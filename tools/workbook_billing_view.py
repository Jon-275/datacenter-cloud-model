"""Operating-mode billing economics on the Unit Economics worksheet."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook

from contracts import WorkbookRegistry
from xl_styles import ALIGN_WRAP_LEFT, BORDER_GRID, FILL_SUBTOTAL, FMT_CURR_2, FMT_CURR_3, FMT_PCT, write_cell


def build_billing_view(wb: Workbook, ref: dict[str, Any]) -> None:
    """Put the active billing unit, additive costs, price and contribution together."""
    ws = wb["Unit Economics"]
    reg: WorkbookRegistry = ref["reg"]
    a, u = ref["assump"], ref["unit"]
    landlord = a["is_pure_propco"]
    token = a["is_token_mode"]
    rent = f"({a['propco_lease_kw_mo']}*{a['scen_price_mult']})"
    noi = reg.ts_ref("fin", "site_noi", "G")
    yield_on_cost = reg.cell("val", "yield_on_cost").abs_ref

    def by_mode(chip: str, serving: str, property_: str) -> str:
        """Use the live model's operating mode to select a display expression."""
        return f"IF({landlord}=1,{property_},IF({token}=1,{serving},{chip}))"

    has_volume = by_mode(f"ISNUMBER({u['active_tco_hr']})", f"ISNUMBER({u['active_tco_mtok']})", "TRUE")

    def text_by_mode(chip: str, serving: str, property_: str) -> str:
        """Quote display labels before passing them to the mode selector."""
        return by_mode(f'"{chip}"', f'"{serving}"', f'"{property_}"')

    ws.merge_cells("E18:G18")
    ws.merge_cells("H18:J18")
    write_cell(ws, 18, 5, "Active billing basis", bold=True, fill=FILL_SUBTOTAL)
    write_cell(
        ws,
        18,
        8,
        "=" + text_by_mode("Chip-hour · compute rental", "Million blended tokens", "kW-month · property leasing"),
        bold=True,
        fill=FILL_SUBTOTAL,
    )
    metrics = (
        (
            "billing_hw_cost",
            ("Hardware depreciation", "Hardware depreciation", "Scenario base rent"),
            f'IF({has_volume},{by_mode(u["active_hw_da_hr"], u["billing_token_hw"], rent)},"N/A")',
            "$/kW-mo",
        ),
        (
            "billing_site_cost",
            ("Facility, power and operations", "Facility, power and operations", "Annual rent per MW"),
            f'IF({has_volume},{by_mode(u["active_fac_pwr_hr"], u["billing_token_site"], f"{rent}*12/1000")},"N/A")',
            "$M/MW-yr",
        ),
        (
            "billing_debt_cost",
            ("Allocated debt interest", "Allocated debt interest", "Year 3 site NOI"),
            f'IF({has_volume},{by_mode(u["active_int_hr"], u["billing_token_interest"], noi)},"N/A")',
            "$M",
        ),
        (
            "billing_cost",
            ("All-in chip-hour cost", "All-in serving cost", "Year 3 NOI yield on cost"),
            by_mode(u["active_tco_hr"], u["active_tco_mtok"], f'TEXT({yield_on_cost},"0.0%")'),
            "%",
        ),
        (
            "billing_price",
            ("Effective committed rate", "Realized API price", "Power pass-through"),
            by_mode(u["active_price_hr"], u["active_rev_mtok"], f'IF({a["propco_nnn_passthrough"]}=1,"On","Off")'),
            "",
        ),
        (
            "billing_contribution",
            ("Unit contribution after interest", "Unit contribution after interest", "Compute unit contribution"),
            f'IF(OR({landlord}=1,NOT({has_volume})),"N/A",I23-I22)',
            "",
        ),
        (
            "billing_margin",
            ("Unit contribution / unit price", "Unit contribution / unit price", "Compute unit margin"),
            f'IF(OR({landlord}=1,NOT({has_volume})),"N/A",IF(I23>0,I24/I23,"N/A"))',
            "",
        ),
    )
    for row, (key, labels, expression, property_unit) in enumerate(metrics, 19):
        ws.merge_cells(start_row=row, start_column=5, end_row=row, end_column=7)
        label = write_cell(ws, row, 5, "=" + text_by_mode(*labels), border=BORDER_GRID)
        label.alignment = ALIGN_WRAP_LEFT
        compute_unit = '"%"' if key == "billing_margin" else text_by_mode("$/Chip-hr", "$/1M Tok", "")
        write_cell(ws, row, 8, f'=IF({landlord}=1,"{property_unit}",{compute_unit})', border=BORDER_GRID)
        fmt = {"billing_margin": FMT_PCT, "billing_price": FMT_CURR_3}.get(key, FMT_CURR_2)
        write_cell(ws, row, 9, "=" + expression, fmt, bold=row >= 22, border=BORDER_GRID)
        u[key] = reg.register_cell("unit", key, ws.title, "I", row).abs_ref
    ws.merge_cells("E27:J27")
    note = ws["E27"]
    note.value = (
        f'=IF({a["commit_rate_override_hr"]}>0,"Accelerator reference table applies the same stressed quote override'
        ' to every SKU.","Accelerator reference table uses each SKU rate after the active stress.")'
    )
    note.alignment = ALIGN_WRAP_LEFT
    ws.row_dimensions[27].height = 24
