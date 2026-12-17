"""Connect the active investment to live scenario results and diligence actions."""

from __future__ import annotations

from typing import Any
from openpyxl import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from contracts import WorkbookRegistry, qsheet
from sheets_summary import (
    ALIGN_L_WRAP,
    FILL_RPT_BAND,
    FILL_RPT_HEAD,
    FONT_NAV_HEAD,
    FONT_NAV_NOTE,
    FONT_RPT_SEC,
    FONT_RPT_THEAD,
    _merge_write,
    _set_link,
)
from workbook_navigation import active_case_caption
from xl_styles import FILL_ZEBRA, BORDER_GRID, write_cell


def _comparison(ws: Worksheet, reg: WorkbookRegistry, valuation: dict[str, Any]) -> None:
    """Show live sponsor returns on the printed page and key funding figures in the side rail."""

    def display(scenario: str, key: str, fmt: str) -> str:
        """Preserve missing coverage or returns rather than showing a zero."""
        address = reg.cell("sensitivities", f"{scenario}_{key}").abs_ref
        return f'IF(ISNUMBER({address}),TEXT({address},"{fmt}"),"N/A")'

    base = display("base", "lev_irr", "0.00%")
    down = display("downside", "lev_irr", "0.00%")
    strip = ws["B24"]
    sheet = qsheet("Valuation & Returns")
    strip.value = (
        f'="Equity IRR    Base "&{base}&"    •    Downside "&{down}'
        f'&"    |    Interim cash "&TEXT({sheet}!D{valuation["lev_dist"]},"$#,##0.0")'
        f'&"M    •    Net exit "&TEXT({sheet}!D{valuation["lev_exit_eq"]},"$#,##0.0")&"M"'
    )
    ws.row_dimensions[strip.row].height = 28
    _set_link(ws, "K27", "Base and Downside", "'Sensitivities'!A90", "Compare the same deal across five scenarios")
    for i, (label, key, fmt) in enumerate(
        (
            ("Equity IRR", "lev_irr", "0.00%"),
            ("Equity ($M)", "sponsor_equity", "#,##0.0"),
            ("Peak debt ($M)", "peak_debt", "#,##0.0"),
            ("Combined DSCR", "avg_dscr", "0.00x"),
        )
    ):
        row = 28 + i * 2
        write_cell(ws, row, 11, label, font=FONT_NAV_HEAD, fill=FILL_RPT_BAND)
        write_cell(
            ws,
            row + 1,
            11,
            f'={display("base", key, fmt)}&"   /   "&{display("downside", key, fmt)}',
            font=FONT_NAV_NOTE,
        )


def _diligence(ws: Worksheet, ref: dict[str, Any]) -> None:
    """Map material checks to owners, evidence and a direct return to the underlying test."""
    checks = ref["checks"]
    first = checks["pg_last_row"] + 3
    target = f"{qsheet(ws.title)}!A{first}"
    _set_link(ws, "B24", "Due diligence", target, "Find the owner and evidence for each issue")
    _merge_write(
        ws,
        24,
        3,
        24,
        5,
        "Review funding, contracts, site evidence and model checks before sharing.",
        font=FONT_NAV_NOTE,
    )
    ws.row_dimensions[24].height = 23
    ref["reg"].register_section(ws.title, "Due diligence", first)
    _merge_write(ws, first, 1, first, 5, "Due diligence", font=FONT_RPT_SEC, fill=FILL_RPT_BAND)
    ws.row_dimensions[first].height = 24
    _merge_write(
        ws,
        first + 1,
        1,
        first + 1,
        5,
        "A pass covers the stated test. Confirm contract terms and site evidence separately.",
        font=FONT_NAV_NOTE,
    )
    for i, heading in enumerate(("Priority", "Review", "Owner", "Result", "Evidence or next step"), 1):
        write_cell(ws, first + 2, i, heading, font=FONT_RPT_THEAD, fill=FILL_RPT_HEAD)
    ws.row_dimensions[first + 2].height = 20
    rows = [
        (
            "Model and debt checks",
            "Finance",
            "master_status",
            "Resolve failed checks and covenant warnings before relying on returns.",
        ),
        (
            "Combined debt coverage",
            "Treasury",
            "dscr_status_cell",
            "Confirm the test years and minimum ratio with the lender. Check the weakest quarter separately.",
        ),
        (
            "Floor loading",
            "Engineering",
            "slab_status_cell",
            "Obtain rack and slab ratings from the host or the structural engineer. Verify any reinforcement budget.",
        ),
        (
            "Cooling capacity",
            "Engineering",
            "retrofit_status_cell",
            "Confirm the equipment load and any retrofit allowance with the operator or tenant.",
        ),
        (
            "Air permitting",
            "Site lead",
            "air_review_row",
            "Get emissions data from the site owner and check local permit requirements.",
        ),
        (
            "Host lease term",
            "Legal",
            "host_lease_status_cell",
            "Cover the full customer term with the host lease or document the renewal plan.",
        ),
        (
            "Debt yield",
            "Treasury",
            "debt_yield_status_cell",
            "Review the stabilized yield target separately from required coverage.",
        ),
        (
            "Input validity",
            "Analyst",
            "input_bounds_status_cell",
            "Correct pasted values and check the service dates for each active phase.",
        ),
        (
            "Customer advance",
            "Commercial",
            "advance_status",
            "Check the prepayment against committed bookings and the refund terms.",
        ),
        (
            "Portfolio reconciliation",
            "Controller",
            "chk_13_status",
            "Reconcile ownership, capacity, liquidity and tax losses across enabled sites.",
        ),
    ]
    for offset, (label, owner, key, evidence) in enumerate(rows, 3):
        r = first + offset
        source = checks.get(key) or ref["reg"].cell("checks", key).coord
        addr = f"D{source}" if isinstance(source, int) else source
        ws.row_dimensions[r].height = 39
        severity = f'=IF(OR(D{r}="FAIL",D{r}="AUDIT FAIL"),"Stop",IF(D{r}="PASS","Clear",IF(OR(D{r}="AUTO-RETROFIT",D{r}="SLAB-UPGRADED"),"Costed","Review")))'
        for col, value in enumerate((severity, label, owner, f"={addr}", evidence), 1):
            write_cell(
                ws, r, col, value, align=ALIGN_L_WRAP, border=BORDER_GRID, fill=FILL_ZEBRA if offset % 2 else None
            )
        _set_link(ws, f"B{r}", label, f"{qsheet(ws.title)}!{addr}", "Open the source check")
    footer = first + len(rows) + 3
    _set_link(ws, f"B{footer}", "Review the deal terms", "'Inputs'!A150", "Check sample terms against the contract")
    _set_link(ws, f"D{footer}", "Back to Summary", "'Summary'!B1", "Return to the investment decision")
    ws.row_dimensions[footer].height = 24


def build_decision_workflow(wb: Workbook, ref: dict[str, Any]) -> None:
    """Use completed schedules so no financial calculation depends on a display panel."""
    summary = wb["Summary"]
    _comparison(summary, ref["reg"], ref["val"])
    valid = "AND('Inputs'!$K$4,'Inputs'!$K$5,'Inputs'!$K$151,'Inputs'!$K$162,SUM('Inputs'!$K$155:$K$161)=0)"
    for coordinate in ("B3", "B14", "B24", "E11", "I8", "I9", "I10", "I11", "I12", "I13", "I14"):
        cell = summary[coordinate]
        issue = "Check the deal terms and scenario on Inputs" if coordinate in ("B3", "B24") else "N/A"
        cell.value = f'=IF({valid},{cell.value[1:]},"{issue}")'
    _diligence(wb["Checks"], ref)
    ws = wb["Corporate Roll-Up"]
    ws.row_dimensions[12].height = 34
    _merge_write(
        ws,
        12,
        1,
        12,
        4,
        '="Active case for option 0   •   "&' + active_case_caption(ref["assump"])[1:],
        font=FONT_NAV_NOTE,
        align=ALIGN_L_WRAP,
        fill=FILL_RPT_BAND,
    )
    _merge_write(
        ws,
        12,
        5,
        12,
        14,
        "Use 0 to follow the active campus. For 1–5, set size and start year for each site. All sites share the scenario. Pipeline MW is future capacity.",
        font=FONT_NAV_NOTE,
        align=ALIGN_L_WRAP,
        fill=FILL_RPT_BAND,
    )
