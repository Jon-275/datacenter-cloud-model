"""Private, case-specific evidence for the fixed deal inputs on Inputs."""

from typing import Any
from dataclasses import replace
from openpyxl.worksheet.worksheet import Worksheet
from deal_terms import SLOTS
from contracts import DEAL_PRESETS, DealField, ValidationRule, WorkbookRegistry
from model_data import SCENARIOS
from input_validation import _cell_guard_term
from start_here import _set_internal_link
from xl_styles import ALIGN_WRAP_LEFT, FILL_BAND, FILL_COL_HDR, FONT_REPORT_LINK, write_cell

FIRST = 180
TEXT = ValidationRule("textLength", "between", "1", "80", "Use a short document reference or site name.")
KINDS = ValidationRule("list", None, "Sample,Estimate,Quote,Contract,Published", None, "Choose the evidence type.")
DATE = ValidationRule("date", "between", "1", "2958465", "Enter a valid Excel date.")
AMOUNT = ValidationRule("decimal", "between", "-1E100", "1E100", "Enter the reviewed value in the unit shown.")


def _entry(ws: Worksheet, reg: WorkbookRegistry, addr: str, rule: ValidationRule, fmt: str) -> None:
    """Keep the register optional. The review formula independently checks pasted entries."""
    cell = ws[addr]
    write_cell(ws, cell.row, cell.column, None, num_fmt=fmt, is_input=True)
    optional = replace(rule, allow_blank=True, evidence=True)
    reg.add_editable_range(ws.title, addr, optional)
    check = _cell_guard_term(addr, optional)
    if check is None:
        raise ValueError(f"Missing paste check for {addr}")
    count = ws[f"K{cell.row}"]
    count.value = f"{count.value}+{check}" if count.value else f"={check}"


def _record(ws: Worksheet, reg: WorkbookRegistry, row: int, source: str, label: str, field: DealField) -> None:
    """Require a dated source and a literal snapshot. A zero override is not a signed price."""
    fmt = ws[source].number_format
    invalid = _cell_guard_term(source, field.rule)
    if invalid is None:
        raise ValueError(f"Missing evidence validation for {field.key}")
    ws.row_dimensions[row].height = 31
    write_cell(ws, row, 1, label, align=ALIGN_WRAP_LEFT)
    write_cell(ws, row, 2, field.unit, align=ALIGN_WRAP_LEFT)
    write_cell(ws, row, 3, f'=IF({invalid}=0,{source},"Check")', num_fmt=fmt, fill=FILL_BAND)
    _entry(ws, reg, f"D{row}", AMOUNT, fmt)
    _entry(ws, reg, f"E{row}", KINDS, "General")
    _entry(ws, reg, f"F{row}", DATE, "yyyy-mm-dd")
    _entry(ws, reg, f"G{row}", TEXT, "@")
    active = f"C{row}>0," if field.key == "commit_rate_override_hr" else ""
    linked = ",".join(f"_xlfn.ISFORMULA({col}{row})" for col in "DEFG")
    ws[f"H{row}"] = (
        f"=IFERROR(IF(AND(NOT(OR({linked})),{active}ISNUMBER(C{row}),ISNUMBER(D{row}),C{row}=D{row},"
        f'OR(E{row}="Contract",E{row}="Quote",E{row}="Published"),'
        f"ISNUMBER(F{row}),INT(F{row})=F{row},F{row}>0,F{row}<=2958465,"
        f'ISTEXT(G{row}),LEN(TRIM(G{row}))>0,LEN(G{row})<=80),"Confirmed","Open"),"Open")'
    )
    _set_internal_link(ws, f"I{row}", f"Edit {source}", f"'Inputs'!{source}", "Change the original term")


def build_evidence(ws: Worksheet, ref: dict[str, Any], terms: dict[str, str]) -> None:
    """Keep one evidence row per permanent key, deal and stress, including alternate operating modes."""
    reg: WorkbookRegistry = ref["reg"]
    fields: dict[str, DealField] = ref["fields"]
    rows: dict[tuple[int, int, str], int] = {}
    ref["evidence"] = rows
    ws["A178"] = "Site name or location"
    ws.row_dimensions[178].height = 28
    ws["D178"] = (
        """=IF(K4,HYPERLINK("#'Inputs'!"&CHOOSE(K6,"E","F","G","H","I")&"178","Edit "&CHOOSE(K6,"E","F","G","H","I")&"178"),"Check")"""
    )
    ws["D178"].font = FONT_REPORT_LINK
    reg.register_cell("review", "open_terms", ws.title, "C", 176)
    reg.register_cell("review", "invalid_metadata", ws.title, "K", 177)
    for col in "EFGHI":
        _entry(ws, reg, f"{col}178", TEXT, "@")
    ws.merge_cells("A179:I179")
    ws["A179"] = (
        "Copy the value in C into D as a number. Choose the evidence type and enter the document date and reference."
    )
    ws.row_dimensions[179].height = 25
    block = len(terms) + 2
    for deal in DEAL_PRESETS:
        for scenario in SCENARIOS:
            n = (deal.deal_id - 1) * len(SCENARIOS) + scenario.scen_id - 1
            first = FIRST + n * block
            ws.merge_cells(f"A{first}:F{first}")
            write_cell(
                ws, first, 1, f"{deal.short_label}  •  {scenario.name}  |  Source documents", bold=True, fill=FILL_BAND
            )
            _set_internal_link(ws, f"G{first}", "Deal Setup", "'Inputs'!A150", "Return to the active terms")
            ws.row_dimensions[first].height = 25
            ws.row_dimensions[first + 1].height = 31
            for col, header in enumerate(
                ("Term", "Unit", "Live value", "Reviewed", "Type", "As of", "Source", "Evidence", "Input"), 1
            ):
                write_cell(ws, first + 1, col, header, bold=True, fill=FILL_COL_HDR, align=ALIGN_WRAP_LEFT)
            for offset, (key, label) in enumerate(terms.items(), 2):
                row = first + offset
                rows[deal.deal_id, scenario.scen_id, key] = row
                field = fields[key]
                _record(ws, reg, row, field.source(deal.deal_id), label, field)
    ws["K177"] = f"=SUM(K178:K{max(rows.values())})"
    ws["K176"] = f"=IF(AND(K4,K5),{FIRST}+((K6-1)*{len(SCENARIOS)}+K7-1)*{block},0)"
    ws["A176"] = "Evidence for the selected case"
    ws["C176"] = f'=IF(K150,{len(SLOTS)}-COUNTIF(F157:F{156 + len(SLOTS)},"Confirmed"),"Check")'
    ws.merge_cells("D176:F176")
    ws["D176"] = "key terms still open"
    ws.merge_cells("G176:I176")
    ws["G176"] = '=IF(K176,HYPERLINK("#\'Inputs\'!A"&K176,"Edit A"&K176),"Check selection")'
    ws["G176"].font = FONT_REPORT_LINK
    ws.row_dimensions[176].height = 24
    ws["A177"] = "Enter the site name below"
    ws.merge_cells("B177:I177")
    ws["B177"] = "Keep this copy private. Evidence applies only to this deal and scenario. Estimates stay open."
    ws.row_dimensions[177].height = 24


def setup_filter(ws: Worksheet, ref: dict[str, Any], keys: set[str]) -> None:
    """Open the original source matrix on key terms. D6 restores advanced and technical rows."""
    fields: dict[str, DealField] = ref["fields"]
    financing = {
        "base_sofr",
        "propco_spread_bps",
        "propco_amort_qtrs",
        "ddtl_spread_bps",
        "ddtl_amort_qtrs",
        "exit_ebitda_mult",
        "terminal_method",
        "colo_lease_term_qtrs",
    }
    primary = {fields[key].row for key in keys | financing}
    ws.auto_filter.ref = "D6:D117"
    ws.auto_filter.add_filter_column(0, ["Key", "Section"])
    ws["D6"] = "Show"
    ws["D2"] = "Enter terms in the highlighted column.\nUse D6 to show all rows."
    ws.sheet_properties.filterMode = True
    for row in range(7, 118):
        if ws[f"B{row}"].value is None:
            group = "Section"
        elif row in primary:
            group = "Key"
        else:
            group = "Technical" if row < 21 or ws[f"D{row}"].value == "CALC" else "Advanced"
            ws.row_dimensions[row].hidden = True
        ws[f"D{row}"] = group
    for row in primary:
        ws.row_dimensions[row].height = 28
        ws[f"A{row}"].alignment = ALIGN_WRAP_LEFT
    ws.merge_cells("G3:I3")
    ws["G3"] = "10-year forecast  •  FY2027–2036"
