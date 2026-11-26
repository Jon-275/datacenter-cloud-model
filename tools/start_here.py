"""Builders for the 'Start Here' orientation sheet and 'Appendix' schedule divider sheet."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink
from openpyxl.worksheet.worksheet import Worksheet

from contracts import TAB_COLORS, qsheet


INK = "182C42"
MUTED = "455A6C"
TEAL = "126761"
BLUE = "135A9C"
PALE_BAND = "EDF4F7"
ALT_ROW = "F2F6F9"
LINE_HEX = "CBD5E1"

FONT_TITLE = Font(name="Arial", size=22, bold=True, color=INK)
FONT_KICKER = Font(name="Arial", size=10, bold=True, color=TEAL)
FONT_SECTION = Font(name="Arial", size=13, bold=True, color=INK)
FONT_BAND = Font(name="Arial", size=11, bold=True, color=INK)
FONT_BODY = Font(name="Arial", size=10.5, bold=False, color=INK)
FONT_BODY_BOLD = Font(name="Arial", size=10.5, bold=True, color=INK)
FONT_CAPTION = Font(name="Arial", size=10, bold=False, color=MUTED)
FONT_FOOTNOTE = Font(name="Arial", size=9.5, bold=False, color=MUTED)
FONT_LINK = Font(name="Arial", size=10.5, bold=True, underline="single", color=BLUE)
FONT_STATUS = Font(name="Arial", size=10.5, bold=True, color=INK)
FONT_TBL_HEAD = Font(name="Arial", size=10, bold=True, color="FFFFFF")

FILL_BAND = PatternFill("solid", fgColor=PALE_BAND)
FILL_ALT = PatternFill("solid", fgColor=ALT_ROW)
FILL_HEAD = PatternFill("solid", fgColor=INK)

SIDE_LINE = Side(border_style="thin", color=LINE_HEX)
SIDE_INK = Side(border_style="thin", color=INK)
BORDER_BOTTOM = Border(bottom=SIDE_LINE)
BORDER_BOX = Border(left=SIDE_LINE, right=SIDE_LINE, top=SIDE_LINE, bottom=SIDE_LINE)
BORDER_BANNER = Border(top=SIDE_INK, bottom=SIDE_INK, left=SIDE_LINE, right=SIDE_LINE)

ALIGN_LEFT_WRAP = Alignment(horizontal="left", vertical="center", wrap_text=True)
ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
ALIGN_CENTER = Alignment(horizontal="center", vertical="center")

START_HERE_LINKS: dict[str, str] = {
    "B12": "Inputs!A1",
    "F12": "'Pre-NTP & Queue Security'!A1",
    "B16": "Summary!B3",
    "F16": "'Unit Economics'!A1",
    "B20": "Appendix!B3",
    "F20": "'Corporate Roll-Up'!A1",
}

# Canonical 9 post-Appendix schedules (Tabs 9..17) grouped by underwriting question
APPENDIX_SCHEDULE_GROUPS: tuple[tuple[str, str, tuple[tuple[str, str, str], ...]], ...] = (
    (
        "1. Pre-NTP Entitlements, Queue Collateral, Megawatt Ramp & Depreciation",
        "Are air permits, ISO/RTO queue deposits, and HV transformer slots cleared ahead of NTP, and how fast do MW ramp?",
        (
            (
                "Pre-NTP & Queue Security",
                "Permitting, NOx, Queue & MPT Security",
                "EPA Title V / Tier-4 SCR NOx physics, FERC 2023 & retail ESA escrows vs L/Cs, MPT slot deposits, ESA rights & AROs.",
            ),
            (
                "Capacity & Power",
                "40-Qtr Physical & Token Ramp",
                "Utility MW, PUE, Critical IT MW, racks, CDUs, white-space SqFt, billable chips, MWh & token output.",
            ),
            (
                "CapEx & D&A",
                "Construction S-Curves & Book/Tax D&A",
                "Land/shell/MEP S-curves, capitalized IDC, vendor & MPT deposits, CapEx AP, 4/5/6-yr GPU D&A & MACRS tax D&A.",
            ),
        ),
    ),
    (
        "2. Commercial Backlog, Pricing Mix & Cost Structure",
        "How do take-or-pay RPO contracts, prepayments, token APIs, metered power, and ASC 842 leases drive Site NOI?",
        (
            (
                "Revenue & RPO",
                "Rent, Compute, Token & RPO Waterfalls",
                "PropCo NNN rent, committed/spot cluster revenue, token API pricing, RPO backlog & prepayment amortization.",
            ),
            (
                "OpEx & Leases",
                "Site COGS, Corporate OpEx & ASC 842",
                "Grid/BTM power, water/glycol, site ops, RMA spares, SRE/R&D/SG&A, and ASC 842 ROU lease liabilities.",
            ),
        ),
    ),
    (
        "3. Capital Structure, Integrated Statements & Returns",
        "How much senior PropCo and RPO-gated DDTL debt can the campus carry, and what are project and sponsor returns?",
        (
            (
                "Debt & Preferred",
                "Senior PropCo Loan, GPU DDTL & Covenants",
                "Construction-to-term facility debt, RPO-backed GPU DDTL SPV, preferred equity, CFADS, DSCR & Debt Yield.",
            ),
            (
                "Three Statements",
                "GAAP & Burdened P&L, Cash Flow & Balance Sheet",
                "Integrated 40-quarter / 10-FY income statement, cash flows, balance sheet (A = L+E) & REIT FFO/AFFO.",
            ),
            (
                "Valuation & Returns",
                "Project & Sponsor DCF Waterfalls",
                "Unlevered project & levered common equity cash flows, exit valuation toggle, IRR, NPV, MOIC & YoC.",
            ),
        ),
    ),
    (
        "4. Automated Reconciliation, Physics & Covenant Audit",
        "Do all 40 quarters reconcile with zero circularity, physical cooling/slab compliance, and covenant headroom?",
        (
            (
                "Checks",
                "Master 11-Gate Integrity & Engineering Audit",
                "Balance sheet identity, independent cash conservation, roll-forwards, retrofit/slab tags, DSCR & paste guard.",
            ),
        ),
    ),
)


def _get_or_create_sheet(wb: Workbook, title: str, index: int | None = None) -> Worksheet:
    if title in wb.sheetnames:
        ws = wb[title]
        for rng in list(ws.merged_cells.ranges):
            ws.unmerge_cells(str(rng))
        for row in ws.iter_rows():
            for cell in row:
                cell.value = None
                cell.hyperlink = None
        return ws
    return wb.create_sheet(title, index) if index is not None else wb.create_sheet(title)


def _merge_band(
    ws: Worksheet,
    row: int,
    c1: int,
    c2: int,
    value: Any,
    *,
    font: Font,
    align: Alignment = ALIGN_LEFT_WRAP,
    fill: PatternFill | None = None,
    border: Border | None = None,
) -> Any:
    if c2 > c1:
        ws.merge_cells(start_row=row, start_column=c1, end_row=row, end_column=c2)
    top_left = ws.cell(row, c1, value)
    top_left.font = font
    top_left.alignment = align
    for col in range(c1, c2 + 1):
        cell = ws.cell(row, col)
        if fill is not None:
            cell.fill = fill
        if border is not None:
            cell.border = border
    return top_left


def _set_internal_link(ws: Worksheet, coord: str, label: str, target_location: str, tooltip: str) -> None:
    cell = ws[coord]
    cell.value = label
    cell.font = FONT_LINK
    cell.alignment = ALIGN_LEFT
    cell.hyperlink = Hyperlink(ref=coord, location=target_location, tooltip=tooltip)


def _checks_cell_ref(ref: dict[str, Any], key: str, default_coord: str) -> str:
    cov = ref.get("checks") or ref.get("cover") or {}
    raw = str(cov.get(key, default_coord))
    if "!" in raw:
        sh, addr = raw.split("!", 1)
        sh_clean = sh.strip("'")
        return f"{qsheet(sh_clean)}!{addr}"
    addr = raw if raw.startswith("$") else f"${raw[0]}${raw[1:]}"
    return f"{qsheet('Checks')}!{addr}"


def build_start_here_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    """Build 'Start Here' (Tab 1) bounded strictly within A1:I22."""
    ws = _get_or_create_sheet(wb, "Start Here", 0)
    ws.sheet_properties.tabColor = TAB_COLORS["Start Here"]
    ws.views.sheetView[0].showGridLines = False
    ws.freeze_panes = None

    ws.column_dimensions["A"].width = 3.0
    for col_idx in range(2, 10):
        ws.column_dimensions[get_column_letter(col_idx)].width = 11.5

    # Anchor A1 without content spill so worksheet dimension starts cleanly at A1
    ws.cell(1, 1, None)
    row_heights = {
        1: 10,
        2: 18,
        3: 34,
        4: 8,
        5: 38,
        6: 10,
        7: 24,
        8: 40,
        9: 8,
        10: 24,
        11: 38,
        12: 22,
        13: 8,
        14: 24,
        15: 38,
        16: 22,
        17: 8,
        18: 24,
        19: 36,
        20: 22,
        21: 8,
        22: 24,
    }
    for r_idx, ht in row_heights.items():
        ws.row_dimensions[r_idx].height = ht

    _merge_band(
        ws,
        2,
        2,
        9,
        "DIGITAL INFRASTRUCTURE, CLOUD & COMPUTE UNDERWRITING WORKBOOK",
        font=FONT_KICKER,
        align=ALIGN_LEFT,
    )
    _merge_band(
        ws,
        3,
        2,
        9,
        "Data Center, Cloud & Compute Financial Model",
        font=FONT_TITLE,
        align=ALIGN_LEFT,
    )
    _merge_band(
        ws,
        5,
        2,
        9,
        (
            "Scope: Underwrite phased 100 MW data center campuses, Pre-NTP utility queue & permitting prerequisites, "
            "ASC 842 leases, $/Chip-hr & $/1M-token TCO, senior PropCo + DDTL debt, and 1..N corporate portfolio roll-ups."
        ),
        font=FONT_BODY,
    )

    # Step 1: Synthetic 100 MW notice & macro-free note
    _merge_band(
        ws,
        7,
        2,
        9,
        "1. Save a private copy — synthetic 100 MW campus & macro-free workbook",
        font=FONT_SECTION,
        align=ALIGN_LEFT,
    )
    _merge_band(
        ws,
        8,
        2,
        9,
        (
            "Synthetic benchmark notice: All default numbers represent an illustrative 100 MW campus calibrated "
            "to public filings and engineering specs—save a local copy before entering private deal terms. "
            "Macro-free guarantee: Zero VBA or macros are used; every formula runs natively in Excel and LibreOffice."
        ),
        font=FONT_CAPTION,
    )

    # Step 2: Role-Based Guided Safari — Deal Desk & Pre-NTP Prerequisites (15 min)
    _merge_band(
        ws,
        10,
        2,
        9,
        "2. Deal Desk & Grid Path (15 min) — Test Deals 1-5, Top-10 levers & Pre-NTP security",
        font=FONT_SECTION,
        align=ALIGN_LEFT,
    )
    _merge_band(
        ws,
        11,
        2,
        9,
        (
            "Switch 5 reference 100 MW deals (GB300 Self-Build, Leased-Colo, Rubin Token Factory, PropCo Landlord, "
            "Air Retrofit) and Top-10 key levers on Inputs, or size queue escrows vs. Standby L/Cs on Pre-NTP."
        ),
        font=FONT_CAPTION,
    )
    ws.merge_cells("B12:D12")
    _set_internal_link(ws, "B12", "Open Inputs (Deals & Levers) →", START_HERE_LINKS["B12"], "Jump to Inputs!A1")
    ws.merge_cells("F12:I12")
    _set_internal_link(
        ws, "F12", "Open Pre-NTP & Queue (Tab 9) →", START_HERE_LINKS["F12"], "Jump to Pre-NTP & Queue Security!A1"
    )

    # Step 3: Executive & Commercial Path — 4-Page IC Verdict & Unit Economics (5 min)
    _merge_band(
        ws,
        14,
        2,
        9,
        "3. Executive Verdict & Pricing Floor (5 min) — Review 4-page IC summary & 9-SKU TCO",
        font=FONT_SECTION,
        align=ALIGN_LEFT,
    )
    _merge_band(
        ws,
        15,
        2,
        9,
        (
            "Scan the 60-second reconciliation verdict, mode-aware IRRs, $/Chip-hr & $/1M-token pricing floors, "
            "GAAP vs. burdened margins, balanced Sources & Uses, and Page-4 Input Decisions Record."
        ),
        font=FONT_CAPTION,
    )
    ws.merge_cells("B16:D16")
    _set_internal_link(ws, "B16", "Open Summary (4-Page IC) →", START_HERE_LINKS["B16"], "Jump to Summary!B3")
    ws.merge_cells("F16:I16")
    _set_internal_link(
        ws, "F16", "Open Unit Economics (9 SKUs) →", START_HERE_LINKS["F16"], "Jump to Unit Economics!A1"
    )

    # Step 4: Credit, Audit & Platform Path — 40-Quarter Schedules & Multi-Campus Roll-Up (30 min)
    _merge_band(
        ws,
        18,
        2,
        9,
        "4. Platform & Credit Audit (30 min) — Consolidate JVs or audit 40-quarter schedules",
        font=FONT_SECTION,
        align=ALIGN_LEFT,
    )
    _merge_band(
        ws,
        19,
        2,
        9,
        (
            "Consolidate Wholly-Owned, VIE, and Equity-Method JV clusters on Corporate Roll-Up, or use Appendix to "
            "audit all 9 schedules across Q1'27–Q4'36 (40 quarters) and FY2027E–FY2036E."
        ),
        font=FONT_CAPTION,
    )
    ws.merge_cells("B20:D20")
    _set_internal_link(ws, "B20", "Open Appendix (9 Schedules) →", START_HERE_LINKS["B20"], "Jump to Appendix!B3")
    ws.merge_cells("F20:I20")
    _set_internal_link(
        ws, "F20", "Open Corporate Roll-Up (Tab 7) →", START_HERE_LINKS["F20"], "Jump to Corporate Roll-Up!A1"
    )

    # Row 22 footer completing exact A1:I22 bounding box
    _merge_band(
        ws,
        22,
        2,
        9,
        (
            "Conventions: Blue (#0000FF) = Editable input  •  Black (#000000) = Same-sheet formula  •  "
            "Green (#006B3C) = Cross-sheet link  •  Zero circularity"
        ),
        font=FONT_FOOTNOTE,
        align=ALIGN_LEFT,
        fill=FILL_BAND,
        border=BORDER_BANNER,
    )

    reg = ref.get("reg")
    if reg is not None:
        reg.register_section("Start Here", "Overview & Quick Start", 3)

    ref["start_here"] = {
        "bounds": "A1:I22",
        "links": dict(START_HERE_LINKS),
    }


def build_appendix_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    """Build 'Appendix' (Tab 7) grouping Tabs 8..15 by underwriting question with live 'Checks' readout."""
    ws = _get_or_create_sheet(wb, "Appendix")
    ws.sheet_properties.tabColor = TAB_COLORS["Appendix"]
    ws.views.sheetView[0].showGridLines = False
    ws.freeze_panes = None

    widths = {
        "A": 3.0,
        "B": 23.0,
        "C": 28.0,
        "D": 14.0,
        "E": 14.0,
        "F": 14.0,
        "G": 14.0,
        "H": 14.0,
        "I": 14.0,
        "J": 3.0,
        "K": 28.0,
    }
    for col_l, w_val in widths.items():
        ws.column_dimensions[col_l].width = w_val

    ws.cell(1, 1, None)
    ws.row_dimensions[1].height = 10
    ws.row_dimensions[2].height = 18
    ws.row_dimensions[3].height = 34
    ws.row_dimensions[4].height = 24
    ws.row_dimensions[5].height = 28
    ws.row_dimensions[6].height = 10

    _merge_band(
        ws,
        2,
        2,
        9,
        "SUPPORTING QUARTERLY & ANNUAL SCHEDULES (TABS 9–17)",
        font=FONT_KICKER,
        align=ALIGN_LEFT,
    )
    _merge_band(
        ws,
        3,
        2,
        9,
        "Appendix — Detailed Underwriting Schedules & Audit Map",
        font=FONT_TITLE,
        align=ALIGN_LEFT,
    )
    _merge_band(
        ws,
        4,
        2,
        9,
        (
            "Each schedule below spans 10 fiscal years (FY2027E–FY2036E, Cols E:N) and 40 quarters "
            "(Q1'27–Q4'36 (40 quarters), Cols O:BB). Select any schedule link to inspect cell-level formulas."
        ),
        font=FONT_CAPTION,
        align=ALIGN_LEFT,
    )

    master_ref = _checks_cell_ref(ref, "master_status", "D18")
    fail_ref = _checks_cell_ref(ref, "fail_count", "C18")
    retro_ref = _checks_cell_ref(ref, "retrofit_status_cell", "D13")
    slab_ref = _checks_cell_ref(ref, "slab_status_cell", "D14")
    dscr_ref = _checks_cell_ref(ref, "dscr_status_cell", "D15")

    status_formula = (
        f'="Live Checks Readout: "&{master_ref}'
        f'&"   •   Failed Gates: "&{fail_ref}'
        f'&"   •   Cooling: "&{retro_ref}'
        f'&"   •   Slab: "&{slab_ref}'
        f'&"   •   DSCR: "&{dscr_ref}'
    )
    _merge_band(
        ws,
        5,
        2,
        9,
        status_formula,
        font=FONT_STATUS,
        align=ALIGN_LEFT,
        fill=FILL_BAND,
        border=BORDER_BANNER,
    )

    # Table header row (Row 7)
    ws.row_dimensions[7].height = 24
    ws.cell(7, 2, "Open Schedule").font = FONT_TBL_HEAD
    ws.cell(7, 2).fill = FILL_HEAD
    ws.cell(7, 2).alignment = ALIGN_LEFT
    ws.cell(7, 3, "Schedule Scope").font = FONT_TBL_HEAD
    ws.cell(7, 3).fill = FILL_HEAD
    ws.cell(7, 3).alignment = ALIGN_LEFT
    _merge_band(
        ws,
        7,
        4,
        9,
        "Key Outputs & Reconciliation Role",
        font=FONT_TBL_HEAD,
        align=ALIGN_LEFT,
        fill=FILL_HEAD,
    )

    r = 8
    schedule_links: dict[str, str] = {}
    reg = ref.get("reg")
    if reg is not None:
        for k_del in [k for k, addr in reg.cells.items() if addr.sheet == "Appendix"]:
            del reg.cells[k_del]
        reg.sections.pop("Appendix", None)
        reg.register_cell("appendix", "status_banner", "Appendix", "B", 5, editable=False)

    for grp_title, grp_question, items in APPENDIX_SCHEDULE_GROUPS:
        ws.row_dimensions[r].height = 24
        _merge_band(
            ws,
            r,
            2,
            9,
            f"{grp_title}  —  {grp_question}",
            font=FONT_BAND,
            align=ALIGN_LEFT_WRAP,
            fill=FILL_BAND,
            border=BORDER_BOTTOM,
        )
        if reg is not None:
            reg.register_section("Appendix", grp_title, r)
        r += 1

        for idx, (tab_name, role_short, desc) in enumerate(items):
            ws.row_dimensions[r].height = 26
            row_fill = FILL_ALT if idx % 2 == 1 else None
            target_loc = f"{qsheet(tab_name)}!A1" if (" " in tab_name or "&" in tab_name) else f"{tab_name}!A1"
            link_coord = f"B{r}"
            _set_internal_link(
                ws,
                link_coord,
                f"{tab_name} →",
                target_loc,
                f"Open {tab_name}",
            )
            if row_fill is not None:
                ws.cell(r, 2).fill = row_fill
            ws.cell(r, 2).border = BORDER_BOX

            c_role = ws.cell(r, 3, role_short)
            c_role.font = FONT_BODY_BOLD
            c_role.alignment = ALIGN_LEFT_WRAP
            if row_fill is not None:
                c_role.fill = row_fill
            c_role.border = BORDER_BOX

            _merge_band(
                ws,
                r,
                4,
                9,
                desc,
                font=FONT_CAPTION,
                align=ALIGN_LEFT_WRAP,
                fill=row_fill,
                border=BORDER_BOX,
            )
            schedule_links[tab_name] = link_coord
            r += 1

        ws.row_dimensions[r].height = 8
        r += 1

    # Right-hand navigation rail in Col K (non-overlapping with B..I)
    ws.cell(2, 11, "On this sheet").font = FONT_SECTION
    ws.cell(2, 11).alignment = ALIGN_LEFT
    nav_items = [
        (3, "← Back to Summary", "Summary!B3", "Return to 4-page IC Summary"),
        (4, "← Open Start Here", "'Start Here'!B3", "Return to Start Here guide"),
        (5, "← Edit Deal Inputs", "Inputs!A1", "Edit assumptions & deal presets"),
        (6, "Open Corporate Roll-Up →", "'Corporate Roll-Up'!A1", "Inspect multi-campus HoldCo roll-up"),
        (7, "Open Unit Economics →", "'Unit Economics'!A1", "Inspect 9-SKU unit economics"),
        (8, "Open Chip & Cooling Specs →", "'Chip & Cooling Specs'!A1", "Inspect silicon & cooling specs"),
        (9, "Open Sensitivities →", "Sensitivities!A1", "Inspect 2D stress matrices"),
        (10, "Open Master Checks →", "Checks!A1", "Inspect master audit & covenant gates"),
    ]
    for nav_r, lbl, loc, tip in nav_items:
        _set_internal_link(ws, f"K{nav_r}", lbl, loc, tip)
    ws.cell(11, 11, "Read-only schedule index.").font = FONT_FOOTNOTE
    ws.cell(11, 11).alignment = ALIGN_LEFT

    ref["appendix"] = {
        "status_banner_cell": "B5",
        "schedule_links": schedule_links,
        "last_row": r - 1,
    }
