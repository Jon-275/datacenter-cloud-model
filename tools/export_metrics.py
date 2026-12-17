"""Serialize analytical bindings as hidden, workbook-scoped Excel names."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from openpyxl.utils.cell import coordinate_from_string
from openpyxl.workbook.defined_name import DefinedName

from contracts import CellRef, ContractValidationError, ExportMetric, WorkbookRegistry

PREFIX = "DCM."
INDEX = "DCM.index_v1"
LEGACY_SHA256 = "afd0a38ab93c1105ea840c58e243756c5b0016c83bd8f7045e4f989913c6bb03"


def _fingerprint(names: dict[str, DefinedName]) -> str:
    """Detect accidental edits, deletions or swaps of bindings, independently of model values."""
    records = [(name, names[name].attr_text, names[name].comment) for name in sorted(names)]
    return hashlib.sha256(json.dumps(records).encode()).hexdigest()


def save_metrics(wb: Any, reg: WorkbookRegistry) -> None:
    """Preserve the exact compiler bindings before workbook layout and cache injection."""
    names = {}
    for key, metric in sorted(reg.metrics.items()):
        ref = metric.ref
        if wb[ref.sheet][ref.coord].value is None:
            raise ContractValidationError(f"Missing source for {key} at {ref.abs_ref}")
        metadata = json.dumps([metric.unit, metric.period, metric.aggregation], ensure_ascii=False)
        name = PREFIX + key
        names[name] = DefinedName(name, attr_text=ref.abs_ref, hidden=True, comment=metadata)
    if not names or any(name.startswith(PREFIX) for name in wb.defined_names):
        raise ContractValidationError("Missing or duplicated workbook metric index")
    wb.defined_names.update(names)
    wb.defined_names.add(DefinedName(INDEX, attr_text=f'"{_fingerprint(names)}"', hidden=True))


def load_metrics(wb: Any, workbook_sha256: str = "") -> dict[str, ExportMetric]:
    """Reject absent or altered metric names before taking any values from a current build."""
    if workbook_sha256 == LEGACY_SHA256:
        # Only this immutable release predates embedded names. Never infer bindings from captions.
        frozen = json.loads(Path(__file__).with_name("export_metrics_v040.json").read_text(encoding="utf-8"))
        result = {}
        for name, (sheet, coord, unit, period, aggregation) in frozen.items():
            col, row = coordinate_from_string(coord)
            result[name] = ExportMetric(CellRef(sheet, col, row), unit, period, aggregation)
        return result
    names = {key: value for key, value in wb.defined_names.items() if key.startswith(PREFIX)}
    check = names.pop(INDEX, None)
    if check is None or not names or check.attr_text != f'"{_fingerprint(names)}"':
        raise ContractValidationError("Missing or changed workbook metric bindings")
    reg = WorkbookRegistry()
    for name, binding in names.items():
        namespace, key = name.removeprefix(PREFIX).split(".", 1)
        [(sheet, address)] = binding.destinations
        col, row = coordinate_from_string(address)
        unit, period, aggregation = json.loads(binding.comment)
        ref = CellRef(sheet, col, row)
        if sheet not in wb.sheetnames or binding.attr_text != ref.abs_ref:
            raise ContractValidationError(f"Invalid export metric source {name}")
        reg.register_metric(namespace, key, ref, unit, period, aggregation)
    return reg.metrics


def bind_model_metrics(wb: Any, reg: WorkbookRegistry, unit_start: int) -> None:
    """Select the exact source period on each published schedule, independent of report wording."""
    from openpyxl.utils.cell import get_column_letter

    from xl_styles import COL_TOTAL, fy_col, q_col

    for (namespace, key), ref in reg.cells.items():
        if namespace == "inputs" and key != "preset_status":
            unit = {"active_deal_id": "Deal ID", "scenario_id": "Scenario ID"}.get(
                key, wb[ref.sheet].cell(ref.row, 2).value
            )
            reg.register_metric(namespace, key, ref, unit, "case", "input")

    def schedule(namespace: str, key: str, col: str, unit: str, period: str, aggregation: str) -> None:
        """Use the schedule's own row registry and the selected horizon's column."""
        sheet, row = reg.rows[namespace, key]
        reg.register_metric(namespace, key, CellRef(sheet, col, row), unit, period, aggregation)

    for key, unit in (
        ("active_it_mw", "MW"),
        ("utility_mw", "MW"),
        ("compute_racks", "racks"),
        ("billable_chips", "chips"),
    ):
        schedule("cap", key, q_col(12), unit, "Q12", "end")
    for key in ("rev", "gaap_gp", "burd_gp", "site_noi", "adj_ebitda", "affo"):
        schedule("fin", key, fy_col(3), "$M", "FY3", "sum")
    for namespace, keys in (
        ("capex", ("tot_fac_capex", "it_g1_add", "it_g2_add")),
        ("rev", ("prepay_in",)),
        ("debt", ("prop_draw", "ddtl_draw", "pref_draw", "fees_paid")),
        ("fin", ("eq_issued",)),
    ):
        for key in keys:
            schedule(namespace, key, get_column_letter(COL_TOTAL), "$M", "10Y", "sum")
    for namespace, key in (("debt", "tot_debt_end"), ("rev", "rpo_end")):
        schedule(namespace, key, q_col(1), "$M", "Q1:Q40", "max")

    for namespace, keys, unit, period, aggregation in (
        ("val", ("unlev_irr", "lev_irr"), "%", "10Y", "annualized IRR"),
        ("val", ("unlev_npv", "lev_npv"), "$M", "10Y", "NPV"),
        ("val", ("unlev_moic", "lev_moic"), "x", "10Y", "ratio"),
        ("val", ("yield_on_cost",), "%", "stabilized", "ratio"),
        ("val", ("lev_payback_yrs",), "years", "10Y", "payback"),
        ("specs", ("eff_pue",), "x", "case", "ratio"),
        ("unit", ("active_tco_hr", "active_price_hr"), "$/chip-hour", "case", "ratio"),
        ("unit", ("active_tco_mtok",), "$/1M tokens", "case", "ratio"),
        ("unit", ("joules_per_tok",), "J/token", "case", "ratio"),
        (
            "checks",
            ("chk_08_status", "chk_09_status", "chk_10_status", "debt_yield_status", "master_status"),
            "status",
            "case",
            "test",
        ),
        ("checks", ("chk_10_val",), "x", "covenant", "ratio of sums"),
        ("checks", ("debt_yield_val",), "%", "Q12", "ratio"),
        ("summary", ("required_dscr",), "x", "covenant", "ratio of sums"),
        ("summary", ("advisory_yield",), "%", "Q12", "ratio"),
        ("summary", ("cash_reserve",), "$M", "10Y", "sum"),
        ("debt", ("dscr_start_year", "dscr_end_year"), "year", "covenant", "input"),
        ("debt", ("dscr_low",), "x", "covenant", "min"),
        ("debt", ("dscr_low_q",), "quarter", "covenant", "argmin"),
        ("debt", ("dscr_excluded",), "quarters", "covenant", "count"),
    ):
        for key in keys:
            reg.register_metric(namespace, key, reg.cell(namespace, key), unit, period, aggregation)

    # Each SKU series begins on the first registered row of the comparison table.
    for key, col, unit in (
        ("id", "A", "SKU"),
        ("pue", "D", "x"),
        ("it", "E", "MW"),
        ("racks", "F", "racks"),
        ("space", "G", "sq ft"),
        ("chips", "H", "chips"),
        ("cost", "I", "$M"),
        ("tco", "M", "$/chip-hour"),
        ("rate", "N", "$/chip-hour"),
        ("throughput", "O", "M tokens/s"),
        ("token_cost", "P", "$/1M tokens"),
    ):
        reg.register_metric("sku", key, CellRef("Unit Economics", col, unit_start), unit, "case", "by SKU")


def verify_metric_caches(wb: Any, metrics: dict[str, ExportMetric], evaluated: dict[tuple[str, str], Any]) -> None:
    """Reconcile every point in each exported range before applying scenario mutations."""
    from openpyxl.utils.cell import column_index_from_string

    from report_spec import SKU_LABELS

    for key, metric in metrics.items():
        rows, cols = 1, 1
        if metric.aggregation == "by SKU":
            rows = len(SKU_LABELS)
        elif metric.aggregation == "series":
            cols = 10 if metric.period == "FY1:FY10" else len(SKU_LABELS)
        elif metric.period == "Q1:Q40":
            cols = 40
        ref = metric.ref
        first = column_index_from_string(ref.col)
        for offset in range(rows):
            for col in range(first, first + cols):
                cell = wb[ref.sheet].cell(ref.row + offset, col)
                expected = evaluated[ref.sheet, cell.coordinate]
                actual = cell.value
                if actual == expected or (actual is None and expected == ""):
                    continue
                if (
                    isinstance(actual, (float, int))
                    and isinstance(expected, (float, int))
                    and abs(actual - expected) < 1e-6
                ):
                    continue
                raise ContractValidationError(f"Stale cache for {key} at {ref.sheet}!{cell.coordinate}")
