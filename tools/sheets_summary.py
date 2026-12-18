"""Shared report helpers and builder for the 4-Page IC 'Summary' (Tab 3) report."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils.cell import absolute_coordinate
from openpyxl.worksheet.hyperlink import Hyperlink
from openpyxl.worksheet.pagebreak import Break
from openpyxl.worksheet.worksheet import Worksheet

from contracts import ACCOUNTING, DEAL_PRESETS, TAB_COLORS, WorkbookRegistry, qsheet
from model_data import SCENARIOS
from report_spec import SKU_LABELS
from workbook_navigation import custom_caption_suffix
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_RIGHT,
    FILL_ALERT,
    FILL_WARN,
    FMT_CURR_2,
    FMT_CURR_3,
    FMT_CURR_M,
    FMT_DEC_1,
    FMT_DEC_2,
    FMT_INT,
    FMT_MULT,
    FMT_PCT,
    FMT_PCT_2,
    conditional_status_fill,
    fy_col,
    q_col,
)


INK = "182C42"
MUTED = "455A6C"
TEAL = "126761"
BLUE = "135A9C"
PALE_BAND = "EDF4F7"
ALT_ROW = "F2F6F9"
LINE_HEX = "CBD5E1"

FONT_RPT_KICKER = Font(name="Arial", size=10, bold=True, color=TEAL)
FONT_RPT_TITLE = Font(name="Arial", size=20, bold=True, color=INK)
FONT_RPT_PAGE_TITLE = Font(name="Arial", size=17, bold=True, color=INK)
FONT_RPT_RIBBON = Font(name="Arial", size=9.5, bold=False, color=MUTED)
FONT_RPT_BANNER = Font(name="Arial", size=11, bold=True, color=INK)
FONT_RPT_SEC = Font(name="Arial", size=11, bold=True, color=INK)
FONT_RPT_THEAD = Font(name="Arial", size=9.5, bold=True, color="FFFFFF")
FONT_RPT_LABEL = Font(name="Arial", size=9.5, bold=False, color=INK)
FONT_RPT_LABEL_B = Font(name="Arial", size=9.5, bold=True, color=INK)
FONT_RPT_UNIT = Font(name="Arial", size=9, bold=False, color=MUTED)
FONT_RPT_VAL = Font(name="Arial", size=9.5, bold=False, color=INK)
FONT_RPT_VAL_B = Font(name="Arial", size=9.5, bold=True, color=INK)
FONT_RPT_KEY_VALUE = Font(name="Arial", size=11, bold=True, color=INK)
FONT_P4_BAND = Font(name="Arial", size=9.5, bold=True, color=INK)
FONT_P4_LBL = Font(name="Arial", size=8.5, bold=False, color=INK)
FONT_P4_VAL = Font(name="Arial", size=8.5, bold=True, color=INK)
FONT_P4_SIGN = Font(name="Arial", size=8.5, bold=True, color=INK)
FONT_NAV_HEAD = Font(name="Arial", size=11, bold=True, color=INK)
FONT_NAV_LINK = Font(name="Arial", size=9.5, bold=True, underline="single", color=BLUE)
FONT_NAV_NOTE = Font(name="Arial", size=9, bold=False, color=MUTED)
FONT_DTL_TITLE = Font(name="Arial", size=16, bold=True, color=INK)
FONT_DTL_SUB = Font(name="Arial", size=9.5, bold=False, color=MUTED)
FONT_NOTE_ARIAL = Font(name="Arial", size=9, italic=False, color=MUTED)

FILL_RPT_HEAD = PatternFill("solid", fgColor=INK)
FILL_RPT_BAND = PatternFill("solid", fgColor=PALE_BAND)
FILL_RPT_ALT = PatternFill("solid", fgColor=ALT_ROW)
FILL_RPT_TOP10 = PatternFill("solid", fgColor="CBEAE4")
FONT_P4_TOP10 = Font(name="Arial", size=8.5, bold=True, color="0B3D39")

SIDE_THIN = Side(border_style="thin", color=LINE_HEX)
SIDE_INK = Side(border_style="thin", color=INK)
SIDE_DOUBLE = Side(border_style="double", color=INK)

BDR_RPT_CELL = Border(bottom=SIDE_THIN)
BDR_RPT_BOX = Border(left=SIDE_THIN, right=SIDE_THIN, top=SIDE_THIN, bottom=SIDE_THIN)
BDR_RPT_SUB = Border(top=SIDE_INK, bottom=SIDE_INK)
BDR_RPT_TOT = Border(top=SIDE_INK, bottom=SIDE_DOUBLE)
BDR_RPT_BANNER = Border(top=SIDE_INK, bottom=SIDE_INK, left=SIDE_THIN, right=SIDE_THIN)

ALIGN_L_WRAP = Alignment(horizontal="left", vertical="center", wrap_text=True)
ALIGN_R_WRAP = Alignment(horizontal="right", vertical="center", wrap_text=True)

SUMMARY_PAGE_BREAKS: tuple[int, int, int] = (36, 72, 108)
SUMMARY_PRINT_LAST_ROW = 151
SUMMARY_PRINT_AREA = f"B2:I{SUMMARY_PRINT_LAST_ROW}"
SUMMARY_AUDIT_SIGNOFF_ROW = 148
SUMMARY_STATUS_ROWS = (5, 75, SUMMARY_AUDIT_SIGNOFF_ROW)

LEGACY_TO_CANONICAL: dict[str, str] = {
    "00_Cover_Checks": "Checks",
    "01_Dashboard_IC": "Summary",
    "02_Assumptions": "Inputs",
    "03_Chip_Cooling_Specs": "Chip & Cooling Specs",
    "04_Capacity_Space_Power": "Capacity & Power",
    "05_CapEx_Depreciation": "CapEx & D&A",
    "06_Unit_Economics_Tokens": "Unit Economics",
    "07_Revenue_RPO": "Revenue & RPO",
    "08_OpEx_Leases": "OpEx & Leases",
    "09_Debt_Preferred": "Debt & Preferred",
    "10_Three_Statements": "Three Statements",
    "11_Valuation_Returns": "Valuation & Returns",
    "12_Sensitivities": "Sensitivities",
}
CANONICAL_TO_LEGACY: dict[str, str] = {v: k for k, v in LEGACY_TO_CANONICAL.items()}


def _get_or_create_sheet(wb: Workbook, title: str, index: int | None = None) -> Worksheet:
    if title in wb.sheetnames:
        ws = wb[title]
        if not isinstance(ws, Worksheet):
            raise TypeError(f"Expected Worksheet for {title!r}")
        for rng in list(ws.merged_cells.ranges):
            ws.unmerge_cells(str(rng))
        for row in ws.iter_rows():
            for cell in row:
                cell.value = None
                cell.hyperlink = None
        return ws
    ws_new = wb.create_sheet(title, index) if index is not None else wb.create_sheet(title)
    if not isinstance(ws_new, Worksheet):
        raise TypeError(f"Expected Worksheet for {title!r}")
    return ws_new


def _resolve_sheet_name(wb: Workbook, canonical: str) -> str:
    if canonical in wb.sheetnames:
        return canonical
    legacy = CANONICAL_TO_LEGACY.get(canonical)
    if legacy and legacy in wb.sheetnames:
        return legacy
    return canonical


def _qsh(wb: Workbook, canonical: str) -> str:
    return qsheet(_resolve_sheet_name(wb, canonical))


def _sref(
    wb: Workbook,
    mapping: dict[str, Any],
    key: str,
    default_canonical_sheet: str,
    fallback_expr: str | None = None,
) -> str:
    """Normalize a ref coordinate or row into a single-quoted cross-sheet reference."""
    raw = mapping.get(key)
    if raw is None:
        if fallback_expr is not None:
            return fallback_expr
        raise KeyError(f"Missing required ref key {key!r} for {default_canonical_sheet!r}")
    if isinstance(raw, int):
        return f"{_qsh(wb, default_canonical_sheet)}!$C${raw}"
    raw_str = str(raw).strip()
    if "!" in raw_str:
        sh_part, coord_part = raw_str.split("!", 1)
        sh_clean = sh_part.strip("'").replace("''", "'")
        if sh_clean not in wb.sheetnames and sh_clean in LEGACY_TO_CANONICAL:
            canon = LEGACY_TO_CANONICAL[sh_clean]
            sh_clean = _resolve_sheet_name(wb, canon)
        return f"{qsheet(sh_clean)}!{coord_part}"
    if raw_str.isdigit():
        return f"{_qsh(wb, default_canonical_sheet)}!$C${raw_str}"
    coord = raw_str
    if not coord.startswith("$") and len(coord) >= 2 and coord[0].isalpha() and coord[1:].isdigit():
        coord = f"${coord[0].upper()}${coord[1:]}"
    return f"{_qsh(wb, default_canonical_sheet)}!{coord}"


def _set_link(ws: Worksheet, coord: str, text: str, location: str, tooltip: str) -> None:
    c = ws[coord]
    c.value = text
    c.font = FONT_NAV_LINK
    c.alignment = ALIGN_LEFT
    c.hyperlink = Hyperlink(ref=coord, location=location, tooltip=tooltip)


def _lender_result_text(
    status: str, actual: str, floor: str, number_format: str, exempt: str, exempt_reason: str
) -> str:
    """Show the check outcome, comparison, and any apparent equality due to rounding."""
    actual_text = f'TEXT({actual},"{number_format}")'
    floor_text = f'TEXT({floor},"{number_format}")'
    rounded = f'IF(AND({status}="REVIEW",{actual_text}={floor_text}),", rounded","")'
    return f'IF({exempt},"N/A ({exempt_reason})",{status}&" ("&{actual_text}&" vs "&{floor_text}&{rounded}&")")'


def _merge_write(
    ws: Worksheet,
    r1: int,
    c1: int,
    r2: int,
    c2: int,
    value: Any,
    *,
    font: Font,
    align: Alignment = ALIGN_LEFT,
    num_fmt: str | None = None,
    fill: PatternFill | None = None,
    border: Border | None = None,
) -> Any:
    if r2 > r1 or c2 > c1:
        ws.merge_cells(start_row=r1, start_column=c1, end_row=r2, end_column=c2)
    tl = ws.cell(r1, c1, value)
    tl.font = font
    tl.alignment = align
    if num_fmt:
        tl.number_format = num_fmt
    for rr in range(r1, r2 + 1):
        for cc in range(c1, c2 + 1):
            cell = ws.cell(rr, cc)
            if fill is not None:
                cell.fill = fill
            if border is not None:
                cell.border = border
    return tl


def _reset_sheet_registry(reg: WorkbookRegistry | None, sheet_name: str) -> None:
    """Clear previously registered cells, rows, sections, and editable ranges for sheet_name on rebuild."""
    if reg is None:
        return
    for k_del in [k for k, addr in reg.cells.items() if addr.sheet == sheet_name]:
        del reg.cells[k_del]
    for k_del in [k for k, r_addr in reg.rows.items() if r_addr[0] == sheet_name]:
        del reg.rows[k_del]
    reg.sections.pop(sheet_name, None)
    reg.editable_ranges = [er for er in reg.editable_ranges if er[0] != sheet_name]


def _active_deal_expressions(wb: Workbook, a: dict[str, Any]) -> tuple[str, str]:
    sh_inp = _qsh(wb, "Inputs")
    if "active_deal_id" in a:
        deal_sel = _sref(wb, a, "active_deal_id", "Inputs")
        hdr_r = int(a.get("deal_header_row", 6))
        deal_lbl = f'IFERROR(INDEX({sh_inp}!$E${hdr_r}:$I${hdr_r},1,IF({deal_sel}>=1,{deal_sel},99)),"Invalid Deal")'
        return deal_sel, deal_lbl
    return "1", '"1: Reference Campus"'


def _selected_label(selector: str, count: int, valid: str, invalid: str) -> str:
    """Return a caption only for a valid whole-number selector."""
    return (
        f"IF(IF(ISNUMBER({selector}),AND({selector}=INT({selector}),{selector}>=1,{selector}<={count}),FALSE),"
        f'{valid},"{invalid}")'
    )


def build_dashboard_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    """Build the four-page portrait Summary report."""
    ws = _get_or_create_sheet(wb, "Summary")
    _reset_sheet_registry(ref.get("reg"), "Summary")
    ws.sheet_properties.tabColor = TAB_COLORS["Summary"]
    ws.views.sheetView[0].showGridLines = False
    ws.freeze_panes = None

    # Configure Letter/A4 1-page-wide portrait print geometry & manual horizontal breaks
    ws.print_area = SUMMARY_PRINT_AREA
    ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT
    ws.page_setup.paperSize = ws.PAPERSIZE_LETTER
    if ws.sheet_properties.pageSetUpPr is not None:
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_margins.left = 0.35
    ws.page_margins.right = 0.35
    ws.page_margins.top = 0.40
    ws.page_margins.bottom = 0.42
    ws.page_margins.header = 0.25
    ws.page_margins.footer = 0.25
    ws.print_options.horizontalCentered = True
    ws.print_options.gridLines = False

    ws.row_breaks.brk.clear()
    for br_row in SUMMARY_PAGE_BREAKS:
        ws.row_breaks.append(Break(id=br_row))

    col_widths = {
        "A": 3.0,
        "B": 19.0,
        "C": 17.0,
        "D": 11.0,
        "E": 13.0,
        "F": 18.0,
        "G": 14.0,
        "H": 11.0,
        "I": 13.0,
        "J": 3.0,
        "K": 28.0,
    }
    for col_l, w_val in col_widths.items():
        ws.column_dimensions[col_l].width = w_val

    a = ref["assump"]
    s = ref["specs"]
    c = ref["cap"]
    x = ref["capex"]
    u = ref["unit"]
    rv = ref["rev"]
    d = ref["debt"]
    f = ref["fin"]
    v = ref["val"]
    cov = ref.get("checks") or ref.get("cover") or {}

    sh_sp = _qsh(wb, "Chip & Cooling Specs")
    sh_cp = _qsh(wb, "Capacity & Power")
    sh_cx = _qsh(wb, "CapEx & D&A")
    sh_ue = _qsh(wb, "Unit Economics")
    sh_rv = _qsh(wb, "Revenue & RPO")
    sh_db = _qsh(wb, "Debt & Preferred")
    sh_ts = _qsh(wb, "Three Statements")
    sh_vl = _qsh(wb, "Valuation & Returns")

    deal_sel, deal_lbl = _active_deal_expressions(wb, a)

    op_mode = _sref(wb, a, "operating_mode", "Inputs")
    g1_id = _sref(wb, a, "primary_chip_id", "Inputs")
    g2_id = _sref(wb, a, "refresh_chip_id", "Inputs")
    cool_id = _sref(wb, a, "cooling_tier_id", "Inputs")
    scen_id = _sref(wb, a, "scenario_id", "Inputs")
    gpu_life = _sref(wb, a, "gpu_useful_life_yrs", "Inputs")
    wl_id = _sref(wb, a, "workload_profile_id", "Inputs")
    fp4_on = _sref(wb, a, "use_fp4_precision", "Inputs")
    yr6_ref = _sref(wb, a, "enable_yr6_refresh", "Inputs")
    has_prop = _sref(wb, a, "has_propco", "Inputs")
    has_op = _sref(wb, a, "has_opco", "Inputs")
    is_colo = _sref(wb, a, "is_leased_colo", "Inputs")
    is_tok = _sref(wb, a, "is_token_mode", "Inputs")
    is_prop_only = _sref(wb, a, "is_pure_propco", "Inputs")

    scenario_names = ",".join(f'"{scenario.name}"' for scenario in SCENARIOS)
    active_scenario = _selected_label(
        scen_id, len(SCENARIOS), f"CHOOSE({scen_id},{scenario_names})", "Invalid scenario ID"
    )
    active_deal = _selected_label(deal_sel, len(DEAL_PRESETS), deal_lbl, "Invalid deal ID")
    case_caption = f'{active_deal}&"  •  "&{active_scenario}{custom_caption_suffix(a)}'

    cs, ce = int(s["chip_start_r"]), int(s["chip_end_r"])
    ts, te = int(s["cool_start_r"]), int(s["cool_end_r"])

    chk_fail_ref = _sref(wb, cov, "fail_count", "Checks", f"{_qsh(wb, 'Checks')}!$C$18")
    chk_dscr_stat = _sref(wb, cov, "dscr_status_cell", "Checks", f"{_qsh(wb, 'Checks')}!$D$15")
    chk_dscr_val = _sref(wb, cov, "dscr_val_cell", "Checks", f"{_qsh(wb, 'Checks')}!$C$15")
    chk_dy_stat = _sref(wb, cov, "debt_yield_status_cell", "Checks")
    chk_dy_val = _sref(wb, cov, "debt_yield_val_cell", "Checks")
    chk_retro_stat = _sref(wb, cov, "retrofit_status_cell", "Checks", f"{_qsh(wb, 'Checks')}!$D$13")
    chk_slab_stat = _sref(wb, cov, "slab_status_cell", "Checks", f"{_qsh(wb, 'Checks')}!$D$14")
    chk_retro_detail = _sref(wb, cov, "retrofit_detail_cell", "Checks")
    chk_slab_detail = _sref(wb, cov, "slab_detail_cell", "Checks")
    chk_host_stat = _sref(wb, cov, "host_lease_status_cell", "Checks")
    chk_sig_ref = _sref(wb, cov, "context_sig_cell", "Checks", f"{_qsh(wb, 'Checks')}!$C$19")
    chk_bs_val = _sref(wb, cov, "bs_val_cell", "Checks", f"{_qsh(wb, 'Checks')}!$C$6")

    min_dscr = _sref(wb, a, "propco_min_dscr_cov", "Inputs")
    min_dy = _sref(wb, a, "propco_min_debt_yield", "Inputs", "0.095")
    prop_rent = _sref(wb, a, "propco_lease_kw_mo", "Inputs")
    sc_price = _sref(wb, a, "scen_price_mult", "Inputs")
    min_cash = _sref(wb, a, "min_cash_buffer_m", "Inputs")

    u_tco_hr = _sref(wb, u, "active_tco_hr", "Unit Economics")
    u_hw_da = _sref(wb, u, "active_hw_da_hr", "Unit Economics")
    u_fac_pwr = _sref(wb, u, "active_fac_pwr_hr", "Unit Economics")
    u_int_hr = _sref(wb, u, "active_int_hr", "Unit Economics")
    u_billing_hw = _sref(wb, u, "billing_hw_cost", "Unit Economics", u_hw_da)
    u_billing_site = _sref(wb, u, "billing_site_cost", "Unit Economics", u_fac_pwr)
    u_billing_interest = _sref(wb, u, "billing_debt_cost", "Unit Economics", u_int_hr)
    u_price_hr = _sref(wb, u, "active_price_hr", "Unit Economics")
    u_marg_pct = _sref(wb, u, "active_unit_margin_pct", "Unit Economics")
    u_tco_mtok = _sref(wb, u, "active_tco_mtok", "Unit Economics")
    u_rev_mtok = _sref(wb, u, "active_rev_mtok", "Unit Economics")
    u_tok_gm_pct = _sref(
        wb,
        u,
        "active_tok_gm_pct",
        "Unit Economics",
        f"IFERROR(({u_rev_mtok}-{u_tco_mtok})/{u_rev_mtok},0)",
    )
    u_be_util = _sref(wb, u, "ondemand_be_util", "Unit Economics")
    rent_kw_month = f"{prop_rent}*{sc_price}"
    unit_cost = f"IF({is_tok}=1,{u_tco_mtok},{u_tco_hr})"
    unit_price = f"IF({is_tok}=1,{u_rev_mtok},{u_price_hr})"
    compute_unit = f'IF({is_tok}=1,"$/1M Tok","$/Chip-hr")'

    v_u_irr = _sref(wb, v, "unlev_irr", "Valuation & Returns")
    v_u_npv = _sref(wb, v, "unlev_npv", "Valuation & Returns")
    v_l_irr = _sref(wb, v, "lev_irr", "Valuation & Returns")
    v_l_moic = _sref(wb, v, "lev_moic", "Valuation & Returns")
    v_peak_eq = _sref(wb, v, "peak_sponsor_eq", "Valuation & Returns")
    v_yoc = _sref(wb, v, "yield_on_cost", "Valuation & Returns")

    q1_l, q12_l, q40_l = q_col(1), q_col(12), q_col(40)
    fy1, fy3, fy6, fy10 = fy_col(1), fy_col(3), fy_col(6), fy_col(10)
    reg = ref.get("reg")
    window = reg.cell("debt", "dscr_period").abs_ref if reg and "debt_evidence_row" in ref else '"Y3–6"'
    stabilized_dscr = f'IF({cov["dscr_exempt"]},"N/A",{chk_dscr_val})'
    advisory_yield = f'IF({cov["debt_yield_exempt"]},"N/A",{chk_dy_val})'

    # ------------------------------------------------------------------
    # Non-printing navigation rail in Column K, outside the print area.
    # ------------------------------------------------------------------
    ws.cell(2, 11, "On this sheet").font = FONT_NAV_HEAD
    ws.cell(2, 11).alignment = ALIGN_LEFT
    c_nav_ctx = ws.cell(3, 11, f"={case_caption}")
    c_nav_ctx.font = FONT_NAV_NOTE
    c_nav_ctx.alignment = ALIGN_L_WRAP

    nav_links = [
        (5, "Edit deal inputs", "Inputs", "C4"),
        (6, "Page 1 · Financial summary", "Summary", "B2"),
        (7, "Page 2 · Unit economics", "Summary", f"B{SUMMARY_PAGE_BREAKS[0] + 1}"),
        (8, "Page 3 · Capital and covenants", "Summary", f"B{SUMMARY_PAGE_BREAKS[1] + 1}"),
        (9, "Page 4 · Key assumptions", "Summary", f"B{SUMMARY_PAGE_BREAKS[2] + 1}"),
        (11, "Open Unit Economics", "Unit Economics", "A1"),
        (12, "Open Pre-NTP & Queue Security", "Pre-NTP & Queue Security", "A1"),
        (13, "Open Corporate Roll-Up", "Corporate Roll-Up", "A1"),
        (14, "Open Sensitivities", "Sensitivities", "A1"),
        (15, "Open Appendix", "Appendix", "B3"),
        (16, "Open Checks", "Checks", "A1"),
    ]
    for row, label, target_sheet, address in nav_links:
        _set_link(ws, f"K{row}", label, f"{qsheet(target_sheet)}!{address}", label)

    _set_link(ws, "K21", "Compare with a reference case", "'Sensitivities'!A65", "Open the named case comparison")
    _set_link(ws, "K44", "All nine chart cost components", f"{sh_ue}!A5", "Open the accelerator reference table")
    _set_link(ws, "K45", "Active billing basis and price", f"{sh_ue}!E18", "Open the active unit economics panel")
    evidence_links = (
        (22, "Peak debt and lender evidence", "Debt & Preferred", "debt_evidence_row"),
        (23, "Peak collateral and year-end", "Pre-NTP & Queue Security", "collateral_evidence_row"),
        (24, "Sponsor cash-flow bridge", "Valuation & Returns", "sponsor_bridge_row"),
        (25, "Phase handoff", "Capacity & Power", "phase_handoff_row"),
    )
    for row, label, sheet, key in evidence_links:
        if key in ref:
            _set_link(ws, f"K{row}", label, f"{qsheet(sheet)}!A{ref[key]}", label)
    for start, rows in ((37, (37, 38, 39, 41)), (73, (73, 74, 75, 77)), (109, (109, 110, 111, 112))):
        for row, label, target in zip(
            rows,
            ("Page 1 · Decision", "Page 2 · Unit economics", "Page 3 · Funding", "Page 4 · Assumptions"),
            (2, 37, 73, 109),
            strict=True,
        ):
            _set_link(ws, f"K{row}", label, f"'Summary'!B{target}", f"{label} from page starting at row {start}")

    ws.cell(18, 11, "Print Summary only").font = FONT_RPT_LABEL_B
    ws.cell(18, 11).alignment = ALIGN_LEFT
    c_pnote = ws.cell(19, 11, "Print Preview: four portrait pages.")
    c_pnote.font = FONT_NAV_NOTE
    c_pnote.alignment = ALIGN_L_WRAP

    # ==================================================================
    # PAGE 1 (Rows 2–36): Financial Summary, Unit Economics & Trajectory
    # ==================================================================
    ws.row_dimensions[1].height = 23
    for area, addr, label, target in (
        ("B1:C1", "B1", "Open reviews", "'Checks'!A20"),
        ("D1:E1", "D1", "Compare cases", "'Sensitivities'!A90"),
        ("F1:G1", "F1", "Edit case", "'Inputs'!A150"),
        ("H1:I1", "H1", "Start Here", "'Start Here'!B3"),
    ):
        ws.merge_cells(area)
        _set_link(ws, addr, label, target, label)
    ws.row_dimensions[2].height = 18
    ws.row_dimensions[3].height = 28
    ws.row_dimensions[4].height = 20
    verdict_row = SUMMARY_STATUS_ROWS[0]
    ws.row_dimensions[verdict_row].height = 30
    ws.row_dimensions[6].height = 18
    reg = ref.get("reg")
    verdict_cell = f"B{verdict_row}"
    if reg is not None:
        verdict_cell = reg.register_cell("summary", "verdict_banner", "Summary", "B", verdict_row).coord

    _merge_write(
        ws,
        2,
        2,
        2,
        9,
        f'="1 / Decision and returns  •  "&{case_caption}',
        font=FONT_RPT_KICKER,
    )
    p1_title_formula = (
        '=IF(ISNUMBER(I10),TEXT(I10,"0.0%"),I10)&" Equity IRR ("&IF(ISNUMBER(I8),TEXT(I8,"0.0%"),I8)&" Project)  •  "'
        f'&IF({is_prop_only}=1,TEXT(E10,"$0")&"/kW-mo NNN Lease ("&TEXT(E12,"0.0%")&" YoC)",'
        'IF(NOT(ISNUMBER(E10)),"No billable volume",'
        f'IF({is_tok}=1,TEXT(E10,"$0.00")&"/1M Tok Cost vs. "&TEXT(E11,"$0.000")&" API Price",'
        'TEXT(E10,"$0.00")&"/hr TCO vs. "&TEXT(E11,"$0.000")&"/hr Rate")))'
    )
    _merge_write(ws, 3, 2, 3, 9, p1_title_formula, font=FONT_RPT_PAGE_TITLE)

    g1_ix = f"IF({g1_id}>=1,{g1_id},99)"
    accelerator = f'IFERROR(INDEX({sh_sp}!$C${cs}:$C${ce},{g1_ix}),"INVALID")'
    dc_cnt = _sref(wb, a, "campus_dc_count", "Inputs", "1")
    tot_mw_ref = _sref(wb, a, "total_campus_mw", "Inputs", "100")
    ribbon_formula = (
        f'="Campus: "&TEXT({tot_mw_ref},"#,##0.#")&" MW ("&TEXT({dc_cnt},"0")&IF({dc_cnt}=1," site)"," sites)")'
        f'&"  •  Mode: "&IFERROR(CHOOSE({op_mode},"Self-Build Neocloud","Leased-Colo Neocloud","Full-Stack Token Factory","Pure PropCo Landlord"),"INVALID")'
        f'&"  •  "&IF({has_op}=1,"Accelerator: ","Tenant design: ")&{accelerator}'
    )
    _merge_write(ws, 4, 2, 4, 9, ribbon_formula, font=FONT_RPT_RIBBON)

    dscr_text = _lender_result_text(
        chk_dscr_stat, chk_dscr_val, min_dscr, "0.00x", cov["dscr_exempt"], "no material debt service"
    )
    valid_years = reg.cell("debt", "dscr_valid").abs_ref if reg and "debt_evidence_row" in ref else "1"
    dscr_text = f'IF({valid_years}=0,"N/A (check years)",{dscr_text})'
    debt_yield_text = _lender_result_text(
        chk_dy_stat, chk_dy_val, min_dy, "0.00%", cov["debt_yield_exempt"], "no material debt balance"
    )
    verdict_formula = (
        f'="Model integrity: "&IF({chk_fail_ref}>0,"AUDIT FAIL ("&{chk_fail_ref}&")","PASS")'
        f'&"  •  DSCR: "&{dscr_text}'
        f'&"  •  Debt yield advisory: "&{debt_yield_text}'
        f'&IF({chk_retro_stat}="FAIL","  •  Cooling sizing failure",'
        f'IF({chk_retro_stat}="REVIEW TENANT COOLING","  •  Tenant cooling review",'
        f'IF({chk_retro_stat}="AUTO-RETROFIT","  •  Cooling: AUTO-RETROFIT","")))'
        f'&IF({chk_slab_stat}="REVIEW HOST SLAB","  •  Slab: REVIEW HOST",'
        f'IF({chk_slab_stat}="SLAB-UPGRADED","  •  Slab: SLAB-UPGRADED",""))'
        f'&IF({chk_host_stat}="FAIL","  •  Host lease gap","")'
    )
    _merge_write(
        ws,
        verdict_row,
        2,
        verdict_row,
        9,
        verdict_formula,
        font=FONT_RPT_BANNER,
        align=ALIGN_L_WRAP,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_BANNER,
    )
    if "air_review_row" in cov:
        air = ref["prentp"]["nox_screen_result"]
        action = (
            f'=IF({air}="Host review","Air review: Get emissions data from the site host.",'
            f'"Site air review required. "&{air}&" (synthetic NOx screen).")'
        )
        ws.row_dimensions[6].height = 27
        air_link = _merge_write(ws, 6, 2, 6, 5, action, font=FONT_NAV_LINK, align=ALIGN_L_WRAP, fill=FILL_RPT_BAND)
        air_link.hyperlink = Hyperlink(ref="B6", location=f"{qsheet('Checks')}!B{cov['air_review_row']}")

        floor_action = (
            f'=IF({chk_slab_stat}="REVIEW HOST SLAB","Ask the host to confirm rack and floor limits.",'
            f'IF({chk_slab_stat}="SLAB-UPGRADED","Floor reinforcement included. Review its cost.",'
            '"Review rack weight and floor loading."))'
        )
        slab = _merge_write(ws, 6, 6, 6, 9, floor_action, font=FONT_NAV_LINK, align=ALIGN_L_WRAP, fill=FILL_RPT_BAND)
        slab.hyperlink = Hyperlink(ref="F6", location=f"{qsheet('Checks')}!{cov['slab_status_cell']}")

    # Headline Two-Column KPI Cards (Rows 7–13)
    ws.row_dimensions[7].height = 20
    _merge_write(ws, 7, 2, 7, 3, "Capacity and unit economics", font=FONT_RPT_THEAD, fill=FILL_RPT_HEAD)
    _merge_write(ws, 7, 4, 7, 4, "Units", font=FONT_RPT_THEAD, align=ALIGN_CENTER, fill=FILL_RPT_HEAD)
    _merge_write(ws, 7, 5, 7, 5, "Active", font=FONT_RPT_THEAD, align=ALIGN_RIGHT, fill=FILL_RPT_HEAD)
    _merge_write(ws, 7, 6, 7, 7, "Returns and debt coverage", font=FONT_RPT_THEAD, fill=FILL_RPT_HEAD)
    _merge_write(ws, 7, 8, 7, 8, "Units", font=FONT_RPT_THEAD, align=ALIGN_CENTER, fill=FILL_RPT_HEAD)
    _merge_write(ws, 7, 9, 7, 9, "Active", font=FONT_RPT_THEAD, align=ALIGN_RIGHT, fill=FILL_RPT_HEAD)

    p1_kpis = [
        (
            "Critical IT capacity (Year 3 Q4)",
            "MW",
            f"={sh_cp}!{q12_l}{c['active_it_mw']}",
            FMT_DEC_1,
            "Unlevered Project IRR (10-Yr)",
            "%",
            f"={v_u_irr}",
            FMT_PCT,
        ),
        (
            f'=IF({is_prop_only}=1,"Tenant rack slots (Year 3 Q4)","Billable accelerators (Year 3 Q4)")',
            f'=IF({is_prop_only}=1,"Racks","Chips")',
            f"=IF({is_prop_only}=1,{sh_cp}!{q12_l}{c['compute_racks']},{sh_cp}!{q12_l}{c['billable_chips']})",
            FMT_INT,
            "Unlevered Project NPV (@ WACC)",
            "$M",
            f"={v_u_npv}",
            FMT_CURR_M,
        ),
        (
            f'=IF({is_prop_only}=1,"Base PropCo NNN Lease Rate",IF({is_tok}=1,"All-in serving cost","All-in chip-hour cost"))',
            f'=IF({is_prop_only}=1,"$/kW-mo",{compute_unit})',
            f"=IF({is_prop_only}=1,{rent_kw_month},{unit_cost})",
            FMT_CURR_2,
            "Levered Sponsor Equity IRR",
            "%",
            f"={v_l_irr}",
            FMT_PCT,
        ),
        (
            f'=IF({is_prop_only}=1,"Annualized Base Rent per MW",IF({is_tok}=1,"Realized Blended API Price","Contracted Cluster Rate"))',
            f'=IF({is_prop_only}=1,"$M/MW-yr",{compute_unit})',
            f"=IF({is_prop_only}=1,{rent_kw_month}*12/1000,{unit_price})",
            FMT_CURR_3,
            "Levered Sponsor Common MOIC",
            "x",
            f"={v_l_moic}",
            FMT_MULT,
        ),
        (
            f'=IF({is_prop_only}=1,"Stabilized Year-3 NOI Yield on Cost","Year-3 Burdened Compute GM %")',
            "%",
            f"=IF({is_prop_only}=1,{v_yoc},IFERROR({sh_ts}!{fy3}{f['burd_gp']}/{sh_ts}!{fy3}{f['rev']},0))",
            FMT_PCT,
            "Sponsor Common Equity Invested",
            "$M",
            f"={v_peak_eq}",
            FMT_CURR_M,
        ),
        (
            "Year-3 Adjusted EBITDA (FY29E)",
            "$M",
            f"={sh_ts}!{fy3}{f['adj_ebitda']}",
            FMT_CURR_M,
            f'="Combined DSCR ("&{window}&")"',
            "x",
            f"={stabilized_dscr}",
            FMT_MULT,
        ),
    ]
    for off_k, (ll, lu, lv, lfmt, rl, ru, rv_f, rfmt) in enumerate(p1_kpis, start=8):
        ws.row_dimensions[off_k].height = 18.5
        for col, label, unit, value, fmt, primary in (
            (2, ll, lu, lv, lfmt, off_k in (10, 11)),
            (6, rl, ru, rv_f, rfmt, off_k in (8, 10)),
        ):
            fill = FILL_RPT_BAND if primary else None
            _merge_write(
                ws,
                off_k,
                col,
                off_k,
                col + 1,
                label,
                font=FONT_RPT_LABEL_B if primary else FONT_RPT_LABEL,
                fill=fill,
                border=BDR_RPT_CELL,
            )
            _merge_write(
                ws,
                off_k,
                col + 2,
                off_k,
                col + 2,
                unit,
                font=FONT_RPT_UNIT,
                align=ALIGN_CENTER,
                fill=fill,
                border=BDR_RPT_CELL,
            )
            _merge_write(
                ws,
                off_k,
                col + 3,
                off_k,
                col + 3,
                value,
                font=FONT_RPT_KEY_VALUE if primary else FONT_RPT_VAL,
                align=ALIGN_RIGHT,
                num_fmt=fmt,
                fill=fill,
                border=BDR_RPT_CELL,
            )

    peak_debt_row = 14
    ws.row_dimensions[peak_debt_row].height = 18.5
    debt_end_row = d["tot_debt_end"]
    peak_debt = f"=MAX({sh_db}!{q1_l}{debt_end_row}:{q40_l}{debt_end_row})"
    peak_label = "Highest quarter-end balance of PropCo senior and GPU DDTL debt."
    if reg is not None and "debt_evidence_row" in ref:
        debt_period = reg.cell("debt", "peak_review_quarter").abs_ref
        peak_label = f'=IF(I14>0,"Peak quarter-end "&{debt_period}&" · Senior + GPU DDTL","No debt in the forecast")'
    peak_link = _merge_write(
        ws,
        peak_debt_row,
        2,
        peak_debt_row,
        5,
        peak_label,
        font=FONT_NAV_LINK if "debt_evidence_row" in ref else FONT_RPT_LABEL,
    )
    if "debt_evidence_row" in ref:
        peak_link.hyperlink = Hyperlink(ref=f"B{peak_debt_row}", location=f"{sh_db}!A{ref['debt_evidence_row']}")
    _merge_write(
        ws, peak_debt_row, 6, peak_debt_row, 7, "Peak debt (Q1–Q40)", font=FONT_RPT_LABEL_B, fill=FILL_RPT_BAND
    )
    _merge_write(
        ws, peak_debt_row, 8, peak_debt_row, 8, "$M", font=FONT_RPT_UNIT, align=ALIGN_CENTER, fill=FILL_RPT_BAND
    )
    _merge_write(
        ws,
        peak_debt_row,
        9,
        peak_debt_row,
        9,
        peak_debt,
        font=FONT_RPT_KEY_VALUE,
        align=ALIGN_RIGHT,
        num_fmt="$#,##0.0;($#,##0.0)",
        fill=FILL_RPT_BAND,
    )

    # The live comparison is bound after the scenario calculations are built.
    ws.row_dimensions[24].height = 22
    p1_takeaway_formula = (
        f'="Common equity: "&TEXT(I12,"$#,##0.0")&"M  •  Interim cash: "&'
        f'TEXT({sh_vl}!D{v["lev_dist"]},"$#,##0.0")&"M  •  Net exit: "&'
        f'TEXT({sh_vl}!D{v["lev_exit_eq"]},"$#,##0.0")&"M"'
        if "sponsor_bridge_row" in ref
        else '="Summary: FY29E adjusted EBITDA is "&TEXT(E13,"$#,##0.0")&"M."'
    )
    sponsor_link = _merge_write(
        ws,
        24,
        2,
        24,
        9,
        p1_takeaway_formula,
        font=FONT_NAV_LINK if "sponsor_bridge_row" in ref else FONT_RPT_LABEL_B,
        align=ALIGN_L_WRAP,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_BANNER,
    )
    if "sponsor_bridge_row" in ref:
        sponsor_link.hyperlink = Hyperlink(ref="B24", location=f"{sh_vl}!A{ref['sponsor_bridge_row']}")
    # Chart 1 zone: B25:I36 (strictly empty cells, explicit row heights)
    for r_ch1 in range(25, 37):
        ws.row_dimensions[r_ch1].height = 18

    # ==================================================================
    # PAGE 2 (Rows 37–72): Unit TCO Waterfall, Margin Bridge & Cross-SKU
    # ==================================================================
    ws.row_dimensions[37].height = 18
    ws.row_dimensions[38].height = 26
    ws.row_dimensions[39].height = 18
    ws.row_dimensions[40].height = 5

    _merge_write(
        ws,
        37,
        2,
        37,
        9,
        f'="2 / Unit economics  •  "&{case_caption}',
        font=FONT_RPT_KICKER,
    )
    p2_title_formula = (
        f'=IF({is_prop_only}=1,"Base rent: "&TEXT(E42,"$0.00")&" per kW-month",'
        'IF(NOT(ISNUMBER(E45)),"No billable volume in the active case",'
        f'IF({is_tok}=1,"Serving cost: ","Chip-hour cost: ")&TEXT(E45,"$0.00")&'
        f'IF({is_tok}=1," vs. realized price "," vs. committed rate ")&TEXT(E46,"$0.000")&'
        f'IF({is_tok}=1," per 1M tokens"," per chip-hour")))'
    )
    _merge_write(ws, 38, 2, 38, 9, p2_title_formula, font=FONT_RPT_PAGE_TITLE)
    _merge_write(
        ws,
        39,
        2,
        39,
        9,
        (
            f'=IF({is_prop_only}=1,"Tenant fleet design: ","Selected accelerator: ")&{accelerator}&'
            f'IF({is_prop_only}=1,"  •  Tenant owns the fleet. Landlord collects base rent.",'
            '"  •  Compare the active costs with the forecast margin bridge.")'
        ),
        font=FONT_RPT_RIBBON,
    )

    # Side-by-Side: Active Unit TCO Waterfall (B:E) + Year-3 Margin Bridge (F:I), Rows 41–49
    ws.row_dimensions[41].height = 20
    _merge_write(ws, 41, 2, 41, 3, "Active economics", font=FONT_RPT_THEAD, fill=FILL_RPT_HEAD)
    _merge_write(ws, 41, 4, 41, 4, "Units", font=FONT_RPT_THEAD, align=ALIGN_CENTER, fill=FILL_RPT_HEAD)
    _merge_write(ws, 41, 5, 41, 5, "Active", font=FONT_RPT_THEAD, align=ALIGN_RIGHT, fill=FILL_RPT_HEAD)
    _merge_write(ws, 41, 6, 41, 7, "Year-3 Margin Bridge (FY29E)", font=FONT_RPT_THEAD, fill=FILL_RPT_HEAD)
    _merge_write(ws, 41, 8, 41, 8, "$M", font=FONT_RPT_THEAD, align=ALIGN_RIGHT, fill=FILL_RPT_HEAD)
    _merge_write(ws, 41, 9, 41, 9, "% of revenue", font=FONT_RPT_THEAD, align=ALIGN_RIGHT, fill=FILL_RPT_HEAD)

    p2_start_r = 42
    p2_bridge = [
        (
            f'=IF({is_prop_only}=1,"Scenario base rent","Server, GPU & Fabric Book D&A")',
            f'=IF({is_prop_only}=1,"$/kW-mo",{compute_unit})',
            f'=IF({is_prop_only}=1,E10,IF({has_op}=1,{u_billing_hw},"N/A"))',
            FMT_CURR_2,
            False,
            "Gross GAAP Revenue (FY29E)",
            f"={sh_ts}!{fy3}{f['rev']}",
            False,
        ),
        (
            f'=IF({is_prop_only}=1,"Annual base rent per MW","Facility D&A / Colo, Power & Ops")',
            f'=IF({is_prop_only}=1,"$M/MW-yr",{compute_unit})',
            f'=IF({is_prop_only}=1,E11,IF({has_op}=1,{u_billing_site},"N/A"))',
            FMT_CURR_2,
            False,
            "Less: Direct Site Cash COGS",
            f"=-{sh_ts}!{fy3}{f['cash_cogs']}",
            False,
        ),
        (
            f'=IF({is_prop_only}=1,"Year-3 site NOI","Allocated debt interest")',
            f'=IF({is_prop_only}=1,"$M",{compute_unit})',
            f'=IF({is_prop_only}=1,{sh_ts}!{fy3}{f["site_noi"]},IF({has_op}=1,{u_billing_interest},"N/A"))',
            FMT_CURR_2,
            False,
            "Site Net Operating Income (NOI)",
            f"={sh_ts}!{fy3}{f['site_noi']}",
            True,
        ),
        (
            f'=IF({is_prop_only}=1,"Year-3 site cash costs",IF({is_tok}=1,"All-in serving cost","All-in chip-hour cost"))',
            f'=IF({is_prop_only}=1,"$M",{compute_unit})',
            f"=IF({is_prop_only}=1,{sh_ts}!{fy3}{f['cash_cogs']},{unit_cost})",
            FMT_CURR_2,
            True,
            "Less: Facility Core/Shell & MEP D&A",
            f"=-{sh_ts}!{fy3}{f['fac_da']}",
            False,
        ),
        (
            f'=IF({is_prop_only}=1,"Power pass-through",IF({is_tok}=1,"Realized API price","Effective committed rate"))',
            f'=IF({is_prop_only}=1,"",{compute_unit})',
            f'=IF({is_prop_only}=1,IF({_sref(wb, a, "propco_nnn_passthrough", "Inputs", "0")}=1,"On","Off"),{unit_price})',
            FMT_CURR_3,
            True,
            "GAAP Gross Profit (Unburdened)",
            f"={sh_ts}!{fy3}{f['gaap_gp']}",
            True,
        ),
        (
            f'=IF({is_prop_only}=1,"Stabilized Year-3 NOI yield on cost","Unit contribution / unit price")',
            "%",
            f'=IF({is_prop_only}=1,{v_yoc},IF(AND(ISNUMBER(E45),E46>0),IF({is_tok}=1,{u_tok_gm_pct},{u_marg_pct}),"N/A"))',
            FMT_PCT,
            False,
            "Less: Server, GPU & Fabric Book D&A",
            f"=-{sh_ts}!{fy3}{f['it_da']}",
            False,
        ),
        (
            "Unit contribution after interest",
            f'=IF({is_prop_only}=1,"",{compute_unit})',
            f'=IF(AND({has_op}=1,ISNUMBER(E45)),E46-E45,"N/A")',
            FMT_CURR_2,
            True,
            f'=IF({is_prop_only}=1,"Property Gross Profit","Burdened Compute Gross Profit")',
            f"={sh_ts}!{fy3}{f['burd_gp']}",
            True,
        ),
        (
            "Own-vs-Spot Breakeven Utilization",
            "%",
            f'=IF({has_op}=1,{u_be_util},"N/A")',
            FMT_PCT,
            False,
            "Adjusted EBITDA (FY29E)",
            f"={sh_ts}!{fy3}{f['adj_ebitda']}",
            True,
        ),
    ]
    for r_p2, (ll, lu, lv, lfmt, lb, rl, rv_m, rb_flag) in enumerate(p2_bridge, start=p2_start_r):
        rv_pct = f"=IF(H{r_p2}>0,1,0)" if r_p2 == p2_start_r else f"=IF($H${p2_start_r}>0,H{r_p2}/$H${p2_start_r},0)"
        ws.row_dimensions[r_p2].height = 18
        lf = FILL_RPT_BAND if lb else (FILL_RPT_ALT if r_p2 % 2 == 0 else None)
        rf = FILL_RPT_BAND if rb_flag else (FILL_RPT_ALT if r_p2 % 2 == 0 else None)
        lbdr = BDR_RPT_SUB if lb else BDR_RPT_CELL
        rbdr = BDR_RPT_SUB if rb_flag else BDR_RPT_CELL

        _merge_write(ws, r_p2, 2, r_p2, 3, ll, font=FONT_RPT_LABEL_B if lb else FONT_RPT_LABEL, fill=lf, border=lbdr)
        _merge_write(ws, r_p2, 4, r_p2, 4, lu, font=FONT_RPT_UNIT, align=ALIGN_CENTER, fill=lf, border=lbdr)
        _merge_write(
            ws,
            r_p2,
            5,
            r_p2,
            5,
            lv,
            font=FONT_RPT_VAL_B if lb else FONT_RPT_VAL,
            align=ALIGN_RIGHT,
            num_fmt=lfmt,
            fill=lf,
            border=lbdr,
        )

        _merge_write(
            ws, r_p2, 6, r_p2, 7, rl, font=FONT_RPT_LABEL_B if rb_flag else FONT_RPT_LABEL, fill=rf, border=rbdr
        )
        _merge_write(
            ws,
            r_p2,
            8,
            r_p2,
            8,
            rv_m,
            font=FONT_RPT_VAL_B if rb_flag else FONT_RPT_VAL,
            align=ALIGN_RIGHT,
            num_fmt=FMT_CURR_M,
            fill=rf,
            border=rbdr,
        )
        _merge_write(
            ws,
            r_p2,
            9,
            r_p2,
            9,
            rv_pct,
            font=FONT_RPT_VAL_B if rb_flag else FONT_RPT_VAL,
            align=ALIGN_RIGHT,
            num_fmt=FMT_PCT,
            fill=rf,
            border=rbdr,
        )

    ws.row_dimensions[50].height = 5

    # The selected accelerator stays above the forecast. All nine remain in the chart.
    ws.row_dimensions[51].height = 20
    _merge_write(ws, 51, 2, 51, 3, "Primary accelerator", font=FONT_RPT_THEAD, fill=FILL_RPT_HEAD)
    for ci, htxt in (
        (4, "Crit IT MW"),
        (5, "Billable Chips"),
        (6, "CapEx ($M)"),
        (7, "TCO ($/hr)"),
        (8, "M Tok/s"),
        (9, "TCO ($/1M)"),
    ):
        _merge_write(ws, 51, ci, 51, ci, htxt, font=FONT_RPT_THEAD, align=ALIGN_RIGHT, fill=FILL_RPT_HEAD)

    u_tbl_start = int(u.get("tbl_start_r", 6))
    short_sku_choices = ",".join(f'"{label}"' for label in SKU_LABELS)
    ws.row_dimensions[52].height = 18
    _merge_write(
        ws,
        52,
        2,
        52,
        3,
        f'=IFERROR(CHOOSE({g1_id},{short_sku_choices}),"N/A")',
        font=FONT_RPT_LABEL,
        fill=FILL_RPT_ALT,
        border=BDR_RPT_CELL,
    )
    for dest, source, fmt in (
        (4, "E", FMT_DEC_1),
        (5, "H", FMT_INT),
        (6, "I", FMT_CURR_M),
        (7, "M", FMT_CURR_2),
        (8, "O", FMT_DEC_2),
        (9, "P", FMT_CURR_2),
    ):
        lookup = f"INDEX({sh_ue}!{source}{u_tbl_start}:{source}{u_tbl_start + len(SKU_LABELS) - 1},{g1_ix})"
        if dest >= 6:
            lookup = f'IF({has_op}=1,{lookup},"N/A")'
        _merge_write(
            ws,
            52,
            dest,
            52,
            dest,
            f'=IFERROR({lookup},"N/A")',
            font=FONT_RPT_VAL_B if dest in (7, 9) else FONT_RPT_VAL,
            align=ALIGN_RIGHT,
            num_fmt=fmt,
            fill=FILL_RPT_ALT,
            border=BDR_RPT_CELL,
        )

    # Active operating forecast, with the full annual schedules available beside it.
    ws.row_dimensions[53].height = 20
    _merge_write(ws, 53, 2, 53, 3, "Active forecast", font=FONT_RPT_THEAD, fill=FILL_RPT_HEAD)
    for ci, htxt in (
        (4, "Units"),
        (5, "10 years"),
        (6, "FY27E"),
        (7, "FY29E"),
        (8, "FY32E"),
        (9, "FY36E"),
    ):
        _merge_write(
            ws,
            53,
            ci,
            53,
            ci,
            htxt,
            font=FONT_RPT_THEAD,
            align=ALIGN_CENTER if ci == 4 else ALIGN_RIGHT,
            fill=FILL_RPT_HEAD,
        )

    ic_rows = [
        ("Total GAAP Revenue", "$M", sh_ts, f["rev"], FMT_CURR_M, True),
        ("Adjusted EBITDA", "$M", sh_ts, f["adj_ebitda"], FMT_CURR_M, True),
        ("Operating cash flow", "$M", sh_ts, f["cfo"], FMT_CURR_M, False),
        ("Sponsor common cash flow", "$M", sh_vl, v["lev_tot_cf"], FMT_CURR_M, True),
    ]
    ckpt_cols = ("D", fy1, fy3, fy6, fy10)
    for r_ic, (lbl, unit, sh_src, src_r, fmt, is_b) in enumerate(ic_rows, start=54):
        ws.row_dimensions[r_ic].height = 18
        rf = FILL_RPT_BAND if is_b else (FILL_RPT_ALT if r_ic % 2 == 0 else None)
        rb = BDR_RPT_SUB if is_b else BDR_RPT_CELL
        _merge_write(
            ws,
            r_ic,
            2,
            r_ic,
            3,
            lbl,
            font=FONT_RPT_LABEL_B if is_b else FONT_RPT_LABEL,
            fill=rf,
            border=rb,
        )
        _merge_write(ws, r_ic, 4, r_ic, 4, unit, font=FONT_RPT_UNIT, align=ALIGN_CENTER, fill=rf, border=rb)
        for c_off, src_col in enumerate(ckpt_cols, start=5):
            _merge_write(
                ws,
                r_ic,
                c_off,
                r_ic,
                c_off,
                f"={sh_src}!{src_col}{src_r}",
                font=FONT_RPT_VAL_B if (is_b or c_off == 5) else FONT_RPT_VAL,
                align=ALIGN_RIGHT,
                num_fmt=fmt,
                fill=rf,
                border=rb,
            )

    _set_link(ws, "K54", "Annual operating results", f"{sh_ts}!A{f['rev']}", "Read the full annual forecast")
    _set_link(ws, "K57", "Sponsor cash flows", f"{sh_vl}!A{v['lev_tot_cf']}", "See all sponsor cash flows")
    ws.row_dimensions[58].height = 22
    p2_takeaway_formula = (
        f"=IF({is_prop_only}=1,"
        '"Tenant accelerator reference. The tenant owns the fleet and bears hardware costs.",'
        f"IF({_sref(wb, a, 'commit_rate_override_hr', 'Inputs', '0')}>0,"
        '"Accelerator reference uses the same stressed override for every SKU.",'
        '"Accelerator reference uses each catalog rate after the active stress."))'
    )
    _merge_write(
        ws,
        58,
        2,
        58,
        9,
        p2_takeaway_formula,
        font=FONT_RPT_LABEL_B,
        align=ALIGN_L_WRAP,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_BANNER,
    )
    # Chart 2 zone: B59:I72 (strictly empty cells)
    for r_ch2 in range(59, 73):
        ws.row_dimensions[r_ch2].height = 18

    # ==================================================================
    # PAGE 3 (Rows 73–108): Balanced Sources & Uses, Covenants & AFFO
    # ==================================================================
    ws.row_dimensions[73].height = 18
    ws.row_dimensions[74].height = 26
    ws.row_dimensions[75].height = 28
    ws.row_dimensions[76].height = 5

    _merge_write(
        ws,
        73,
        2,
        73,
        9,
        f'="3 / Funding and covenants  •  "&{case_caption}',
        font=FONT_RPT_KICKER,
    )
    p3_title_formula = '="10-year sources and uses  •  "&TEXT(D84,"$#,##0")&"M"'
    _merge_write(ws, 74, 2, 74, 9, p3_title_formula, font=FONT_RPT_PAGE_TITLE)
    _merge_write(
        ws,
        75,
        2,
        75,
        9,
        f"={verdict_cell}",
        font=FONT_RPT_LABEL_B,
        align=ALIGN_L_WRAP,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_BANNER,
    )

    # Balanced 10-Yr Sources & Uses (Rows 77–84)
    ws.row_dimensions[77].height = 20
    _merge_write(ws, 77, 2, 77, 3, "10-Yr Sources of Capital", font=FONT_RPT_THEAD, fill=FILL_RPT_HEAD)
    _merge_write(ws, 77, 4, 77, 4, "$M", font=FONT_RPT_THEAD, align=ALIGN_RIGHT, fill=FILL_RPT_HEAD)
    _merge_write(ws, 77, 5, 77, 5, "% Stack", font=FONT_RPT_THEAD, align=ALIGN_RIGHT, fill=FILL_RPT_HEAD)
    _merge_write(ws, 77, 6, 77, 7, "10-Yr Uses of Capital", font=FONT_RPT_THEAD, fill=FILL_RPT_HEAD)
    _merge_write(ws, 77, 8, 77, 8, "$M", font=FONT_RPT_THEAD, align=ALIGN_RIGHT, fill=FILL_RPT_HEAD)
    _merge_write(ws, 77, 9, 77, 9, "% Stack", font=FONT_RPT_THEAD, align=ALIGN_RIGHT, fill=FILL_RPT_HEAD)

    p_map = ref.get("prentp")
    has_pr_sum = isinstance(p_map, dict) and "Pre-NTP & Queue Security" in wb.sheetnames
    sh_pr = qsheet("Pre-NTP & Queue Security")
    min_cash_esa_lbl = "Min Cash & Pre-NTP ESA Rights" if has_pr_sum else "Minimum Operating Cash Reserve"
    min_cash_esa_f = f"={min_cash}+{sh_pr}!D{p_map['esa_add']}" if has_pr_sum else f"={min_cash}"

    su_items = [
        (
            "PropCo Senior Facility Debt Draws",
            f"={sh_db}!D{d['prop_draw']}",
            "Facility Land, Shell, MEP & IDC",
            f"={sh_cx}!D{x['tot_fac_capex']}",
        ),
        (
            "GPU DDTL SPV Debt Draws",
            f"={sh_db}!D{d['ddtl_draw']}",
            "Gen-1 Initial GPU & Fabric BOM",
            f"={sh_cx}!D{x['it_g1_add']}",
        ),
        (
            "Customer Upfront Prepayments",
            f"={sh_rv}!D{rv['prepay_in']}",
            "Gen-2 Mid-Life Refresh GPU BOM",
            f"={sh_cx}!D{x['it_g2_add']}",
        ),
        (
            "Perpetual Preferred Equity Draws",
            f"={sh_db}!D{d['pref_draw']}",
            "Upfront Debt Arrangement Fees",
            f"={sh_db}!D{d['fees_paid']}",
        ),
        (
            "Sponsor Common Equity Contributed",
            f"={sh_ts}!D{f['eq_issued']}",
            min_cash_esa_lbl,
            min_cash_esa_f,
        ),
    ]
    su_start_r = 78
    su_ext_end_r = su_start_r + len(su_items) - 1
    su_plug_r = su_ext_end_r + 1
    su_tot_r = su_plug_r + 1
    su_items.append(
        (
            "Operating Cash Flow Reinvested",
            f"=MAX(0,SUM(H{su_start_r}:H{su_ext_end_r})-SUM(D{su_start_r}:D{su_ext_end_r}))",
            "Surplus Working Capital / Buffer",
            f"=MAX(0,SUM(D{su_start_r}:D{su_ext_end_r})-SUM(H{su_start_r}:H{su_ext_end_r}))",
        )
    )
    for r_su, (s_lbl, s_f, u_lbl, u_f) in enumerate(su_items, start=su_start_r):
        ws.row_dimensions[r_su].height = 18
        rf = FILL_RPT_ALT if r_su % 2 == 0 else None
        _merge_write(ws, r_su, 2, r_su, 3, s_lbl, font=FONT_RPT_LABEL, fill=rf, border=BDR_RPT_CELL)
        _merge_write(
            ws,
            r_su,
            4,
            r_su,
            4,
            s_f,
            font=FONT_RPT_VAL,
            align=ALIGN_RIGHT,
            num_fmt=FMT_CURR_M,
            fill=rf,
            border=BDR_RPT_CELL,
        )
        _merge_write(
            ws,
            r_su,
            5,
            r_su,
            5,
            f"=IF($D${su_tot_r}>0,D{r_su}/$D${su_tot_r},0)",
            font=FONT_RPT_VAL,
            align=ALIGN_RIGHT,
            num_fmt=FMT_PCT,
            fill=rf,
            border=BDR_RPT_CELL,
        )
        _merge_write(ws, r_su, 6, r_su, 7, u_lbl, font=FONT_RPT_LABEL, fill=rf, border=BDR_RPT_CELL)
        _merge_write(
            ws,
            r_su,
            8,
            r_su,
            8,
            u_f,
            font=FONT_RPT_VAL,
            align=ALIGN_RIGHT,
            num_fmt=FMT_CURR_M,
            fill=rf,
            border=BDR_RPT_CELL,
        )
        _merge_write(
            ws,
            r_su,
            9,
            r_su,
            9,
            f"=IF($H${su_tot_r}>0,H{r_su}/$H${su_tot_r},0)",
            font=FONT_RPT_VAL,
            align=ALIGN_RIGHT,
            num_fmt=FMT_PCT,
            fill=rf,
            border=BDR_RPT_CELL,
        )

    ws.row_dimensions[su_tot_r].height = 19.5
    _merge_write(
        ws,
        su_tot_r,
        2,
        su_tot_r,
        3,
        "Total Capital Sources",
        font=FONT_RPT_LABEL_B,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_TOT,
    )
    _merge_write(
        ws,
        su_tot_r,
        4,
        su_tot_r,
        4,
        f"=SUM(D{su_start_r}:D{su_plug_r})",
        font=FONT_RPT_VAL_B,
        align=ALIGN_RIGHT,
        num_fmt=FMT_CURR_M,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_TOT,
    )
    _merge_write(
        ws,
        su_tot_r,
        5,
        su_tot_r,
        5,
        f"=SUM(E{su_start_r}:E{su_plug_r})",
        font=FONT_RPT_VAL_B,
        align=ALIGN_RIGHT,
        num_fmt=FMT_PCT,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_TOT,
    )
    _merge_write(
        ws,
        su_tot_r,
        6,
        su_tot_r,
        7,
        "Total Capital Uses",
        font=FONT_RPT_LABEL_B,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_TOT,
    )
    _merge_write(
        ws,
        su_tot_r,
        8,
        su_tot_r,
        8,
        f"=SUM(H{su_start_r}:H{su_plug_r})",
        font=FONT_RPT_VAL_B,
        align=ALIGN_RIGHT,
        num_fmt=FMT_CURR_M,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_TOT,
    )
    _merge_write(
        ws,
        su_tot_r,
        9,
        su_tot_r,
        9,
        f"=SUM(I{su_start_r}:I{su_plug_r})",
        font=FONT_RPT_VAL_B,
        align=ALIGN_RIGHT,
        num_fmt=FMT_PCT,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_TOT,
    )

    ws.row_dimensions[85].height = 18
    if reg is not None and "debt_evidence_row" in ref:
        required_cfads = reg.cell("debt", "required_cfads").abs_ref
        required_service = reg.cell("debt", "required_tot_debt_svc").abs_ref
        bridge = (
            f'=IF({cov["dscr_exempt"]},"Required DSCR ("&{window}&"): N/A (no material debt service)",'
            f'"Required DSCR ("&{window}&"): "&TEXT({required_cfads},"$#,##0.0")'
            f'&"M CFADS / "&TEXT({required_service},"$#,##0.0")&"M cash debt service")'
        )
        bridge = f'=IF({valid_years}=0,"Required DSCR: N/A (check years)",{bridge[1:]})'
        bridge_link = _merge_write(ws, 85, 2, 85, 9, bridge, font=FONT_NAV_LINK, align=ALIGN_L_WRAP)
        bridge_link.hyperlink = Hyperlink(ref="B85", location=f"{sh_db}!A{ref['required_dscr_bridge_row']}")

    # Lender Covenant, Debt Sizing & REIT AFFO Strip (Rows 86–93)
    ws.row_dimensions[86].height = 20
    _merge_write(ws, 86, 2, 86, 3, "Coverage and cash flow", font=FONT_RPT_THEAD, fill=FILL_RPT_HEAD)
    for ci, htxt in (
        (4, "Target / Basis"),
        (5, "Summary"),
        (6, "FY27E"),
        (7, "FY29E"),
        (8, "FY32E"),
        (9, "FY36E"),
    ):
        _merge_write(
            ws,
            86,
            ci,
            86,
            ci,
            htxt,
            font=FONT_RPT_THEAD,
            align=ALIGN_CENTER if ci == 4 else ALIGN_RIGHT,
            fill=FILL_RPT_HEAD,
        )

    cov_strip = [
        (
            "Cash Flow Avail. for Debt Service (CFADS)",
            "$M (Sum)",
            FMT_CURR_M,
            True,
            f"={sh_db}!D{d['cfads']}",
            tuple(f"={sh_db}!{fc}{d['cfads']}" for fc in (fy1, fy3, fy6, fy10)),
        ),
        (
            f'="DSCR (required: "&{window}&")"',
            f'="Min "&TEXT({min_dscr},"0.00x")',
            FMT_MULT,
            True,
            f"={stabilized_dscr}",
            tuple(
                f'=IF({sh_db}!{fc}{d["tot_debt_svc"]}>{ACCOUNTING.dscr_min_debt_svc_m},{sh_db}!{fc}{d["dscr"]},"N/A")'
                for fc in (fy1, fy3, fy6, fy10)
            ),
        ),
        (
            "Debt yield (advisory: Year 3 Q4)",
            f'="Target "&TEXT({min_dy},"0.0%")',
            FMT_PCT,
            False,
            f"={advisory_yield}",
            tuple(
                f"=IF({sh_db}!{fc}{d['tot_debt_end']}>{ACCOUNTING.debt_ratio_min_denom_m},"
                f'{sh_db}!{fc}{d["debt_yield"]},"N/A")'
                for fc in (fy1, fy3, fy6, fy10)
            ),
        ),
        (
            "Debt / net PP&E (peak at left)",
            "Period-End %",
            FMT_PCT,
            False,
            f"=IF(MAX({sh_cx}!{q1_l}{x['tot_ppe_end']}:{q40_l}{x['tot_ppe_end']})>"
            f'{ACCOUNTING.debt_ratio_min_denom_m},MAX({sh_db}!{q1_l}{d["ltv_ppe"]}:{q40_l}{d["ltv_ppe"]}),"N/A")',
            tuple(
                f"=IF({sh_cx}!{fc}{x['tot_ppe_end']}>{ACCOUNTING.debt_ratio_min_denom_m},"
                f'{sh_db}!{fc}{d["ltv_ppe"]},"N/A")'
                for fc in (fy1, fy3, fy6, fy10)
            ),
        ),
        (
            "RPO / GPU debt (peak at left)",
            "Backlog x",
            FMT_MULT,
            False,
            f"=IF(MAX({sh_db}!{q1_l}{d['ddtl_end']}:{q40_l}{d['ddtl_end']})>"
            f'{ACCOUNTING.debt_ratio_min_denom_m},MAX({sh_db}!{q1_l}{d["rpo_ddtl_cov"]}:{q40_l}{d["rpo_ddtl_cov"]}),"N/A")',
            tuple(
                f"=IF({sh_db}!{fc}{d['ddtl_end']}>{ACCOUNTING.debt_ratio_min_denom_m},"
                f'{sh_db}!{fc}{d["rpo_ddtl_cov"]},"N/A")'
                for fc in (fy1, fy3, fy6, fy10)
            ),
        ),
        (
            "REIT / PropCo AFFO",
            "$M (FFO-Maint)",
            FMT_CURR_M,
            True,
            f"={sh_ts}!D{f['affo']}",
            tuple(f"={sh_ts}!{fc}{f['affo']}" for fc in (fy1, fy3, fy6, fy10)),
        ),
        (
            "Net Common Equity Exit Proceeds",
            "$M @ Q40 Exit",
            FMT_CURR_M,
            True,
            f"={sh_vl}!D{v['lev_exit_eq']}",
            ("=0", "=0", "=0", f"={sh_vl}!{fy10}{v['lev_exit_eq']}"),
        ),
    ]
    for r_cs, (lbl, basis, fmt, is_b, f_tot, f_fys) in enumerate(cov_strip, start=87):
        ws.row_dimensions[r_cs].height = 18
        rf = FILL_RPT_BAND if is_b else (FILL_RPT_ALT if r_cs % 2 == 0 else None)
        rb = BDR_RPT_SUB if is_b else BDR_RPT_CELL
        _merge_write(ws, r_cs, 2, r_cs, 3, lbl, font=FONT_RPT_LABEL_B if is_b else FONT_RPT_LABEL, fill=rf, border=rb)
        _merge_write(ws, r_cs, 4, r_cs, 4, basis, font=FONT_RPT_UNIT, align=ALIGN_CENTER, fill=rf, border=rb)
        _merge_write(
            ws, r_cs, 5, r_cs, 5, f_tot, font=FONT_RPT_VAL_B, align=ALIGN_RIGHT, num_fmt=fmt, fill=rf, border=rb
        )
        for idx_fy, f_fy in enumerate(f_fys, start=6):
            _merge_write(
                ws,
                r_cs,
                idx_fy,
                r_cs,
                idx_fy,
                f_fy,
                font=FONT_RPT_VAL_B if is_b else FONT_RPT_VAL,
                align=ALIGN_RIGHT,
                num_fmt=fmt,
                fill=rf,
                border=rb,
            )

    ws.row_dimensions[94].height = 22
    p3_takeaway = (
        "Annual DSCR is diagnostic. + marks FY29–FY32, the combined covenant. "
        "An asterisk marks years without material debt service."
    )
    if reg and "debt_evidence_row" in ref:
        low = reg.cell("debt", "dscr_low").abs_ref
        when = reg.cell("debt", "dscr_low_date").abs_ref
        excluded = reg.cell("debt", "dscr_excluded").abs_ref
        p3_takeaway = (
            f'="Lowest quarterly DSCR: "&IF(ISNUMBER({low}),TEXT({low},"0.00x")&" in "&{when},"N/A")'
            f'&" · Excluded quarters: "&{excluded}&" · + covenant year · * no material service"'
        )
    _merge_write(
        ws,
        94,
        2,
        94,
        9,
        p3_takeaway,
        font=FONT_RPT_LABEL_B,
        align=ALIGN_L_WRAP,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_BANNER,
    )
    # Chart 3 zone: B95:I108 (strictly empty cells)
    for r_ch3 in range(95, 109):
        ws.row_dimensions[r_ch3].height = 18

    # ==================================================================
    # PAGE 4: Active Model Assumptions
    # ==================================================================
    p4_first_row = 109
    ws.row_dimensions[109].height = 16
    ws.row_dimensions[110].height = 22
    ws.row_dimensions[111].height = 29

    _merge_write(
        ws,
        109,
        2,
        109,
        9,
        f'="4 / Assumptions and checks  •  "&{case_caption}',
        font=FONT_RPT_KICKER,
    )
    _merge_write(
        ws,
        110,
        2,
        110,
        9,
        "Active Model Assumptions",
        font=FONT_RPT_PAGE_TITLE,
    )
    air_note = "Site air review required."
    air = ref.get("prentp")
    if air:
        air_note = (
            f'=IF({is_colo}=1,"Site air review required. Get emissions data from the host.",'
            f'"Site air review required. NOx "&TEXT({air["nox_tpy"]},"0.00")'
            f'&" tpy vs "&TEXT({air["nox_screen"]},"0.00")&" synthetic. "&{air["nox_screen_result"]}&".")'
        )
    _merge_write(ws, 111, 2, 111, 5, air_note, font=FONT_RPT_RIBBON, align=ALIGN_L_WRAP)

    report_cooling = (
        f'OR({chk_retro_stat}="AUTO-RETROFIT",{chk_retro_stat}="REVIEW TENANT COOLING",{chk_retro_stat}="FAIL")'
    )
    report_slab = f'OR({chk_slab_stat}="SLAB-UPGRADED",{chk_slab_stat}="REVIEW HOST SLAB")'
    engineering_note = (
        f'=IF({report_cooling},"Cooling: "&{chk_retro_detail},"")'
        f'&IF(AND({report_cooling},{report_slab}),"  •  ","")'
        f'&IF({report_slab},"Slab: "&{chk_slab_detail},"")'
    )
    _merge_write(ws, 111, 6, 111, 9, engineering_note, font=FONT_RPT_RIBBON, align=ALIGN_L_WRAP)

    ddtl_am_q = _sref(wb, s, "eff_ddtl_amort_q", "Chip & Cooling Specs")

    def ar(key: str, fallback: str | None = None) -> str:
        return _sref(wb, a, key, "Inputs", fallback)

    eff_pue = _sref(wb, s, "eff_pue", "Chip & Cooling Specs")
    tot_fac_mw = _sref(wb, s, "total_fac_m_mw", "Chip & Cooling Specs")
    commit_ovr = ar("commit_rate_override_hr", "0")
    eff_g1_rate = ar("eff_g1_commit_rate_hr", u_price_hr)
    eff_g2_rate = ar("eff_g2_commit_rate_hr", eff_g1_rate)

    # Exactly 10 key drivers highlighted in high-contrast mint-teal against white rows
    p4_top10_labels: frozenset[str] = frozenset(
        {
            "Operating Mode (1-4)",
            "Gen-1 Primary Chip SKU",
            "Facility Cooling Tier (1-4)",
            "GPU GAAP Useful Life (Yrs)",
            "Phase 1 IT MW & Eff. RFS Qtr",
            "Effective G1 / G2 after stress ($/chip-hr)",
            "Committed Take-or-Pay Share",
            "PropCo NNN Rent ($/kW-mo)",
            "Grid Power Tariff ($/MWh)",
            "PropCo Max LTC, Spread & Amort",
        }
    )
    # Give compound decision values two lines while keeping page 4 within its print-height budget.
    p4_two_line_rows = frozenset({114, 116, 117, 118, 119, 120, 124, 127, 134, 137, 139, 140, 146})

    def _write_p4_band(row_idx: int, left_title: str, right_title: str) -> None:
        ws.row_dimensions[row_idx].height = 17
        _merge_write(ws, row_idx, 2, row_idx, 5, left_title, font=FONT_P4_BAND, fill=FILL_RPT_BAND, border=BDR_RPT_SUB)
        _merge_write(ws, row_idx, 6, row_idx, 9, right_title, font=FONT_P4_BAND, fill=FILL_RPT_BAND, border=BDR_RPT_SUB)

    def _write_p4_rows(
        start_r: int,
        pairs: list[tuple[str, str, str | None, str, str, str | None]],
    ) -> int:
        curr_r = start_r
        for l_lbl, l_f, l_fmt, r_lbl, r_f, r_fmt in pairs:
            ws.row_dimensions[curr_r].height = 22.5 if curr_r in p4_two_line_rows else 12
            l_hi = l_lbl in p4_top10_labels
            r_hi = r_lbl in p4_top10_labels
            lf = FILL_RPT_TOP10 if l_hi else None
            rf = FILL_RPT_TOP10 if r_hi else None
            _merge_write(
                ws,
                curr_r,
                2,
                curr_r,
                4,
                l_lbl,
                font=FONT_P4_TOP10 if l_hi else FONT_P4_LBL,
                align=ALIGN_L_WRAP,
                fill=lf,
                border=BDR_RPT_CELL,
            )
            _merge_write(
                ws,
                curr_r,
                5,
                curr_r,
                5,
                l_f,
                font=FONT_P4_TOP10 if l_hi else FONT_P4_VAL,
                align=ALIGN_R_WRAP,
                num_fmt=l_fmt,
                fill=lf,
                border=BDR_RPT_CELL,
            )
            _merge_write(
                ws,
                curr_r,
                6,
                curr_r,
                8,
                r_lbl,
                font=FONT_P4_TOP10 if r_hi else FONT_P4_LBL,
                align=ALIGN_L_WRAP,
                fill=rf,
                border=BDR_RPT_CELL,
            )
            _merge_write(
                ws,
                curr_r,
                9,
                curr_r,
                9,
                r_f,
                font=FONT_P4_TOP10 if r_hi else FONT_P4_VAL,
                align=ALIGN_R_WRAP,
                num_fmt=r_fmt,
                fill=rf,
                border=BDR_RPT_CELL,
            )
            curr_r += 1
        return curr_r

    # Block A (Row 112 header + Rows 113–122 = 10 pairs)
    _write_p4_band(112, "A1. Archetype, Hardware & Cooling", "A2. Global Stress & Campus Schedule")
    block_a_pairs: list[tuple[str, str, str | None, str, str, str | None]] = [
        (
            "Selected deal",
            f"=IF(ISNUMBER('Inputs'!$C$4),'Inputs'!$C$4,{deal_sel})",
            FMT_INT,
            "Selected scenario",
            f"=IF(ISNUMBER('Inputs'!$C$5),'Inputs'!$C$5,{scen_id})",
            FMT_INT,
        ),
        (
            "Operating Mode (1-4)",
            f'=IFERROR(CHOOSE({op_mode},"1: Self-Build","2: Leased-Colo","3: Token Factory","4: Pure PropCo"),"INVALID")',
            None,
            "Stress Price / CapEx Mult",
            f'=TEXT({ar("scen_price_mult")},"0.00x")&" / "&TEXT({ar("scen_capex_mult")},"0.00x")',
            None,
        ),
        (
            "Gen-1 Primary Chip SKU",
            f'=IFERROR(INDEX({sh_sp}!$B${cs}:$B${ce},IF({g1_id}>=1,{g1_id},99)),"INVALID")',
            None,
            "Stress Power Mult / RFS Slip",
            f'=TEXT({ar("scen_power_mult")},"0.00x")&" / +"&{ar("scen_delay_qtrs")}&"Q"',
            None,
        ),
        (
            "Gen-2 Refresh Chip SKU",
            f'=IF(AND({has_op}=1,{yr6_ref}=1),IFERROR(INDEX({sh_sp}!$B${cs}:$B${ce},IF({g2_id}>=1,{g2_id},99)),"INVALID"),"N/A")',
            None,
            "Stress Util / Spread / Retain",
            f'=TEXT({ar("scen_util_delta")},"0.0%")&" / "&TEXT({ar("scen_spread_bps")},"0")&"bp / "&TEXT({ar("scen_retain_delta")},"0.0%")',
            None,
        ),
        (
            "Facility Cooling Tier (1-4)",
            f'=IFERROR(INDEX({sh_sp}!$B${ts}:$B${te},IF({cool_id}>=1,{cool_id},99)),"INVALID")',
            None,
            "Phase 1 IT MW & Eff. RFS Qtr",
            f'=TEXT({ar("phase1_mw")},"0.0")&" MW (Q"&{ar("eff_p1_rfs_q")}&", bQ"&{ar("phase1_rfs_q")}&")"',
            None,
        ),
        (
            "Effective Facility PUE",
            f"={eff_pue}",
            FMT_DEC_2,
            "Phase 2 IT MW & Eff. RFS Qtr",
            f'=TEXT({ar("phase2_mw")},"0.0")&" MW (Q"&{ar("eff_p2_rfs_q")}&", bQ"&{ar("phase2_rfs_q")}&")"',
            None,
        ),
        (
            "GPU GAAP Useful Life (Yrs)",
            f'=IF({has_op}=1,{gpu_life},"N/A")',
            FMT_INT,
            "Phase 3 IT MW & Eff. RFS Qtr",
            f'=TEXT({ar("phase3_mw")},"0.0")&" MW (Q"&{ar("eff_p3_rfs_q")}&", bQ"&{ar("phase3_rfs_q")}&")"',
            None,
        ),
        (
            "Inference SLA Profile (1-4)",
            f'=IF({has_op}=1,{wl_id},"N/A")',
            FMT_INT,
            "Data Centers / IT MW / Last RFS",
            (
                f'=TEXT({ar("campus_dc_count", "1")},"0")&"x / "&TEXT({ar("total_campus_mw")},"0.0")&" MW / "'
                f'&IF({ar("last_active_rfs_q")}>0,"Q"&{ar("last_active_rfs_q")},"None")'
            ),
            None,
        ),
        (
            "Native FP4 Serving (0/1)",
            f'=IF({has_op}=1,IF({fp4_on}=1,"Enabled (1)","FP8 Only (0)"),"N/A")',
            None,
            "Construction quarters per phase",
            f'=IF({has_prop}=1,{ar("build_quarters")},"N/A")',
            FMT_INT,
        ),
        (
            "Year-6 Fleet Refresh (0/1)",
            f'=IF({has_op}=1,IF({yr6_ref}=1,"Enabled (1)","Run-Off (0)"),"N/A")',
            None,
            "Compute IT Share / RMA Buffer",
            f'=IF({has_op}=1,TEXT({ar("compute_it_share")},"0.0%")&" / "&TEXT({ar("rma_spare_buffer")},"0.0%"),TEXT({ar("compute_it_share")},"0.0%")&" / N/A")',
            None,
        ),
    ]
    _write_p4_rows(113, block_a_pairs)

    # Block B (Row 123 header + Rows 124–134 = 11 pairs)
    _write_p4_band(123, "B1. Facility CapEx & PropCo Lease Terms", "B2. Compute Commercial, Colo & Token Pricing")
    block_b_pairs: list[tuple[str, str, str | None, str, str, str | None]] = [
        (
            "Land & Interconnect ($M/MW)",
            f'=IF({has_prop}=1,{ar("land_interconnect_m_mw")},"N/A")',
            FMT_CURR_2,
            "Effective G1 / G2 after stress ($/chip-hr)",
            f'=IF(OR({op_mode}=1,{op_mode}=2),TEXT({eff_g1_rate},"$0.000")&" / "&'
            f'IF({yr6_ref}=1,TEXT({eff_g2_rate},"$0.000"),"N/A"),"N/A")',
            None,
        ),
        (
            "Core & Shell Cost ($M/MW)",
            f'=IF({has_prop}=1,{ar("core_shell_m_mw")},"N/A")',
            FMT_CURR_2,
            "Committed Take-or-Pay Share",
            f'=IF(OR({op_mode}=1,{op_mode}=2),{ar("committed_share")},"N/A")',
            FMT_PCT,
        ),
        (
            "Base MEP Cost ($M/MW)",
            f'=IF({has_prop}=1,{ar("base_mep_m_mw")},"N/A")',
            FMT_CURR_2,
            "Committed Contract Tenor (Qtrs)",
            f'=IF({has_op}=1,{ar("contract_term_qtrs")},"N/A")',
            FMT_INT,
        ),
        (
            "Sales Tax & DC Exemption",
            f'=TEXT({ar("sales_tax_rate")},"0.0%")&" / "&TEXT({ar("dc_tax_exemption_pct")},"0%")&" ("&TEXT({ar("eff_sales_tax_mult")},"0.000x")&")"',
            None,
            "Customer Prepay (% CapEx)",
            f'=IF(OR({op_mode}=1,{op_mode}=2),{ar("customer_prepay_pct")},"N/A")',
            FMT_PCT,
        ),
        (
            "Shell / MEP Useful Lives (Yrs)",
            f'=IF({has_prop}=1,{ar("shell_life_yrs")}&"y / "&{ar("mep_life_yrs")}&"y","N/A")',
            None,
            "Spot Util & Secondary Retain",
            f'=IF(OR({op_mode}=1,{op_mode}=2),TEXT({ar("spot_base_util")},"0%")&" / "&TEXT({ar("secondary_rate_retain")},"0%"),"N/A")',
            None,
        ),
        (
            "Maintenance CapEx (% Rev)",
            f"={ar('maint_capex_pct_rev')}",
            FMT_PCT_2,
            "OEM Deposit & CapEx AP %",
            f'=IF({has_op}=1,TEXT({ar("hw_vendor_deposit_pct")},"0%")&" / "&TEXT({ar("unpaid_capex_ap_pct")},"0%"),"N/A")',
            None,
        ),
        (
            "PropCo NNN Rent ($/kW-mo)",
            f'=IF({is_prop_only}=1,{ar("propco_lease_kw_mo")},"N/A")',
            FMT_CURR_2,
            "Leased Colo Rent ($/kW-mo)",
            f'=IF({is_colo}=1,{ar("colo_rent_kw_mo")},"N/A")',
            FMT_CURR_2,
        ),
        (
            "PropCo / Colo Escalator (%)",
            f'=IF(OR({is_prop_only}=1,{is_colo}=1),{ar("propco_annual_escalator")},"N/A")',
            FMT_PCT_2,
            "ASC 842 Term & Discount Rate",
            f'=IF({is_colo}=1,{ar("colo_lease_term_qtrs")}&"Q @ "&TEXT({ar("asc842_discount_rate")},"0.0%"),"N/A")',
            None,
        ),
        (
            "PropCo NNN Power Pass-Thru",
            f'=IF({is_prop_only}=1,{ar("propco_nnn_passthrough")},"N/A")',
            FMT_PCT,
            "Token Input Price & Cache Disc",
            f'=IF(OR({is_tok}=1,{has_op}=1),TEXT({ar("input_price_m_tok")},"$0.00")&" / "&TEXT({ar("cached_input_disc")},"0%"),"N/A")',
            None,
        ),
        (
            "Cross-Connect ($/rack-mo)",
            f'=IF({is_prop_only}=1,{ar("cross_connect_rack_mo")},"N/A")',
            FMT_CURR_2,
            "Token Output Price & Share",
            f'=IF(OR({is_tok}=1,{has_op}=1),TEXT({ar("output_price_m_tok")},"$0.00")&" / "&TEXT({ar("output_token_share")},"0.0%"),"N/A")',
            None,
        ),
        (
            "Resolved Turnkey Build ($M/MW)",
            f'=IF({has_prop}=1,{tot_fac_mw},"N/A")',
            FMT_CURR_2,
            "Cache Hit, Blended $/1M & Util",
            f'=IF(OR({is_tok}=1,{has_op}=1),TEXT({ar("prompt_cache_hit_rate")},"0%")&" / "&TEXT({ar("blended_tok_price")},"$0.00")&" / "&TEXT({ar("inference_fleet_util")},"0%"),"N/A")',
            None,
        ),
    ]
    _write_p4_rows(124, block_b_pairs)
    ws["F124"] = (
        '="Effective G1 / G2 after stress ($/chip-hr)"'
        f'&IF(OR({op_mode}=1,{op_mode}=2),IF({commit_ovr}>0," • Unstressed override "&TEXT({commit_ovr},"$0.00"),"")'
        f'&IF({yr6_ref}=1,""," • Refresh off"),"")'
    )

    # Block C (Row 135 header + Rows 136–146 = 11 pairs)
    _write_p4_band(135, "C1. Power, Site COGS & Corporate OpEx", "C2. Capital Stack, Covenants, Tax & Valuation")
    block_c_pairs: list[tuple[str, str, str | None, str, str, str | None]] = [
        (
            "Grid Power Tariff ($/MWh)",
            f"={ar('grid_power_mwh')}",
            FMT_CURR_2,
            "Benchmark SOFR Rate (%)",
            f"={ar('base_sofr')}",
            FMT_PCT_2,
        ),
        (
            "BTM Gas Share & $/MWh",
            f'=TEXT({ar("btm_gas_share")},"0%")&" @ "&TEXT({ar("btm_power_mwh")},"$0.00")',
            None,
            "PropCo Max LTC, Spread & Amort",
            f'=IF({has_prop}=1,TEXT({ar("propco_max_ltc")},"0%")&" / "&TEXT({ar("propco_spread_bps")},"0")&"bp / "&{ar("propco_amort_qtrs")}&"Q","N/A")',
            None,
        ),
        (
            "Year 1 $/MWh & annual escalation",
            f'=TEXT({ar("blended_base_mwh")},"$0.00")&" / "&TEXT({ar("power_annual_esc")},"0.0%")',
            None,
            "Min DSCR & Debt Yield Targets",
            f'=TEXT({min_dscr},"0.00x")&" / "&TEXT({min_dy},"0.0%")',
            None,
        ),
        (
            "Water & Loop Chem ($/MWh)",
            f"={ar('water_chem_mwh')}",
            FMT_CURR_2,
            "Preferred Share, PIK & Floor",
            f'=IF(AND({has_prop}=1,{ar("enable_pref_equity")}=1),TEXT({ar("pref_share_of_fac")},"0%")&" / "&TEXT({ar("pref_pik_div_rate")},"0.00%")&" / "&TEXT({ar("pref_moic_floor")},"0.00x"),"N/A")',
            None,
        ),
        (
            "Site Ops Staff ($M/MW-yr)",
            f"={ar('dc_ops_staff_mw_yr')}",
            FMT_CURR_2,
            "GPU Debt Adv, Spread & Amort",
            (
                f'=IF({has_op}=0,"N/A",IF({ar("ddtl_advance_rate")}=0,"No GPU loan requested",'
                f'IF({ddtl_am_q}=0,"No GPU loan for 1Q term",TEXT({ar("ddtl_advance_rate")},"0%")'
                f'&" / "&TEXT({ar("ddtl_spread_bps")},"0")&"bp / "&{ddtl_am_q}&"Q"'
                f'&IF({ddtl_am_q}<{ar("ddtl_amort_qtrs")}," of "&{ar("ddtl_amort_qtrs")}&"Q",""))))'
            ),
            None,
        ),
        (
            "Hardware RMA (% IT BOM/yr)",
            f'=IF({has_op}=1,{ar("rma_maint_pct_it")},"N/A")',
            FMT_PCT_2,
            "Debt Upfront Fee & Amort",
            f'=TEXT({ar("debt_upfront_fee_pct")},"0.00%")&" / "&{ar("fee_amort_qtrs")}&"Q"',
            None,
        ),
        (
            "Property Tax & Ins ($M/MW-yr)",
            f'=IF({has_prop}=1,{ar("prop_tax_ins_mw_yr")},"N/A")',
            FMT_CURR_2,
            "Corp Tax Rate & Original IT Bonus",
            f'=TEXT({ar("corp_tax_rate")},"0.0%")&" / "&TEXT({ar("year1_bonus_depr_pct")},"0%")',
            None,
        ),
        (
            "Platform SRE (% Rev)",
            f'=IF({has_op}=1,{ar("sre_infra_pct_rev")},"N/A")',
            FMT_PCT_2,
            "Min Cash & Sweep Threshold",
            f'=TEXT({min_cash},"$0.0")&"M / "&TEXT({ar("cash_sweep_threshold_m")},"$0.0")&"M"',
            None,
        ),
        (
            "Platform R&D ($M/q + % Rev)",
            f'=IF({has_op}=1,TEXT({ar("rd_base_qtr_m")},"$0.0")&"M + "&TEXT({ar("rd_pct_rev")},"0.0%"),"N/A")',
            None,
            "Common Cash Sweep Share (%)",
            f"={ar('common_dist_sweep_pct')}",
            FMT_PCT,
        ),
        (
            "Corp SG&A ($M/q + % Rev)",
            f'=TEXT({ar("sga_base_qtr_m")},"$0.0")&"M + "&TEXT({ar("sga_pct_rev")},"0.0%")',
            None,
            "WACC & Cost of Equity (Ke)",
            f'=TEXT({ar("wacc")},"0.00%")&" / "&TEXT({ar("cost_of_equity")},"0.00%")',
            None,
        ),
        (
            "AR / AP Days & FP4 / PD Mult",
            f'=TEXT({ar("ar_days")},"0")&"d / "&TEXT({ar("ap_days")},"0")&"d"&IF({has_op}=1," • "&TEXT({ar("fp4_throughput_mult")},"0.00x")&"/"&TEXT({ar("pd_disagg_mult")},"0.00x"),"")',
            None,
            "Terminal Method & Exit Multiple",
            f'=IF({ar("terminal_method")}=2,"2: Salvage ("&TEXT({ar("hw_salvage_pct")},"0%")&")",IF({is_prop_only}=1,"1: Cap Rate ("&TEXT({ar("exit_cap_rate")},"0.00%")&")","1: EV/EBITDA ("&TEXT({ar("exit_ebitda_mult")},"0.00x")&")"))',
            None,
        ),
    ]
    _write_p4_rows(136, block_c_pairs)

    ws.row_dimensions[147].height = 22
    ws.row_dimensions[SUMMARY_AUDIT_SIGNOFF_ROW].height = 22
    _merge_write(
        ws,
        147,
        2,
        147,
        9,
        f'="Scenario context: "&{chk_sig_ref}',
        font=FONT_P4_SIGN,
        align=ALIGN_L_WRAP,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_BANNER,
    )
    _merge_write(
        ws,
        SUMMARY_AUDIT_SIGNOFF_ROW,
        2,
        SUMMARY_AUDIT_SIGNOFF_ROW,
        9,
        f'="Model checks: "&{verdict_cell}&"  •  B/S difference: $"&TEXT({chk_bs_val},"0.00")&"M"',
        font=FONT_P4_SIGN,
        align=ALIGN_L_WRAP,
        fill=FILL_RPT_BAND,
        border=BDR_RPT_BANNER,
    )
    if "exit_renew_expiring_host_lease" in a:
        audit_assumptions = (
            (
                f'="Expiring host lease renewal "&IF({ar("exit_renew_expiring_host_lease")}=1,"on","off")'
                f'&"  •  "&TEXT({ar("exit_host_renewal_cost_m")},"$0.0")&"M renewal  •  "'
                f'&TEXT({ar("exit_gpu_replacement_cost_m")},"$0.0")&"M exit GPU replacement  •  "'
                f'&TEXT({ar("exit_closure_cost_m")},"$0.0")&"M closure"'
            ),
            (
                f'=IF({ar("propco_underwriting_basis")}=2,"Standalone","Integrated")'
                f'&" property loan sizing  •  Standalone inputs "&TEXT({ar("propco_underwriting_rent_kw_mo")},"$0.0")&"/kW-mo rent  •  "'
                f'&TEXT({ar("propco_underwriting_owner_cost_m_mw_yr")},"$0.00")&"M/MW-yr owner cost  •  "'
                f'&TEXT({ar("propco_underwriting_reserve_m_mw_yr")},"$0.00")&"M/MW-yr tax and capex reserve"'
            ),
            (
                f'="Original GPU bonus eligibility "&TEXT({ar("original_gpu_bonus_eligible_share")},"0%")'
                f'&"  •  Replacement GPU eligibility "&TEXT({ar("refresh_gpu_bonus_eligible_share")},"0%")'
                f'&" at "&TEXT({ar("refresh_bonus_depr_pct")},"0%")&" bonus rate"'
            ),
        )
        for row, formula in enumerate(audit_assumptions, start=SUMMARY_AUDIT_SIGNOFF_ROW + 1):
            ws.row_dimensions[row].height = 13
            _merge_write(ws, row, 2, row, 9, formula, font=FONT_P4_LBL, align=ALIGN_L_WRAP, border=BDR_RPT_CELL)

    for row in SUMMARY_STATUS_ROWS:
        for text, fill in (("AUDIT FAIL", FILL_ALERT), (": REVIEW", FILL_WARN)):
            rule = FormulaRule(
                formula=[f'ISNUMBER(SEARCH("{text}",$B{row}))'],
                fill=conditional_status_fill(fill),
                stopIfTrue=True,
            )
            ws.conditional_formatting.add(f"B{row}:I{row}", rule)

    if reg is not None:
        reg.register_section("Summary", "Page 1 · Executive Verdict", 2)
        reg.register_section("Summary", "Page 2 · Unit Economics & Margin Bridge", 37)
        reg.register_section("Summary", "Page 3 · Capital Stack & Covenants", 73)
        reg.register_section("Summary", "Page 4 · Input & Financing Decisions Record", 109)
        reg.register_cell("summary", "unlev_irr", "Summary", "I", 8, editable=False)
        reg.register_cell("summary", "lev_irr", "Summary", "I", 10, editable=False)
        reg.register_cell("summary", "sponsor_equity", "Summary", "I", 12, editable=False)
        reg.register_cell("summary", "cash_reserve", "Summary", "H", su_ext_end_r)
        reg.register_cell("summary", "required_dscr", "Summary", "E", 88)
        reg.register_cell("summary", "advisory_yield", "Summary", "E", 89)
        reg.register_cell("summary", "avg_dscr", "Summary", "I", 13, editable=False)
        reg.register_cell("summary", "peak_debt", "Summary", "I", peak_debt_row, editable=False)
        reg.register_cell("summary", "tco_hr", "Summary", "E", p2_start_r + 3, editable=False)
        reg.register_cell("summary", "unit_price", "Summary", "E", p2_start_r + 4, editable=False)
        reg.register_cell("summary", "unit_margin_pct", "Summary", "E", p2_start_r + 5, editable=False)
        reg.register_cell("summary", "tco_mtok", "Summary", "E", p2_start_r + 6, editable=False)
        reg.register_cell("summary", "y3_rev_bridge", "Summary", "H", p2_start_r, editable=False)
        reg.register_cell("summary", "gaap_gm_y3", "Summary", "I", p2_start_r + 4, editable=False)
        reg.register_cell("summary", "burd_gm_y3", "Summary", "I", p2_start_r + 6, editable=False)
        reg.register_cell("summary", "tot_sources", "Summary", "D", su_tot_r, editable=False)
        reg.register_cell("summary", "tot_uses", "Summary", "H", su_tot_r, editable=False)
        reg.register_cell("summary", "audit_signoff", "Summary", "B", SUMMARY_AUDIT_SIGNOFF_ROW, editable=False)

    ref["summary"] = {
        "print_area": f"Summary!{absolute_coordinate(SUMMARY_PRINT_AREA)}",
        "page_breaks": SUMMARY_PAGE_BREAKS,
        "unlev_irr_cell": "I8",
        "lev_irr_cell": "I10",
        "avg_dscr_cell": "I13",
        "verdict_banner_cell": verdict_cell,
        "tco_hr_cell": f"E{p2_start_r + 3}",
        "unit_price_cell": f"E{p2_start_r + 4}",
        "unit_margin_pct_cell": f"E{p2_start_r + 5}",
        "tco_mtok_cell": f"E{p2_start_r + 6}",
        "gaap_gm_y3_cell": f"I{p2_start_r + 4}",
        "burd_gm_y3_cell": f"I{p2_start_r + 6}",
        "tot_sources_cell": f"D{su_tot_r}",
        "tot_uses_cell": f"H{su_tot_r}",
        "p4_first_row": p4_first_row,
        "p4_last_row": SUMMARY_PRINT_LAST_ROW,
    }
