"""An engineering handoff from editable RFS assumptions to effective capacity."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook

from contracts import WorkbookRegistry
from workbook_financing_views import add_evidence_link, quarter_label, quarter_range, table_header
from xl_styles import (
    ALIGN_WRAP_LEFT,
    FMT_DEC_1,
    FMT_DEC_2,
    FONT_REPORT_LINK,
    add_section_row,
    set_row_height,
    write_cell,
)


def build_phase_handoff(wb: Workbook, ref: dict[str, Any]) -> None:
    """Show base and effective dates, power in service and the relevant site action."""
    sheet = "Capacity & Power"
    ws = wb[sheet]
    reg: WorkbookRegistry = ref["reg"]
    inputs = ref["assump"]
    pre_ntp = ref["prentp"]
    start = ws.max_row + 2
    add_section_row(ws, start, "Phase handoff", 8, reg=reg)
    ws.merge_cells(start_row=start + 1, start_column=1, end_row=start + 1, end_column=8)
    note = write_cell(
        ws,
        start + 1,
        1,
        f'="Forecast starts "&{quarter_label(sheet, "1", reg)}&" · Prerequisite lead "'
        f'&{pre_ntp["crit_lead"]}&" quarters. Lead-time start unspecified. Pre-model commitments unspecified."',
    )
    note.alignment = ALIGN_WRAP_LEFT
    set_row_height(ws, start + 1, 25)
    table_header(
        ws,
        start + 2,
        ("Phase", "Base RFS", "Effective RFS", "Added IT MW", "Total IT MW", "Utility MW", "PUE", "Open site action"),
    )
    build_duration = inputs["build_quarters"]
    shortened_phases = []
    shortened_notes = []
    for phase in range(1, 4):
        row = start + 2 + phase
        base = inputs[f"phase{phase}_rfs_q"]
        effective = inputs[f"eff_p{phase}_rfs_q"]
        mw = f"({inputs['campus_dc_count']}*{inputs[f'phase{phase}_mw']})"
        valid_base = f"AND({base}>=1,{base}<=40)"
        in_horizon = f"AND({effective}>=1,{effective}<=40)"
        shortened = f"AND({inputs['has_propco']}=1,{mw}>0,{in_horizon},{effective}<{build_duration})"
        shortened_phases.append(shortened)
        shortened_notes.append(
            f'IF({shortened},"Phase {phase} uses "&{effective}&" of "&{build_duration}&" planned build quarters. ","")'
        )
        write_cell(ws, row, 1, f"Phase {phase}")
        write_cell(
            ws,
            row,
            2,
            f'=IF({mw}<=0,"Inactive",IF({valid_base},{quarter_label(sheet, base, reg)},"Invalid date"))',
        )
        write_cell(
            ws,
            row,
            3,
            f'=IF({mw}<=0,"Inactive",IF({in_horizon},{quarter_label(sheet, effective, reg)},"After horizon"))',
        )
        write_cell(ws, row, 4, f"={mw}", FMT_DEC_1)
        for col, key, fmt in ((5, "active_it_mw", FMT_DEC_1), (6, "utility_mw", FMT_DEC_1), (7, "eff_pue", FMT_DEC_2)):
            quarters = quarter_range(reg.row("cap", key))
            write_cell(ws, row, col, f'=IF(AND({mw}>0,{in_horizon}),INDEX({quarters},1,{effective}),"N/A")', fmt)
        action = write_cell(
            ws,
            row,
            8,
            f'=IF({mw}<=0,"N/A",IF({pre_ntp["nox_screen_result"]}="Host review","Host review","Site air review"))',
        )
        action.font = FONT_REPORT_LINK
        add_evidence_link(ws, f"H{row}", "Checks", f"B{ref['checks']['air_review_row']}")
    timing_row = start + 6
    ws.merge_cells(start_row=timing_row, start_column=1, end_row=timing_row, end_column=8)
    timing = write_cell(
        ws,
        timing_row,
        1,
        f'=IF({inputs["has_propco"]}=0,"No owned-facility construction in this case.",'
        f'IF(OR({",".join(shortened_phases)}),{"&".join(shortened_notes)},"Full build duration fits for active phases."))',
    )
    timing.alignment = ALIGN_WRAP_LEFT
    set_row_height(ws, timing_row, 25)
    ref["phase_handoff_row"] = start
