"""Shared openpyxl styling, column grid constants, and formula-writing helpers."""

from __future__ import annotations

from typing import Any
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet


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

FONT_FAMILY = "Calibri"

FONT_TITLE = Font(name=FONT_FAMILY, size=14, bold=True, color="FFFFFF")
FONT_SUBTITLE = Font(name=FONT_FAMILY, size=10, italic=True, color="D9E2EC")
FONT_SEC = Font(name=FONT_FAMILY, size=10, bold=True, color="FFFFFF")
FONT_TBL_HDR = Font(name=FONT_FAMILY, size=10, bold=True, color="102A43")
FONT_LABEL = Font(name=FONT_FAMILY, size=10, bold=False, color="102A43")
FONT_LABEL_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color="102A43")
FONT_NOTE = Font(name=FONT_FAMILY, size=9, italic=True, color="627D98")

# Institutional color standard: Blue = Input, Black = Same-Sheet Formula, Green = Cross-Sheet Link
FONT_INPUT = Font(name=FONT_FAMILY, size=10, bold=False, color="0000FF")
FONT_INPUT_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color="0000FF")
FONT_FORMULA = Font(name=FONT_FAMILY, size=10, bold=False, color="000000")
FONT_FORMULA_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color="000000")
FONT_LINK = Font(name=FONT_FAMILY, size=10, bold=False, color="008000")
FONT_LINK_BOLD = Font(name=FONT_FAMILY, size=10, bold=True, color="008000")

FILL_NAVY = PatternFill("solid", fgColor="1B365D")
FILL_SLATE_DARK = PatternFill("solid", fgColor="2C5282")
FILL_COL_HDR = PatternFill("solid", fgColor="D9E2EC")
FILL_SUBTOTAL = PatternFill("solid", fgColor="EBF1F6")
FILL_INPUT = PatternFill("solid", fgColor="F0F6FF")
FILL_ZEBRA = PatternFill("solid", fgColor="F8FAFC")
FILL_OK = PatternFill("solid", fgColor="D4EDDA")
FILL_WARN = PatternFill("solid", fgColor="FFF3CD")

THIN_GRAY = Side(border_style="thin", color="CBD5E1")
MED_NAVY = Side(border_style="medium", color="1B365D")
DOUBLE_BOTTOM = Side(border_style="double", color="102A43")
THIN_TOP = Side(border_style="thin", color="102A43")

BORDER_GRID = Border(left=THIN_GRAY, right=THIN_GRAY, top=THIN_GRAY, bottom=THIN_GRAY)
BORDER_SUBTOTAL = Border(top=THIN_TOP, bottom=THIN_TOP)
BORDER_TOTAL = Border(top=THIN_TOP, bottom=DOUBLE_BOTTOM)
BORDER_HDR = Border(top=MED_NAVY, bottom=MED_NAVY, left=THIN_GRAY, right=THIN_GRAY)

ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center")
ALIGN_CENTER = Alignment(horizontal="center", vertical="center")

FMT_CURR_M = '$#,##0.0;($#,##0.0);"-"'
FMT_CURR_2 = '$#,##0.00;($#,##0.00);"-"'
FMT_INT = '#,##0;(#,##0);"-"'
FMT_DEC_1 = '#,##0.0;(#,##0.0);"-"'
FMT_DEC_2 = '#,##0.00;(#,##0.00);"-"'
FMT_PCT = "0.0%"
FMT_PCT_2 = "0.00%"
FMT_MULT = '0.00"x"'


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
    ws.cell(1, 1, title).font = FONT_TITLE
    ws.cell(2, 1, subtitle).font = FONT_SUBTITLE
    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 18


def setup_timeseries_headers(ws: Worksheet, title: str, subtitle: str) -> None:
    style_banner(ws, title, subtitle, COL_Q_END)
    ws.row_dimensions[4].height = 20
    ws.row_dimensions[5].height = 18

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
        ws.cell(5, c, "" if c != COL_TOTAL else "Summary").font = FONT_NOTE
        ws.cell(5, c).fill = FILL_COL_HDR
        ws.cell(5, c).alignment = ALIGN_CENTER if c == COL_TOTAL else ALIGN_LEFT
        ws.cell(5, c).border = BORDER_HDR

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
        c5 = ws.cell(5, c, q)  # Numeric quarter index 1..40 used by dynamic formulas!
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


def add_section_row(ws: Worksheet, row: int, text: str, max_col: int = COL_Q_END) -> None:
    ws.row_dimensions[row].height = 20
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
) -> Any:
    c = ws.cell(row, col, val)
    if isinstance(val, str) and val.startswith("="):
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
    q_formula_fn,
    num_fmt: str = FMT_CURR_M,
    agg: str = "sum",  # 'sum', 'end', 'avg', 'max', 'min_pos'
    is_subtotal: bool = False,
    is_total: bool = False,
) -> int:
    """Write a complete 54-column time-series row with quarterly formulas, annual roll-ups, and 10-yr summary."""
    ws.row_dimensions[row].height = 18.5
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
    else:
        tot_f = f"=SUM({fy_rng})"
    write_cell(ws, row, COL_TOTAL, tot_f, num_fmt=num_fmt, bold=True, fill=row_fill or FILL_ZEBRA, border=row_border)
    return row
