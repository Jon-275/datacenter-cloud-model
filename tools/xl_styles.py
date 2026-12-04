"""Shared openpyxl styling, semantic report tokens, row-height rules, and time-series helpers."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

if TYPE_CHECKING:
    from contracts import WorkbookRegistry


# Time-series column grid:
# A: Line Item | B: Units | C: Basis / Notes | D: 10-Yr Summary | E..N: FY1..FY10 | O..BB: Q1..Q40
COL_LABEL = 1
COL_UNIT = 2
COL_NOTE = 3
COL_TOTAL = 4
COL_FY_START = 5  # E (FY2027) .. N (col 14, FY2036)
COL_FY_END = 14
COL_Q_START = 15  # O (Q1'27) .. BB (col 54, Q40'36)
COL_Q_END = 54

FONT_FAMILY = "Arial"

# Semantic institutional palette
COLOR_INK = "182C42"
COLOR_TEAL = "126761"
COLOR_BLUE = "135A9C"
COLOR_MUTED = "455A6C"
COLOR_INPUT_BLUE = "0000FF"
COLOR_FORMULA_BLACK = "000000"
COLOR_LINK_GREEN = "006B3C"

# Schedule & working-tab fonts
FONT_TITLE = Font(name=FONT_FAMILY, size=14, bold=True, color="FFFFFF")
FONT_SUBTITLE = Font(name=FONT_FAMILY, size=10, italic=False, color="D9E2EC")
FONT_SEC = Font(name=FONT_FAMILY, size=10, bold=True, color="FFFFFF")
FONT_TBL_HDR = Font(name=FONT_FAMILY, size=10, bold=True, color=COLOR_INK)
FONT_LABEL = Font(name=FONT_FAMILY, size=10, bold=False, color=COLOR_INK)
FONT_LABEL_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color=COLOR_INK)
FONT_NOTE = Font(name=FONT_FAMILY, size=9, italic=False, color=COLOR_MUTED)

# Semantic report & decision-view typography scale
FONT_REPORT_TITLE = Font(name=FONT_FAMILY, size=24, bold=True, color=COLOR_INK)
FONT_REPORT_AMOUNT = Font(name=FONT_FAMILY, size=19, bold=True, color=COLOR_INK)
FONT_REPORT_PCT_AMOUNT = Font(name=FONT_FAMILY, size=19, bold=True, color=COLOR_TEAL)
FONT_DETAIL_TITLE = Font(name=FONT_FAMILY, size=17, bold=True, color=COLOR_INK)
FONT_REPORT_RESULT = Font(name=FONT_FAMILY, size=15, bold=True, color=COLOR_INK)
FONT_REPORT_SECTION = Font(name=FONT_FAMILY, size=13, bold=True, color=COLOR_INK)
FONT_DETAIL_BAND = Font(name=FONT_FAMILY, size=11, bold=True, color=COLOR_INK)
FONT_REPORT_TBL_HEAD = Font(name=FONT_FAMILY, size=10, bold=True, color="FFFFFF")
FONT_INPUT_VALUE = Font(name=FONT_FAMILY, size=10, bold=False, color=COLOR_INPUT_BLUE)
FONT_INPUT_SELECTED = Font(name=FONT_FAMILY, size=10, bold=True, color=COLOR_INK)
FONT_REPORT_BODY = Font(name=FONT_FAMILY, size=10, bold=False, color=COLOR_INK)
FONT_REPORT_BODY_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color=COLOR_INK)
FONT_REPORT_CAPTION = Font(name=FONT_FAMILY, size=10, bold=False, color=COLOR_MUTED)
FONT_REPORT_KICKER = Font(name=FONT_FAMILY, size=10, bold=True, color=COLOR_TEAL)
FONT_REPORT_LINK = Font(name=FONT_FAMILY, size=10, bold=True, underline="single", color=COLOR_BLUE)

# Institutional formula color discipline:
# Blue (#0000FF) = Input | Black (#000000) = Same-Sheet Formula | Green (#006B3C) = Cross-Sheet Link
FONT_INPUT = Font(name=FONT_FAMILY, size=10, bold=False, color=COLOR_INPUT_BLUE)
FONT_INPUT_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color=COLOR_INPUT_BLUE)
FONT_FORMULA = Font(name=FONT_FAMILY, size=10, bold=False, color=COLOR_FORMULA_BLACK)
FONT_FORMULA_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color=COLOR_FORMULA_BLACK)
FONT_LINK = Font(name=FONT_FAMILY, size=10, bold=False, color=COLOR_LINK_GREEN)
FONT_LINK_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color=COLOR_LINK_GREEN)

# Fills
FILL_NAVY = PatternFill("solid", fgColor=COLOR_INK)
FILL_SLATE_DARK = PatternFill("solid", fgColor="2C5282")
FILL_COL_HDR = PatternFill("solid", fgColor="D9E2EC")
FILL_SUBTOTAL = PatternFill("solid", fgColor="EBF1F6")
FILL_INPUT = PatternFill("solid", fgColor="EAF3FB")
FILL_SELECTED = PatternFill("solid", fgColor="F2F6F9")
FILL_ACTIVE_DEAL = PatternFill("solid", fgColor="DCEAF5")
FILL_BAND = PatternFill("solid", fgColor="EDF4F7")
FILL_ZEBRA = PatternFill("solid", fgColor="F8FAFC")
FILL_OK = PatternFill("solid", fgColor="D4EDDA")
FILL_WARN = PatternFill("solid", fgColor="FFF3CD")
FILL_ALERT = PatternFill("solid", fgColor="FAE7E3")


def conditional_status_fill(fill: PatternFill) -> PatternFill:
    """Encode the same solid status color for Excel and Calc conditional formatting."""
    color = f"FF{fill.fgColor.rgb[-6:]}"
    return PatternFill("solid", fgColor=color, bgColor=color)


# Borders
THIN_GRAY = Side(border_style="thin", color="CBD5E1")
MED_NAVY = Side(border_style="medium", color=COLOR_INK)
DOUBLE_BOTTOM = Side(border_style="double", color=COLOR_INK)
THIN_TOP = Side(border_style="thin", color=COLOR_INK)

BORDER_GRID = Border(left=THIN_GRAY, right=THIN_GRAY, top=THIN_GRAY, bottom=THIN_GRAY)
BORDER_BOTTOM_THIN = Border(bottom=THIN_GRAY)
BORDER_SUBTOTAL = Border(top=THIN_TOP, bottom=THIN_TOP)
BORDER_TOTAL = Border(top=THIN_TOP, bottom=DOUBLE_BOTTOM)
BORDER_HDR = Border(top=MED_NAVY, bottom=MED_NAVY, left=THIN_GRAY, right=THIN_GRAY)

# Alignments
ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center")
ALIGN_CENTER = Alignment(horizontal="center", vertical="center")
ALIGN_WRAP_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
ALIGN_WRAP_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)

# Explicit row-height constants (zero clipped text)
HT_REPORT_TITLE = 37.0
HT_DETAIL_TITLE = 28.0
HT_SUBTITLE = 20.0
HT_REPORT_RESULT = 30.0
HT_REPORT_SECTION = 26.0
HT_SECTION = 22.0
HT_TBL_HDR = 24.0
HT_TBL_HDR_WRAP = 34.0
HT_INPUT_ROW = 21.0
HT_DATA_ROW = 20.0
HT_SPACER = 8.0

# Number formats
FMT_CURR_M = '$#,##0.0;($#,##0.0);"-"'
FMT_CURR_2 = '$#,##0.00;($#,##0.00);"-"'
FMT_CURR_3 = '$#,##0.000;($#,##0.000);"-"'
FMT_INT = '#,##0;(#,##0);"-"'
FMT_DEC_1 = '#,##0.0;(#,##0.0);"-"'
FMT_DEC_2 = '#,##0.00;(#,##0.00);"-"'
FMT_PCT = "0.0%"
FMT_PCT_2 = "0.00%"
FMT_MULT = '0.00"x"'
FMT_PAYBACK = '[>=99]"Never (>10y)";0.00" yrs"'


def set_row_height(ws: Worksheet, row: int, height: float) -> None:
    """Assign an explicit row height (openpyxl automatically emits customHeight='1')."""
    ws.row_dimensions[row].height = float(height)


def wrapped_row_height(text: str, span_width: float, *, min_ht: float = 22.0, line_ht: float = 14.5) -> float:
    """Compute minimum non-clipping height for wrapped caption or note text."""
    eff_chars = max(12, int(math.floor(span_width * 0.90)))
    lines = max(1, int(math.ceil(len(text) / eff_chars)))
    return max(min_ht, lines * line_ht + 6.0)


def q_col(q1: int) -> str:
    """Return column letter for 1-indexed quarter q1 in 1..40 (O..BB)."""
    return get_column_letter(COL_Q_START + q1 - 1)


def fy_col(y1: int) -> str:
    """Return column letter for 1-indexed fiscal year y1 in 1..10 (E..N)."""
    return get_column_letter(COL_FY_START + y1 - 1)


def fy_q_range(y1: int, row: int) -> str:
    """Return quarterly cell range string (e.g. O12:R12) for fiscal year y1 in 1..10."""
    q_start = (y1 - 1) * 4 + 1
    q_end = y1 * 4
    return f"{q_col(q_start)}{row}:{q_col(q_end)}{row}"


def fy_end_q_cell(y1: int, row: int) -> str:
    """Return ending Q4 cell coordinate for fiscal year y1."""
    return f"{q_col(y1 * 4)}{row}"


def style_banner(ws: Worksheet, title: str, subtitle: str, max_col: int = COL_Q_END) -> None:
    ws.views.sheetView[0].showGridLines = True
    for r in (1, 2):
        for c in range(1, max_col + 1):
            ws.cell(r, c).fill = FILL_NAVY
    c1 = ws.cell(1, 1, title)
    c1.font = FONT_TITLE
    c1.alignment = ALIGN_LEFT
    c2 = ws.cell(2, 1, subtitle)
    c2.font = FONT_SUBTITLE
    c2.alignment = ALIGN_LEFT
    set_row_height(ws, 1, HT_DETAIL_TITLE)
    set_row_height(ws, 2, HT_SUBTITLE)
    set_row_height(ws, 3, 18.0)


def setup_timeseries_headers(
    ws: Worksheet,
    title: str,
    subtitle: str,
    reg: WorkbookRegistry | None = None,
) -> None:
    style_banner(ws, title, subtitle, COL_Q_END)
    set_row_height(ws, 4, 22.0)
    set_row_height(ws, 5, 19.0)

    if reg is not None:
        reg.register_ts_sheet(ws.title, 5)

    headers = [
        (COL_LABEL, "Line Item / Schedule"),
        (COL_UNIT, "Units"),
        (COL_NOTE, "Driver / Formula Basis"),
        (COL_TOTAL, "10-Yr / End"),
    ]
    for c, text in headers:
        cell = ws.cell(4, c, text)
        cell.font = FONT_TBL_HDR
        cell.fill = FILL_COL_HDR
        cell.alignment = ALIGN_LEFT if c in (1, 3) else ALIGN_CENTER
        cell.border = BORDER_HDR
        c5 = ws.cell(5, c, "" if c != COL_TOTAL else "Summary")
        c5.font = FONT_NOTE
        c5.fill = FILL_COL_HDR
        c5.alignment = ALIGN_CENTER if c == COL_TOTAL else ALIGN_LEFT
        c5.border = BORDER_HDR

    for y in range(1, 11):
        c = COL_FY_START + y - 1
        c4 = ws.cell(4, c, f"FY{2026 + y}E")
        c4.font = FONT_TBL_HDR
        c4.fill = FILL_COL_HDR
        c4.alignment = ALIGN_CENTER
        c4.border = BORDER_HDR
        c5 = ws.cell(5, c, f"Year {y}")
        c5.font = FONT_NOTE
        c5.fill = FILL_COL_HDR
        c5.alignment = ALIGN_CENTER
        c5.border = BORDER_HDR

    for q in range(1, 41):
        c = COL_Q_START + q - 1
        yr = 2027 + (q - 1) // 4
        qn = ((q - 1) % 4) + 1
        c4 = ws.cell(4, c, f"Q{qn}'{str(yr)[2:]}")
        c4.font = FONT_TBL_HDR
        c4.fill = FILL_COL_HDR
        c4.alignment = ALIGN_CENTER
        c4.border = BORDER_HDR
        c5 = ws.cell(5, c, q)  # Numeric quarter index 1..40 used by dynamic formulas
        c5.font = FONT_NOTE
        c5.fill = FILL_COL_HDR
        c5.alignment = ALIGN_CENTER
        c5.border = BORDER_HDR

    ws.freeze_panes = "E6"
    ws.column_dimensions["A"].width = 40
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 34
    ws.column_dimensions["D"].width = 14
    for c in range(COL_FY_START, COL_FY_END + 1):
        ws.column_dimensions[get_column_letter(c)].width = 12.5
    for c in range(COL_Q_START, COL_Q_END + 1):
        ws.column_dimensions[get_column_letter(c)].width = 11.5


def add_section_row(
    ws: Worksheet,
    row: int,
    text: str,
    max_col: int = COL_Q_END,
    *,
    reg: WorkbookRegistry | None = None,
) -> None:
    set_row_height(ws, row, HT_SECTION)
    if reg is not None:
        reg.register_section(ws.title, text, row)
    for c in range(1, max_col + 1):
        ws.cell(row, c).fill = FILL_SLATE_DARK
    cell = ws.cell(row, 1, text)
    cell.font = FONT_SEC
    cell.alignment = ALIGN_LEFT


def write_cell(
    ws: Worksheet,
    row: int,
    col: int,
    val: Any,
    num_fmt: str | None = None,
    is_input: bool = False,
    bold: bool = False,
    align: Alignment | None = None,
    fill: PatternFill | None = None,
    border: Border | None = None,
    font: Font | None = None,
) -> Any:
    c = ws.cell(row, col, val)
    if font is not None:
        c.font = font
    elif isinstance(val, str) and val.startswith("="):
        has_link = "!" in val
        if has_link:
            c.font = FONT_LINK_BOLD if bold else FONT_LINK
        else:
            c.font = FONT_FORMULA_BOLD if bold else FONT_FORMULA
    elif is_input:
        c.font = FONT_INPUT_BOLD if bold else FONT_INPUT
        if fill is None:
            fill = FILL_INPUT
    else:
        c.font = FONT_LABEL_BOLD if bold else FONT_LABEL

    if num_fmt:
        c.number_format = num_fmt
    c.alignment = align or (
        ALIGN_RIGHT
        if (num_fmt or isinstance(val, (int, float)) or (isinstance(val, str) and val.startswith("=")))
        else ALIGN_LEFT
    )
    if fill:
        c.fill = fill
    if border:
        c.border = border
    return c


def write_ts_row(
    ws: Worksheet,
    row: int,
    label: str,
    unit: str,
    note: str,
    q_formula_fn: Any,
    num_fmt: str = FMT_CURR_M,
    agg: str = "sum",  # 'sum', 'end', 'avg', 'max', 'ratio'
    is_subtotal: bool = False,
    is_total: bool = False,
    *,
    num_row: int | None = None,
    den_row: int | None = None,
    min_den: float = 0.001,
    reg: WorkbookRegistry | None = None,
    ns: str | None = None,
    key: str | None = None,
) -> int:
    """Write a complete 54-column time-series row with quarterly formulas, annual roll-ups, and 10-yr summary."""
    if agg == "ratio" and (num_row is None or den_row is None):
        raise ValueError(f"write_ts_row(agg='ratio') requires both num_row and den_row for {ws.title!r} row {row}")

    if reg is not None and ns is not None and key is not None:
        if (ns, key) not in reg.rows:
            reg.register_ts_row(ns, key, ws.title, row)

    set_row_height(ws, row, HT_DATA_ROW)
    bold = is_subtotal or is_total
    row_fill = FILL_SUBTOTAL if (is_subtotal or is_total) else None
    row_border = BORDER_TOTAL if is_total else (BORDER_SUBTOTAL if is_subtotal else BORDER_GRID)

    c_lbl = ws.cell(row, COL_LABEL, label)
    c_lbl.font = FONT_LABEL_BOLD if bold else FONT_LABEL
    c_lbl.alignment = ALIGN_LEFT
    if row_fill:
        c_lbl.fill = row_fill
    c_lbl.border = row_border

    c_unit = ws.cell(row, COL_UNIT, unit)
    c_unit.font = FONT_NOTE
    c_unit.alignment = ALIGN_CENTER
    if row_fill:
        c_unit.fill = row_fill
    c_unit.border = row_border

    c_note = ws.cell(row, COL_NOTE, note)
    c_note.font = FONT_NOTE
    c_note.alignment = ALIGN_LEFT
    if row_fill:
        c_note.fill = row_fill
    c_note.border = row_border

    # Quarterly formulas Q1..Q40
    for q1 in range(1, 41):
        col = COL_Q_START + q1 - 1
        col_ltr = q_col(q1)
        prev_ltr = q_col(q1 - 1) if q1 > 1 else None
        f_str = q_formula_fn(q1, col_ltr, prev_ltr)
        write_cell(ws, row, col, f_str, num_fmt=num_fmt, bold=bold, fill=row_fill, border=row_border)

    # Annual columns FY1..FY10 (E..N)
    for y1 in range(1, 11):
        col = COL_FY_START + y1 - 1
        qrng = fy_q_range(y1, row)
        qend = fy_end_q_cell(y1, row)
        if agg == "sum":
            fy_f = f"=SUM({qrng})"
        elif agg == "end":
            fy_f = f"={qend}"
        elif agg == "avg":
            fy_f = f"=AVERAGE({qrng})"
        elif agg == "max":
            fy_f = f"=MAX({qrng})"
        elif agg == "ratio":
            assert num_row is not None and den_row is not None
            n_rng = fy_q_range(y1, num_row)
            d_rng = fy_q_range(y1, den_row)
            fy_f = f"=IF(SUM({d_rng})>{min_den},SUM({n_rng})/SUM({d_rng}),0)"
        else:
            fy_f = f"=SUM({qrng})"
        write_cell(ws, row, col, fy_f, num_fmt=num_fmt, bold=bold, fill=row_fill, border=row_border)

    # 10-Yr Summary in Col D
    fy_rng = f"{fy_col(1)}{row}:{fy_col(10)}{row}"
    if agg == "sum":
        tot_f = f"=SUM({fy_rng})"
    elif agg == "end":
        tot_f = f"={fy_col(10)}{row}"
    elif agg == "avg":
        tot_f = f"=AVERAGE({fy_rng})"
    elif agg == "max":
        tot_f = f"=MAX({fy_rng})"
    elif agg == "ratio":
        assert num_row is not None and den_row is not None
        n_all = f"{q_col(1)}{num_row}:{q_col(40)}{num_row}"
        d_all = f"{q_col(1)}{den_row}:{q_col(40)}{den_row}"
        tot_f = f"=IF(SUM({d_all})>{min_den},SUM({n_all})/SUM({d_all}),0)"
    else:
        tot_f = f"=SUM({fy_rng})"
    write_cell(ws, row, COL_TOTAL, tot_f, num_fmt=num_fmt, bold=True, fill=row_fill or FILL_ZEBRA, border=row_border)
    return row
