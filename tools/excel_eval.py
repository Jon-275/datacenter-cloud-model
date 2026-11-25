"""Topological DAG validator, Excel formula evaluator, and XML cached-value injector."""

from __future__ import annotations

import math
from pathlib import Path
import re
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile

from lxml import etree as E
import numpy_financial as npf
from openpyxl import load_workbook
from openpyxl.utils.cell import column_index_from_string, coordinate_from_string, get_column_letter


MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

TOKEN_RE = re.compile(
    r"""
    (?P<STR>"(?:""|[^"])*")
  | (?P<RANGE>(?:'[^']+'|[A-Za-z0-9_]+)?!\$?[A-Za-z]{1,3}\$?\d+:\$?[A-Za-z]{1,3}\$?\d+|\$?[A-Za-z]{1,3}\$?\d+:\$?[A-Za-z]{1,3}\$?\d+)
  | (?P<REF>(?:'[^']+'|[A-Za-z0-9_]+)?!\$?[A-Za-z]{1,3}\$?\d+)
  | (?P<FUNC>[A-Za-z_][A-Za-z0-9_.]*(?=\s*\())
  | (?P<LOCALREF>\$?[A-Za-z]{1,3}\$?\d+)
  | (?P<NUM>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?%?)
  | (?P<BOOL>\bTRUE\b|\bFALSE\b)
  | (?P<OP><=|>=|<>|[+\-*/^=<>,()])
  | (?P<WS>\s+)
    """,
    re.VERBOSE | re.IGNORECASE,
)


class FormulaEvalError(RuntimeError):
    """Raised on syntax, reference, or circularity error in a workbook formula."""


def norm_addr(addr: str) -> str:
    col, row = coordinate_from_string(addr.replace("$", ""))
    return f"{col.upper()}{row}"


def split_sheet_ref(raw: str, default_sheet: str) -> tuple[str, str]:
    if "!" in raw:
        sh, rest = raw.split("!", 1)
        sh = sh.strip("'")
        return sh, rest
    return default_sheet, raw


def expand_range(sheet: str, start_addr: str, end_addr: str) -> list[list[tuple[str, str]]]:
    c1_str, r1 = coordinate_from_string(start_addr.replace("$", ""))
    c2_str, r2 = coordinate_from_string(end_addr.replace("$", ""))
    c1, c2 = column_index_from_string(c1_str), column_index_from_string(c2_str)
    if c1 > c2:
        c1, c2 = c2, c1
    if r1 > r2:
        r1, r2 = r2, r1
    grid: list[list[tuple[str, str]]] = []
    for r in range(r1, r2 + 1):
        row_cells = [(sheet, f"{get_column_letter(c)}{r}") for c in range(c1, c2 + 1)]
        grid.append(row_cells)
    return grid


def tokenize(formula: str) -> list[tuple[str, str]]:
    expr = formula[1:].strip() if formula.startswith("=") else formula.strip()
    pos = 0
    tokens: list[tuple[str, str]] = []
    while pos < len(expr):
        m = TOKEN_RE.match(expr, pos)
        if not m:
            raise FormulaEvalError(f"Unexpected token at pos {pos} in formula: {formula!r}")
        kind = m.lastgroup
        val = m.group(0)
        pos = m.end()
        if kind != "WS" and kind is not None:
            tokens.append((kind, val))
    return tokens


def extract_dependencies(formula: str, sheet: str) -> set[tuple[str, str]]:
    deps: set[tuple[str, str]] = set()
    for kind, val in tokenize(formula):
        if kind == "RANGE":
            sh, rng = split_sheet_ref(val, sheet)
            a, b = rng.split(":")
            for row in expand_range(sh, a, b):
                deps.update(row)
        elif kind in ("REF", "LOCALREF"):
            sh, addr = split_sheet_ref(val, sheet)
            deps.add((sh, norm_addr(addr)))
    return deps


class Parser:
    def __init__(
        self, tokens: list[tuple[str, str]], sheet: str, values: dict[tuple[str, str], Any], valid_sheets: set[str]
    ):
        self.tokens = tokens
        self.pos = 0
        self.sheet = sheet
        self.values = values
        self.valid_sheets = valid_sheets

    def peek(self) -> tuple[str, str] | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self, expected_val: str | None = None) -> tuple[str, str]:
        tok = self.peek()
        if tok is None:
            raise FormulaEvalError("Unexpected end of formula")
        if expected_val is not None and tok[1] != expected_val:
            raise FormulaEvalError(f"Expected {expected_val!r}, got {tok[1]!r}")
        self.pos += 1
        return tok

    def parse(self) -> Any:
        res = self.parse_comparison()
        if self.peek() is not None:
            raise FormulaEvalError(f"Trailing token {self.peek()!r}")
        return res

    def parse_comparison(self) -> Any:
        left = self.parse_add()
        while (tok := self.peek()) and tok[0] == "OP" and tok[1] in ("=", "<>", "<", "<=", ">", ">="):
            op = self.consume()[1]
            right = self.parse_add()
            if op == "=":
                left = left == right
            elif op == "<>":
                left = left != right
            elif op == "<":
                left = self._num(left) < self._num(right)
            elif op == "<=":
                left = self._num(left) <= self._num(right)
            elif op == ">":
                left = self._num(left) > self._num(right)
            elif op == ">=":
                left = self._num(left) >= self._num(right)
        return left

    def parse_add(self) -> Any:
        left = self.parse_mul()
        while (tok := self.peek()) and tok[0] == "OP" and tok[1] in ("+", "-"):
            op = self.consume()[1]
            right = self.parse_mul()
            left = (self._num(left) + self._num(right)) if op == "+" else (self._num(left) - self._num(right))
        return left

    def parse_mul(self) -> Any:
        left = self.parse_pow()
        while (tok := self.peek()) and tok[0] == "OP" and tok[1] in ("*", "/"):
            op = self.consume()[1]
            right = self.parse_pow()
            if op == "*":
                left = self._num(left) * self._num(right)
            else:
                denom = self._num(right)
                if denom == 0.0:
                    raise ZeroDivisionError("#DIV/0!")
                left = self._num(left) / denom
        return left

    def parse_pow(self) -> Any:
        base = self.parse_unary()
        if (tok := self.peek()) and tok[0] == "OP" and tok[1] == "^":
            self.consume()
            exp = self.parse_pow()
            return self._num(base) ** self._num(exp)
        return base

    def parse_unary(self) -> Any:
        tok = self.peek()
        if tok and tok[0] == "OP" and tok[1] in ("+", "-"):
            op = self.consume()[1]
            val = self._num(self.parse_unary())
            return -val if op == "-" else val
        return self.parse_primary()

    def parse_primary(self) -> Any:
        tok = self.peek()
        if tok is None:
            raise FormulaEvalError("Unexpected EOF in primary")
        kind, val = tok
        if kind == "OP" and val == "(":
            self.consume("(")
            inner = self.parse_comparison()
            self.consume(")")
            return inner
        if kind == "NUM":
            self.consume()
            if val.endswith("%"):
                return float(val[:-1]) / 100.0
            return float(val)
        if kind == "STR":
            self.consume()
            return val[1:-1].replace('""', '"')
        if kind == "BOOL":
            self.consume()
            return val.upper() == "TRUE"
        if kind == "RANGE":
            self.consume()
            sh, rng = split_sheet_ref(val, self.sheet)
            if sh not in self.valid_sheets:
                raise FormulaEvalError(f"#REF! Unknown sheet {sh!r}")
            a, b = rng.split(":")
            grid = expand_range(sh, a, b)
            return [[self.values.get(cell, 0.0) for cell in row] for row in grid]
        if kind in ("REF", "LOCALREF"):
            self.consume()
            sh, addr = split_sheet_ref(val, self.sheet)
            if sh not in self.valid_sheets:
                raise FormulaEvalError(f"#REF! Unknown sheet {sh!r}")
            v = self.values.get((sh, norm_addr(addr)), 0.0)
            return 0.0 if v is None else v
        if kind == "FUNC":
            fn = self.consume()[1].upper()
            if fn.startswith("_XLFN."):
                fn = fn[6:]
            self.consume("(")
            return self.eval_func(fn)
        raise FormulaEvalError(f"Unhandled token {tok!r}")

    def eval_func(self, fn: str) -> Any:
        # Lazy evaluation for IF / IFERROR / ISERROR so un-taken branches don't raise ZeroDivisionError!
        if fn == "IF":
            cond = self.parse_comparison()
            self.consume(",")
            if bool(cond):
                true_val = self.parse_comparison()
                if self.peek() and self.peek()[1] == ",":
                    self.consume(",")
                    self._skip_arg()
                self.consume(")")
                return true_val
            else:
                self._skip_arg()
                false_val: Any = False
                if self.peek() and self.peek()[1] == ",":
                    self.consume(",")
                    false_val = self.parse_comparison()
                self.consume(")")
                return false_val

        if fn == "IFERROR":
            saved = self.pos
            try:
                val = self.parse_comparison()
                self.consume(",")
                self._skip_arg()
                self.consume(")")
                return val
            except (ZeroDivisionError, ValueError, FloatingPointError):
                self.pos = saved
                self._skip_arg()
                self.consume(",")
                fallback = self.parse_comparison()
                self.consume(")")
                return fallback

        if fn == "ISERROR":
            saved = self.pos
            try:
                _ = self.parse_comparison()
                self.consume(")")
                return False
            except (ZeroDivisionError, ValueError, FloatingPointError):
                self.pos = saved
                self._skip_arg()
                self.consume(")")
                return True

        args: list[Any] = []
        if self.peek() and self.peek()[1] != ")":
            while True:
                args.append(self.parse_comparison())
                if self.peek() and self.peek()[1] == ",":
                    self.consume(",")
                else:
                    break
        self.consume(")")

        if fn == "SUM":
            return sum(self._nums(args))
        if fn == "AVERAGE":
            ns = self._nums(args)
            if not ns:
                raise ZeroDivisionError("#DIV/0! Empty AVERAGE")
            return sum(ns) / len(ns)
        if fn == "MIN":
            ns = self._nums(args)
            return min(ns) if ns else 0.0
        if fn == "MAX":
            ns = self._nums(args)
            return max(ns) if ns else 0.0
        if fn == "ABS":
            return abs(self._num(args[0]))
        if fn == "INT":
            return float(math.floor(self._num(args[0])))
        if fn == "ROUND":
            nd = int(round(self._num(args[1]))) if len(args) > 1 else 0
            return round(self._num(args[0]), nd)
        if fn == "ROUNDUP":
            val = self._num(args[0])
            nd = int(round(self._num(args[1]))) if len(args) > 1 else 0
            factor = 10.0**nd
            return math.ceil(val * factor - 1e-12) / factor if val >= 0 else math.floor(val * factor + 1e-12) / factor
        if fn == "MOD":
            return self._num(args[0]) % self._num(args[1])
        if fn == "AND":
            return all(bool(x) for x in self._flat(args))
        if fn == "OR":
            return any(bool(x) for x in self._flat(args))
        if fn == "NOT":
            return not bool(args[0])
        if fn == "CHOOSE":
            idx = int(round(self._num(args[0])))
            if idx < 1 or idx >= len(args):
                raise ValueError(f"CHOOSE index {idx} out of range")
            return args[idx]
        if fn == "INDEX":
            arr = args[0]
            if not isinstance(arr, list):
                return arr
            r_idx = int(round(self._num(args[1])))
            if len(args) >= 3:
                c_idx = int(round(self._num(args[2])))
                return arr[r_idx - 1][c_idx - 1]
            # 1D row or column vector convenience in Excel
            if len(arr) == 1:
                return arr[0][r_idx - 1]
            return arr[r_idx - 1][0]
        if fn == "COUNTIF":
            flat = self._flat([args[0]])
            crit = args[1]
            if isinstance(crit, str) and any(crit.startswith(op) for op in ("<=", ">=", "<>", "<", ">", "=")):
                for op in ("<=", ">=", "<>", "<", ">", "="):
                    if crit.startswith(op):
                        rhs = float(crit[len(op) :])
                        return float(
                            sum(1 for x in flat if isinstance(x, (int, float)) and self._cmp(float(x), op, rhs))
                        )
            return float(sum(1 for x in flat if x == crit))
        if fn == "NPV":
            rate = self._num(args[0])
            cfs = self._nums(args[1:])
            return float(sum(cf / ((1.0 + rate) ** (i + 1)) for i, cf in enumerate(cfs)))
        if fn == "IRR":
            cfs = self._nums([args[0]])
            val = float(npf.irr(cfs))
            if not math.isfinite(val):
                raise ValueError("#NUM! IRR did not converge")
            return val
        raise FormulaEvalError(f"#NAME? Unsupported function {fn}")

    def _skip_arg(self) -> None:
        depth = 0
        while (tok := self.peek()) is not None:
            if tok[0] == "OP" and tok[1] == "(":
                depth += 1
            elif tok[0] == "OP" and tok[1] == ")":
                if depth == 0:
                    return
                depth -= 1
            elif tok[0] == "OP" and tok[1] == "," and depth == 0:
                return
            self.pos += 1

    @staticmethod
    def _cmp(a: float, op: str, b: float) -> bool:
        return {"<=": a <= b, ">=": a >= b, "<>": a != b, "<": a < b, ">": a > b, "=": a == b}[op]

    @staticmethod
    def _num(x: Any) -> float:
        if isinstance(x, bool):
            return 1.0 if x else 0.0
        if isinstance(x, (int, float)):
            return float(x)
        if x is None or x == "":
            return 0.0
        raise ValueError(f"#VALUE! Expected number, got {x!r}")

    def _flat(self, items: list[Any]) -> list[Any]:
        out: list[Any] = []
        for it in items:
            if isinstance(it, list):
                for row in it:
                    if isinstance(row, list):
                        out.extend(row)
                    else:
                        out.append(row)
            else:
                out.append(it)
        return out

    def _nums(self, items: list[Any]) -> list[float]:
        out: list[float] = []
        for x in self._flat(items):
            if isinstance(x, bool):
                continue
            if isinstance(x, (int, float)):
                out.append(float(x))
        return out


def evaluate_workbook_dict(
    literals: dict[tuple[str, str], Any],
    formulas: dict[tuple[str, str], str],
    valid_sheets: set[str],
) -> tuple[dict[tuple[str, str], Any], list[tuple[str, str]]]:
    """Topologically sort and evaluate all formulas. Raises FormulaEvalError on any cycle or error."""
    deps_map: dict[tuple[str, str], set[tuple[str, str]]] = {}
    rev_map: dict[tuple[str, str], list[tuple[str, str]]] = {k: [] for k in formulas}
    in_deg: dict[tuple[str, str], int] = {}

    for node, f_str in formulas.items():
        raw_deps = extract_dependencies(f_str, node[0])
        for sh, _ in raw_deps:
            if sh not in valid_sheets:
                raise FormulaEvalError(f"#REF! Invalid sheet {sh!r} in {node[0]}!{node[1]}: {f_str}")
        f_deps = {d for d in raw_deps if d in formulas}
        deps_map[node] = f_deps
        in_deg[node] = len(f_deps)
        for d in f_deps:
            rev_map[d].append(node)

    queue = [n for n, deg in in_deg.items() if deg == 0]
    topo_order: list[tuple[str, str]] = []
    idx = 0
    while idx < len(queue):
        curr = queue[idx]
        idx += 1
        topo_order.append(curr)
        for nxt in rev_map[curr]:
            in_deg[nxt] -= 1
            if in_deg[nxt] == 0:
                queue.append(nxt)

    if len(topo_order) != len(formulas):
        cycled = [n for n, deg in in_deg.items() if deg > 0][:10]
        raise FormulaEvalError(
            f"Circular reference detected among {len(formulas) - len(topo_order)} cells, e.g. {cycled}"
        )

    values: dict[tuple[str, str], Any] = dict(literals)
    for node in topo_order:
        f_str = formulas[node]
        try:
            toks = tokenize(f_str)
            val = Parser(toks, node[0], values, valid_sheets).parse()
        except Exception as exc:
            raise FormulaEvalError(f"Evaluation failed at {node[0]}!{node[1]} ({f_str}): {exc}") from exc
        values[node] = val

    return values, topo_order


def load_workbook_cells(xlsx_path: Path) -> tuple[dict[tuple[str, str], Any], dict[tuple[str, str], str], set[str]]:
    wb = load_workbook(xlsx_path, data_only=False)
    valid_sheets = set(wb.sheetnames)
    literals: dict[tuple[str, str], Any] = {}
    formulas: dict[tuple[str, str], str] = {}
    for sname in wb.sheetnames:
        ws = wb[sname]
        for row in ws.iter_rows():
            for cell in row:
                if cell.value is None:
                    continue
                key = (sname, cell.coordinate)
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    formulas[key] = cell.value
                else:
                    literals[key] = cell.value
    return literals, formulas, valid_sheets


def evaluate_and_inject_cached_values(xlsx_path: Path) -> dict[tuple[str, str], Any]:
    """Evaluate all formulas in xlsx_path, verify 0 errors/cycles, and inject <v> cached results + fullCalcOnLoad."""
    literals, formulas, valid_sheets = load_workbook_cells(xlsx_path)
    values, _ = evaluate_workbook_dict(literals, formulas, valid_sheets)

    tmp_path = xlsx_path.with_suffix(".tmp.xlsx")
    parser = E.XMLParser(resolve_entities=False, load_dtd=False, no_network=True, huge_tree=True)

    with ZipFile(xlsx_path, "r") as zin:
        wb_xml = E.fromstring(zin.read("xl/workbook.xml"), parser)
        rels_xml = E.fromstring(zin.read("xl/_rels/workbook.xml.rels"), parser)
        rel_targets = {r.get("Id"): r.get("Target") for r in rels_xml}
        sheet_part_to_name: dict[str, str] = {}
        for s in wb_xml.find(MAIN_NS + "sheets"):
            rid = s.get(REL_NS + "id")
            tgt = rel_targets[rid]
            part = tgt.lstrip("/") if tgt.startswith("/") else f"xl/{tgt}"
            sheet_part_to_name[part] = s.get("name")

        # Ensure calcPr forces full recalculation on open in desktop Excel
        calc_pr = wb_xml.find(MAIN_NS + "calcPr")
        if calc_pr is None:
            calc_pr = E.SubElement(wb_xml, MAIN_NS + "calcPr")
        calc_pr.attrib.update({"calcMode": "auto", "fullCalcOnLoad": "1", "forceFullCalc": "1"})

        with ZipFile(tmp_path, "w", compression=ZIP_DEFLATED, compresslevel=6) as zout:
            for item in zin.infolist():
                part = item.filename
                raw = zin.read(item)
                if part == "xl/workbook.xml":
                    raw = E.tostring(wb_xml, encoding="UTF-8", xml_declaration=True)
                elif part in sheet_part_to_name:
                    sname = sheet_part_to_name[part]
                    sroot = E.fromstring(raw, parser)
                    for c_el in sroot.iter(MAIN_NS + "c"):
                        f_el = c_el.find(MAIN_NS + "f")
                        if f_el is not None:
                            addr = c_el.get("r")
                            val = values.get((sname, addr))
                            for old_v in c_el.findall(MAIN_NS + "v"):
                                c_el.remove(old_v)
                            c_el.attrib.pop("t", None)
                            if isinstance(val, bool):
                                c_el.set("t", "b")
                                E.SubElement(c_el, MAIN_NS + "v").text = "1" if val else "0"
                            elif isinstance(val, (int, float)) and math.isfinite(float(val)):
                                E.SubElement(c_el, MAIN_NS + "v").text = repr(float(val))
                            elif isinstance(val, str):
                                c_el.set("t", "str")
                                E.SubElement(c_el, MAIN_NS + "v").text = val
                    raw = E.tostring(sroot, encoding="UTF-8", xml_declaration=True)
                zout.writestr(part, raw)

    tmp_path.replace(xlsx_path)
    return values
