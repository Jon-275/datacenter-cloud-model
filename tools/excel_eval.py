"""Topological DAG validator, pre-compiled AST Excel formula evaluator, and XML cached-value injector."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, localcontext
from functools import lru_cache
import math
import os
from pathlib import Path
import re
from typing import Any
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from lxml import etree as E
import numpy_financial as npf
from openpyxl import load_workbook
from openpyxl.utils.cell import column_index_from_string, coordinate_from_string, get_column_letter


MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
FIXED_ZIP_DT = (2026, 1, 1, 0, 0, 0)

TOKEN_RE = re.compile(
    r"""
    (?P<STR>"(?:""|[^"])*")
  | (?P<RANGE>(?:'(?:''|[^'])+'|[A-Za-z0-9_]+)?!\$?[A-Za-z]{1,3}\$?\d+:\$?[A-Za-z]{1,3}\$?\d+|\$?[A-Za-z]{1,3}\$?\d+:\$?[A-Za-z]{1,3}\$?\d+)
  | (?P<REF>(?:'(?:''|[^'])+'|[A-Za-z0-9_]+)?!\$?[A-Za-z]{1,3}\$?\d+)
  | (?P<FUNC>[A-Za-z_][A-Za-z0-9_.]*(?=\s*\())
  | (?P<BOOL>\bTRUE\b|\bFALSE\b)
  | (?P<LOCALREF>\$?[A-Za-z]{1,3}\$?\d+)
  | (?P<NUM>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?%?)
  | (?P<OP><=|>=|<>|[+\-*/^&=<>,()])
  | (?P<WS>\s+)
    """,
    re.VERBOSE | re.IGNORECASE,
)


class FormulaEvalError(RuntimeError):
    """Raised on syntax, reference, or circularity error in a workbook formula."""


@lru_cache(maxsize=16_384)
def norm_addr(addr: str) -> str:
    col, row = coordinate_from_string(addr.replace("$", ""))
    return f"{col.upper()}{row}"


def split_sheet_ref(raw: str, default_sheet: str) -> tuple[str, str]:
    if "!" in raw:
        sh, rest = raw.split("!", 1)
        if sh.startswith("'") and sh.endswith("'"):
            sh = sh[1:-1].replace("''", "'")
        return sh, rest
    return default_sheet, raw


@lru_cache(maxsize=4_096)
def expand_range(sheet: str, start_addr: str, end_addr: str) -> tuple[tuple[tuple[str, str], ...], ...]:
    c1_str, r1 = coordinate_from_string(start_addr.replace("$", ""))
    c2_str, r2 = coordinate_from_string(end_addr.replace("$", ""))
    c1, c2 = column_index_from_string(c1_str), column_index_from_string(c2_str)
    if c1 > c2:
        c1, c2 = c2, c1
    if r1 > r2:
        r1, r2 = r2, r1
    return tuple(tuple((sheet, f"{get_column_letter(c)}{r}") for c in range(c1, c2 + 1)) for r in range(r1, r2 + 1))


def tokenize(formula: str) -> list[tuple[str, str]]:
    expr = formula[1:].strip() if formula.startswith("=") else formula.strip()
    pos = 0
    tokens: list[tuple[str, str]] = []
    for m in TOKEN_RE.finditer(expr):
        if m.start() != pos:
            raise FormulaEvalError(f"Unexpected token at pos {pos} in formula: {formula!r}")
        kind = m.lastgroup
        val = m.group(0)
        pos = m.end()
        if kind != "WS" and kind is not None:
            tokens.append((kind, val))
    if pos != len(expr):
        raise FormulaEvalError(f"Unexpected token at pos {pos} in formula: {formula!r}")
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


def format_three_decimal_amount(value: float, *, group_digits: bool) -> str:
    """Match Excel's midpoint rounding for three-decimal currency displays."""
    amount = Decimal(format(value, ".15g"))
    with localcontext() as context:
        context.rounding = ROUND_HALF_UP
        return format(amount, ",.3f" if group_digits else ".3f")


def format_excel_text(value: Any, fmt_code: str) -> str:
    """Format a scalar using common Excel TEXT() format codes."""
    if isinstance(value, str) and not fmt_code.startswith("@"):
        return value
    if fmt_code == "@" or value is None:
        return "" if value is None else str(value)
    num = _to_num(value)
    sections = fmt_code.split(";")
    if num < 0 and len(sections) >= 2:
        sec = sections[1]
        num = abs(num)
    elif num == 0 and len(sections) >= 3:
        sec = sections[2]
    else:
        sec = sections[0]

    # Strip quoted literal suffixes/prefixes cleanly while preserving them
    prefix = ""
    suffix = ""
    core = sec
    if core.startswith("$"):
        prefix = "$"
        core = core[1:]
    m_suf = re.search(r'(?:"([^"]*)"|([xX]))$', core)
    if m_suf:
        suffix = m_suf.group(1) if m_suf.group(1) is not None else m_suf.group(2)
        core = core[: m_suf.start()]

    if "E+" in core.upper() or "E-" in core.upper():
        dec_m = re.search(r"\.(0+)[eE]", core)
        nd = len(dec_m.group(1)) if dec_m else 6
        return f"{prefix}{num:.{nd}E}{suffix}"

    is_pct = core.endswith("%")
    if is_pct:
        num *= 100.0
        core = core[:-1]
        suffix = "%" + suffix

    use_comma = "," in core
    dec_m = re.search(r"\.([0#]+)", core)
    nd = len(dec_m.group(1)) if dec_m else 0
    if prefix == "$" and nd == 3 and not is_pct:
        return f"{prefix}{format_three_decimal_amount(num, group_digits=use_comma)}{suffix}"
    fmt_str = f",.{nd}f" if use_comma else f".{nd}f"
    return f"{prefix}{format(num, fmt_str)}{suffix}"


def _to_num(x: Any) -> float:
    if isinstance(x, bool):
        return 1.0 if x else 0.0
    if isinstance(x, (int, float)):
        return float(x)
    if x is None or x == "":
        return 0.0
    raise ValueError(f"#VALUE! Expected number, got {x!r}")


def _to_str(x: Any) -> str:
    if x is None:
        return ""
    if isinstance(x, bool):
        return "TRUE" if x else "FALSE"
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return str(x)


def _excel_eq(a: Any, b: Any) -> bool:
    a_norm = 0.0 if a is None else a
    b_norm = 0.0 if b is None else b
    if isinstance(a, str) and isinstance(b, str):
        return a.lower() == b.lower()
    if a is None and b == "":
        return True
    if b is None and a == "":
        return True
    return bool(a_norm == b_norm)


def _flat(items: list[Any]) -> list[Any]:
    out: list[Any] = []
    for it in items:
        if isinstance(it, (list, tuple)):
            for row in it:
                if isinstance(row, (list, tuple)):
                    out.extend(row)
                else:
                    out.append(row)
        else:
            out.append(it)
    return out


def _nums(items: list[Any]) -> list[float]:
    out: list[float] = []
    for x in _flat(items):
        if isinstance(x, bool):
            continue
        if isinstance(x, (int, float)):
            out.append(float(x))
    return out


def _cmp_num(a: float, op: str, b: float) -> bool:
    if op == "<=":
        return a <= b
    if op == ">=":
        return a >= b
    if op == "<>":
        return a != b
    if op == "<":
        return a < b
    if op == ">":
        return a > b
    return a == b


class ASTCompiler:
    """Compile tokenized Excel formulas into fast tuple-AST nodes."""

    def __init__(
        self,
        tokens: list[tuple[str, str]],
        sheet: str,
        valid_sheets: set[str],
        formula_cells: dict[tuple[str, str], str] | None = None,
    ):
        """Bind formula presence to the current workbook graph, independent of its cached results."""
        self.formula_cells = formula_cells
        self.tokens = tokens
        self.pos = 0
        self.sheet = sheet
        self.valid_sheets = valid_sheets
        self.dependencies: set[tuple[str, str]] = set()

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

    def compile(self) -> tuple[Any, ...]:
        node = self.parse_comparison()
        if self.peek() is not None:
            raise FormulaEvalError(f"Trailing token {self.peek()!r}")
        return node

    def parse_comparison(self) -> tuple[Any, ...]:
        left = self.parse_concat()
        while (tok := self.peek()) and tok[0] == "OP" and tok[1] in ("=", "<>", "<", "<=", ">", ">="):
            op = self.consume()[1]
            right = self.parse_concat()
            left = ("CMP", op, left, right)
        return left

    def parse_concat(self) -> tuple[Any, ...]:
        left = self.parse_add()
        while (tok := self.peek()) and tok[0] == "OP" and tok[1] == "&":
            self.consume()
            right = self.parse_add()
            left = ("CONCAT", left, right)
        return left

    def parse_add(self) -> tuple[Any, ...]:
        left = self.parse_mul()
        while (tok := self.peek()) and tok[0] == "OP" and tok[1] in ("+", "-"):
            op = self.consume()[1]
            right = self.parse_mul()
            left = ("BIN", op, left, right)
        return left

    def parse_mul(self) -> tuple[Any, ...]:
        left = self.parse_pow()
        while (tok := self.peek()) and tok[0] == "OP" and tok[1] in ("*", "/"):
            op = self.consume()[1]
            right = self.parse_pow()
            left = ("BIN", op, left, right)
        return left

    def parse_pow(self) -> tuple[Any, ...]:
        base = self.parse_unary()
        if (tok := self.peek()) and tok[0] == "OP" and tok[1] == "^":
            self.consume()
            exp = self.parse_pow()
            return ("BIN", "^", base, exp)
        return base

    def parse_unary(self) -> tuple[Any, ...]:
        tok = self.peek()
        if tok and tok[0] == "OP" and tok[1] in ("+", "-"):
            op = self.consume()[1]
            inner = self.parse_unary()
            return ("NEG", inner) if op == "-" else ("POS", inner)
        return self.parse_primary()

    def parse_primary(self) -> tuple[Any, ...]:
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
            num = float(val[:-1]) / 100.0 if val.endswith("%") else float(val)
            return ("LIT", num)
        if kind == "STR":
            self.consume()
            return ("LIT", val[1:-1].replace('""', '"'))
        if kind == "BOOL":
            self.consume()
            return ("LIT", val.upper() == "TRUE")
        if kind == "RANGE":
            self.consume()
            sh, rng = split_sheet_ref(val, self.sheet)
            if sh not in self.valid_sheets:
                raise FormulaEvalError(f"#REF! Unknown sheet {sh!r}")
            a, b = rng.split(":")
            grid = expand_range(sh, a, b)
            for row in grid:
                self.dependencies.update(row)
            return ("RANGE", grid)
        if kind in ("REF", "LOCALREF"):
            self.consume()
            sh, addr = split_sheet_ref(val, self.sheet)
            if sh not in self.valid_sheets:
                raise FormulaEvalError(f"#REF! Unknown sheet {sh!r}")
            reference = (sh, norm_addr(addr))
            self.dependencies.add(reference)
            return ("REF", reference)
        if kind == "FUNC":
            fn = self.consume()[1].upper()
            if fn.startswith("_XLFN."):
                fn = fn[6:]
            self.consume("(")
            args: list[tuple[Any, ...]] = []
            if self.peek() and self.peek()[1] != ")":
                while True:
                    args.append(self.parse_comparison())
                    if self.peek() and self.peek()[1] == ",":
                        self.consume(",")
                    else:
                        break
            self.consume(")")
            if fn == "ISFORMULA":
                if len(args) != 1 or args[0][0] != "REF" or self.formula_cells is None:
                    raise FormulaEvalError("ISFORMULA requires one cell in a compiled workbook")
                return ("LIT", args[0][1] in self.formula_cells)
            return ("FUNC", fn, tuple(args))
        raise FormulaEvalError(f"Unhandled token {tok!r}")


def _eval_ast(node: tuple[Any, ...], values: dict[tuple[str, str], Any]) -> Any:
    op = node[0]
    if op == "LIT":
        return node[1]
    if op == "REF":
        return values.get(node[1])
    if op == "RANGE":
        return [[values.get(cell) for cell in row] for row in node[1]]
    if op == "NEG":
        return -_to_num(_eval_ast(node[1], values))
    if op == "POS":
        return _to_num(_eval_ast(node[1], values))
    if op == "CONCAT":
        return _to_str(_eval_ast(node[1], values)) + _to_str(_eval_ast(node[2], values))
    if op == "BIN":
        bop = node[1]
        lv = _to_num(_eval_ast(node[2], values))
        rv = _to_num(_eval_ast(node[3], values))
        if bop == "+":
            return lv + rv
        if bop == "-":
            return lv - rv
        if bop == "*":
            return lv * rv
        if bop == "/":
            if rv == 0.0:
                raise ZeroDivisionError("#DIV/0!")
            return lv / rv
        res_pow = lv**rv
        if isinstance(res_pow, complex) or not math.isfinite(float(res_pow)):
            raise ValueError("#NUM!")
        return float(res_pow)
    if op == "CMP":
        cop = node[1]
        lv = _eval_ast(node[2], values)
        rv = _eval_ast(node[3], values)
        if cop == "=":
            return _excel_eq(lv, rv)
        if cop == "<>":
            return not _excel_eq(lv, rv)
        return _cmp_num(_to_num(lv), cop, _to_num(rv))
    if op == "FUNC":
        fn: str = node[1]
        raw_args: tuple[tuple[Any, ...], ...] = node[2]
        if fn == "HYPERLINK":
            location = _eval_ast(raw_args[0], values)
            if (
                len(raw_args) != 2
                or not isinstance(location, str)
                or not re.fullmatch(r"#(?:'Inputs'|Inputs)!\$?[A-I]\$?[1-9][0-9]{0,2}", location)
            ):
                raise FormulaEvalError("Only internal Inputs links are supported")
            label = _eval_ast(raw_args[1], values)
            if label != "Edit " + location.split("!")[1].replace("$", ""):
                raise FormulaEvalError("Edit label does not match its destination")
            return label
        if fn == "IF":
            cond = _eval_ast(raw_args[0], values)
            if bool(cond):
                return _eval_ast(raw_args[1], values)
            return _eval_ast(raw_args[2], values) if len(raw_args) >= 3 else False
        if fn == "IFERROR":
            try:
                return _eval_ast(raw_args[0], values)
            except (ZeroDivisionError, ValueError, FloatingPointError, IndexError):
                return _eval_ast(raw_args[1], values)
        if fn == "ISERROR":
            try:
                _ = _eval_ast(raw_args[0], values)
                return False
            except (ZeroDivisionError, ValueError, FloatingPointError, IndexError):
                return True
        if fn == "ISBLANK":
            target = raw_args[0]
            if target[0] == "REF":
                raw_v = values.get(target[1])
                return raw_v is None or raw_v == ""
            val = _eval_ast(target, values)
            return val is None or val == ""
        if fn == "CHOOSE":
            idx = int(round(_to_num(_eval_ast(raw_args[0], values))))
            if idx < 1 or idx >= len(raw_args):
                raise ValueError(f"CHOOSE index {idx} out of range")
            return _eval_ast(raw_args[idx], values)
        if fn == "INDEX" and raw_args[0][0] == "RANGE":
            grid = raw_args[0][1]
            r_idx = int(round(_to_num(_eval_ast(raw_args[1], values))))
            if len(raw_args) >= 3:
                c_idx = int(round(_to_num(_eval_ast(raw_args[2], values))))
                if r_idx < 1 or r_idx > len(grid) or c_idx < 1 or c_idx > len(grid[r_idx - 1]):
                    raise IndexError("#REF! INDEX 2D coordinate out of range")
                res = values.get(grid[r_idx - 1][c_idx - 1])
                return 0.0 if res is None else res
            if len(grid) == 1:
                if r_idx < 1 or r_idx > len(grid[0]):
                    raise IndexError("#REF! INDEX 1D column coordinate out of range")
                res = values.get(grid[0][r_idx - 1])
                return 0.0 if res is None else res
            if r_idx < 1 or r_idx > len(grid):
                raise IndexError("#REF! INDEX 1D row coordinate out of range")
            res = values.get(grid[r_idx - 1][0])
            return 0.0 if res is None else res
        if fn == "SUM":
            ns_sum: list[float] = []
            for a in raw_args:
                if a[0] == "RANGE":
                    for row in a[1]:
                        for cell in row:
                            v = values.get(cell)
                            if type(v) in (int, float):
                                ns_sum.append(float(v))
                elif a[0] == "REF":
                    v = values.get(a[1])
                    if type(v) in (int, float):
                        ns_sum.append(float(v))
                else:
                    ev_a = _eval_ast(a, values)
                    if isinstance(ev_a, list):
                        for x in _flat([ev_a]):
                            if type(x) in (int, float):
                                ns_sum.append(float(x))
                    elif type(ev_a) in (int, float):
                        ns_sum.append(float(ev_a))
            return float(sum(ns_sum))

        args = [_eval_ast(a, values) for a in raw_args]
        if fn == "TRUE":
            return True
        if fn == "FALSE":
            return False
        if fn == "SUM":
            return sum(_nums(args))
        if fn == "AVERAGE":
            ns = _nums(args)
            if not ns:
                raise ZeroDivisionError("#DIV/0! Empty AVERAGE")
            return sum(ns) / len(ns)
        if fn == "MIN":
            ns = _nums(args)
            return min(ns) if ns else 0.0
        if fn == "MAX":
            ns = _nums(args)
            return max(ns) if ns else 0.0
        if fn == "COUNT":
            return float(sum(1 for x in _flat(args) if isinstance(x, (int, float)) and not isinstance(x, bool)))
        if fn == "COUNTA":
            return float(sum(1 for x in _flat(args) if x not in (None, "")))
        if fn == "SUMPRODUCT":
            arrays = [[_to_num(x) if isinstance(x, (int, float, bool)) else 0.0 for x in _flat([a])] for a in args]
            if not arrays or len({len(a) for a in arrays}) != 1:
                raise ValueError("#VALUE! SUMPRODUCT length mismatch")
            total = 0.0
            for i in range(len(arrays[0])):
                prod = 1.0
                for arr in arrays:
                    prod *= arr[i]
                total += prod
            return total
        if fn == "ABS":
            if isinstance(args[0], list):
                raise ValueError("#VALUE! Scalar ABS applied to range without CSE")
            return abs(_to_num(args[0]))
        if fn == "INT":
            return float(math.floor(_to_num(args[0])))
        if fn == "ROUND":
            nd = int(round(_to_num(args[1]))) if len(args) > 1 else 0
            return round(_to_num(args[0]), nd)
        if fn == "ROUNDUP":
            val = _to_num(args[0])
            nd = int(round(_to_num(args[1]))) if len(args) > 1 else 0
            factor = 10.0**nd
            return math.ceil(val * factor - 1e-12) / factor if val >= 0 else math.floor(val * factor + 1e-12) / factor
        if fn == "MOD":
            return _to_num(args[0]) % _to_num(args[1])
        if fn == "AND":
            return all(bool(x) for x in _flat(args))
        if fn == "OR":
            return any(bool(x) for x in _flat(args))
        if fn == "NOT":
            return not bool(args[0])
        if fn == "ISNUMBER":
            return isinstance(args[0], (int, float)) and not isinstance(args[0], bool)
        if fn == "ISTEXT":
            return isinstance(args[0], str)
        if fn == "N":
            x = args[0]
            if isinstance(x, bool):
                return 1.0 if x else 0.0
            return float(x) if isinstance(x, (int, float)) else 0.0
        if fn == "TEXT":
            return format_excel_text(args[0], str(args[1]))
        if fn == "LEN":
            return float(len(_to_str(args[0])))
        if fn == "TRIM":
            return " ".join(_to_str(args[0]).split())
        if fn == "LEFT":
            n = int(round(_to_num(args[1]))) if len(args) > 1 else 1
            return _to_str(args[0])[: max(0, n)]
        if fn == "RIGHT":
            n = int(round(_to_num(args[1]))) if len(args) > 1 else 1
            s = _to_str(args[0])
            return "" if n <= 0 else s[-n:]
        if fn == "SUBSTITUTE":
            s, old, new = _to_str(args[0]), _to_str(args[1]), _to_str(args[2])
            if len(args) >= 4:
                occ = int(round(_to_num(args[3])))
                parts = s.split(old)
                if occ < 1 or occ >= len(parts):
                    return s
                return old.join(parts[:occ]) + new + old.join(parts[occ:])
            return s.replace(old, new)
        if fn == "CHOOSE":
            idx = int(round(_to_num(args[0])))
            if idx < 1 or idx >= len(args):
                raise ValueError(f"CHOOSE index {idx} out of range")
            return args[idx]
        if fn == "INDEX":
            arr = args[0]
            if not isinstance(arr, list):
                return 0.0 if arr is None else arr
            r_idx = int(round(_to_num(args[1])))
            if len(args) >= 3:
                c_idx = int(round(_to_num(args[2])))
                if r_idx < 1 or r_idx > len(arr) or c_idx < 1 or c_idx > len(arr[r_idx - 1]):
                    raise IndexError("#REF! INDEX 2D coordinate out of range")
                res = arr[r_idx - 1][c_idx - 1]
                return 0.0 if res is None else res
            if len(arr) == 1:
                if r_idx < 1 or r_idx > len(arr[0]):
                    raise IndexError("#REF! INDEX 1D column coordinate out of range")
                res = arr[0][r_idx - 1]
                return 0.0 if res is None else res
            if r_idx < 1 or r_idx > len(arr):
                raise IndexError("#REF! INDEX 1D row coordinate out of range")
            res = arr[r_idx - 1][0]
            return 0.0 if res is None else res
        if fn == "COUNTIF":
            flat = _flat([args[0]])
            crit = args[1]
            if isinstance(crit, str) and any(crit.startswith(op2) for op2 in ("<=", ">=", "<>", "<", ">", "=")):
                for op2 in ("<=", ">=", "<>", "<", ">", "="):
                    if crit.startswith(op2):
                        rhs_str = crit[len(op2) :]
                        try:
                            rhs = float(rhs_str)
                            return float(
                                sum(
                                    1
                                    for x in flat
                                    if isinstance(x, (int, float))
                                    and not isinstance(x, bool)
                                    and _cmp_num(float(x), op2, rhs)
                                )
                            )
                        except ValueError:
                            if op2 == "<>":
                                return float(sum(1 for x in flat if not _excel_eq(x, rhs_str)))
                            if op2 == "=":
                                return float(sum(1 for x in flat if _excel_eq(x, rhs_str)))
            return float(sum(1 for x in flat if _excel_eq(x, crit)))
        if fn == "NPV":
            rate = _to_num(args[0])
            cfs = _nums(args[1:])
            return float(sum(cf / ((1.0 + rate) ** (i + 1)) for i, cf in enumerate(cfs)))
        if fn == "IRR":
            cfs = _nums([args[0]])
            val = float(npf.irr(cfs))
            if not math.isfinite(val):
                raise ValueError("#NUM! IRR did not converge")
            return val
        raise FormulaEvalError(f"#NAME? Unsupported function {fn}")
    raise FormulaEvalError(f"Unknown AST op {op!r}")


@dataclass(frozen=True)
class CompiledWorkbook:
    topo_order: tuple[tuple[str, str], ...]
    compiled_nodes: tuple[tuple[tuple[str, str], str, tuple[Any, ...]], ...]

    def evaluate(self, literals: dict[tuple[str, str], Any]) -> dict[tuple[str, str], Any]:
        values: dict[tuple[str, str], Any] = dict(literals)
        for key, f_str, ast_node in self.compiled_nodes:
            try:
                res = _eval_ast(ast_node, values)
                if isinstance(res, complex) or (isinstance(res, float) and not math.isfinite(res)):
                    raise ValueError("#NUM!")
                values[key] = 0.0 if res is None else res
            except Exception as exc:
                raise FormulaEvalError(f"Evaluation failed at {key[0]}!{key[1]} ({f_str}): {exc}") from exc
        return values


def compile_workbook(formulas: dict[tuple[str, str], str], valid_sheets: set[str]) -> CompiledWorkbook:
    """Validate sheet references, run Kahn topological sort, and pre-compile all formulas to AST."""
    return _compile_graph(tuple(formulas.items()), frozenset(valid_sheets))


@lru_cache(maxsize=1)
def _compile_graph(entries: tuple[tuple[tuple[str, str], str], ...], sheets: frozenset[str]) -> CompiledWorkbook:
    """Reuse only the last exact formula graph, never input values or calculated results."""
    formulas = dict(entries)
    valid_sheets = set(sheets)
    rev_map: dict[tuple[str, str], list[tuple[str, str]]] = {k: [] for k in formulas}
    in_deg: dict[tuple[str, str], int] = {}
    compiled: dict[tuple[str, str], tuple[Any, ...]] = {}

    for node, f_str in formulas.items():
        if "None" in f_str and "None" in re.sub(r'"(?:""|[^"])*"', "", f_str):
            raise FormulaEvalError(f"Unbound None coordinate in {node[0]}!{node[1]}: {f_str}")
        try:
            compiler = ASTCompiler(tokenize(f_str), node[0], valid_sheets, formulas)
            compiled[node] = compiler.compile()
        except Exception as exc:
            raise FormulaEvalError(f"Compile failed at {node[0]}!{node[1]} ({f_str}): {exc}") from exc
        f_deps = {d for d in compiler.dependencies if d in formulas}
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

    compiled_nodes = tuple((node, formulas[node], compiled[node]) for node in topo_order)
    return CompiledWorkbook(topo_order=tuple(topo_order), compiled_nodes=compiled_nodes)


def evaluate_workbook_dict(
    literals: dict[tuple[str, str], Any],
    formulas: dict[tuple[str, str], str],
    valid_sheets: set[str],
) -> tuple[dict[tuple[str, str], Any], list[tuple[str, str]]]:
    """Topologically sort and evaluate all formulas. Raises FormulaEvalError on any cycle or error."""
    compiled = compile_workbook(formulas, valid_sheets)
    return compiled.evaluate(literals), list(compiled.topo_order)


def load_workbook_cells(xlsx_path: Path) -> tuple[dict[tuple[str, str], Any], dict[tuple[str, str], str], set[str]]:
    with Path(xlsx_path).open("rb") as fh:
        wb = load_workbook(fh, data_only=False, read_only=True)
        try:
            valid_sheets = set(wb.sheetnames)
            literals: dict[tuple[str, str], Any] = {}
            formulas: dict[tuple[str, str], str] = {}
            for sname in wb.sheetnames:
                ws = wb[sname]
                ws.reset_dimensions()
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
        finally:
            wb.close()


def reserve_workbook_staging_file(target: Path) -> Path:
    """Reserve a unique file beside the destination using normal output permissions."""
    candidate = target.with_name(f".{target.stem}.{uuid4().hex}{target.suffix}")
    with candidate.open("xb"):
        pass
    return candidate


def write_deterministic_zip(target_path: Path, entries: dict[str, bytes]) -> None:
    """Write zip entries in deterministic sorted order with fixed epoch timestamps."""
    target_path = Path(target_path)
    tmp_path = reserve_workbook_staging_file(target_path)
    try:
        with ZipFile(tmp_path, "w", compression=ZIP_DEFLATED, compresslevel=6) as zout:
            for name in sorted(entries.keys()):
                zi = ZipInfo(filename=name, date_time=FIXED_ZIP_DT)
                zi.compress_type = ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                zout.writestr(zi, entries[name])
        os.replace(tmp_path, target_path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def evaluate_and_inject_cached_values(xlsx_path: Path) -> dict[tuple[str, str], Any]:
    """Evaluate all formulas in xlsx_path, verify 0 errors/cycles, and inject <v> cached results + fullCalcOnLoad."""
    literals, formulas, valid_sheets = load_workbook_cells(xlsx_path)
    values, _ = evaluate_workbook_dict(literals, formulas, valid_sheets)

    parser = E.XMLParser(resolve_entities=False, load_dtd=False, no_network=True, huge_tree=False)
    entries: dict[str, bytes] = {}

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

        calc_pr = wb_xml.find(MAIN_NS + "calcPr")
        if calc_pr is None:
            calc_pr = E.SubElement(wb_xml, MAIN_NS + "calcPr")
        calc_pr.attrib.update({"calcMode": "auto", "fullCalcOnLoad": "1", "forceFullCalc": "1"})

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
                        key = (sname, addr)
                        if key not in formulas or key not in values:
                            raise FormulaEvalError(f"Missing evaluated formula at {sname}!{addr}")
                        val = values[key]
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
            entries[part] = raw

    write_deterministic_zip(xlsx_path, entries)
    return values
