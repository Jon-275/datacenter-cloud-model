"""Compare live stresses without switching the active property, terms or covenant years."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from contracts import WorkbookRegistry, qsheet
from input_validation import _cell_guard_term
from sheets_core import STRESS_CHOICES
from sheets_exec import _refresh_checks_paste_guard
from sheets_summary import (
    FILL_RPT_BAND,
    FILL_RPT_HEAD,
    FONT_NAV_NOTE,
    FONT_RPT_SEC,
    FONT_RPT_THEAD,
    _merge_write,
    _set_link,
)
from workbook_case_formulas import CellKey, build_numbered_cases
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_WRAP_LEFT,
    ALIGN_WRAP_CENTER,
    BORDER_GRID,
    BORDER_HDR,
    FILL_ZEBRA,
    FMT_MULT,
    FMT_PCT_2,
    write_cell,
)

LIVE_ROW = 90
CASES = (*STRESS_CHOICES, "Custom")
DRIVERS = (
    ("scen_price_mult", "Commercial price", "x"),
    ("scen_util_delta", "Spot / inference utilization", "additive %"),
    ("scen_capex_mult", "Facility and hardware capex", "x"),
    ("scen_delay_qtrs", "Service delay", "quarters"),
    ("scen_power_mult", "Power tariff", "x"),
    ("scen_spread_bps", "Debt spread", "bps"),
    ("scen_retain_delta", "Post-contract rate retention", "additive %"),
)
METRICS = (
    ("summary", "lev_irr", "Sponsor equity IRR", "%", FMT_PCT_2),
    ("summary", "unlev_irr", "Project IRR", "%", FMT_PCT_2),
    ("summary", "sponsor_equity", "Sponsor common equity", "$M", "$#,##0.0"),
    ("summary", "peak_debt", "Peak quarter-end debt", "$M", "$#,##0.0"),
    ("summary", "avg_dscr", "Combined DSCR", "x", FMT_MULT),
    ("debt", "dscr_low_date", "Weakest covered quarter", "date", "General"),
    ("debt", "dscr_low", "Lowest quarterly DSCR", "x", FMT_MULT),
)


def _header(ws: Worksheet, row: int, label: str) -> None:
    """Repeat column names for results, signed changes and editable assumptions."""
    ws.row_dimensions[row].height = 22
    for i, name in enumerate((label, *CASES, "Unit"), 1):
        write_cell(
            ws,
            row,
            i,
            name,
            font=FONT_RPT_THEAD,
            fill=FILL_RPT_HEAD,
            align=ALIGN_LEFT if i == 1 else ALIGN_CENTER,
            border=BORDER_HDR,
        )


def _drivers(wb: Workbook, ws: Worksheet, reg: WorkbookRegistry, selectors_valid: str) -> list[dict[CellKey, str]]:
    """Bind each overlay directly to its source, checking blanks before Excel converts them to zero."""
    rules = {coord: rule for sheet, coord, rule in reg.editable_ranges if sheet == "Inputs" and rule}
    bindings: list[dict[CellKey, str]] = []
    _header(ws, 109, "Stress drivers")
    write_cell(ws, 117, 1, "Driver checks", bold=True)
    for index, col in enumerate("BCDEF", 2):
        custom = col == "F"
        checks = []
        binding = {}
        for row, (key, label, unit) in enumerate(DRIVERS, 110):
            driver = reg.cell("inputs", key)
            base = wb[driver.sheet][f"E{driver.row}"]
            rule = rules[f"E{driver.row}:H{driver.row}"]
            if index == 2:
                ws.row_dimensions[row].height = 19
                write_cell(ws, row, 1, label, border=BORDER_GRID)
                write_cell(ws, row, 7, unit, align=ALIGN_CENTER, border=BORDER_GRID)
            if custom:
                target = reg.register_cell(
                    "sensitivities", f"custom_{key}", ws.title, col, row, editable=True, rule=rule
                )
                source = target.local_abs
                value = base.value
            else:
                source = driver.col_at("EFGH"[index - 2], abs_col=True, abs_row=True)
                value = f'=IF(ISNUMBER({source}),{source},"Check input")'
            write_cell(ws, row, index, value, num_fmt=base.number_format, is_input=custom, border=BORDER_GRID)
            guard = _cell_guard_term(source, rule)
            if guard is None:
                raise ValueError(f"Missing stress validation for {key}")
            checks.append(guard)
            # Keep intermediate arithmetic defined even on pasted text. Invalid outputs are withheld below.
            binding[driver.sheet, driver.coord] = f'=IF({col}$117="Ready",{source},{base.value})'
        status = (
            f'=IF({selectors_valid},IF(AND({"+".join(checks)}=0,\'Inputs\'!$K$162),"Ready","Check inputs"),"Check IDs")'
        )
        write_cell(ws, 117, index, status, align=ALIGN_CENTER)
        bindings.append(binding)
    return bindings


def build_live_comparison(wb: Workbook, ref: dict[str, Any]) -> None:
    """Rebase only the seven stress drivers, leaving the selected deal and financing window shared."""
    ws = wb["Sensitivities"]
    reg: WorkbookRegistry = ref["reg"]
    ws.merge_cells("E1:F1")
    _set_link(ws, "E1", "Compare live scenarios", f"{qsheet(ws.title)}!A{LIVE_ROW}", "Compare the same deal")
    title = "Live scenario comparison"
    reg.register_section(ws.title, title, LIVE_ROW)
    _merge_write(ws, LIVE_ROW, 1, LIVE_ROW, 7, title, font=FONT_RPT_SEC, fill=FILL_RPT_BAND)
    ws.row_dimensions[LIVE_ROW].height = 22
    period = reg.cell("debt", "dscr_period").abs_ref
    for row, note in (
        (91, '="Active case · "&A2&"   |   Shared covenant years · "&' + period),
        (
            92,
            "Every column uses the active deal. Edit Base through Delay on Inputs. Custom affects only this comparison.",
        ),
        (
            107,
            "Changes use unrounded amounts. pp means percentage points. N/A means a value is unavailable or a driver failed validation.",
        ),
        (
            108,
            "Custom inputs use 1.10 for a 10% increase, −5% for a five-point cut, 2 for two quarters and 50 for 50 basis points.",
        ),
        (
            118,
            "Combined DSCR divides total cash available by total debt service. Quarterly lows exclude service of $0.05M or less.",
        ),
    ):
        ws.row_dimensions[row].height = 26
        _merge_write(ws, row, 1, row, 7, note, font=FONT_NAV_NOTE, align=ALIGN_WRAP_LEFT)
    for col, end, label, target in (
        ("A", "A", "Edit standard drivers", reg.cell("inputs", DRIVERS[0][0]).col_at("E")),
        ("B", "C", "Set covenant years", reg.cell("debt", "dscr_start_year").abs_ref),
        ("D", "E", "Review Summary", "'Summary'!B1"),
        ("F", "G", "Historical snapshots", "'Sensitivities'!A65"),
    ):
        if col != end:
            ws.merge_cells(f"{col}119:{end}119")
        _set_link(ws, f"{col}119", label, target, label)

    deal_valid = reg.cell("inputs", "active_deal_id").col_at("K", abs_col=True, abs_row=True)
    stress_valid = reg.cell("inputs", "scenario_id").col_at("K", abs_col=True, abs_row=True)
    bindings = _drivers(wb, ws, reg, f"AND({deal_valid}=TRUE,{stress_valid}=TRUE)")
    _refresh_checks_paste_guard(wb, ref)
    sources = [reg.cell(namespace, key) for namespace, key, *_ in METRICS]
    roots = {(cell.sheet, cell.coord) for cell in sources}
    cases = build_numbered_cases(
        wb, ws, roots, selector=None, start_row=142, deal_count=len(CASES), overrides=bindings, stress_names=CASES
    )
    _rank_shocks(wb, ws, reg, bindings[0])
    reg.register_row_group(ws.title, 135, ws.max_row)
    _header(ws, 93, "Same deal")
    _header(ws, 101, "Change from Base")
    for row, (source, (_, key, label, unit, fmt)) in enumerate(zip(sources, METRICS, strict=True), 94):
        for metric_row in (row, row + 8) if row <= 98 else (row,):
            ws.row_dimensions[metric_row].height = 20
            write_cell(ws, metric_row, 1, label, bold=True, border=BORDER_GRID)
            write_cell(
                ws,
                metric_row,
                7,
                "pp" if unit == "%" and metric_row != row else unit,
                align=ALIGN_CENTER,
                border=BORDER_GRID,
            )
        for i, (col, name, case) in enumerate(zip("BCDEF", CASES, cases, strict=True), 2):
            reg.register_cell("sensitivities", f"{name.lower()}_{key}", ws.title, col, row)
            address = case[source.sheet, source.coord]
            value = f'=IF({col}$117="Ready",{address},"N/A")'
            write_cell(ws, row, i, value, num_fmt=fmt, border=BORDER_GRID, fill=FILL_ZEBRA if i == 2 else None)
            if row <= 98:
                scale = 100 if unit == "%" else 1
                change = f'=IF(AND(ISNUMBER({col}{row}),ISNUMBER($B{row})),({col}{row}-$B{row})*{scale},"N/A")'
                digits = "#,##0.0" if unit == "$M" else "0.00"
                write_cell(ws, row + 8, i, change, num_fmt=f"+{digits};-{digits};{digits}", border=BORDER_GRID)


def _rank_shocks(wb: Workbook, ws: Worksheet, reg: WorkbookRegistry, base: dict[CellKey, str]) -> None:
    """Stress one live Base driver at a time. Rank available equity IRR changes by magnitude."""
    has_compute = reg.cell("inputs", "has_opco").abs_ref
    shocks = (
        ("Selling price −15%", "scen_price_mult", "$B$110*0.85", "TRUE"),
        ("Utilization −10 pp", "scen_util_delta", "$B$111-0.10", f"AND({has_compute}=1,$B$111>=-0.40)"),
        ("Service delay +2 quarters", "scen_delay_qtrs", "$B$113+2", "$B$113<=6"),
        ("Power tariff +10%", "scen_power_mult", "$B$114*1.10", "TRUE"),
    )
    ws["A134"] = "Trace ranking and scenarios"
    bindings = []
    for row, (label, key, expression, supported) in enumerate(shocks, 136):
        driver = reg.cell("inputs", key)
        ws[f"A{row}"] = label
        ws[f"I{row}"] = f'=IF($B$117="Ready",IF({supported},1,0),0)'
        replacement = f"=IF(I{row}=1,{expression},{base[driver.sheet, driver.coord][1:]})"
        bindings.append(base | {(driver.sheet, driver.coord): replacement})

    # The ranking does not need another project IRR solver, debt peak or quarterly minimum.
    outputs = [reg.cell("summary", key) for key in ("lev_irr", "sponsor_equity", "avg_dscr")]
    roots = [(cell.sheet, cell.coord) for cell in outputs]
    cases = build_numbered_cases(
        wb,
        ws,
        set(roots),
        selector=None,
        start_row=ws.max_row + 2,
        deal_count=len(shocks),
        overrides=bindings,
        stress_names=tuple(shock[0] for shock in shocks),
    )
    headers = (
        "Shock to Base",
        "Rank",
        "Equity IRR",
        "IRR change (pp)",
        "Extra equity ($M)",
        "Combined DSCR",
        "DSCR change (x)",
    )
    for i, label in enumerate((*headers, "Absolute pp", "Eligible"), 1):
        write_cell(ws, 135, i, label, bold=True, align=ALIGN_WRAP_LEFT)
    ws.row_dimensions[135].height = 32
    for row, case in enumerate(cases, 136):
        irr, equity, coverage = (case[root] for root in roots)
        for col, address in (("C", irr), ("F", coverage)):
            ws[f"{col}{row}"] = f'=IF(AND(I{row}=1,ISNUMBER({address})),{address},"N/A")'
        for col, source, baseline, scale in (
            ("D", f"C{row}", "$B$94", 100),
            ("E", equity, "$B$96", 1),
            ("G", f"F{row}", "$B$98", 1),
        ):
            ws[f"{col}{row}"] = (
                f'=IF(AND(I{row}=1,ISNUMBER({source}),ISNUMBER({baseline})),({source}-{baseline})*{scale},"N/A")'
            )
        # A negative sorting key puts unavailable shocks last. Earlier source rows win exact ties.
        ws[f"H{row}"] = f"=IF(ISNUMBER(D{row}),ABS(D{row}),-1)"
        ahead = [f"IF(H{i}{'>=' if i < row else '>'}H{row},1,0)" for i in range(136, 140) if i != row]
        ws[f"B{row}"] = "=1+" + "+".join(ahead)

    for addr in ("G1", "A120"):
        _set_link(ws, addr, "Rank shocks", "'Sensitivities'!A122", "Compare separate changes to Base")
    title = "Ranked sensitivities · one change to Base at a time"
    reg.register_section(ws.title, title, 122)
    _merge_write(ws, 122, 1, 122, 7, title, font=FONT_RPT_SEC, fill=FILL_RPT_BAND)
    ws.row_dimensions[122].height = 22
    for row, text in (
        (
            123,
            '="Largest absolute change in sponsor equity IRR first. All changes are relative to live Base. DSCR uses "&'
            + reg.cell("debt", "dscr_period").abs_ref
            + ' &"."',
        ),
        (
            129,
            "pp means percentage points. Spot or inference utilization follows the model limits. Landlords have no utilization test.",
        ),
        (
            130,
            "N/A means unavailable or outside driver limits. Total delay cannot exceed 8 quarters. The utilization adjustment cannot fall below −50 pp.",
        ),
        (131, "For numerical break-even ranges and hurdle tests, see thresholds.md in the optional analyst study."),
    ):
        ws.row_dimensions[row].height = 28
        _merge_write(ws, row, 1, row, 7, text, font=FONT_NAV_NOTE, align=ALIGN_WRAP_LEFT)
    _set_link(ws, "A132", "Compare live scenarios", "'Sensitivities'!A90", "Return to the live comparison")
    ws.row_dimensions[124].height = 32
    signed = "+0.00;-0.00;0.00"
    formats = ("General", "0", FMT_PCT_2, signed, "+#,##0.0;-#,##0.0;0.0", FMT_MULT, signed)
    for i, (col, label, fmt) in enumerate(zip("ABCDEFG", headers, formats, strict=True), 1):
        write_cell(
            ws,
            124,
            i,
            label,
            align=ALIGN_WRAP_CENTER if i > 1 else ALIGN_LEFT,
            font=FONT_RPT_THEAD,
            fill=FILL_RPT_HEAD,
            border=BORDER_HDR,
        )
        for rank in range(1, 5):
            row = rank + 124
            ws.row_dimensions[row].height = 21
            value = f"{col}139"
            for r in (138, 137, 136):
                value = f"IF($B{r}={rank},{col}{r},{value})"
            if col == "B":
                value = f'IF(ISNUMBER(D{row}),{rank},"N/A")'
            write_cell(
                ws,
                row,
                i,
                "=" + value,
                align=ALIGN_LEFT if i == 1 else ALIGN_CENTER,
                num_fmt=fmt,
                border=BORDER_GRID,
                fill=FILL_ZEBRA if rank == 1 else None,
            )
