"""Serialize analytical bindings as hidden, workbook-scoped Excel names."""

from __future__ import annotations

import hashlib
import json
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


def load_metrics(wb: Any) -> dict[str, ExportMetric]:
    """Reject absent or altered metric names before taking any values from a current build."""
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
