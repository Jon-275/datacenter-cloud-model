"""Deterministic pure-Python 4-page Tagged PDF 1.7 IC report and PNG preview renderer."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
import os
from pathlib import Path
import re
from typing import Any
from zipfile import ZipFile
import zlib

from lxml import etree as ET
from openpyxl import load_workbook
from openpyxl.utils.cell import get_column_letter, range_boundaries
from PIL import Image
from PIL.PngImagePlugin import PngInfo
import pypdfium2 as pdfium

from excel_eval import evaluate_workbook_dict, load_workbook_cells


PAGE_W = 612.0
PAGE_H = 792.0
X_LEFT = 28.0
X_RIGHT = 584.0
CONTENT_W = X_RIGHT - X_LEFT  # 556.0 pt

MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
ERROR_TOKENS: tuple[str, ...] = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "Err:")
REQUIRED_REPORT_SHEETS: tuple[str, ...] = ("Summary", "Three Statements", "Unit Economics", "Debt & Preferred")
SAFE_XML_PARSER = ET.XMLParser(
    resolve_entities=False,
    load_dtd=False,
    no_network=True,
    huge_tree=False,
)

DEFAULT_SUMMARY_BREAKS: tuple[int, int, int] = (36, 72, 108)
FOOTER_LEFT_TEXT = "Synthetic 100 MW reference benchmark"

PAGE_BOOKMARKS: tuple[str, ...] = (
    "1. Financial Summary & Returns",
    "2. Unit Economics & Workload Costs",
    "3. Capital Stack & Lender Covenants",
    "4. Model Assumptions & Top 10 Drivers",
)

PAGE_PNG_NAMES: tuple[str, ...] = (
    "summary.png",
    "unit-economics.png",
    "capital-covenants.png",
    "input-decisions.png",
)

# RGB tuples in [0.0, 1.0]
C_NAVY = (0x18 / 255.0, 0x2C / 255.0, 0x42 / 255.0)
C_TEAL = (0x12 / 255.0, 0x67 / 255.0, 0x61 / 255.0)
C_BLUE = (0x13 / 255.0, 0x5A / 255.0, 0x9C / 255.0)
C_SLATE = (0x3E / 255.0, 0x68 / 255.0, 0x6A / 255.0)
C_STEEL = (0x48 / 255.0, 0x61 / 255.0, 0x7A / 255.0)
C_GRAY = (0x71 / 255.0, 0x80 / 255.0, 0x90 / 255.0)
C_MUTED = (0x45 / 255.0, 0x5A / 255.0, 0x6C / 255.0)
C_AMBER = (0xB4 / 255.0, 0x53 / 255.0, 0x09 / 255.0)
C_WHITE = (1.0, 1.0, 1.0)
C_BAND = (0xED / 255.0, 0xF4 / 255.0, 0xF7 / 255.0)
C_SUBTOTAL = (0xEB / 255.0, 0xF1 / 255.0, 0xF6 / 255.0)
C_ZEBRA = (0xF8 / 255.0, 0xFA / 255.0, 0xFC / 255.0)
C_OK_BG = (0xD4 / 255.0, 0xED / 255.0, 0xDA / 255.0)
C_TOP10_BG = (0xCB / 255.0, 0xEA / 255.0, 0xE4 / 255.0)
C_TOP10_FG = (0x0B / 255.0, 0x3D / 255.0, 0x39 / 255.0)
C_GRID = (0xCB / 255.0, 0xD5 / 255.0, 0xE1 / 255.0)
C_SOCIAL_BG = (0x12 / 255.0, 0x2D / 255.0, 0x36 / 255.0)  # Exact #122d36
C_SOCIAL_CARD = (0x19 / 255.0, 0x3B / 255.0, 0x46 / 255.0)
C_SOCIAL_MINT = (0x5E / 255.0, 0xEA / 255.0, 0xD4 / 255.0)

# Base-14 Helvetica / Helvetica-Bold character widths (1/1000 em)
_HELV_REGULAR_W: dict[str, int] = {
    " ": 278,
    "!": 278,
    '"': 355,
    "#": 556,
    "$": 556,
    "%": 889,
    "&": 667,
    "'": 191,
    "(": 333,
    ")": 333,
    "*": 389,
    "+": 584,
    ",": 278,
    "-": 333,
    ".": 278,
    "/": 278,
    "0": 556,
    "1": 556,
    "2": 556,
    "3": 556,
    "4": 556,
    "5": 556,
    "6": 556,
    "7": 556,
    "8": 556,
    "9": 556,
    ":": 278,
    ";": 278,
    "<": 584,
    "=": 584,
    ">": 584,
    "?": 556,
    "@": 1015,
    "A": 667,
    "B": 667,
    "C": 722,
    "D": 722,
    "E": 667,
    "F": 611,
    "G": 778,
    "H": 722,
    "I": 278,
    "J": 500,
    "K": 667,
    "L": 556,
    "M": 833,
    "N": 722,
    "O": 778,
    "P": 667,
    "Q": 778,
    "R": 722,
    "S": 667,
    "T": 611,
    "U": 722,
    "V": 667,
    "W": 944,
    "X": 667,
    "Y": 667,
    "Z": 611,
    "[": 278,
    "\\": 278,
    "]": 278,
    "^": 469,
    "_": 556,
    "a": 556,
    "b": 556,
    "c": 500,
    "d": 556,
    "e": 556,
    "f": 278,
    "g": 556,
    "h": 556,
    "i": 222,
    "j": 222,
    "k": 500,
    "l": 222,
    "m": 833,
    "n": 556,
    "o": 556,
    "p": 556,
    "q": 556,
    "r": 333,
    "s": 500,
    "t": 278,
    "u": 556,
    "v": 500,
    "w": 722,
    "x": 500,
    "y": 500,
    "z": 500,
    "{": 334,
    "|": 260,
    "}": 334,
    "~": 584,
    "•": 350,
    "–": 556,
    "—": 1000,
    "°": 400,
    "²": 333,
    "×": 584,
}
_HELV_BOLD_W: dict[str, int] = {
    **_HELV_REGULAR_W,
    " ": 278,
    "$": 556,
    "%": 889,
    "&": 722,
    "A": 722,
    "B": 722,
    "C": 722,
    "D": 722,
    "E": 667,
    "F": 611,
    "G": 778,
    "H": 722,
    "I": 278,
    "J": 556,
    "K": 722,
    "L": 611,
    "M": 833,
    "N": 722,
    "O": 778,
    "P": 667,
    "Q": 778,
    "R": 722,
    "S": 667,
    "T": 611,
    "U": 722,
    "V": 667,
    "W": 944,
    "X": 667,
    "Y": 667,
    "Z": 611,
    "a": 556,
    "b": 611,
    "c": 556,
    "d": 611,
    "e": 556,
    "f": 333,
    "g": 611,
    "h": 611,
    "i": 278,
    "j": 278,
    "k": 556,
    "l": 278,
    "m": 889,
    "n": 611,
    "o": 611,
    "p": 611,
    "q": 611,
    "r": 389,
    "s": 556,
    "t": 333,
    "u": 611,
    "v": 556,
    "w": 778,
    "x": 556,
    "y": 556,
    "z": 500,
}

_UNICODE_FALLBACKS = str.maketrans(
    {
        "\u2190": "<-",
        "\u2192": "->",
        "\u2264": "<=",
        "\u2265": ">=",
        "\u2212": "-",
        "\u00a0": " ",
    }
)


def sanitize_pdf_text(text: str) -> str:
    """Normalize characters to WinAnsi-compatible printable glyphs without dropping words."""
    mapped = text.translate(_UNICODE_FALLBACKS)
    return mapped.encode("cp1252", errors="replace").decode("cp1252")


def _pdf_string_bytes(text: str) -> bytes:
    clean = sanitize_pdf_text(text)
    raw = clean.encode("cp1252")
    out = bytearray(b"(")
    for b in raw:
        if b in (0x28, 0x29, 0x5C):  # ( ) \
            out.append(0x5C)
            out.append(b)
        elif b == 0x0A:
            out.extend(b"\\n")
        elif b == 0x0D:
            out.extend(b"\\r")
        elif 0x20 <= b <= 0x7E:
            out.append(b)
        else:
            out.extend(f"\\{b:03o}".encode("ascii"))
    out.append(0x29)
    return bytes(out)


def measure_text_pt(text: str, *, bold: bool, size: float) -> float:
    table = _HELV_BOLD_W if bold else _HELV_REGULAR_W
    clean = sanitize_pdf_text(text)
    units = sum(table.get(ch, 556) for ch in clean)
    return units * size / 1000.0


def _validate_scalar(value: Any, location: str) -> Any:
    """Fail closed on any Excel error token or non-finite numeric value."""
    if isinstance(value, str):
        for tok in ERROR_TOKENS:
            if tok in value:
                raise ValueError(f"Excel error token {tok!r} in {location}: {value!r}")
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        if not math.isfinite(float(value)):
            raise ValueError(f"Non-finite numeric value in {location}: {value!r}")
    return value


def format_cell_display(value: Any, number_format: str | None) -> str:
    """Format a cached workbook cell value matching Excel display semantics."""
    _validate_scalar(value, "cell display")
    if value is None or value == "":
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, str):
        return sanitize_pdf_text(" ".join(value.splitlines()).strip())

    num = float(value)
    if not math.isfinite(num):
        raise ValueError(f"Non-finite numeric value in cell display: {value!r}")

    fmt = (number_format or "General").strip()
    if fmt in ("General", "@", ""):
        if abs(num - round(num)) < 1e-9:
            return str(int(round(num)))
        return f"{num:.4g}"

    is_neg = False
    sections = fmt.split(";")
    if abs(num) < 1e-11 and len(sections) >= 3:
        z_sec = sections[2].strip()
        unquoted = z_sec.replace('"', "").strip()
        if unquoted in ("-", "–", "—", "$ -"):
            return unquoted
        sec = z_sec
        use_parens = False
        abs_num = 0.0
    elif num < 0:
        is_neg = True
        if len(sections) >= 2:
            sec = sections[1].strip()
            use_parens = "(" in sec and ")" in sec
            abs_num = abs(num)
        else:
            sec = sections[0].strip()
            use_parens = False
            abs_num = abs(num)
    else:
        sec = sections[0].strip()
        use_parens = False
        abs_num = num

    work = sec.strip("()")
    if work.startswith("-"):
        work = work[1:].lstrip()
    prefix = ""
    suffix = ""

    # Leading quoted prefix or '$'
    m_lead_q = re.match(r'^"([^"]*)"', work)
    if m_lead_q:
        prefix = m_lead_q.group(1)
        work = work[m_lead_q.end() :]
    elif work.startswith("$"):
        prefix = "$"
        work = work[1:]

    # Trailing quoted suffix or % or x
    m_trail_q = re.search(r'"([^"]*)"$', work)
    if m_trail_q:
        suffix = m_trail_q.group(1)
        work = work[: m_trail_q.start()]
    elif work.endswith(("x", "X")):
        suffix = work[-1]
        work = work[:-1]

    is_pct = "%" in work
    if is_pct:
        abs_num *= 100.0
        work = work.replace("%", "")
        suffix = "%" + suffix

    use_comma = "," in work
    dec_match = re.search(r"\.([0#]+)", work)
    decimals = len(dec_match.group(1)) if dec_match else 0

    if is_neg and not use_parens:
        sign = "-"
        mag = abs(abs_num)
    else:
        sign = ""
        mag = abs(abs_num)

    # Guard -0.0 rounding artifacts
    if round(mag, decimals) == 0:
        mag = 0.0
        if len(sections) >= 3 and sections[2].replace('"', "").strip() == "-":
            return "-"
        use_parens = False
        sign = ""

    num_str = format(mag, f",.{decimals}f" if use_comma else f".{decimals}f")
    body = f"{sign}{prefix}{num_str}{suffix}"
    return f"({body})" if use_parens else body


@dataclass(frozen=True)
class SummaryCellSpan:
    col_start: int
    col_end: int
    text: str
    is_numeric: bool
    is_bold: bool
    align: str  # "left", "center", "right"
    bg_rgb: tuple[float, float, float] | None
    fg_rgb: tuple[float, float, float]


@dataclass(frozen=True)
class SummaryRowRender:
    excel_row: int
    kind: str  # "title", "kicker", "section", "callout", "thead", "subtotal", "data", "spacer"
    spans: tuple[SummaryCellSpan, ...]


@dataclass(frozen=True)
class ChartSpec:
    title: str
    subtitle: str
    alt_text: str
    categories: tuple[str, ...]
    bar_series: tuple[tuple[str, tuple[float, ...], tuple[float, float, float]], ...]
    stacked: bool
    line_label: str
    line_values: tuple[float, ...]
    line_color: tuple[float, float, float]
    line_right_axis: bool
    y_prefix: str
    y_suffix: str
    focal_cat_idx: int | None = None
    ref_line_val: float | None = None
    ref_line_label: str = ""
    callout_idx: int | None = None
    callout_text: str = ""


class _ContentStream:
    """Deterministic PDF page content stream builder."""

    def __init__(self) -> None:
        self.ops: list[str] = []

    def raw(self, cmd: str) -> None:
        self.ops.append(cmd)

    def rect_fill(self, x: float, y: float, w: float, h: float, rgb: tuple[float, float, float]) -> None:
        self.ops.append(f"{rgb[0]:.4f} {rgb[1]:.4f} {rgb[2]:.4f} rg {x:.3f} {y:.3f} {w:.3f} {h:.3f} re f")

    def line(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        rgb: tuple[float, float, float],
        width: float = 0.5,
    ) -> None:
        self.ops.append(
            f"{width:.3f} w {rgb[0]:.4f} {rgb[1]:.4f} {rgb[2]:.4f} RG {x0:.3f} {y0:.3f} m {x1:.3f} {y1:.3f} l S"
        )

    def polyline(
        self,
        pts: list[tuple[float, float]],
        rgb: tuple[float, float, float],
        width: float = 1.6,
    ) -> None:
        if len(pts) < 2:
            return
        segs = [f"{pts[0][0]:.3f} {pts[0][1]:.3f} m"]
        segs.extend(f"{px:.3f} {py:.3f} l" for px, py in pts[1:])
        self.ops.append(f"{width:.3f} w 1 J 1 j {rgb[0]:.4f} {rgb[1]:.4f} {rgb[2]:.4f} RG {' '.join(segs)} S")

    def text(
        self,
        x: float,
        y: float,
        value: str,
        *,
        bold: bool = False,
        size: float = 8.0,
        rgb: tuple[float, float, float] = C_NAVY,
    ) -> None:
        if not value:
            return
        font = "/F2" if bold else "/F1"
        lit = _pdf_string_bytes(value).decode("latin1")
        self.ops.append(
            f"BT {font} {size:.2f} Tf {rgb[0]:.4f} {rgb[1]:.4f} {rgb[2]:.4f} rg {x:.3f} {y:.3f} Td {lit} Tj ET"
        )

    def encode(self) -> bytes:
        return ("\n".join(self.ops) + "\n").encode("latin1")


def _wrap_text_to_width(text: str, max_w: float, *, bold: bool, base_size: float) -> tuple[list[str], float]:
    """Fit text inside max_w without ever truncating words; wraps to <=2 lines and scales font if needed."""
    if not text:
        return [], base_size

    for size in (base_size, base_size - 0.5, base_size - 1.0, base_size - 1.5, 6.0, 5.5, 5.0):
        if size <= 0:
            continue
        if measure_text_pt(text, bold=bold, size=size) <= max_w:
            return [text], size
        tokens = text.split(" ")
        if len(tokens) >= 2:
            lines: list[str] = []
            cur = tokens[0]
            for tok in tokens[1:]:
                cand = f"{cur} {tok}"
                if measure_text_pt(cand, bold=bold, size=size) <= max_w:
                    cur = cand
                else:
                    lines.append(cur)
                    cur = tok
            lines.append(cur)
            if len(lines) <= 2 and all(measure_text_pt(ln, bold=bold, size=size) <= max_w for ln in lines):
                return lines, size

    # Ultra-wide single token fallback: shrink font size proportionally so zero characters are dropped
    w_at_1pt = max(0.01, measure_text_pt(text, bold=bold, size=1.0))
    fit_sz = max(3.5, min(base_size, (max_w * 0.98) / w_at_1pt))
    return [text], fit_sz


def _read_summary_structure(
    xlsx_path: Path,
) -> tuple[tuple[int, int, int], int, list[tuple[int, int, int, int]], bool]:
    """Extract Summary rowBreaks, print_area last row, mergeCell bounds, and XML cached-value status."""
    breaks: tuple[int, int, int] = DEFAULT_SUMMARY_BREAKS
    last_row = 148
    merges: list[tuple[int, int, int, int]] = []
    has_xml_cached = False

    with ZipFile(xlsx_path, "r") as zin:
        archive_names = set(zin.namelist())
        wb_xml = ET.fromstring(zin.read("xl/workbook.xml"), SAFE_XML_PARSER)
        rels_xml = ET.fromstring(zin.read("xl/_rels/workbook.xml.rels"), SAFE_XML_PARSER)
        rel_targets = {r.get("Id"): r.get("Target", "") for r in rels_xml}

        sheets_el = wb_xml.find(MAIN_NS + "sheets")
        if sheets_el is None:
            raise ValueError(f"Workbook {xlsx_path} has no <sheets> element")

        sheet_parts: dict[str, tuple[int, str]] = {}
        for idx, s_el in enumerate(sheets_el):
            s_name = s_el.get("name", "")
            rid = s_el.get(REL_NS + "id")
            tgt = rel_targets.get(rid, "")
            part = tgt.lstrip("/") if tgt.startswith("/") else f"xl/{tgt}"
            sheet_parts[s_name] = (idx, part)

        missing_sheets = [req for req in REQUIRED_REPORT_SHEETS if req not in sheet_parts]
        if missing_sheets:
            raise ValueError(f"Missing required worksheet(s) for IC report: {missing_sheets}")

        summary_idx, summary_part = sheet_parts["Summary"]
        for dn in wb_xml.findall(f"{MAIN_NS}definedNames/{MAIN_NS}definedName"):
            if dn.get("name") == "_xlnm.Print_Area" and dn.get("localSheetId") == str(summary_idx):
                body = (dn.text or "").split("!")[-1]
                try:
                    _, _, _, r2 = range_boundaries(body)
                except ValueError as exc:
                    raise ValueError(f"Invalid Summary Print_Area {dn.text!r}: {exc}") from exc
                if r2 is not None:
                    last_row = int(r2)

        # Fail closed on XML error cells/tokens across report & check sheets, and verify Summary <v> cache
        sheets_to_scan = [*REQUIRED_REPORT_SHEETS, *(("Checks",) if "Checks" in sheet_parts else ())]
        for sh_name in sheets_to_scan:
            _, part = sheet_parts[sh_name]
            if part not in archive_names:
                raise ValueError(f"Missing worksheet XML archive part {part!r} for {sh_name!r}")
            sroot = ET.fromstring(zin.read(part), SAFE_XML_PARSER)
            f_cnt = 0
            v_cnt = 0
            for c_el in sroot.iter(MAIN_NS + "c"):
                coord = c_el.get("r", "?")
                cell_t = c_el.get("t")
                v_el = c_el.find(MAIN_NS + "v")
                v_txt = v_el.text if v_el is not None else None
                if cell_t == "e":
                    raise ValueError(f"Excel error cell @t='e' at {sh_name}!{coord}: {v_txt!r}")
                if v_txt:
                    _validate_scalar(v_txt, f"{sh_name}!{coord}")
                if sh_name == "Summary" and c_el.find(MAIN_NS + "f") is not None:
                    f_cnt += 1
                    if v_el is not None and (v_txt is not None or cell_t == "str"):
                        v_cnt += 1

            if sh_name == "Summary":
                has_xml_cached = f_cnt == 0 or v_cnt == f_cnt
                rb = sroot.find(MAIN_NS + "rowBreaks")
                if rb is not None:
                    ids = sorted(int(b.get("id")) for b in rb.findall(MAIN_NS + "brk") if b.get("id"))
                    if len(ids) >= 3:
                        breaks = (ids[0], ids[1], ids[2])
                for m_el in sroot.iter(MAIN_NS + "mergeCell"):
                    m_ref = m_el.get("ref")
                    if m_ref:
                        c1, r1, c2, r2 = range_boundaries(m_ref)
                        if c1 is not None and r1 is not None and c2 is not None and r2 is not None:
                            merges.append((c1, r1, c2, r2))

    return breaks, last_row, merges, has_xml_cached


def _extract_cached_values_fallback(xlsx_path: Path) -> dict[tuple[str, str], Any]:
    literals, formulas, valid_sheets = load_workbook_cells(xlsx_path)
    vals, _ = evaluate_workbook_dict(literals, formulas, valid_sheets)
    return vals


def _rgb_hex_from_cell(cell: Any) -> str | None:
    fill = getattr(cell, "fill", None)
    if fill is not None and fill.fill_type == "solid" and fill.fgColor is not None and fill.fgColor.rgb:
        rgb = str(fill.fgColor.rgb)
        if len(rgb) == 8 and rgb != "00000000":
            return rgb[2:].upper()
        if len(rgb) == 6:
            return rgb.upper()
    return None


def _parse_summary_pages(
    wb: Any,
    fallback_vals: dict[tuple[str, str], Any] | None,
    breaks: tuple[int, int, int],
    last_row: int,
    merges: list[tuple[int, int, int, int]],
) -> tuple[str, list[float], list[list[SummaryRowRender]]]:
    if "Summary" not in wb.sheetnames:
        raise ValueError("Missing required 'Summary' worksheet in workbook")
    summary_name = "Summary"
    ws = wb[summary_name]

    # Column widths for Cols B..I (indices 2..9)
    raw_widths: list[float] = []
    for c_idx in range(2, 10):
        ltr = get_column_letter(c_idx)
        w = ws.column_dimensions[ltr].width
        raw_widths.append(max(8.0, min(38.0, float(w) if w else 13.0)))
    tot_w = sum(raw_widths)
    col_x = [X_LEFT]
    for w in raw_widths:
        col_x.append(col_x[-1] + CONTENT_W * (w / tot_w))
    col_x[-1] = X_RIGHT

    # Map merged cells clipped to B..I (2..9)
    merge_top_left: dict[tuple[int, int], int] = {}
    merge_covered: set[tuple[int, int]] = set()
    for c1, r1, c2, r2 in merges:
        if c2 < 2 or c1 > 9:
            continue
        mc1 = max(2, c1)
        mc2 = min(9, c2)
        for r_idx in range(r1, r2 + 1):
            if r_idx == r1 and c1 >= 2:
                merge_top_left[(r1, mc1)] = mc2
                for cc in range(mc1 + 1, mc2 + 1):
                    merge_covered.add((r1, cc))
            else:
                for cc in range(mc1, mc2 + 1):
                    merge_covered.add((r_idx, cc))

    def _cell_val(r_idx: int, c_idx: int) -> tuple[Any, Any]:
        cell = ws.cell(r_idx, c_idx)
        coord = f"{get_column_letter(c_idx)}{r_idx}"
        v = cell.value
        if v is None and fallback_vals is not None:
            v = fallback_vals.get((summary_name, coord))
        _validate_scalar(v, f"{summary_name}!{coord}")
        return cell, v

    max_pop_row = last_row
    for r_idx in range(2, max(last_row, ws.max_row) + 1):
        if any(_cell_val(r_idx, cc)[1] not in (None, "") for cc in range(2, 10)):
            max_pop_row = max(max_pop_row, r_idx)
    eff_last_row = max(last_row, min(max_pop_row, last_row + 20))

    slices = [
        (2, breaks[0]),
        (breaks[0] + 1, breaks[1]),
        (breaks[1] + 1, breaks[2]),
        (breaks[2] + 1, eff_last_row),
    ]

    pages_out: list[list[SummaryRowRender]] = []
    for p_idx, (r_start, r_end) in enumerate(slices):
        page_rows: list[SummaryRowRender] = []
        seen_title = False
        for r_idx in range(r_start, r_end + 1):
            raw_cells: list[tuple[int, Any, Any, str]] = []
            for c_idx in range(2, 10):
                if (r_idx, c_idx) in merge_covered:
                    continue
                cell, val = _cell_val(r_idx, c_idx)
                disp = format_cell_display(val, cell.number_format)
                raw_cells.append((c_idx, cell, val, disp))

            populated = [(c_idx, cell, val, disp) for c_idx, cell, val, disp in raw_cells if disp != ""]
            if not populated:
                page_rows.append(SummaryRowRender(excel_row=r_idx, kind="spacer", spans=()))
                continue

            # Determine row semantic role
            first_c, first_cell, first_val, first_disp = populated[0]
            first_bg = _rgb_hex_from_cell(first_cell)
            f_sz = float(first_cell.font.size or 10.0) if first_cell.font else 10.0
            f_bold = bool(first_cell.font and first_cell.font.bold)

            if len(populated) == 1 and first_c == 2:
                if not seen_title and ("/" in first_disp[:8] or r_idx == r_start):
                    row_kind = "kicker"
                elif not seen_title and (f_sz >= 13.0 or r_idx <= r_start + 2):
                    row_kind = "title"
                    seen_title = True
                elif first_disp.startswith(("Summary:", "Decision Takeaway:")):
                    row_kind = "callout"
                    seen_title = True
                elif f_bold or first_bg in ("1B365D", "2C5282", "182C42", "EDF4F7", "D9E2EC"):
                    row_kind = "section"
                    seen_title = True
                else:
                    row_kind = "data"
            elif (
                first_bg in ("1B365D", "182C42", "2C5282", "D9E2EC")
                or (
                    first_bg is None
                    and len(populated) >= 3
                    and all(bool(c.font and c.font.bold) for _, c, _, _ in populated)
                )
            ) and all(isinstance(v, str) for _, _, v, _ in populated):
                row_kind = "thead"
                seen_title = True
            elif first_bg in ("EBF1F6", "F2F6F9") and f_bold:
                row_kind = "subtotal"
            else:
                row_kind = "data"
                seen_title = True

            # Build non-overlapping column spans for populated cells on this row
            pop_indices = [item[0] for item in populated]
            spans: list[SummaryCellSpan] = []
            for idx_p, (c_idx, cell, val, disp) in enumerate(populated):
                is_num = isinstance(val, (int, float)) and not isinstance(val, bool)
                c_bold = bool(cell.font and cell.font.bold) or row_kind in (
                    "title",
                    "kicker",
                    "section",
                    "callout",
                    "thead",
                    "subtotal",
                )
                h_align = (cell.alignment.horizontal or "") if cell.alignment else ""

                if (r_idx, c_idx) in merge_top_left:
                    c_end = merge_top_left[(r_idx, c_idx)]
                elif not is_num:
                    next_pop_c = pop_indices[idx_p + 1] if idx_p + 1 < len(pop_indices) else 10
                    c_end = max(c_idx, next_pop_c - 1)
                else:
                    c_end = c_idx

                if row_kind in ("title", "kicker", "section", "callout") and len(populated) == 1:
                    c_start_eff, c_end_eff = 2, 9
                else:
                    c_start_eff, c_end_eff = c_idx, min(9, c_end)

                if h_align in ("left", "center", "right"):
                    align = h_align
                else:
                    align = "right" if is_num else "left"
                if row_kind == "thead" and c_start_eff == c_end_eff and c_idx >= 4 and disp not in ("Units", "Basis"):
                    align = "right"
                if row_kind in ("title", "kicker", "section", "callout") and len(populated) == 1:
                    align = "left"

                cell_bg_hex = _rgb_hex_from_cell(cell)
                bg_rgb: tuple[float, float, float] | None = None
                fg_rgb = C_NAVY
                if row_kind == "title":
                    bg_rgb = C_NAVY
                    fg_rgb = C_WHITE
                elif row_kind == "kicker":
                    fg_rgb = C_TEAL
                elif row_kind == "section":
                    bg_rgb = C_BAND
                    fg_rgb = C_NAVY
                elif row_kind == "callout":
                    bg_rgb = (0xE8 / 255.0, 0xF3 / 255.0, 0xF0 / 255.0)
                    fg_rgb = C_NAVY
                elif row_kind == "thead":
                    bg_rgb = C_NAVY
                    fg_rgb = C_WHITE
                elif row_kind == "subtotal":
                    bg_rgb = C_SUBTOTAL
                elif cell_bg_hex == "D4EDDA" or "ALL CHECKS PASS" in disp:
                    bg_rgb = C_OK_BG
                elif cell_bg_hex == "CBEAE4" or disp.startswith("[Top 10]"):
                    bg_rgb = C_TOP10_BG
                    fg_rgb = C_TOP10_FG
                elif cell_bg_hex == "EDF4F7":
                    bg_rgb = C_BAND

                spans.append(
                    SummaryCellSpan(
                        col_start=c_start_eff,
                        col_end=c_end_eff,
                        text=disp,
                        is_numeric=is_num,
                        is_bold=c_bold,
                        align=align,
                        bg_rgb=bg_rgb,
                        fg_rgb=fg_rgb,
                    )
                )

            page_rows.append(SummaryRowRender(excel_row=r_idx, kind=row_kind, spans=tuple(spans)))

        # Trim leading/trailing pure blank spacer rows on each page
        while page_rows and page_rows[0].kind == "spacer":
            page_rows.pop(0)
        while page_rows and page_rows[-1].kind == "spacer":
            page_rows.pop()
        pages_out.append(page_rows)

    return summary_name, col_x, pages_out


def _require_sheet(wb: Any, name: str) -> Any:
    if name not in wb.sheetnames:
        raise ValueError(f"Missing required worksheet {name!r} in workbook")
    return wb[name]


def _num_val(ws: Any, sheet_name: str, r_idx: int, c_idx: int, fallback: dict[tuple[str, str], Any] | None) -> float:
    coord = f"{get_column_letter(c_idx)}{r_idx}"
    loc = f"{sheet_name}!{coord}"
    v = ws.cell(r_idx, c_idx).value
    if v is None and fallback is not None:
        v = fallback.get((sheet_name, coord))
    _validate_scalar(v, loc)
    if v is None or isinstance(v, (bool, str)) or not isinstance(v, (int, float)):
        raise ValueError(f"Missing or non-numeric chart cell value at {loc}: {v!r}")
    return float(v)


def _find_row_by_keywords(
    ws: Any,
    sheet_name: str,
    fallback: dict[tuple[str, str], Any] | None,
    include: tuple[str, ...],
    exclude: tuple[str, ...] = (),
) -> int | None:
    for r_idx in range(1, ws.max_row + 1):
        raw = ws.cell(r_idx, 1).value
        if raw is None and fallback is not None:
            raw = fallback.get((sheet_name, f"A{r_idx}"))
        _validate_scalar(raw, f"{sheet_name}!A{r_idx}")
        if not isinstance(raw, str):
            continue
        low = raw.lower()
        if all(k in low for k in include) and not any(bad in low for bad in exclude):
            return r_idx
    return None


def _require_row_by_keywords(
    ws: Any,
    sheet_name: str,
    fallback: dict[tuple[str, str], Any] | None,
    include: tuple[str, ...],
    exclude: tuple[str, ...] = (),
) -> int:
    row_idx = _find_row_by_keywords(ws, sheet_name, fallback, include, exclude)
    if row_idx is None:
        raise ValueError(f"Required chart row matching {include!r} (excluding {exclude!r}) missing on {sheet_name!r}")
    return row_idx


def _extract_charts(wb: Any, fallback: dict[tuple[str, str], Any] | None) -> tuple[ChartSpec, ChartSpec, ChartSpec]:
    fy_cats = tuple(f"FY{27 + i}" for i in range(10))

    # --- Page 1 Chart: Three Statements (Revenue, Adjusted EBITDA, Burdened GP) ---
    ws_fin = _require_sheet(wb, "Three Statements")
    fin_name = ws_fin.title
    r_rev = _require_row_by_keywords(ws_fin, fin_name, fallback, ("revenue",), ("%", "deferred", "cost"))
    r_ebitda = _require_row_by_keywords(ws_fin, fin_name, fallback, ("adjusted ebitda",), ("%", "margin"))
    r_bgp = _require_row_by_keywords(ws_fin, fin_name, fallback, ("burdened", "gross profit"), ("%",))
    rev_vals = tuple(_num_val(ws_fin, fin_name, r_rev, 5 + i, fallback) for i in range(10))
    ebitda_vals = tuple(_num_val(ws_fin, fin_name, r_ebitda, 5 + i, fallback) for i in range(10))
    bgp_vals = tuple(_num_val(ws_fin, fin_name, r_bgp, 5 + i, fallback) for i in range(10))

    # Optional active chip SKU & covenant floor from Inputs (if present)
    focal_sku_idx: int | None = 3
    min_dscr_floor: float = 1.25
    if "Inputs" in wb.sheetnames:
        ws_in = wb["Inputs"]
        r_sku_in = _find_row_by_keywords(ws_in, "Inputs", fallback, ("primary", "chip")) or _find_row_by_keywords(
            ws_in, "Inputs", fallback, ("accelerator", "sku")
        )
        if r_sku_in is not None:
            try:
                sku_raw = int(round(_num_val(ws_in, "Inputs", r_sku_in, 3, fallback)))
                if 1 <= sku_raw <= 9:
                    focal_sku_idx = sku_raw - 1
            except ValueError:
                pass
        r_dscr_in = _find_row_by_keywords(ws_in, "Inputs", fallback, ("min", "dscr"))
        if r_dscr_in is not None:
            try:
                cand_floor = _num_val(ws_in, "Inputs", r_dscr_in, 3, fallback)
                if 0.5 <= cand_floor <= 5.0:
                    min_dscr_floor = cand_floor
            except ValueError:
                pass

    y3_ebitda = ebitda_vals[2] if len(ebitda_vals) >= 3 else max(ebitda_vals, default=0.0)
    y3_rev = rev_vals[2] if len(rev_vals) >= 3 else max(rev_vals, default=1.0)
    y3_eb_pct = (100.0 * y3_ebitda / y3_rev) if y3_rev > 0 else 0.0
    chart1 = ChartSpec(
        title=f"Stabilized ${y3_ebitda:,.0f}M Adj. EBITDA ({y3_eb_pct:.0f}% Margin) Scales by FY29",
        subtitle="Annual GAAP Revenue, Adjusted EBITDA, and Burdened Gross Profit ($M)",
        alt_text="Page 1 combo chart of 10-year annual GAAP revenue, adjusted EBITDA, and burdened gross profit in millions of dollars.",
        categories=fy_cats,
        bar_series=(
            ("GAAP Revenue", rev_vals, C_NAVY),
            ("Adjusted EBITDA", ebitda_vals, C_TEAL),
        ),
        stacked=False,
        line_label="Burdened GP",
        line_values=bgp_vals,
        line_color=C_AMBER,
        line_right_axis=False,
        y_prefix="$",
        y_suffix="M",
        callout_idx=2,
        callout_text=f"FY29: ${y3_rev:,.0f}M Rev / ${y3_ebitda:,.0f}M EBITDA",
    )

    # --- Page 2 Chart: Unit Economics (9-SKU $/Chip-hr TCO Stack vs Committed Rate) ---
    ws_ue = _require_sheet(wb, "Unit Economics")
    ue_name = ws_ue.title
    col_hw: int | None = None
    col_fp: int | None = None
    col_int: int | None = None
    col_rate: int | None = None
    for hr in range(1, min(12, ws_ue.max_row + 1)):
        row_txts = {cc: str(ws_ue.cell(hr, cc).value or "").lower() for cc in range(1, min(22, ws_ue.max_column + 1))}
        if any("hw d&a" in t for t in row_txts.values()):
            for cc, t in row_txts.items():
                if "hw d&a" in t:
                    col_hw = cc
                elif ("fac" in t or "pwr" in t) and "$/hr" in t:
                    col_fp = cc
                elif "int" in t and "$/hr" in t:
                    col_int = cc
                elif "commit" in t and "$/hr" in t:
                    col_rate = cc
            break

    if col_hw is None or col_fp is None or col_int is None or col_rate is None:
        raise ValueError(
            f"Missing required 9-SKU cost columns on {ue_name!r} "
            f"(hw={col_hw}, fac_pwr={col_fp}, debt_int={col_int}, commit_rate={col_rate})"
        )

    sku_labels: list[str] = []
    hw_list: list[float] = []
    fp_list: list[float] = []
    in_list: list[float] = []
    rate_list: list[float] = []
    short_sku = ("H200", "B200", "GB200", "GB300", "Rubin", "MI355X", "Helios", "TPUv7", "Trn3")
    for r_idx in range(4, min(25, ws_ue.max_row + 1)):
        raw_sku = ws_ue.cell(r_idx, 1).value
        if raw_sku is None and fallback is not None:
            raw_sku = fallback.get((ue_name, f"A{r_idx}"))
        _validate_scalar(raw_sku, f"{ue_name}!A{r_idx}")
        if not isinstance(raw_sku, (int, float)) or isinstance(raw_sku, bool):
            continue
        sku_v = float(raw_sku)
        if 1 <= round(sku_v) <= 9 and abs(sku_v - round(sku_v)) < 1e-6 and len(sku_labels) < 9:
            idx_s = int(round(sku_v)) - 1
            sku_labels.append(short_sku[idx_s])
            hw_list.append(_num_val(ws_ue, ue_name, r_idx, col_hw, fallback))
            fp_list.append(_num_val(ws_ue, ue_name, r_idx, col_fp, fallback))
            in_list.append(_num_val(ws_ue, ue_name, r_idx, col_int, fallback))
            rate_list.append(_num_val(ws_ue, ue_name, r_idx, col_rate, fallback))

    if len(sku_labels) != 9:
        raise ValueError(f"Expected 9 accelerator SKUs on {ue_name!r}, found {len(sku_labels)}")

    f_idx = focal_sku_idx if (focal_sku_idx is not None and 0 <= focal_sku_idx < len(sku_labels)) else 3
    act_tco = hw_list[f_idx] + fp_list[f_idx] + in_list[f_idx]
    hw_share = (100.0 * hw_list[f_idx] / act_tco) if act_tco > 0 else 0.0
    chart2 = ChartSpec(
        title=f"Active {sku_labels[f_idx]} (${act_tco:.2f}/hr TCO vs. ${rate_list[f_idx]:.2f} Rate) — HW D&A is {hw_share:.0f}% of Cost",
        subtitle="Stacked $/Chip-hr Cost vs. Market Committed Rate (Active Deal SKU Highlighted vs. Muted Peers)",
        alt_text="Page 2 stacked bar and line chart comparing hardware depreciation, facility and power cost, and allocated debt interest per chip-hour against committed contract rates across nine accelerator architectures.",
        categories=tuple(sku_labels),
        bar_series=(
            ("HW D&A", tuple(hw_list), C_NAVY),
            ("Fac+Pwr+Ops", tuple(fp_list), C_TEAL),
            ("Debt Int", tuple(in_list), C_BLUE),
        ),
        stacked=True,
        line_label="Commit Rate",
        line_values=tuple(rate_list),
        line_color=C_BLUE,
        line_right_axis=False,
        y_prefix="$",
        y_suffix="",
        focal_cat_idx=f_idx,
        callout_idx=f_idx,
        callout_text=f"${act_tco:.2f} TCO",
    )

    # --- Page 3 Chart: Debt & Preferred (Stacked Ending Capital + DSCR Line) ---
    ws_debt = _require_sheet(wb, "Debt & Preferred")
    d_name = ws_debt.title
    r_prop = _require_row_by_keywords(ws_debt, d_name, fallback, ("ending propco",))
    r_ddtl = _require_row_by_keywords(ws_debt, d_name, fallback, ("ending gpu ddtl",))
    r_pref = _require_row_by_keywords(ws_debt, d_name, fallback, ("ending accreted preferred",))
    r_dscr = _require_row_by_keywords(ws_debt, d_name, fallback, ("dscr",))
    prop_vals = tuple(_num_val(ws_debt, d_name, r_prop, 5 + i, fallback) for i in range(10))
    ddtl_vals = tuple(_num_val(ws_debt, d_name, r_ddtl, 5 + i, fallback) for i in range(10))
    pref_vals = tuple(_num_val(ws_debt, d_name, r_pref, 5 + i, fallback) for i in range(10))
    dscr_vals = tuple(_num_val(ws_debt, d_name, r_dscr, 5 + i, fallback) for i in range(10))

    stack_totals = [prop_vals[i] + ddtl_vals[i] + pref_vals[i] for i in range(10)]
    peak_idx = max(range(10), key=lambda i: stack_totals[i])
    peak_cap = stack_totals[peak_idx]
    min_stab_dscr = min((v for v in dscr_vals[2:6] if v > 0), default=max(dscr_vals, default=0.0))
    chart3 = ChartSpec(
        title=f"Stack De-Levers from ${peak_cap:,.0f}M Peak; Stabilized DSCR >={min_stab_dscr:.2f}x vs. {min_dscr_floor:.2f}x Floor",
        subtitle="Stacked Ending PropCo Debt, GPU DDTL & Preferred ($M) with Consolidated DSCR & Lender Floor",
        alt_text="Page 3 stacked bar and line chart showing ending PropCo senior debt, GPU DDTL SPV debt, and preferred equity balances alongside consolidated debt service coverage ratios and minimum covenant floor across ten fiscal years.",
        categories=fy_cats,
        bar_series=(
            ("PropCo Debt", prop_vals, C_NAVY),
            ("GPU DDTL", ddtl_vals, C_BLUE),
            ("Preferred", pref_vals, C_STEEL),
        ),
        stacked=True,
        line_label="DSCR (x)",
        line_values=dscr_vals,
        line_color=C_TEAL,
        line_right_axis=True,
        y_prefix="$",
        y_suffix="M",
        ref_line_val=min_dscr_floor,
        ref_line_label=f"{min_dscr_floor:.2f}x Floor",
        callout_idx=peak_idx,
        callout_text=f"Peak ${peak_cap:,.0f}M",
    )

    return chart1, chart2, chart3


def _nice_axis_max(raw_max: float) -> tuple[float, int]:
    """Choose a clean 4-interval axis maximum divisible into 4 equal tick steps."""
    if raw_max <= 0:
        return 4.0, 4
    target = raw_max * 1.08
    exp = math.floor(math.log10(target))
    base = 10.0**exp
    for mult in (1.0, 1.2, 1.6, 2.0, 2.4, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0):
        cand = mult * base
        if cand >= target:
            return cand, 4
    return 16.0 * base, 4


def _draw_chart_panel(
    cs: _ContentStream,
    spec: ChartSpec,
    *,
    panel_bottom: float = 38.0,
    panel_top: float = 196.0,
) -> None:
    """Draw a vector combo/stacked chart inside /Figure MCID 2 with exact linear coordinates."""
    cs.raw("/Figure <</MCID 2>> BDC")
    panel_h = panel_top - panel_bottom
    cs.rect_fill(X_LEFT, panel_bottom, CONTENT_W, panel_h, C_ZEBRA)
    cs.line(X_LEFT, panel_top, X_RIGHT, panel_top, C_NAVY, width=0.8)
    cs.line(X_LEFT, panel_bottom, X_RIGHT, panel_bottom, C_GRID, width=0.5)

    # Chart title & legend on top row of panel
    cs.text(X_LEFT + 6.0, panel_top - 12.0, spec.title, bold=True, size=8.0, rgb=C_NAVY)
    cs.text(X_LEFT + 6.0, panel_top - 21.0, spec.subtitle, bold=False, size=6.5, rgb=C_MUTED)

    # Legend items top-right
    leg_x = X_RIGHT - 6.0
    all_leg: list[tuple[str, tuple[float, float, float], str]] = [
        (lbl, clr, "bar") for lbl, _, clr in spec.bar_series
    ] + [(spec.line_label, spec.line_color, "line")]
    if spec.ref_line_val is not None and spec.ref_line_label:
        all_leg.append((spec.ref_line_label, C_AMBER, "dash"))
    for lbl, clr, kind_l in reversed(all_leg):
        tw = measure_text_pt(lbl, bold=False, size=6.4)
        leg_x -= tw
        cs.text(leg_x, panel_top - 12.0, lbl, bold=False, size=6.4, rgb=C_NAVY)
        leg_x -= 10.5
        if kind_l == "bar":
            cs.rect_fill(leg_x, panel_top - 11.5, 7.8, 5.5, clr)
        elif kind_l == "dash":
            cs.line(leg_x, panel_top - 9.0, leg_x + 3.4, panel_top - 9.0, clr, width=1.4)
            cs.line(leg_x + 5.2, panel_top - 9.0, leg_x + 8.6, panel_top - 9.0, clr, width=1.4)
        else:
            cs.line(leg_x, panel_top - 9.0, leg_x + 8.5, panel_top - 9.0, clr, width=1.8)
        leg_x -= 7.0

    plot_x0 = X_LEFT + 44.0
    plot_x1 = X_RIGHT - (38.0 if spec.line_right_axis else 12.0)
    plot_w = plot_x1 - plot_x0
    plot_y0 = panel_bottom + 18.0
    plot_y1 = panel_top - 30.0
    plot_h = plot_y1 - plot_y0

    n_cats = len(spec.categories)
    if spec.stacked:
        pos_totals = [sum(max(0.0, series[1][i]) for series in spec.bar_series) for i in range(n_cats)]
        neg_totals = [sum(min(0.0, series[1][i]) for series in spec.bar_series) for i in range(n_cats)]
        raw_left_max = max(pos_totals, default=1.0)
        raw_left_min = min(0.0, min(neg_totals, default=0.0))
    else:
        raw_left_max = max((v for _, vals, _ in spec.bar_series for v in vals), default=1.0)
        raw_left_min = min(0.0, min((v for _, vals, _ in spec.bar_series for v in vals), default=0.0))
    if not spec.line_right_axis:
        raw_left_max = max(raw_left_max, max(spec.line_values, default=0.0))
        raw_left_min = min(raw_left_min, min(spec.line_values, default=0.0))

    y_pos_max, base_steps = _nice_axis_max(max(raw_left_max, abs(raw_left_min)))
    step_val = y_pos_max / base_steps
    if raw_left_min < -1e-9:
        pos_steps = max(1, math.ceil((max(0.0, raw_left_max) * 1.08) / step_val))
        neg_steps = max(1, math.ceil((abs(raw_left_min) * 1.08) / step_val))
        y_max = pos_steps * step_val
        y_min = -neg_steps * step_val
        n_steps = pos_steps + neg_steps
    else:
        y_max, n_steps = _nice_axis_max(raw_left_max)
        y_min = 0.0
    y_span = max(1e-9, y_max - y_min)
    zero_y = plot_y0 + (-y_min / y_span) * plot_h

    raw_r_min = min(0.0, min(spec.line_values, default=0.0)) if spec.line_right_axis else 0.0
    if spec.line_right_axis:
        raw_r_max = max(0.0, max(spec.line_values, default=1.0))
        r_pos_max, _ = _nice_axis_max(max(raw_r_max, abs(raw_r_min), 1.0))
        if raw_r_min < -1e-9:
            r_unit = r_pos_max / max(1, base_steps)
            r_neg_steps = min(max(1, n_steps - 1), max(1, math.ceil((abs(raw_r_min) * 1.08) / r_unit)))
            r_pos_steps = max(1, n_steps - r_neg_steps)
            r_step = max(r_unit, (raw_r_max * 1.08) / r_pos_steps if raw_r_max > 0 else r_unit)
            r_min = -r_neg_steps * r_step
            r_max = r_pos_steps * r_step
        else:
            r_min = 0.0
            r_max = r_pos_max
    else:
        r_min, r_max = y_min, y_max
    r_span = max(1e-9, r_max - r_min)

    # Horizontal gridlines & axis tick labels
    for step in range(n_steps + 1):
        frac = step / n_steps
        gy = plot_y0 + frac * plot_h
        tick_val = y_min + frac * y_span
        is_zero_line = abs(tick_val) < 1e-7
        cs.line(plot_x0, gy, plot_x1, gy, C_NAVY if is_zero_line else C_GRID, width=0.6 if is_zero_line else 0.35)
        sign_s = "-" if tick_val < -1e-7 else ""
        abs_tick = abs(tick_val)
        if y_span >= 20.0:
            t_lbl = f"{sign_s}{spec.y_prefix}{abs_tick:,.0f}{spec.y_suffix}"
        else:
            t_lbl = f"{sign_s}{spec.y_prefix}{abs_tick:,.2f}{spec.y_suffix}"
        tw = measure_text_pt(t_lbl, bold=False, size=6.2)
        cs.text(plot_x0 - 4.0 - tw, gy - 2.0, t_lbl, bold=False, size=6.2, rgb=C_MUTED)

        if spec.line_right_axis:
            r_val = r_min + frac * r_span
            r_lbl = f"{r_val:.1f}x"
            cs.text(plot_x1 + 4.0, gy - 2.0, r_lbl, bold=False, size=6.2, rgb=spec.line_color)

    slot_w = plot_w / max(1, n_cats)
    group_w = slot_w * 0.62

    # Muted contextual slates when focal_cat_idx highlights one bar stack against peers
    muted_stack_palette: tuple[tuple[float, float, float], ...] = (
        (0.54, 0.62, 0.69),
        (0.67, 0.74, 0.80),
        (0.78, 0.83, 0.88),
    )

    # Draw bars (upward from zero_y when >= 0, downward from zero_y when < 0)
    bar_tops: list[float] = [zero_y for _ in range(n_cats)]
    for i, cat in enumerate(spec.categories):
        cx = plot_x0 + (i + 0.5) * slot_w
        is_muted_peer = spec.focal_cat_idx is not None and i != spec.focal_cat_idx
        is_focal_cat = spec.focal_cat_idx is not None and i == spec.focal_cat_idx
        if spec.stacked:
            pos_base = zero_y
            neg_base = zero_y
            bx = cx - group_w / 2.0
            for s_idx, (_, vals, clr) in enumerate(spec.bar_series):
                v_i = vals[i]
                bh = (abs(v_i) / y_span) * plot_h
                use_clr = muted_stack_palette[s_idx % len(muted_stack_palette)] if is_muted_peer else clr
                if bh > 0.0:
                    if v_i >= 0.0:
                        cs.rect_fill(bx, pos_base, group_w, bh, use_clr)
                        pos_base += bh
                    else:
                        neg_base -= bh
                        cs.rect_fill(bx, neg_base, group_w, bh, use_clr)
            bar_tops[i] = pos_base
        else:
            n_b = len(spec.bar_series)
            sub_w = group_w / max(1, n_b)
            start_bx = cx - group_w / 2.0
            max_by = zero_y
            for s_idx, (_, vals, clr) in enumerate(spec.bar_series):
                v_i = vals[i]
                bh = (abs(v_i) / y_span) * plot_h
                use_clr = muted_stack_palette[s_idx % len(muted_stack_palette)] if is_muted_peer else clr
                if bh > 0.0:
                    by_start = zero_y if v_i >= 0.0 else (zero_y - bh)
                    cs.rect_fill(start_bx + s_idx * sub_w, by_start, sub_w * 0.92, bh, use_clr)
                    max_by = max(max_by, by_start + bh)
            bar_tops[i] = max_by

        cat_w = measure_text_pt(cat, bold=is_focal_cat, size=6.5 if is_focal_cat else 6.3)
        cs.text(
            cx - cat_w / 2.0,
            plot_y0 - 10.0,
            cat,
            bold=is_focal_cat,
            size=6.5 if is_focal_cat else 6.3,
            rgb=C_TEAL if is_focal_cat else C_NAVY,
        )

    # Optional dashed reference threshold line (e.g., 1.25x DSCR lender covenant floor)
    if spec.ref_line_val is not None:
        ref_frac = (
            ((spec.ref_line_val - r_min) / r_span) if spec.line_right_axis else ((spec.ref_line_val - y_min) / y_span)
        )
        if 0.0 <= ref_frac <= 1.0:
            ref_y = plot_y0 + ref_frac * plot_h
            dx = plot_x0
            while dx < plot_x1 - 0.5:
                seg_end = min(plot_x1, dx + 5.0)
                cs.line(dx, ref_y, seg_end, ref_y, C_AMBER, width=0.95)
                dx += 8.5

    # Draw combo polyline
    pts = [
        (
            plot_x0 + (i + 0.5) * slot_w,
            plot_y0 + (((v - r_min) / r_span) if spec.line_right_axis else ((v - y_min) / y_span)) * plot_h,
        )
        for i, v in enumerate(spec.line_values)
    ]
    cs.polyline(pts, spec.line_color, width=1.6)

    # Optional direct data callout annotation on focal/peak bar
    if spec.callout_idx is not None and 0 <= spec.callout_idx < n_cats and spec.callout_text:
        c_idx_slot = spec.callout_idx
        cx_call = plot_x0 + (c_idx_slot + 0.5) * slot_w
        bar_top_y = bar_tops[c_idx_slot]
        line_pt_y = pts[c_idx_slot][1] if c_idx_slot < len(pts) else zero_y
        # Place right above bar top when well below polyline; otherwise clear above both
        if line_pt_y - bar_top_y >= 11.0:
            lbl_y = bar_top_y + 2.4
        else:
            lbl_y = min(plot_y1 - 4.0, max(bar_top_y, line_pt_y) + 3.0)
        ct_w = measure_text_pt(spec.callout_text, bold=True, size=5.9)
        ct_x = max(plot_x0 + 1.0, min(plot_x1 - ct_w - 1.0, cx_call - ct_w / 2.0))
        cs.text(ct_x, lbl_y, spec.callout_text, bold=True, size=5.9, rgb=C_NAVY)

    cs.raw("EMC")


def _render_page_stream(
    page_num: int,
    rows: list[SummaryRowRender],
    col_x: list[float],
    chart: ChartSpec | None,
) -> bytes:
    cs = _ContentStream()

    # Top accent stripe (#126761)
    cs.raw("/Artifact BMC")
    cs.rect_fill(X_LEFT, PAGE_H - 22.0, CONTENT_W, 2.2, C_TEAL)
    cs.raw("EMC")

    y_top_limit = PAGE_H - 26.0
    y_bottom_limit = 210.0 if chart is not None else 36.0
    avail_h = y_top_limit - y_bottom_limit

    # Compute base weights per row so all rows fit comfortably inside avail_h
    base_heights: list[float] = []
    base_font_sizes: list[float] = []
    wrapped_per_row: list[list[tuple[SummaryCellSpan, list[str], float]]] = []

    for r_obj in rows:
        if r_obj.kind == "spacer":
            base_heights.append(8.5 if chart is not None else 4.5)
            base_font_sizes.append(0.0)
            wrapped_per_row.append([])
            continue

        target_fs = {
            "kicker": 8.0,
            "title": 10.8,
            "section": 8.2,
            "callout": 7.7,
            "thead": 7.5,
            "subtotal": 7.6,
            "data": 7.5,
        }[r_obj.kind]

        row_wrapped: list[tuple[SummaryCellSpan, list[str], float]] = []
        max_lines = 1
        for sp in r_obj.spans:
            sx0 = col_x[sp.col_start - 2]
            sx1 = col_x[sp.col_end - 1]
            pad_w = 12.0 if r_obj.kind == "callout" else 6.0
            avail_cell_w = max(14.0, (sx1 - sx0) - pad_w)
            lines, used_fs = _wrap_text_to_width(sp.text, avail_cell_w, bold=sp.is_bold, base_size=target_fs)
            max_lines = max(max_lines, len(lines))
            row_wrapped.append((sp, lines, used_fs))

        base_h = {
            "kicker": 14.0,
            "title": 22.0,
            "section": 16.5,
            "callout": 19.5,
            "thead": 16.0,
            "subtotal": 15.0,
            "data": 14.2 if chart is not None else 13.5,
        }[r_obj.kind]
        if max_lines >= 2:
            base_h += 8.0
        base_heights.append(base_h)
        base_font_sizes.append(target_fs)
        wrapped_per_row.append(row_wrapped)

    tot_req_h = sum(base_heights) if base_heights else 1.0
    max_scale = 1.24 if chart is not None else 1.08
    scale = min(max_scale, avail_h / tot_req_h) if tot_req_h > 0 else 1.0
    fs_scale = min(1.04 if chart is not None else 1.0, max(0.76, scale))

    # Split MCID 0 (header/title rows) vs MCID 1 (table body)
    header_cutoff = 0
    for idx_r, r_obj in enumerate(rows):
        if r_obj.kind in ("kicker", "title") and idx_r <= 2:
            header_cutoff = idx_r + 1
        else:
            break

    cur_y = y_top_limit
    in_h1 = False
    in_tbl = False
    data_zebra_idx = 0

    for idx_r, (r_obj, r_h_raw, r_spans) in enumerate(zip(rows, base_heights, wrapped_per_row)):
        rh = r_h_raw * scale
        row_bottom = cur_y - rh

        if idx_r < header_cutoff:
            if not in_h1:
                cs.raw("/H1 <</MCID 0>> BDC")
                in_h1 = True
        else:
            if in_h1:
                cs.raw("EMC")
                in_h1 = False
            if not in_tbl:
                cs.raw("/Table <</MCID 1>> BDC")
                in_tbl = True

        if r_obj.kind != "spacer":
            # Full-row background fill
            if r_obj.kind == "title":
                cs.rect_fill(X_LEFT, row_bottom, CONTENT_W, rh, C_NAVY)
            elif r_obj.kind == "section":
                cs.rect_fill(X_LEFT, row_bottom, CONTENT_W, rh, C_BAND)
                cs.line(X_LEFT, row_bottom, X_RIGHT, row_bottom, C_NAVY, width=0.6)
            elif r_obj.kind == "callout":
                cs.rect_fill(X_LEFT, row_bottom, CONTENT_W, rh, (0xE8 / 255.0, 0xF3 / 255.0, 0xF0 / 255.0))
                cs.rect_fill(X_LEFT, row_bottom, 3.2, rh, C_TEAL)
                cs.line(X_LEFT, cur_y, X_RIGHT, cur_y, C_GRID, width=0.45)
                cs.line(X_LEFT, row_bottom, X_RIGHT, row_bottom, C_TEAL, width=0.65)
            elif r_obj.kind == "thead":
                cs.rect_fill(X_LEFT, row_bottom, CONTENT_W, rh, C_NAVY)
            elif r_obj.kind == "subtotal":
                cs.rect_fill(X_LEFT, row_bottom, CONTENT_W, rh, C_SUBTOTAL)
                cs.line(X_LEFT, cur_y, X_RIGHT, cur_y, C_NAVY, width=0.5)
                cs.line(X_LEFT, row_bottom, X_RIGHT, row_bottom, C_NAVY, width=0.8)
                data_zebra_idx = 0
            elif r_obj.kind == "data":
                # Keep Page 4 (chart is None) pure white so the 10 teal-highlighted [Top 10] boxes stand out starkly
                if chart is not None and data_zebra_idx % 2 == 1:
                    cs.rect_fill(X_LEFT, row_bottom, CONTENT_W, rh, C_ZEBRA)
                cs.line(X_LEFT, row_bottom, X_RIGHT, row_bottom, C_GRID, width=0.3)
                data_zebra_idx += 1

            # Individual span backgrounds (e.g., green PASS pill, Top-10 mint box, or focal band) & text
            for sp, lines, used_fs in r_spans:
                sx0 = col_x[sp.col_start - 2]
                sx1 = col_x[sp.col_end - 1]
                if sp.bg_rgb in (C_OK_BG, C_BAND, C_TOP10_BG) and r_obj.kind == "data":
                    cs.rect_fill(sx0 + 0.4, row_bottom + 0.5, (sx1 - sx0) - 0.8, rh - 1.0, sp.bg_rgb)
                    if sp.bg_rgb == C_TOP10_BG and sp.text.startswith("[Top 10]"):
                        cs.rect_fill(sx0 + 0.4, row_bottom + 0.5, 3.4, rh - 1.0, C_TEAL)

                eff_fs = used_fs * fs_scale
                n_ln = len(lines)
                line_step = eff_fs * 1.12
                total_txt_h = eff_fs + (n_ln - 1) * line_step
                first_baseline = row_bottom + (rh - total_txt_h) / 2.0 + (n_ln - 1) * line_step + eff_fs * 0.12

                for ln_i, ln_txt in enumerate(lines):
                    tw = measure_text_pt(ln_txt, bold=sp.is_bold, size=eff_fs)
                    if sp.align == "right":
                        tx = max(sx0 + 2.5, sx1 - 3.0 - tw)
                    elif sp.align == "center":
                        tx = max(sx0 + 2.5, sx0 + (sx1 - sx0 - tw) / 2.0)
                    else:
                        is_t10_lbl = sp.bg_rgb == C_TOP10_BG and sp.text.startswith("[Top 10]")
                        left_pad = (
                            6.5
                            if is_t10_lbl
                            else (7.5 if r_obj.kind == "callout" else (5.0 if r_obj.kind == "title" else 3.0))
                        )
                        tx = sx0 + left_pad
                    ty = first_baseline - ln_i * line_step
                    cs.text(tx, ty, ln_txt, bold=sp.is_bold, size=eff_fs, rgb=sp.fg_rgb)

        cur_y = row_bottom

    if in_h1 or in_tbl:
        cs.raw("EMC")
    elif header_cutoff == 0:
        # Ensure MCID 0 and MCID 1 both appear even on sparse pages
        cs.raw("/H1 <</MCID 0>> BDC EMC /Table <</MCID 1>> BDC EMC")

    if chart is not None:
        _draw_chart_panel(cs, chart, panel_bottom=38.0, panel_top=200.0)

    # Pagination footer wrapped as PDF Artifact
    cs.raw("/Artifact BMC")
    cs.line(X_LEFT, 29.0, X_RIGHT, 29.0, C_GRID, width=0.45)
    cs.text(X_LEFT, 18.5, FOOTER_LEFT_TEXT, bold=False, size=7.5, rgb=C_MUTED)
    right_lbl = f"Page {page_num} of 4"
    rw = measure_text_pt(right_lbl, bold=False, size=7.5)
    cs.text(X_RIGHT - rw, 18.5, right_lbl, bold=False, size=7.5, rgb=C_MUTED)
    cs.raw("EMC")

    return cs.encode()


class _DeterministicPDFWriter:
    """Minimal byte-for-byte deterministic PDF 1.7 assembler."""

    def __init__(self) -> None:
        self._objects: list[bytes] = []

    def add_obj(self, body: bytes) -> int:
        self._objects.append(body)
        return len(self._objects)

    def set_obj(self, obj_id: int, body: bytes) -> None:
        self._objects[obj_id - 1] = body

    def add_stream(self, raw_stream: bytes, extra_dict: str = "") -> int:
        compressed = zlib.compress(raw_stream, level=9)
        header = f"<< /Length {len(compressed)} /Filter /FlateDecode {extra_dict} >>\nstream\n".encode("ascii")
        return self.add_obj(header + compressed + b"\nendstream")

    def to_bytes(self, *, root_id: int, info_id: int | None = None) -> bytes:
        buf = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
        offsets: list[int] = []
        for idx, body in enumerate(self._objects, start=1):
            offsets.append(len(buf))
            buf.extend(f"{idx} 0 obj\n".encode("ascii"))
            buf.extend(body)
            buf.extend(b"\nendobj\n")

        xref_pos = len(buf)
        count = len(self._objects) + 1
        buf.extend(f"xref\n0 {count}\n0000000000 65535 f \n".encode("ascii"))
        for off in offsets:
            buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

        info_part = f" /Info {info_id} 0 R" if info_id is not None else ""
        buf.extend(
            f"trailer\n<< /Size {count} /Root {root_id} 0 R{info_part} >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
                "ascii"
            )
        )
        return bytes(buf)


def _assemble_4page_tagged_pdf(
    page_streams: list[bytes],
    charts: tuple[ChartSpec | None, ...],
) -> bytes:
    w = _DeterministicPDFWriter()

    # Reserve core fixed IDs
    catalog_id = w.add_obj(b"")
    pages_id = w.add_obj(b"")
    font_reg_id = w.add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    font_bold_id = w.add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    info_id = w.add_obj(
        b"<< /Title "
        + _pdf_string_bytes("Synthetic 100 MW Data Center & Cloud Financial Summary")
        + b" /Subject "
        + _pdf_string_bytes("Four-page synthetic financial summary and assumption record")
        + b" /Producer "
        + _pdf_string_bytes("datacenter-cloud-model deterministic PDF writer")
        + b" >>"
    )
    outlines_id = w.add_obj(b"")
    struct_root_id = w.add_obj(b"")
    doc_elem_id = w.add_obj(b"")
    parent_tree_id = w.add_obj(b"")

    page_ids: list[int] = []
    for p_idx, stream_raw in enumerate(page_streams):
        s_id = w.add_stream(stream_raw)
        p_id = w.add_obj(
            (
                f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 {font_reg_id} 0 R /F2 {font_bold_id} 0 R >> >> "
                f"/Contents {s_id} 0 R /StructParents {p_idx} >>"
            ).encode("ascii")
        )
        page_ids.append(p_id)

    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    w.set_obj(pages_id, f"<< /Type /Pages /Kids [{kids_str}] /Count 4 >>".encode("ascii"))

    # 4 Outlines bookmarks
    bm_ids = [w.add_obj(b"") for _ in range(4)]
    for i, bm_id in enumerate(bm_ids):
        prev_str = f" /Prev {bm_ids[i - 1]} 0 R" if i > 0 else ""
        next_str = f" /Next {bm_ids[i + 1]} 0 R" if i < 3 else ""
        bm_body = (
            b"<< /Title "
            + _pdf_string_bytes(PAGE_BOOKMARKS[i])
            + f" /Parent {outlines_id} 0 R{prev_str}{next_str} /Dest [{page_ids[i]} 0 R /XYZ 0 792 null] >>".encode(
                "ascii"
            )
        )
        w.set_obj(bm_id, bm_body)
    w.set_obj(
        outlines_id,
        f"<< /Type /Outlines /First {bm_ids[0]} 0 R /Last {bm_ids[-1]} 0 R /Count 4 >>".encode("ascii"),
    )

    # Tagged PDF StructTreeRoot (/Document -> 4 /Sect -> /H1, /Table, [/Figure /Alt])
    sect_ids: list[int] = []
    nums_parts: list[str] = []
    for p_idx, p_id in enumerate(page_ids):
        sect_id = w.add_obj(b"")
        sect_ids.append(sect_id)
        h1_id = w.add_obj(f"<< /Type /StructElem /S /H1 /P {sect_id} 0 R /Pg {p_id} 0 R /K 0 >>".encode("ascii"))
        tbl_id = w.add_obj(f"<< /Type /StructElem /S /Table /P {sect_id} 0 R /Pg {p_id} 0 R /K 1 >>".encode("ascii"))
        mcid_refs = [f"{h1_id} 0 R", f"{tbl_id} 0 R"]

        chart_spec = charts[p_idx]
        if chart_spec is not None:
            fig_id = w.add_obj(
                b"<< /Type /StructElem /S /Figure /Alt "
                + _pdf_string_bytes(chart_spec.alt_text)
                + f" /P {sect_id} 0 R /Pg {p_id} 0 R /K 2 >>".encode("ascii")
            )
            mcid_refs.append(f"{fig_id} 0 R")

        sect_kids = " ".join(mcid_refs)
        w.set_obj(
            sect_id,
            f"<< /Type /StructElem /S /Sect /P {doc_elem_id} 0 R /Pg {p_id} 0 R /K [{sect_kids}] >>".encode("ascii"),
        )
        nums_parts.append(f"{p_idx} [{' '.join(mcid_refs)}]")

    doc_kids = " ".join(f"{sid} 0 R" for sid in sect_ids)
    w.set_obj(
        doc_elem_id,
        f"<< /Type /StructElem /S /Document /P {struct_root_id} 0 R /K [{doc_kids}] >>".encode("ascii"),
    )
    w.set_obj(parent_tree_id, f"<< /Nums [{' '.join(nums_parts)}] >>".encode("ascii"))
    w.set_obj(
        struct_root_id,
        (
            f"<< /Type /StructTreeRoot /K [{doc_elem_id} 0 R] /ParentTree {parent_tree_id} 0 R /ParentTreeNextKey 4 >>"
        ).encode("ascii"),
    )
    w.set_obj(
        catalog_id,
        (
            f"<< /Type /Catalog /Pages {pages_id} 0 R /Lang (en-US) "
            f"/MarkInfo << /Marked true >> /StructTreeRoot {struct_root_id} 0 R "
            f"/Outlines {outlines_id} 0 R >>"
        ).encode("ascii"),
    )
    return w.to_bytes(root_id=catalog_id, info_id=info_id)


def _save_clean_png(img: Image.Image, out_path: Path) -> None:
    rgb = img.convert("RGB")
    stripped = Image.frombytes("RGB", rgb.size, rgb.tobytes())
    tmp = out_path.with_name(f".{out_path.name}.tmp")
    try:
        stripped.save(tmp, format="PNG", pnginfo=PngInfo(), optimize=False, compress_level=9)
        os.replace(tmp, out_path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _build_social_preview_pdf(
    pages: list[list[SummaryRowRender]],
    chart1: ChartSpec,
) -> bytes:
    """Build a crisp 640x320 pt vector social preview card (#122d36) for 2x supersampled 1280x640 rasterization."""
    cw, ch = 640.0, 320.0
    cs = _ContentStream()
    cs.rect_fill(0.0, 0.0, cw, ch, C_SOCIAL_BG)
    cs.rect_fill(28.0, ch - 26.0, cw - 56.0, 3.0, C_SOCIAL_MINT)

    cs.text(28.0, ch - 48.0, "SYNTHETIC 100 MW REFERENCE BENCHMARK", bold=True, size=8.5, rgb=C_SOCIAL_MINT)
    cs.text(28.0, ch - 72.0, "Data Center, Neocloud & Compute", bold=True, size=20.0, rgb=C_WHITE)
    cs.text(28.0, ch - 95.0, "17-Tab Financial & Thermodynamic Model", bold=True, size=17.0, rgb=C_WHITE)
    cs.text(
        28.0,
        ch - 116.0,
        "40 Quarters  •  9 Accelerator SKUs  •  Pre-NTP Queue & Corporate JV Roll-Up",
        bold=False,
        size=8.5,
        rgb=(0.82, 0.89, 0.92),
    )

    # Extract up to 4 headline metric pairs from Summary Page 1 (with clean defaults)
    found_kpis: list[tuple[str, str]] = []
    if pages:
        for r_obj in pages[0]:
            if r_obj.kind in ("data", "subtotal") and len(r_obj.spans) >= 2:
                idx_s = 0
                while idx_s < len(r_obj.spans) - 1 and len(found_kpis) < 4:
                    lbl_s = r_obj.spans[idx_s]
                    if not lbl_s.is_numeric and len(lbl_s.text) >= 6:
                        nxt_s = r_obj.spans[idx_s + 1]
                        if nxt_s.is_numeric:
                            found_kpis.append((lbl_s.text, nxt_s.text))
                            idx_s += 2
                            continue
                        if idx_s + 2 < len(r_obj.spans) and r_obj.spans[idx_s + 2].is_numeric:
                            val_s = r_obj.spans[idx_s + 2]
                            unit_txt = nxt_s.text.strip()
                            disp_v = (
                                f"{val_s.text}M"
                                if unit_txt == "$M" and not val_s.text.endswith("M")
                                else (
                                    f"{val_s.text} {unit_txt}"
                                    if unit_txt in ("MW", "Racks", "Chips", "SqFt", "Years")
                                    else val_s.text
                                )
                            )
                            found_kpis.append((lbl_s.text, disp_v))
                            idx_s += 3
                            continue
                    idx_s += 1
    defaults = [
        ("Critical IT Capacity", "100.0 MW"),
        ("Effective Cooling PUE", "1.14"),
        ("Horizon", "40 Quarters"),
        ("Audit Integrity", "ALL PASS"),
    ]
    while len(found_kpis) < 4:
        found_kpis.append(defaults[len(found_kpis)])

    # 2x2 KPI cards on bottom-left
    for idx, (k_lbl, k_val) in enumerate(found_kpis[:4]):
        col_i = idx % 2
        row_i = idx // 2
        bx = 28.0 + col_i * 158.0
        by = 108.0 - row_i * 68.0
        cs.rect_fill(bx, by, 148.0, 56.0, C_SOCIAL_CARD)
        lbl_lines, lbl_sz = _wrap_text_to_width(k_lbl, 128.0, bold=False, base_size=7.0)
        cs.text(bx + 10.0, by + 40.0, lbl_lines[0], bold=False, size=lbl_sz, rgb=(0.76, 0.85, 0.88))
        cs.text(bx + 10.0, by + 15.0, k_val, bold=True, size=14.0, rgb=C_WHITE)

    # Mini 10-Yr Revenue & EBITDA vector chart card on right
    rx, ry, rw, rh = 354.0, 40.0, 258.0, 150.0
    cs.rect_fill(rx, ry, rw, rh, C_SOCIAL_CARD)
    cs.text(rx + 12.0, ry + rh - 16.0, "10-Year Revenue & Adjusted EBITDA ($M)", bold=True, size=8.0, rgb=C_WHITE)
    rev_bar_rgb = (0.45, 0.78, 0.92)
    leg_y = ry + rh - 28.0
    cs.rect_fill(rx + 12.0, leg_y, 8.0, 5.5, rev_bar_rgb)
    cs.text(rx + 23.0, leg_y, "GAAP Revenue", bold=False, size=6.8, rgb=(0.82, 0.89, 0.92))
    cs.rect_fill(rx + 104.0, leg_y, 8.0, 5.5, C_SOCIAL_MINT)
    cs.text(rx + 115.0, leg_y, "Adjusted EBITDA", bold=False, size=6.8, rgb=(0.82, 0.89, 0.92))

    rev_v = chart1.bar_series[0][1]
    eb_v = chart1.bar_series[1][1]
    ymax = max(max(rev_v, default=1.0), max(eb_v, default=0.0), 1.0) * 1.12
    ymin = min(0.0, min(rev_v, default=0.0), min(eb_v, default=0.0)) * 1.12
    yspan = max(1e-9, ymax - ymin)
    px0, py0, pw, ph = rx + 14.0, ry + 16.0, rw - 28.0, rh - 52.0
    y_zero = py0 + (-ymin / yspan) * ph
    cs.line(px0, y_zero, px0 + pw, y_zero, (0.35, 0.50, 0.55), width=0.6)
    sw = pw / 10.0
    for i in range(10):
        bx = px0 + i * sw + sw * 0.14
        bw = sw * 0.34
        for offset_x, val_i, clr_i in ((0.0, rev_v[i], rev_bar_rgb), (bw + 1.0, eb_v[i], C_SOCIAL_MINT)):
            bh = (abs(val_i) / yspan) * ph
            if bh > 0:
                by_s = y_zero if val_i >= 0.0 else (y_zero - bh)
                cs.rect_fill(bx + offset_x, by_s, bw, bh, clr_i)

    cs.text(
        28.0, 16.0, "Macro-Free .xlsx  •  4-Page Tagged IC PDF  •  Apache-2.0", bold=False, size=7.5, rgb=C_SOCIAL_MINT
    )

    w = _DeterministicPDFWriter()
    cat_id = w.add_obj(b"")
    pgs_id = w.add_obj(b"")
    f1 = w.add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    f2 = w.add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    st_id = w.add_stream(cs.encode())
    pg_id = w.add_obj(
        f"<< /Type /Page /Parent {pgs_id} 0 R /MediaBox [0 0 640 320] "
        f"/Resources << /Font << /F1 {f1} 0 R /F2 {f2} 0 R >> >> /Contents {st_id} 0 R >>".encode("ascii")
    )
    w.set_obj(pgs_id, f"<< /Type /Pages /Kids [{pg_id} 0 R] /Count 1 >>".encode("ascii"))
    w.set_obj(cat_id, f"<< /Type /Catalog /Pages {pgs_id} 0 R >>".encode("ascii"))
    return w.to_bytes(root_id=cat_id)


def render_ic_pdf_and_previews(
    xlsx_path: Path,
    pdf_path: Path,
    images_dir: Path,
    *,
    allow_uncached_fallback: bool = False,
) -> None:
    """Render deterministic 4-page Tagged PDF 1.7 IC report and 5 metadata-stripped PNG previews."""
    xlsx_path = Path(xlsx_path)
    pdf_path = Path(pdf_path)
    images_dir = Path(images_dir)
    if not xlsx_path.is_file():
        raise FileNotFoundError(f"Workbook not found: {xlsx_path}")

    breaks, last_row, merges, has_xml_cached = _read_summary_structure(xlsx_path)
    with xlsx_path.open("rb") as fh:
        wb = load_workbook(fh, data_only=True)
        try:
            missing = [req for req in REQUIRED_REPORT_SHEETS if req not in wb.sheetnames]
            if missing:
                raise ValueError(f"Missing required worksheet(s) for IC report: {missing}")

            ws_sum = wb["Summary"]
            has_cached = has_xml_cached and any(
                ws_sum.cell(r, c).value not in (None, "")
                for r in range(2, min(40, ws_sum.max_row + 1))
                for c in range(2, 10)
            )
            if not has_cached:
                if not allow_uncached_fallback:
                    raise ValueError(
                        f"Workbook {xlsx_path} is missing cached <v> formula values on Summary; run excel_eval first."
                    )
                fallback = _extract_cached_values_fallback(xlsx_path)
            else:
                fallback = None

            _, col_x, summary_pages = _parse_summary_pages(wb, fallback, breaks, last_row, merges)
            chart1, chart2, chart3 = _extract_charts(wb, fallback)
        finally:
            wb.close()

    charts_by_page: tuple[ChartSpec | None, ...] = (chart1, chart2, chart3, None)
    page_streams = [
        _render_page_stream(p_idx + 1, summary_pages[p_idx], col_x, charts_by_page[p_idx]) for p_idx in range(4)
    ]
    pdf_bytes = _assemble_4page_tagged_pdf(page_streams, charts_by_page)

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_pdf = pdf_path.with_name(f".{pdf_path.name}.tmp")
    try:
        tmp_pdf.write_bytes(pdf_bytes)
        os.replace(tmp_pdf, pdf_path)
    except BaseException:
        tmp_pdf.unlink(missing_ok=True)
        raise

    # Rasterize Pages 1..4 to 1160x1500 metadata-stripped PNGs
    images_dir.mkdir(parents=True, exist_ok=True)
    doc = pdfium.PdfDocument(pdf_bytes)
    try:
        for p_idx, png_name in enumerate(PAGE_PNG_NAMES):
            page = doc[p_idx]
            bitmap = page.render(scale=2.0)
            pil_img = bitmap.to_pil().convert("RGB")
            resized = pil_img.resize((1160, 1500), Image.Resampling.LANCZOS)
            _save_clean_png(resized, images_dir / png_name)
            page.close()
    finally:
        doc.close()

    # Render 1280x640 #122d36 social-preview.png directly at exact 2.0x vector scale (640x320 pt -> 1280x640 px)
    social_pdf_bytes = _build_social_preview_pdf(summary_pages, chart1)
    sdoc = pdfium.PdfDocument(social_pdf_bytes)
    try:
        spage = sdoc[0]
        sbitmap = spage.render(scale=2.0)
        spil = sbitmap.to_pil().convert("RGB")
        if spil.size != (1280, 640):
            spil = spil.resize((1280, 640), Image.Resampling.LANCZOS)
        _save_clean_png(spil, images_dir / "social-preview.png")
        spage.close()
    finally:
        sdoc.close()


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workbook",
        type=Path,
        default=root / "workbook" / "datacenter-neocloud-model.xlsx",
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        default=root / "docs" / "examples" / "datacenter-ic-example.pdf",
    )
    parser.add_argument(
        "--images-dir",
        type=Path,
        default=root / "docs" / "images",
    )
    args = parser.parse_args(argv)
    render_ic_pdf_and_previews(args.workbook, args.pdf, args.images_dir)
    print(f"Rendered 4-page Tagged PDF ({args.pdf}) and 5 PNG previews in {args.images_dir}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
