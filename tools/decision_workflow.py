"""Connect the active investment to live scenario results and diligence actions."""

from __future__ import annotations

from typing import Any
from openpyxl import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from contracts import WorkbookRegistry, qsheet
from report_spec import active_report_guard
from sheets_summary import (
    ALIGN_L_WRAP,
    ALIGN_RIGHT,
    BDR_RPT_CELL,
    FONT_RPT_VAL,
    FONT_RPT_VAL_B,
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
    """Compare the same deal under two standard scenarios independently of the active report."""

    def display(scenario: str, key: str, fmt: str) -> str:
        """Preserve missing coverage or returns rather than showing a zero."""
        address = reg.cell("sensitivities", f"{scenario}_{key}").abs_ref
        return f'IF(ISNUMBER({address}),TEXT({address},"{fmt}"),"N/A")'

    def case_heading(name: str, column: str) -> str:
        """Distinguish the actual service delay from the independent shock beneath the table."""
        delay = reg.cell("inputs", "scen_delay_qtrs").col_at(column, abs_col=True, abs_row=True)
        equity = reg.cell("sensitivities", f"{name.lower()}_sponsor_equity").abs_ref
        return f'="{name} · "&IF(ISNUMBER({equity}),IF({delay}=0,"no delay",{delay}&"Q delay"),"check")'

    ws.row_dimensions[15].height = 20
    for start, title in (
        (2, "Same deal and terms"),
        (4, case_heading("Base", "E")),
        (6, case_heading("Downside", "G")),
        (8, "Change from Base"),
    ):
        _merge_write(
            ws,
            15,
            start,
            15,
            start + 1,
            title,
            font=FONT_RPT_THEAD,
            fill=FILL_RPT_HEAD,
            align=ALIGN_RIGHT if start > 2 else ALIGN_L_WRAP,
        )

    dollars = '"$"#,##0.0"M"'
    money_change = '"+$"#,##0.0"M";-"$"#,##0.0"M";"$"0.0"M"'
    pp_change = '"+"0.00" pp";-0.00" pp";0.00" pp"'
    multiple_change = '"+"0.00"x";-0.00"x";0.00"x"'
    metrics = (
        ("Sponsor equity IRR", "lev_irr", "0.00%", pp_change),
        ("Project IRR", "unlev_irr", "0.00%", pp_change),
        ("Sponsor common equity", "sponsor_equity", dollars, money_change),
        ("Peak quarter-end debt", "peak_debt", dollars, money_change),
        ("First quarter at peak debt", "peak_review_quarter", "General", None),
        ("Combined DSCR", "avg_dscr", '0.00"x"', multiple_change),
        ("Weakest quarterly DSCR", "dscr_low", "General", multiple_change),
    )
    for row, (label, key, fmt, change_format) in enumerate(metrics, 16):
        ws.row_dimensions[row].height = 18
        primary = row in (16, 18)
        fill = FILL_RPT_BAND if primary else None
        source = reg.cell("sensitivities", f"base_{key}")
        _merge_write(ws, row, 2, row, 3, label, font=FONT_RPT_VAL, border=BDR_RPT_CELL, fill=fill)
        _set_link(ws, f"B{row}", label, f"{qsheet(source.sheet)}!A{source.row}", f"Compare {label} across scenarios")
        base = source.abs_ref
        downside = reg.cell("sensitivities", f"downside_{key}").abs_ref
        for col, case, value in ((4, "base", base), (6, "downside", downside)):
            if key == "dscr_low":
                date = reg.cell("sensitivities", f"{case}_dscr_low_date").abs_ref
                value = f'IF(ISNUMBER({value}),TEXT({value},"0.00x")&" in "&{date},"N/A")'
            _merge_write(
                ws,
                row,
                col,
                row,
                col + 1,
                f"={value}",
                font=FONT_RPT_VAL_B if primary else FONT_RPT_VAL,
                num_fmt=fmt,
                align=ALIGN_RIGHT,
                border=BDR_RPT_CELL,
                fill=fill,
            )
        change = "—"
        if change_format:
            scale = 100 if fmt == "0.00%" else 1
            change = f'=IF(AND(ISNUMBER({base}),ISNUMBER({downside})),({downside}-{base})*{scale},"N/A")'
        _merge_write(
            ws,
            row,
            8,
            row,
            9,
            change,
            font=FONT_RPT_VAL_B,
            num_fmt=change_format,
            align=ALIGN_RIGHT,
            border=BDR_RPT_CELL,
            fill=fill,
        )

    sensitivity = qsheet("Sensitivities")
    risks = (
        f'=IF(ISNUMBER({sensitivity}!B125),"One change to Base at a time    •    "&{sensitivity}!B121&"    •    "&{sensitivity}!A125'
        f'&IF(ISNUMBER({sensitivity}!B126),"    •    "&{sensitivity}!A126,""),"No ranked changes available")'
    )
    ws.row_dimensions[23].height = 24
    ws.merge_cells("B23:I23")
    _set_link(ws, "B23", risks, f"{sensitivity}!A120", "Review each risk separately against Base")
    ws["B23"].alignment = ALIGN_L_WRAP
    sheet = qsheet("Valuation & Returns")
    ws["B24"].value = (
        f'="Changes calculated before rounding.    •    Active interim cash "&TEXT({sheet}!D{valuation["lev_dist"]},"$#,##0.0")'
        f'&"M    •    Net exit "&TEXT({sheet}!D{valuation["lev_exit_eq"]},"$#,##0.0")&"M"'
    )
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
        result = f"={addr}"
        if key in ("dscr_status_cell", "debt_yield_status_cell"):
            metric = "required_dscr" if key == "dscr_status_cell" else "advisory_yield"
            value_ref = ref["reg"].cell("summary", metric).abs_ref
            result = f'=IF(ISNUMBER({value_ref}),{addr},"N/A")'
            severity = f'=IF(D{r}="N/A","N/A",{severity[1:]})'
        for col, value in enumerate((severity, label, owner, result, evidence), 1):
            write_cell(
                ws, r, col, value, align=ALIGN_L_WRAP, border=BORDER_GRID, fill=FILL_ZEBRA if offset % 2 else None
            )
        _set_link(ws, f"B{r}", label, f"{qsheet(ws.title)}!{addr}", "Open the source check")
    footer = first + len(rows) + 3
    _set_link(ws, f"B{footer}", "Review the deal terms", "'Inputs'!A150", "Check sample terms against the contract")
    _set_link(ws, f"D{footer}", "Back to Summary", "'Summary'!B1", "Return to the investment decision")
    ws.row_dimensions[footer].height = 24
    ws.row_dimensions[footer + 1].height = 37
    _set_link(ws, f"B{footer + 1}", "Key terms", "'Inputs'!A150", "Check each source for this deal and scenario")
    open_terms = ref["reg"].cell("review", "open_terms").abs_ref
    ws[f"A{footer + 1}"] = f"""=IF({open_terms}=0,"Clear","Review")"""
    ws[f"C{footer + 1}"] = "Analyst"
    ws[f"D{footer + 1}"] = f"""={open_terms}&" open" """
    write_cell(
        ws,
        footer + 1,
        5,
        "Use the Evidence column in Deal Setup. Confirm the value, units and dated source.",
        align=ALIGN_L_WRAP,
    )
    # Show the first actionable failure above the complete list. Keep the source links stable.
    prompt = '"Check the evidence below."'
    for offset in (3, 4, 5, 6, 7, 8, 9, 11, 12, 10):
        r = first + offset
        prompt = f'IF(A{r}="Stop","Resolve "&B{r}&" with "&C{r}&" (row {r}).",{prompt})'
    ws[f"A{first + 1}"] = active_case_caption(ref["assump"]) + '&"   •   "&' + prompt
    ws.row_dimensions[first + 1].height = 30


def build_decision_workflow(wb: Workbook, ref: dict[str, Any]) -> None:
    """Use completed schedules so no financial calculation depends on a display panel."""
    summary = wb["Summary"]
    _comparison(summary, ref["reg"], ref["val"])
    reg = ref["reg"]
    open_terms = reg.cell("review", "open_terms").abs_ref
    summary["B110"] = (
        f"""="Active Model Assumptions  •  "&IF(ISNUMBER({open_terms}),{open_terms}&" key terms open","Check selection")"""
    )
    valid = active_report_guard(reg)
    # Guard entire forecast blocks so new metrics cannot slip through a hand-picked column list.
    # Preserve the case identity, independent scenario comparison, and page-four input record.
    messages = {
        "B3": "Check the deal terms and scenario on Inputs",
        "B4": "Correct the active inputs before using this report.",
        "B5": "Model integrity: AUDIT FAIL  •  DSCR: N/A  •  Debt yield advisory: N/A",
        "B24": "Check the deal terms and scenario on Inputs",
        "B38": "Check the active inputs before reviewing unit economics.",
        "B74": "Check the active inputs before reviewing funding.",
    }
    for first, last in ((3, 14), (24, 24), (38, 58), (74, 94)):
        for row in summary.iter_rows(min_row=first, max_row=last, min_col=2, max_col=9):
            for cell in row:
                if cell.data_type != "f" or cell.coordinate == "B75":  # B75 repeats the guarded B5 banner.
                    continue
                issue = messages.get(cell.coordinate, "N/A")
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
        '="Active deal and shared scenario   •   "&' + active_case_caption(ref["assump"])[1:],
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
        "Follow active uses the deal on Inputs. Named deals stay fixed. All use the selected scenario. In K, 1.5× adds 150 MW of pipeline for every 100 MW configured.",
        font=FONT_NAV_NOTE,
        align=ALIGN_L_WRAP,
        fill=FILL_RPT_BAND,
    )
