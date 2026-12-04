"""Readable period and source evidence for credit and sponsor decisions."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.worksheet.hyperlink import Hyperlink
from openpyxl.worksheet.worksheet import Worksheet

from contracts import ACCOUNTING, WorkbookRegistry, qsheet
from workbook_navigation import active_case_caption
from xl_styles import (
    ALIGN_WRAP_LEFT,
    BORDER_GRID,
    FILL_COL_HDR,
    FILL_ZEBRA,
    FMT_CURR_M,
    FMT_MULT,
    FMT_PCT,
    FONT_REPORT_LINK,
    FONT_TBL_HDR,
    add_section_row,
    q_col,
    set_row_height,
    write_cell,
)


def quarter_range(row: int, first: int = 1, last: int = 40) -> str:
    """Return the local time-series range for a given row and inclusive quarter bounds."""
    return f"{q_col(first)}{row}:{q_col(last)}{row}"


def quarter_label(sheet: str, index: str, reg: WorkbookRegistry) -> str:
    """Turn a valid one-based quarter index into the owning schedule's calendar period."""
    header = f"{qsheet(sheet)}!{quarter_range(reg.q_header_row(sheet) - 1)}"
    label = f"INDEX({header},1,{index})"
    return f'LEFT({label},2)&" 20"&RIGHT({label},2)'


def first_peak_quarter(row: int, peak: str, denominator: tuple[str, int] | None = None) -> str:
    """Find the earliest quarter with the peak balance, allowing a denominator guard."""
    terms = []
    for quarter in range(1, 41):
        col = q_col(quarter)
        condition = f"{col}{row}={peak}"
        if denominator is not None:
            sheet, denom_row = denominator
            condition = f"AND({condition},{sheet}{col}{denom_row}>{ACCOUNTING.debt_ratio_min_denom_m})"
        terms.append(f"IF({condition},{quarter},41)")
    return f"MIN({','.join(terms)})"


def table_header(ws: Worksheet, row: int, labels: tuple[str, ...]) -> None:
    """Write legible locked headings for a short evidence table."""
    set_row_height(ws, row, 26)
    for col, label in enumerate(labels, 1):
        cell = ws.cell(row, col, label)
        cell.font = FONT_TBL_HDR
        cell.fill = FILL_COL_HDR
        cell.alignment = ALIGN_WRAP_LEFT
        cell.border = BORDER_GRID


def _debt_evidence(wb: Workbook, ref: dict[str, Any], reg: WorkbookRegistry) -> None:
    """Publish aligned debt-peak, covenant and leverage evidence on the owning tab."""
    sheet = "Debt & Preferred"
    ws = wb[sheet]
    ws["A2"] = active_case_caption(ref["assump"]) + '&" · Debt terms, cash service and lender tests"'
    d = ref["debt"]
    start = ws.max_row + 2
    add_section_row(ws, start, "Quarter-end debt evidence", 6, reg=reg)
    table_header(ws, start + 1, ("Measure", "Period", "Maximum", "At peak debt", "Basis", "Model quarter"))
    row = start + 2
    debt_row = reg.row("debt", "tot_debt_end")
    peak = f"C{row}"
    peak_quarter = f"F{row}"
    no_debt = f"{peak}<=0"
    write_cell(ws, row, 1, "Peak ending senior + SPV debt")
    write_cell(ws, row, 2, f'=IF({no_debt},"N/A",{quarter_label(sheet, peak_quarter, reg)})')
    write_cell(ws, row, 3, f"=MAX({quarter_range(debt_row)})", "$#,##0.0", bold=True, fill=FILL_ZEBRA)
    write_cell(ws, row, 5, "Combined PropCo senior and GPU DDTL debt. Earliest quarter on a tie.")
    write_cell(ws, row, 6, f'=IF({no_debt},"N/A",{first_peak_quarter(debt_row, peak)})')
    reg.register_cell("debt", "peak_review_quarter", sheet, "B", row)
    reg.register_cell("debt", "peak_review_amount", sheet, "C", row)
    for offset, (label, key, denom_sheet, denom_row, fmt) in enumerate(
        (
            ("Debt / net PP&E", "ltv_ppe", "CapEx & D&A", ref["capex"]["tot_ppe_end"], FMT_PCT),
            ("RPO / GPU debt", "rpo_ddtl_cov", sheet, d["ddtl_end"], FMT_MULT),
        ),
        1,
    ):
        ratio_row = reg.row("debt", key)
        dest = row + offset
        numerator = quarter_range(ratio_row)
        denom_range = f"{qsheet(denom_sheet)}!{quarter_range(denom_row)}"
        denom_at_peak = f"INDEX({denom_range},1,{peak_quarter})"
        ratio_at_peak = f"INDEX({numerator},1,{peak_quarter})"
        denom_prefix = "" if denom_sheet == sheet else f"{qsheet(denom_sheet)}!"
        ratio_peak_quarter = f"F{dest}"
        ratio_peak_index = first_peak_quarter(ratio_row, f"C{dest}", (denom_prefix, denom_row))
        minimum = ACCOUNTING.debt_ratio_min_denom_m
        write_cell(ws, dest, 1, label)
        write_cell(ws, dest, 2, f'=IF(ISNUMBER(C{dest}),{quarter_label(sheet, ratio_peak_quarter, reg)},"N/A")')
        write_cell(ws, dest, 3, f'=IF(MAX({denom_range})>{minimum},MAX({numerator}),"N/A")', fmt)
        write_cell(ws, dest, 4, f'=IF({no_debt},"N/A",IF({denom_at_peak}>{minimum},{ratio_at_peak},"N/A"))', fmt)
        write_cell(ws, dest, 5, "Maxima are measured on their own dates. The fourth column uses the debt peak.")
        write_cell(ws, dest, 6, f'=IF(ISNUMBER(C{dest}),{ratio_peak_index},"N/A")')
    bridge = row + 4
    add_section_row(ws, bridge, "Required DSCR bridge", 6, reg=reg)
    table_header(
        ws, bridge + 1, ("Measure", "Period", "Combined CFADS ($M)", "Combined cash debt service ($M)", "Basis")
    )
    set_row_height(ws, bridge + 1, 38)
    total = bridge + 2
    write_cell(ws, total, 1, "Required DSCR cash flow")
    write_cell(ws, total, 2, "Years 3–6")
    for col, key in (("C", "cfads"), ("D", "tot_debt_svc")):
        address = f"{col}{total}"
        ws[address] = f"=SUM({quarter_range(reg.row('debt', key), 9, 24)})"
        ws[address].number_format = FMT_CURR_M
        reg.register_cell("debt", f"required_{key}", sheet, col, total)
    write_cell(ws, total, 5, "Total cash available for debt service / total cash debt service.")
    write_cell(ws, total + 1, 1, "Review Summary covenant").font = FONT_REPORT_LINK
    add_evidence_link(ws, f"A{total + 1}", "Summary", "B85")
    add_evidence_link(wb["Checks"], f"B{ref['checks']['dscr_check_row']}", sheet, f"A{bridge}")
    ref["required_dscr_bridge_row"] = bridge
    ref["debt_evidence_row"] = start


def _collateral_evidence(wb: Workbook, ref: dict[str, Any], reg: WorkbookRegistry) -> None:
    """Show the cash and L/C components at the gross peak and at the first year-end."""
    sheet = "Pre-NTP & Queue Security"
    ws = wb[sheet]
    p = ref["prentp"]
    start = ws.max_row + 2
    add_section_row(ws, start, "Collateral exposure by measurement date", 5, reg=reg)
    table_header(ws, start + 1, ("Measure", "Period", "Gross $M", "Restricted cash $M", "L/Cs and surety $M"))
    row = start + 2
    gross = f"C{row}"
    peak_quarter = first_peak_quarter(p["gross_sec"], gross)
    write_cell(ws, row, 1, "Peak gross security")
    write_cell(ws, row, 2, f'=IF({gross}>0,{quarter_label(sheet, peak_quarter, reg)},"N/A")')
    write_cell(ws, row, 3, f"=MAX({quarter_range(p['gross_sec'])})", "$#,##0.0", bold=True)
    for col, key in ((4, "restr_cash_end"), (5, "lc_posted")):
        write_cell(ws, row, col, f"=IF({gross}>0,INDEX({quarter_range(p[key])},1,{peak_quarter}),0)", "$#,##0.0")
    write_cell(ws, row + 1, 1, "FY2027 year-end security")
    write_cell(ws, row + 1, 2, f"={quarter_label(sheet, '4', reg)}")
    for col, key in ((3, "gross_sec"), (4, "restr_cash_end"), (5, "lc_posted")):
        write_cell(ws, row + 1, col, f"={q_col(4)}{p[key]}", "$#,##0.0")
    write_cell(ws, 3, 5, "Exposure").font = FONT_REPORT_LINK
    add_evidence_link(ws, "E3", sheet, f"A{start}")
    share_addr = f"A{p['lc_share_row']}"
    ws[share_addr].font = FONT_REPORT_LINK
    add_evidence_link(ws, share_addr, sheet, f"A{start}")
    write_cell(ws, row + 2, 1, "Edit L/C substitution share").font = FONT_REPORT_LINK
    add_evidence_link(ws, f"A{row + 2}", sheet, share_addr)
    ws.merge_cells(start_row=row + 2, start_column=2, end_row=row + 2, end_column=5)
    deal = ref["assump"]["active_deal_id"]
    write_cell(
        ws,
        row + 2,
        2,
        f"=IF(IF(ISNUMBER({deal}),AND({deal}=INT({deal}),{deal}>=1,{deal}<=5),FALSE),"
        f'"Editable source: "&CHOOSE({deal},"E","F","G","H","I")&"{p["lc_share_row"]}","Check Inputs C4")',
    )
    ref["collateral_evidence_row"] = start


def add_evidence_link(ws: Worksheet, address: str, sheet: str, target: str, *, tooltip: str | None = None) -> None:
    """Attach one internal worksheet location to a visible result or label."""
    ws[address].hyperlink = Hyperlink(ref=address, location=f"{qsheet(sheet)}!{target}", tooltip=tooltip)


def build_financing_views(wb: Workbook, ref: dict[str, Any]) -> None:
    """Add locked financing and collateral evidence beneath the owning schedules."""
    reg: WorkbookRegistry = ref["reg"]
    _debt_evidence(wb, ref, reg)
    _collateral_evidence(wb, ref, reg)
    for evidence, address, cells in (
        ("Pre-NTP & Queue Security", "F3", "F3:G3"),
        ("Chip & Cooling Specs", "G3", "G3:H3"),
    ):
        ws = wb[evidence]
        ws.merge_cells(cells)
        ws[address] = "Back to open reviews"
        ws[address].font = FONT_REPORT_LINK
        add_evidence_link(
            ws, address, "Checks", f"A{ref['checks']['action_row']}", tooltip="Return to the list of open reviews"
        )

    sheet = "Valuation & Returns"
    ws = wb[sheet]
    start = ws.max_row + 2
    add_section_row(ws, start, "Sponsor cash-flow bridge", 5, reg=reg)
    table_header(ws, start + 1, ("Component", "Unit", "Amount", "Basis", "Cash flow"))
    for offset, (label, key, sign, basis) in enumerate(
        (
            ("Sponsor common equity contributed", "lev_contrib", "-", "Total common equity draws"),
            ("Interim common distributions", "lev_dist", "", "Cash distributions through the 40-quarter model"),
            ("Net common equity exit proceeds", "lev_exit_eq", "", "Quarter 40, after debt and preferred claims"),
        ),
        2,
    ):
        row = start + offset
        write_cell(ws, row, 1, label)
        write_cell(ws, row, 2, "$M")
        series = reg.row("val", key)
        write_cell(ws, row, 3, f"={sign}SUM({quarter_range(series)})", FMT_CURR_M, bold=True)
        write_cell(ws, row, 4, basis)
        write_cell(ws, row, 5, "Open quarterly cash flows").font = FONT_REPORT_LINK
        add_evidence_link(ws, f"E{row}", sheet, f"A{series}")
    ref["sponsor_bridge_row"] = start
