"""Test one live Base driver at nine points with complete, independent borrowing schedules."""

from __future__ import annotations

from openpyxl import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from contracts import ValidationRule, WorkbookRegistry, qsheet
from input_validation import _cell_guard_term
from model_input_rules import RULE_NONNEG
from sheets_summary import FILL_RPT_BAND, FONT_NAV_NOTE, FONT_RPT_SEC, _merge_write, _set_link
from workbook_case_formulas import CellKey, build_numbered_cases
from workbook_financing_views import table_header
from xl_styles import ALIGN_CENTER, ALIGN_WRAP_LEFT, BORDER_GRID, FMT_MULT, FMT_PCT_2, write_cell


DRIVER = ValidationRule(
    "list", None, "Price,Power,Delay,Utilization", None, "Choose Price, Power, Delay or Utilization."
)
RANK = ValidationRule("list", None, "Equity IRR,Equity,Coverage", None, "Choose Equity IRR, Equity or Coverage.")
RETURN = ValidationRule(
    "decimal", "greaterThan", "-1", None, "Enter the sponsor equity return as a percentage above −100%."
)
GRID = range(155, 164)
MONEY = "$#,##0.0"
POINT = "#,##0.0000"


def add_controls(ws: Worksheet, reg: WorkbookRegistry) -> None:
    """Register independent screening assumptions before the workbook-wide paste checks run."""
    _set_link(ws, "C120", "Break-even", "'Sensitivities'!A142", "Test price, power, delay or utilization")
    for name, col, row, label, value, fmt, rule in (
        ("rank_by", "B", 121, "Rank by absolute change in", "Equity IRR", "General", RANK),
        ("threshold_driver", "B", 144, "Driver to test", "Price", "General", DRIVER),
        ("threshold_irr", "D", 144, "IRR target", 0.20, FMT_PCT_2, RETURN),
        ("threshold_cap", "F", 144, "Limit ($M)", 0, MONEY, RULE_NONNEG),
    ):
        address = reg.register_cell("sensitivities", name, ws.title, col, row, editable=True, rule=rule)
        index = ws[address.coord].column
        write_cell(ws, row, index - 1, label, bold=True)
        write_cell(ws, row, index, value, num_fmt=fmt, is_input=True, align=ALIGN_CENTER, border=BORDER_GRID)
        ws.row_dimensions[row].height = 23
    write_cell(ws, 144, 7, "0 = Base")


def _trial_cases(wb: Workbook, ws: Worksheet, reg: WorkbookRegistry, drivers: tuple[str, ...]) -> list[list[str]]:
    """Project the three decision metrics, with all seven live Base drivers independent of the active report."""
    dest = wb["Valuation & Returns"]
    last = dest.max_row
    prefix = qsheet(ws.title) + "!"
    overrides = []
    for i in range(len(GRID)):
        values: dict[CellKey, str] = {}
        trial = f"{prefix}A{171 + i}"
        selection = f"{prefix}B144"
        variants = {
            "scen_price_mult": ("Price", f"{prefix}B110*{trial}"),
            "scen_power_mult": ("Power", f"{prefix}B114*{trial}"),
            "scen_delay_qtrs": ("Delay", str(i)),
            "scen_util_delta": ("Utilization", "0"),
        }
        for j, key in enumerate(drivers, 110):
            source = reg.cell("inputs", key)
            value = f"{prefix}B{j}"
            if key in variants:
                name, expr = variants[key]
                value = f'IF({selection}="{name}",{expr},{value})'
            fallback = wb[source.sheet][f"E{source.row}"].value
            values[source.sheet, source.coord] = f'=IF({prefix}F145="Ready",{value},{fallback})'
        # A zero raw utilization suppresses even positive scenario deltas. Set the physical
        # utilization directly, with the corresponding delta neutralized for this trial only.
        for key, mode in (("spot_base_util", "<=2"), ("inference_fleet_util", "=3")):
            source = reg.cell("inputs", key)
            active = f'AND({prefix}F145="Ready",{selection}="Utilization",{prefix}C170{mode})'
            values[source.sheet, source.coord] = f"=IF({active},{trial},{source.abs_ref})"
        overrides.append(values)
    outputs = [reg.cell("summary", key) for key in ("lev_irr", "avg_dscr", "sponsor_equity")]
    roots = [(ref.sheet, ref.coord) for ref in outputs]
    cases = build_numbered_cases(
        wb,
        dest,
        set(roots),
        selector=None,
        start_row=last + 2,
        deal_count=len(GRID),
        overrides=overrides,
        stress_names=tuple(f"Break-even • Sensitivities row {r}" for r in GRID),
    )
    dest.print_area = f"A1:BB{last}"
    dest.row_dimensions.group(last + 2, dest.max_row, hidden=True)
    dest.cell(last + 1, 1, "Trace break-even trials")
    return [[f"{qsheet(dest.title)}!{case[root]}" for root in roots] for case in cases]


def _note(ws: Worksheet, row: int, text: str, first: int = 1) -> None:
    """Make a short explanation fit within the working columns."""
    ws.row_dimensions[row].height = 31
    _merge_write(ws, row, first, row, 7, text, font=FONT_NAV_NOTE, align=ALIGN_WRAP_LEFT)


def _bounds(ws: Worksheet, row: int, metric: str, flag: str, label: str, fmt: str) -> None:
    """Report a tested bracket only if all nine results are present and move in one direction."""
    write_cell(ws, row, 1, label, bold=True)
    series = f"{metric}155:{metric}163"
    flags = f"{flag}155:{flag}163"
    diffs = f"{metric}172:{metric}179"
    for i, r in enumerate(GRID):
        if i:
            ws[f"{metric}{171 + i}"] = f'=IF(COUNT({metric}{r - 1}:{metric}{r})=2,{metric}{r}-{metric}{r - 1},"")'
        op = "<=" if metric == "D" else ">="
        result = f'IF({metric}{r}{op}B{row},"Pass","Fail")'
        write_cell(
            ws, r, row - 144, f'=IF(COUNT({metric}{r},B{row})=2,{result},"N/A")', border=BORDER_GRID, align=ALIGN_CENTER
        )
    # Compare classifications as well as measured steps. A tiny reversal around the target
    # can change pass to fail even when it sits inside the numerical noise tolerance.
    flips = "+".join(f"IF({flag}{r}={flag}{r - 1},0,1)" for r in GRID[1:])
    reversed_order = f"OR({flips}>1,AND(MIN({diffs})<-0.0000000001,MAX({diffs})>0.0000000001))"
    count = f'COUNTIF({flags},"Pass")'
    status = (
        f'IF(F145<>"Ready",F145,IF(NOT(ISNUMBER(B{row})),"Check inputs",IF(COUNT({series})<9,"Unavailable",'
        f'IF({reversed_order},"Nonmonotone",IF({count}=9,"All pass",IF({count}=0,"None pass",'
        f'IF({flag}155="Pass","Maximum","Minimum")))))))'
    )
    write_cell(ws, row, 3, "=" + status, align=ALIGN_CENTER)
    for col, values, offset in ((4, "A", 0), (5, "A", 1), (6, metric, 0), (7, metric, 1)):
        index = f'IF(C{row}="Maximum",{count}+{offset},10-{count}-{offset})'
        expr = f'=IF(OR(C{row}="Minimum",C{row}="Maximum"),INDEX({values}155:{values}163,{index}),"N/A")'
        write_cell(ws, row, col, expr, num_fmt=POINT if col < 6 else fmt, border=BORDER_GRID)
    ws.row_dimensions[row].height = 21


def _first_fail(ws: Worksheet) -> None:
    """Report first observed failures independently of the monotonicity of the results."""
    write_cell(ws, 152, 1, "First extra delay over limit", bold=True)
    write_cell(ws, 153, 1, "First power failure ($/MWh)", bold=True)
    delay = '"None"'
    power = '"None"'
    for row in reversed(GRID):
        delay = f'IF(AND(A{row}>=B113,G{row}="Fail"),A{row}-B113,{delay})'
        power = f'IF(OR(E{row}="Fail",F{row}="Fail"),A{row},{power})'
    ws["B152"] = f'=IF(AND(B144="Delay",COUNT(D155:D163,B151)=10),{delay},"N/A")'
    ws["B153"] = f'=IF(AND(B144="Power",COUNT(B155:C163,B149,B150)=20),{power},"N/A")'
    _note(ws, 152, "Extra quarters from Base. Zero means Base already exceeds the funding limit.", 3)
    test = 'IF(E{0}="Fail",IF(F{0}="Fail","Both hurdles","Sponsor IRR"),"Lender coverage")'
    descriptor = '"No failure in range"'
    for row in reversed(GRID):
        descriptor = f"IF(A{row}=B153,{test.format(row)},{descriptor})"
    _note(ws, 153, f'=IF(B153="N/A","Requires a Power test with both metrics available.",{descriptor})', 3)


def build_thresholds(
    wb: Workbook, ws: Worksheet, reg: WorkbookRegistry, base: dict[CellKey, str], drivers: tuple[str, ...]
) -> None:
    """Build the visible point table and pass/fail evidence using the same Base and credit years."""
    title = "Break-even • one change to live Base"
    reg.register_section(ws.title, title, 142)
    _merge_write(ws, 142, 1, 142, 7, title, font=FONT_RPT_SEC, fill=FILL_RPT_BAND)
    ws.row_dimensions[142].height = 24
    _note(ws, 143, '="Active report • "&A2&"   |   Trials use Base and "&' + reg.cell("debt", "dscr_period").abs_ref)

    def source(key: str) -> str:
        """Find the projected Base rate even when another scenario prints."""
        cell = reg.cell("inputs", key)
        return base[cell.sheet, cell.coord]

    mode = reg.cell("inputs", "operating_mode").abs_ref
    rent = reg.cell("inputs", "propco_lease_kw_mo").abs_ref
    ws["C170"] = f"={mode}"
    ws["A170"] = (
        f'=IF(B117="Ready",IF(C170=4,{rent}*B110,IF(C170=3,{source("blended_tok_price")},{source("eff_g1_commit_rate_hr")})),0)'
    )
    ws["B170"] = f'=IF(B117="Ready",{source("blended_base_mwh")},0)'
    ws["D170"] = "=IF(C170=3,0.90,0.98)"
    ws["E170"] = '=IF(B144="Price",A170,IF(B144="Power",B170,IF(B144="Utilization",100,1)))'
    ws["F170"] = '=IF(B144="Price",1.1,IF(B144="Power",3,IF(B144="Utilization",D170,8)))/8'
    for c, text in ((1, "Trial units"), (3, "Step"), (5, "Status")):
        write_cell(ws, 145, c, text, bold=True)
    ws.row_dimensions[145].height = 22
    ws["F145"] = (
        f'=IF(OR(B117<>"Ready",{_cell_guard_term("B144", DRIVER)}=1),"Check inputs",'
        'IF(OR(E170<=0,AND(B144="Utilization",C170=4)),"Unsupported","Ready"))'
    )
    ws["F145"].alignment = ALIGN_CENTER
    ws["B145"] = (
        '=IF(F145="Ready",IF(B144="Price",IF(C170=4,"$/kW-mo",IF(C170=3,"$/1M tokens","$/chip-hr")),IF(B144="Power","$/MWh",IF(B144="Delay","quarters","%"))),"N/A")'
    )
    write_cell(ws, 145, 4, '=IF(F145="Ready",E170*F170,"N/A")', num_fmt=POINT)
    _note(
        ws,
        146,
        "The 20% target is illustrative. Enter your hurdle. A zero funding limit uses Base common equity. Trials leave the report unchanged.",
    )
    _note(
        ws,
        147,
        '=IF(B144="Price","40–150% of Base prices. Rentals show the committed rate and reprice spot too. Token sales use blended prices. Rent excludes fees.",IF(B144="Power","0–300% of the Base blended electricity tariff. The generation mix stays fixed.",IF(B144="Delay","Total delay from the original service dates, in whole quarters.",IF(C170=3,"Serving utilization, capped at 90%.","Spot utilization, capped at 98% of uncommitted capacity."))))',
    )
    table_header(ws, 148, ("Test", "Target", "Result", "Pass input", "Fail input", "Pass result", "Fail result"))
    write_cell(ws, 149, 2, f'=IF({_cell_guard_term("D144", RETURN)}=0,D144,"Check")', num_fmt=FMT_PCT_2)
    write_cell(
        ws, 150, 2, f'=IF(B117="Ready",{reg.cell("inputs", "propco_min_dscr_cov").abs_ref},"Check")', num_fmt=FMT_MULT
    )
    base_equity = reg.cell("sensitivities", "base_sponsor_equity").local_abs
    write_cell(
        ws,
        151,
        2,
        f'=IF({_cell_guard_term("F144", RULE_NONNEG)}=0,IF(F144=0,{base_equity},F144),"Check")',
        num_fmt=MONEY,
    )
    _bounds(ws, 149, "B", "E", "Sponsor equity IRR", FMT_PCT_2)
    _bounds(ws, 150, "C", "F", "Combined lender coverage", FMT_MULT)
    _bounds(ws, 151, "D", "G", "Common equity limit ($M)", MONEY)
    _first_fail(ws)
    table_header(ws, 154, ("Trial input", "Equity IRR", "DSCR", "Equity ($M)", "Return", "Coverage", "Funding"))
    cases = _trial_cases(wb, ws, reg, drivers)
    for i, (r, case) in enumerate(zip(GRID, cases, strict=True)):
        ws[f"A{171 + i}"] = f'=IF(B144="Price",0.4,0)+{i}*F170'
        write_cell(ws, r, 1, f'=IF(F145="Ready",A{171 + i}*E170,"N/A")', num_fmt=POINT, border=BORDER_GRID)
        for col, (addr, fmt) in enumerate(zip(case, (FMT_PCT_2, FMT_MULT, MONEY), strict=True), 2):
            write_cell(
                ws, r, col, f'=IF(AND(F145="Ready",ISNUMBER({addr})),{addr},"N/A")', num_fmt=fmt, border=BORDER_GRID
            )
        ws.row_dimensions[r].height = 20
    _note(
        ws,
        164,
        "The pass and fail inputs are one step apart. Results cover tested points only. Nonmonotone means the result changes direction.",
    )
    _note(
        ws,
        165,
        "Borrowing is recalculated at every point. N/A means the test lacks a usable result. Check the Base terms and coverage years.",
    )
    _set_link(ws, "A166", "Compare live scenarios", "'Sensitivities'!A90", "Review the Base drivers")
    _set_link(ws, "B166", "Rank shocks", "'Sensitivities'!A120", "Compare isolated changes")
