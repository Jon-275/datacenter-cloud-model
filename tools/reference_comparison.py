"""Write the live case comparison and dated synthetic reference snapshots."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from openpyxl.worksheet.worksheet import Worksheet

from contracts import ValidationRule, WorkbookRegistry, qsheet
from sheets_summary import (
    BDR_RPT_SUB,
    FILL_RPT_BAND,
    FILL_RPT_HEAD,
    FONT_NAV_NOTE,
    FONT_RPT_LABEL_B,
    FONT_RPT_SEC,
    FONT_RPT_THEAD,
    FONT_RPT_VAL,
    _merge_write,
    _set_link,
)
from workbook_navigation import _selector_caption
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_WRAP_LEFT,
    BORDER_GRID,
    BORDER_HDR,
    FILL_ZEBRA,
    FMT_MULT,
    FMT_PCT_2,
    write_cell,
)

SNAPSHOT_DATE = "2026-12-03"
SOURCE_REVISION = "050ff78bea08159e5c62409008986d84b7f938b5"
SOURCE_DIGEST = "8cbf7cb83883ac103551db42de38e7a5fba0878a1abeb5603d19fbcdcbafbc71"
COMPARISON_ROW = 65
SELECTOR = "$B$66"
INVALID_REFERENCE = "Invalid reference ID"


@dataclass(frozen=True, slots=True)
class ReferenceSnapshot:
    """Recorded metrics and assumptions for one preset and stress in the reviewed workbook."""

    name: str
    assumptions: str
    metrics: tuple[float, float, float, float]


# Evaluate the source workbook with Inputs!C4/C5 set to (1,1), (2,1) and (1,3)
# using excel_eval.compile_workbook. Read Summary!I10, I12, I14 and I13
# in that order. The builder embeds the captured figures without reading an XLSX.
SNAPSHOTS = (
    ReferenceSnapshot(
        "Deal 1 Base",
        "100 MW critical IT. GB300 self-build with service in Q3/Q5/Q8. 85% committed at catalog rates.",
        (0.5407374451832869, 1040.3670598841077, 2488.672143169844, 2.54857770461787),
    ),
    ReferenceSnapshot(
        "Deal 2 Base",
        "100 MW critical IT. GB300 leased-colo at $165/kW-mo with service in Q2/Q4/Q7. 90% committed at catalog rates.",
        (0.6973477707668925, 796.8794752447857, 1645.6340625362316, 2.81985225819435),
    ),
    ReferenceSnapshot(
        "Deal 1 Downside",
        "100 MW critical IT. GB300 self-build with service in Q3/Q5/Q8. "
        "Pricing −15%, spot utilization −10 pp, capex +5%, power tariff +10%, debt spreads +150 bps.",
        (0.31514637675112045, 1443.797858965143, 2616.0686585123854, 1.9796424385914881),
    ),
)


def _snapshot_choice(values: Iterable[str]) -> str:
    """Choose a protected reference value after the name formula validates the selector."""
    return f'=IF($B$68="{INVALID_REFERENCE}","N/A",CHOOSE({SELECTOR},{",".join(values)}))'


def build_reference_comparison(ws: Worksheet, reg: WorkbookRegistry) -> None:
    """Compare registered Summary outputs with one fixed synthetic case inside Sensitivities."""
    title = "Historical comparison · fixed synthetic snapshots"
    ws.merge_cells("C1:D1")
    _set_link(
        ws, "C1", "Historical snapshots", f"{qsheet(ws.title)}!A{COMPARISON_ROW}", "Open the reference comparison"
    )
    ws.row_dimensions[COMPARISON_ROW].height = 22
    _merge_write(
        ws, COMPARISON_ROW, 1, COMPARISON_ROW, 7, title, font=FONT_RPT_SEC, fill=FILL_RPT_BAND, border=BDR_RPT_SUB
    )
    reg.register_section(ws.title, title, COMPARISON_ROW)

    write_cell(ws, 66, 1, "Reference ID (editable)", bold=True)
    write_cell(ws, 66, 2, 1, is_input=True, bold=True, align=ALIGN_CENTER, border=BORDER_GRID)
    choices = "   |   ".join(f"{index}  {snapshot.name}" for index, snapshot in enumerate(SNAPSHOTS, 1))
    _merge_write(ws, 66, 3, 66, 7, choices, font=FONT_NAV_NOTE, align=ALIGN_WRAP_LEFT)
    reg.register_cell(
        "sensitivities",
        "reference_id",
        ws.title,
        "B",
        66,
        editable=True,
        rule=ValidationRule("whole", "between", "1", str(len(SNAPSHOTS)), "Enter a reference ID from 1 to 3."),
    )

    write_cell(ws, 67, 1, "Live active case", bold=True)
    _merge_write(ws, 67, 2, 67, 5, "=$A$2", font=FONT_RPT_VAL, align=ALIGN_WRAP_LEFT)
    ws.merge_cells("F67:G67")
    _set_link(ws, "F67", "Edit active case", "'Inputs'!C4", "Open the active deal and stress controls")
    write_cell(ws, 68, 1, "Fixed reference snapshot", bold=True)
    snapshot_names = tuple(snapshot.name for snapshot in SNAPSHOTS)
    name = "=" + _selector_caption(SELECTOR, snapshot_names, INVALID_REFERENCE)
    _merge_write(ws, 68, 2, 68, 5, name, font=FONT_RPT_LABEL_B, fill=FILL_ZEBRA)
    ws.merge_cells("F68:G68")
    _set_link(ws, "F68", "Review Summary", "'Summary'!B1", "Return to the review and print workflow")
    reg.register_cell("sensitivities", "reference_name", ws.title, "B", 68)

    ws.row_dimensions[69].height = 22
    headers = ("Metric", "Unit", "Live", "Reference", "Change", "Change unit")
    for col, label in enumerate(headers, 1):
        write_cell(
            ws,
            69,
            col,
            label,
            align=ALIGN_LEFT if col == 1 else ALIGN_CENTER,
            font=FONT_RPT_THEAD,
            fill=FILL_RPT_HEAD,
            border=BORDER_HDR,
        )

    metrics = (
        ("lev_irr", "Levered sponsor equity IRR", "%", FMT_PCT_2, "pp", 100, 2),
        ("sponsor_equity", "Sponsor common equity invested", "$M", "$#,##0.0", "$M", 1, 1),
        ("peak_debt", "Peak debt (Q1–Q40)", "$M", "$#,##0.0", "$M", 1, 1),
        ("avg_dscr", "Required DSCR (Years 3–6)", "x", FMT_MULT, "x", 1, 2),
    )
    for index, (key, label, unit, fmt, change_unit, scale, digits) in enumerate(metrics):
        row = 70 + index
        ws.row_dimensions[row].height = 20
        active = reg.cell("summary", key)
        reference = _snapshot_choice(str(snapshot.metrics[index]) for snapshot in SNAPSHOTS)
        change = f'=IF(AND(ISNUMBER(C{row}),ISNUMBER(D{row})),ROUND((C{row}-D{row})*{scale},{digits}),"N/A")'
        if key == "avg_dscr" and ("debt", "dscr_start_year") in reg.cells:
            first = reg.cell("debt", "dscr_start_year").abs_ref
            last = reg.cell("debt", "dscr_end_year").abs_ref
            valid = reg.cell("debt", "dscr_valid").abs_ref
            label = f'=IF({valid}=1,"DSCR Y"&{first}&"–"&{last}&" vs Y3–6","DSCR · Check years")'
            change = f'=IF(AND({first}=3,{last}=6),{change[1:]},"N/A")'
        change_number = "#,##0." + "0" * digits
        change_format = f"+{change_number};-{change_number};{change_number}"
        write_cell(ws, row, 1, label, bold=True, border=BORDER_GRID)
        write_cell(ws, row, 2, unit, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, row, 3, f"={active.abs_ref}", num_fmt=fmt, border=BORDER_GRID)
        write_cell(ws, row, 4, reference, num_fmt=fmt, fill=FILL_ZEBRA, border=BORDER_GRID)
        write_cell(ws, row, 5, change, num_fmt=change_format, border=BORDER_GRID)
        write_cell(ws, row, 6, change_unit, align=ALIGN_CENTER, border=BORDER_GRID)
        for column, name in (("C", "active"), ("D", "reference"), ("E", "change")):
            reg.register_cell("sensitivities", f"{name}_{key}", ws.title, column, row)

    for row, height in ((66, 22), (67, 32), (68, 20), (74, 28), (75, 8), (76, 34), (77, 18), (78, 18), (79, 18)):
        ws.row_dimensions[row].height = height
    _merge_write(
        ws,
        74,
        1,
        74,
        7,
        "Change uses unrounded live minus reference. pp means percentage points. N/A means unavailable or different covenant years.",
        font=FONT_NAV_NOTE,
        align=ALIGN_WRAP_LEFT,
    )
    source_rows = (
        (
            76,
            "Synthetic snapshot assumptions",
            _snapshot_choice('"' + snapshot.assumptions + '"' for snapshot in SNAPSHOTS),
        ),
        (77, "Snapshot date", SNAPSHOT_DATE),
        (78, "Source revision", SOURCE_REVISION),
        (79, "Source workbook SHA-256", SOURCE_DIGEST),
    )
    for row, label, value in source_rows:
        write_cell(ws, row, 1, label, bold=True)
        _merge_write(ws, row, 2, row, 7, value, font=FONT_RPT_VAL, align=ALIGN_WRAP_LEFT)
