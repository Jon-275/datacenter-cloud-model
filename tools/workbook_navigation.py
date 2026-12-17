"""Shared live case context for workbook navigation."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from openpyxl import Workbook
from openpyxl.utils.cell import range_boundaries

from contracts import DEAL_PRESETS, WorkbookRegistry, qsheet
from model_data import SCENARIOS


def _selector_caption(selector: str, captions: tuple[str, ...], invalid: str) -> str:
    """Read a caption only when the selector is a valid whole number."""
    choices = ",".join('"' + caption.replace('"', '""') + '"' for caption in captions)
    return (
        f"IF(IF(ISNUMBER({selector}),AND({selector}=INT({selector}),{selector}>=1,"
        f'{selector}<={len(captions)}),FALSE),CHOOSE({selector},{choices}),"{invalid}")'
    )


def active_case_caption(assumptions: Mapping[str, str]) -> str:
    """Return an Excel formula for the named deal and scenario selected in Inputs."""
    deal = _selector_caption(
        assumptions.get("active_deal_id", "1"), tuple(preset.short_label for preset in DEAL_PRESETS), "Invalid deal ID"
    )
    scenario = _selector_caption(
        assumptions.get("scenario_id", "1"), tuple(scenario.name for scenario in SCENARIOS), "Invalid scenario ID"
    )
    return f'={deal}&"  •  "&{scenario}{custom_caption_suffix(assumptions)}'


def custom_caption_suffix(assumptions: Mapping[str, str]) -> str:
    """Add a compact provenance suffix when the selected source settings have changed."""
    status = assumptions.get("preset_status")
    return f'&IF({status}="Custom assumptions","  •  Custom assumptions","")' if status else ""


def _catalog_edits(wb: Workbook, ref: dict[str, Any], reg: WorkbookRegistry) -> str:
    """Return whether any of the hardware and cooling rows used by the case was edited."""
    sheet = "Chip & Cooling Specs"
    ws = wb[sheet]
    ws.column_dimensions["AG"].hidden = True
    editable = reg.entry_cells(sheet)
    specs, inputs = ref["specs"], ref["assump"]
    for group in ("chip", "cool"):
        for row in range(specs[f"{group}_start_r"], specs[f"{group}_end_r"] + 1):
            terms = [
                f"ISNUMBER({cell.coordinate}),{cell.coordinate}={cell.value}"
                for cell in ws[row]
                if cell.coordinate in editable
            ]
            ws[f"AG{row}"] = f"=IFERROR(IF(AND({','.join(terms)}),0,1),1)"
    chip = f"{qsheet(sheet)}!$AG${specs['chip_start_r']}:$AG${specs['chip_end_r']}"
    cooling = f"{qsheet(sheet)}!$AG${specs['cool_start_r']}:$AG${specs['cool_end_r']}"
    return (
        f"IFERROR(INDEX({chip},{inputs['primary_chip_id']}),0)"
        f"+IF(AND({inputs['has_opco']}=1,{inputs['enable_yr6_refresh']}=1),"
        f"IFERROR(INDEX({chip},{inputs['refresh_chip_id']}),0),0)"
        f"+IFERROR(INDEX({cooling},{inputs['cooling_tier_id']}),0)"
    )


def build_preset_status(wb: Workbook, ref: dict[str, Any]) -> None:
    """Compare the selected editable source cells with the literals emitted by the builders."""
    reg: WorkbookRegistry = ref["reg"]
    ws = wb["Inputs"]
    ws.column_dimensions["K"].hidden = True
    for row, count in ((4, len(DEAL_PRESETS)), (5, len(SCENARIOS))):
        selector = f"$K${row + 2}"
        ws[f"K{row}"] = (
            f"=IF(ISNUMBER({selector}),AND({selector}=INT({selector}),{selector}>=1,{selector}<={count}),FALSE)"
        )
    flag_row = 9
    for sheet, address, rule in reg.editable_ranges:
        if sheet not in ("Inputs", "Pre-NTP & Queue Security") or rule is None:
            continue
        first_col, first_row, last_col, last_row = range_boundaries(address)
        if first_col != 5 or last_col not in (8, 9) or first_row != last_row:
            continue
        selector_row = 5 if (sheet == "Inputs" and last_col == 8) else 4
        terms = []
        for col in range(first_col, last_col + 1):
            seed = wb[sheet].cell(first_row, col)
            if type(seed.value) not in (int, float):
                raise ValueError(f"Expected a numeric preset at {sheet}!{seed.coordinate}")
            source = f"{qsheet(sheet)}!{seed.coordinate}"
            terms.append(f"IF(AND(ISNUMBER({source}),{source}={seed.value}),0,1)")
        ws[f"K{flag_row}"] = f"=IF($K${selector_row},IFERROR(CHOOSE($K${selector_row + 2},{','.join(terms)}),1),0)"
        ref.setdefault("preset_flags", {})[sheet, first_row] = f"K{flag_row}"
        flag_row += 1
    ws["K3"] = "=" + _catalog_edits(wb, ref, reg)
    ws["K2"] = (
        f'=IF(AND(K4,K5),IF(SUM(K9:K{flag_row - 1})+K3>0,"Custom assumptions","Original preset"),"Invalid selection")'
    )
    ref["assump"]["preset_status"] = reg.register_cell("inputs", "preset_status", ws.title, "K", 2).abs_ref
    ws.merge_cells("G2:I2")
    ws["G2"] = "=$K$2"
