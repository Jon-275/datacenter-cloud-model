"""Size each campus before consolidation and translate the date of the exit waterfall."""

from __future__ import annotations

from typing import Any
from openpyxl import Workbook
from openpyxl.utils import coordinate_to_tuple
from openpyxl.worksheet.worksheet import Worksheet

from input_validation import _cell_guard_term
from contracts import WorkbookRegistry, qsheet
from workbook_case_formulas import CellKey, CellReference, _formula_parts, build_numbered_cases
from xl_styles import FMT_CURR_M, FMT_DEC_1, fy_col, q_col, write_cell

VALUATION = "Valuation & Returns"
DEBT = "Debt & Preferred"
CAMPUS = "Inputs"
REVENUE = "Revenue & RPO"
FIN = "Three Statements"
CAP = "Capacity & Power"


def exit_grid(wb: Workbook, ref: dict[str, Any]) -> int:
    """Translate the campus waterfall to each possible local fiscal close, before slot projection.

    A year-2 start has 36 quarters at the end of year 10. Translate the dated
    balances and last year's income, including the lease expiry and cash claims.
    Retain absolute assumptions. Use only preferred draws through the sale.
    """
    reg: WorkbookRegistry = ref["reg"]
    ws = wb[VALUATION]
    v = ref["val"]
    ref["sponsor_bridge_row"] = ws.max_row + 2
    first = ref["sponsor_bridge_row"] + 7
    template = {
        reg.cell("val", key).coord: (key, label)
        for key, label in (
            ("exit_expiring_mw", "Expiring leased MW"),
            ("exit_lost_revenue", "Lost quarterly revenue"),
            ("exit_lost_cost", "Avoided quarterly costs"),
            ("exit_covered_earnings", "Continuing lease earnings"),
            ("exit_host_renewal_m", "Host renewal"),
            ("exit_gpu_replacement_m", "GPU replacement"),
            ("exit_closure_m", "Closure"),
            ("exit_cost_m", "Total exit costs"),
        )
    }
    template[f"{q_col(40)}{v['term_ev_row']}"] = ("ev", "Enterprise value")
    template[f"{q_col(40)}{v['lev_exit_eq']}"] = ("common", "Residual common proceeds")
    offsets = {address: first + i for i, address in enumerate(template)}
    draw = ref["debt"]["pref_draw"]
    write_cell(ws, first - 1, 1, "Campus sale by local year", bold=True)
    for y in range(1, 11):
        write_cell(ws, first - 1, 4 + y, f"Year {y}", bold=True)
    for address, (key, label) in template.items():
        row = offsets[address]
        write_cell(ws, row, 1, label)
        reg.register_ts_row("sale", key, VALUATION, row)
        parts = _formula_parts(VALUATION, ws[address].value)
        for year in range(1, 11):
            expression = "".join(_at_sale(part, year, offsets, draw, key) for part in parts)
            write_cell(
                ws, row, 4 + year, "=" + expression, num_fmt=FMT_DEC_1 if key == "exit_expiring_mw" else FMT_CURR_M
            )
    return offsets[f"{q_col(40)}{v['lev_exit_eq']}"]


def _at_sale(part: str | CellReference, year: int, rows: dict[str, int], draw: int, key: str) -> str:
    """Rebase only time-indexed references in the ten terminal calculations."""
    t = 4 * year
    if isinstance(part, str):
        return str(t + 1) if key == "exit_expiring_mw" and part == "41" else part
    if (part.sheet == DEBT and part.first == f"D{draw}") or (
        part.sheet == "CapEx & D&A" and part.first.startswith("D") and part.first[1:].isdigit()
    ):
        draw = coordinate_to_tuple(part.first)[0]
        return f"SUM({qsheet(part.sheet)}!{q_col(1)}{draw}:{q_col(t)}{draw})"

    def local(address: str) -> str:
        """Preserve scalar references and move ending financial stocks and flows."""
        if part.sheet == VALUATION and address in rows:
            return f"{fy_col(year)}{rows[address]}"
        row, col = coordinate_to_tuple(address)
        if part.sheet in (CAP, DEBT, FIN, REVENUE, "CapEx & D&A", "OpEx & Leases"):
            if col >= 51:
                return f"{q_col(t + col - 54)}{row}"
            if col == 14:
                return f"{fy_col(year)}{row}"
        return address

    prefix = "" if part.sheet == VALUATION else qsheet(part.sheet) + "!"
    # The cost total now runs vertically within the selected local year.
    return prefix + local(part.first) + (":" + local(part.last) if part.last else "")


def project_slots(
    wb: Workbook,
    ws: Worksheet,
    ref: dict[str, Any],
    sources: dict[str, tuple[tuple[str, int, int], ...]],
    selector: CellKey,
    exit_row: int,
) -> dict[str, int]:
    """Recalculate a live schedule per slot at its own scale before applying ownership."""
    cr, a = ref["corp"], ref["assump"]
    reg: WorkbookRegistry = ref["reg"]
    slots = cr["slot_rows"]
    phase_rows = [a[f"phase{i}_mw_row"] for i in (1, 2, 3)]
    fee = (FIN, ref["fin"]["jv_fee_pct"])
    excess = (REVENUE, ref["rev"]["advance_excess_m"])
    gap = (CAP, f"C{ref['cap']['host_lease_gap']}")
    source = dict(sources)
    source["arch_cash_end"] = ((FIN, ref["fin"]["bs_cash"], 1),)
    source["arch_exit_eq"] = ((VALUATION, exit_row, 1),)
    keys = (
        "arch_act_mw",
        "arch_rev",
        "arch_ex_rev",
        "arch_ebitda",
        "arch_da",
        "arch_capex",
        "arch_restr",
        "arch_debt",
        "arch_cash_int",
        "arch_wc",
        "arch_lease_cfo",
        "arch_int",
        "arch_tax",
        "arch_financing",
        "arch_net_inc",
        "arch_eq_contrib",
        "arch_eq_dist",
        "arch_cash_end",
        "arch_exit_eq",
    )
    first = ws.max_row + 9
    write_cell(ws, first - 1, 1, "8. Campus schedules at selected size", bold=True)
    for i in range(1, 11):
        write_cell(ws, first - 1, 4 + i, f"Local Y{i}")
    for q in range(1, 41):
        write_cell(ws, first - 1, 14 + q, f"Local Q{q}")
    blocks = {key: first + i * len(slots) for i, key in enumerate(keys)}
    fields = first + len(slots) * len(keys) + 2
    bindings = []
    checks = []
    for i, sr in enumerate(slots):
        rr = fields + i
        violations = [
            _cell_guard_term(coordinate, rule)
            for sh, coordinate, rule in reg.editable_ranges
            if sh == ws.title and rule is not None and coordinate[1:] == str(sr)
        ]
        ws[f"H{rr}"] = "=" + "+".join(v for v in violations if v)
        select = f"IF(H{rr}>0,1,IF(D{sr}=0,{qsheet(CAMPUS)}!{selector[1]},D{sr}))"
        write_cell(ws, rr, 1, f"Slot {i + 1} · source phase MW")
        for j, r in enumerate(phase_rows):
            write_cell(ws, rr, 2 + j, f"=IFERROR(INDEX({qsheet(CAMPUS)}!E{r}:I{r},1,{select}),0)")
        write_cell(ws, rr, 5, f"=SUM(B{rr}:D{rr})")
        overrides = {
            selector: f"={select}",
            (CAP, f"H{ref['cap']['horizon']}"): f"=IF(H{rr}>0,40,4*(11-H{sr}))",
            (CAMPUS, f"C{a['campus_dc_count_row']}"): f"=IF(H{rr}>0,1,E{sr})",
            (CAMPUS, f"C{a['exit_ebitda_mult_row']}"): f"={cr['corp_mult']}",
            fee: f"=IF(I{sr}=3,{cr['jv_fee_pct']},0)",
        }
        for col, r in zip("BCD", phase_rows):
            overrides[CAMPUS, f"C{r}"] = f"=IF(AND(H{rr}=0,E{rr}>0),{col}{rr}*F{sr}/E{rr},0)"
        bindings.append(overrides)
        checks.append(f"F{rr}")
    cr["profile_errors"] = f"$F${fields + len(slots)}"
    write_cell(ws, fields + len(slots), 1, "Invalid enabled campuses")
    write_cell(ws, fields + len(slots), 6, "=SUM(" + ",".join(checks) + ")")

    def cols(key: str) -> list[str]:
        """Financial flows use local quarters and annual capacity uses fiscal closing stocks."""
        if key == "arch_act_mw":
            return [fy_col(y) for y in range(1, 11)] + [q_col(q) for q in range(1, 41)]
        if key == "arch_exit_eq":
            return [fy_col(y) for y in range(1, 11)]
        return [q_col(q) for q in range(1, 41)]

    roots = {(sh, f"{col}{row}") for k in keys for sh, row, _ in source[k] for col in cols(k)} | {gap, excess}
    cases = build_numbered_cases(
        wb, ws, roots, selector=selector, start_row=fields + len(slots) + 2, deal_count=len(slots), overrides=bindings
    )
    for i, (sr, case) in enumerate(zip(slots, cases)):
        rr = fields + i
        reason = (
            f'IF(H{rr}>0,"Check slot inputs",IF(OR(E{rr}<=0,F{sr}<=0),"Enter phase MW",'
            f'IF({case[excess]}>0.00000001,"Excess advance",IF({case[gap]}>0,"Check host lease",""))))'
        )
        ws[f"G{rr}"] = f'=IF(AND(ISNUMBER(B{sr}),B{sr}=0),"",IFERROR({reason},"Check slot inputs"))'
        ws[f"F{rr}"] = f'=IF(G{rr}="",0,1)'
        cr[f"slot_{sr}_bad"] = f"$F${rr}"
        reg.register_cell("corp", f"slot_{i + 1}_issue", ws.title, "G", rr)
        original = ws[f"C{sr}"].value
        ws[f"C{sr}"] = f'=IF(F{rr}>0,G{rr}&" · Deal "&D{sr},{original[1:]})'
        for key in keys:
            r = blocks[key] + i
            sh, row, _ = source[key][0]
            write_cell(ws, r, 1, f"Slot {i + 1} · {wb[sh].cell(row, 1).value}")
            reg.register_ts_row("slot", f"{i + 1}_{key}", ws.title, r)
            for col in cols(key):
                subtotal = "".join(
                    ("+" if sign > 0 else "-") + case[sh, f"{col}{row}"] for sh, row, sign in source[key]
                )
                ws[f"{col}{r}"] = "=" + subtotal.removeprefix("+")
                ws[f"{col}{r}"].number_format = FMT_DEC_1 if key == "arch_act_mw" else FMT_CURR_M
    return blocks
