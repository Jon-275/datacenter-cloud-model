"""Validate a campus request and build private cases from the released workbook."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any
from zipfile import ZipFile

from lxml import etree as ET
from openpyxl import load_workbook

from check_workbook_privacy import _worksheet_parts, audit_workbook_privacy
from excel_eval import MAIN_NS, evaluate_and_inject_cached_values, write_deterministic_zip
from export_metrics import load_metrics, verify_metric_caches
from model_data import DEAL_KEYS, deal_field, resolve_inputs
from model_input_rules import MODEL_INPUT_RULES, validate_model_input
from release_manifest import WORKBOOK, require_digest

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "workbook" / Path(WORKBOOK).name
VERSION = "v0.7.0"
DIGEST = "5d3b1b6e4ca8bcd100645c4af4eda149fc37937f0af080eb7ad7d1ce5f7f4daa"
Record = dict[str, Any]
SELECTORS = ("active_deal_id", "scenario_id")


def require(ok: object, message: str) -> None:
    """Keep all request checks active under optimized Python."""
    if not ok:
        raise ValueError(message)


def unique(pairs: list[tuple[str, Any]]) -> Record:
    """Refuse silent last-key-wins edits, including nested driver changes."""
    require(len(dict(pairs)) == len(pairs), "Duplicate field in request")
    return dict(pairs)


def shape(row: Record, required: str, optional: str = "") -> None:
    """Reject typos and missing fields before making a case."""
    keys = set(required.split())
    require(
        isinstance(row, dict) and keys <= row.keys() <= keys | set(optional.split()),
        f"Expected {required}. Optional fields {optional or 'none'}.",
    )


def text(value: str) -> str:
    """Require non-empty single-line labels and source locators."""
    require(
        isinstance(value, str) and value.strip() and value.isprintable() and len(value) <= 600,
        "Use a non-empty single line of at most 600 characters",
    )
    return value.strip()


def number(value: Any) -> float:
    """Prevent boolean coercion and non-finite inputs."""
    require(type(value) in (int, float) and abs(value) <= 1e100, "Expected a finite number")
    return float(value)


def normalize(value: float, unit: str, target: str) -> float:
    """Apply only explicit, dimensionally compatible conversions."""
    value = number(value)
    unit = text(unit).replace(" ", "")
    target = target.replace(" ", "")
    if target.startswith("%"):
        require(unit in ("%", target, "fraction"), "Use % for percentage points or fraction for a decimal share")
        return value if unit == "fraction" else value / 100
    if unit == target:
        return value
    factors = {
        ("$/kWh", "$/MWh"): 1000,
        ("$/kW-yr", "$/kW-mo"): 1 / 12,
        ("$/MW-yr", "$M/MW-yr"): 1e-6,
        ("$/MW", "$M/MW"): 1e-6,
        ("$", "$M"): 1e-6,
    }
    require((unit, target) in factors, f"Expected {target} or a supported conversion")
    return value * factors[unit, target]


def study_date(value: str) -> date:
    """Reject invalid dates without echoing private text to the terminal."""
    try:
        parsed = date.fromisoformat(text(value))
        require(value == parsed.isoformat(), "Use YYYY-MM-DD")
        return parsed
    except ValueError:
        raise ValueError("Use a valid date in YYYY-MM-DD format") from None


def parse(raw: bytes) -> Record:
    """Parse a versioned, local JSON brief without evaluating expressions."""
    request = json.loads(raw, object_pairs_hook=unique, parse_constant=number)
    shape(request, "version name as_of deal", "terms benchmarks scenarios required hurdles years")
    require(request["version"] == VERSION, "Use the v0.7.0 request format")
    text(request["name"])
    study_date(request["as_of"])
    validate_model_input("active_deal_id", request["deal"])
    for field in ("benchmarks", "scenarios", "required"):
        require(isinstance(request.get(field, []), list), f"{field} must be a list")
    criteria = request.get("hurdles", {})
    shape(criteria, "", "equity_irr dscr")
    for key, value in criteria.items():
        require(number(value) > 0 if key == "dscr" else number(value) > -1, "Invalid decision threshold")
    return request


def evidence(term: Record, as_of: date) -> int:
    """Check each source and return its age at the analysis date."""
    text(term["source"])
    require(
        term["kind"] in ("sample", "estimate", "quoted", "contract", "published"), "Missing or invalid evidence kind"
    )
    days = (as_of - study_date(term["date"])).days
    require(days >= 0, "Evidence postdates the study")
    return days


class Release:
    """Resolve inputs and reporting cells against the immutable versioned template."""

    def __init__(self) -> None:
        """Bind the exact workbook before reading any formulas or names."""
        # Pin the model independently of Pages, which may still serve the previous version.
        require_digest(ORIGINAL, DIGEST)
        book = load_workbook(ORIGINAL, read_only=True)
        self.metrics = load_metrics(book)
        self.sheet = list(book["Inputs"].iter_rows())
        book.close()

    def fields(self, deal: int) -> Record:
        """Expose registered, editable per-deal source cells in workbook order."""
        deal = int(validate_model_input("active_deal_id", deal))
        fields = {}
        for name, metric in sorted(self.metrics.items(), key=lambda item: item[1].ref.row):
            key = name.removeprefix("inputs.")
            if not name.startswith("inputs.") or key not in MODEL_INPUT_RULES or key in SELECTORS:
                continue
            row = self.sheet[metric.ref.row - 1]
            field = deal_field(key, row[0].value, metric.unit, metric.ref.row)
            cell = row[deal + 3]
            require(
                cell.coordinate == field.source(deal)
                and cell.value == field.defaults[deal - 1]
                and row[1].value == field.unit,
                f"Wrong binding for {key}",
            )
            require(cell.data_type == "n" and cell.protection.locked is False, f"Invalid source for {key}")
            fields[key] = dict(
                label=row[0].value,
                cell=cell.coordinate,
                unit=metric.unit,
                default=cell.value,
                modes=list(field.modes),
                scope=field.scope,
                review_modes=list(field.review_modes),
                rule="Enter a positive chip-hour rate or omit for catalog pricing."
                if key == "commit_rate_override_hr"
                else field.rule.error_msg,
            )
        require(fields.keys() == DEAL_KEYS, "Incomplete input dictionary")
        return fields

    def prepare(self, request: Record) -> Record:
        """Validate all cases before writing. Never inherit another stress case's edits."""
        deal = int(request["deal"])
        fields = self.fields(deal)
        as_of = study_date(request["as_of"])
        required = request.get("required", [])
        require(
            all(isinstance(k, str) and k in fields for k in required) and len(set(required)) == len(required),
            "Unknown or duplicate required input",
        )
        window = request.get("years", [3, 6])
        require(
            isinstance(window, list)
            and len(window) == 2
            and all(type(y) is int for y in window)
            and 1 <= window[0] <= window[1] <= 10,
            "Expected a covenant window within years 1 to 10",
        )
        base = request.get("terms", {})
        require(isinstance(base, dict), "Expected terms keyed by field name")
        cases = []
        for scenario in [dict(name="Base", stress=1), *request.get("scenarios", [])]:
            shape(scenario, "name stress", "terms")
            name = text(scenario["name"])
            require(all(c["name"].casefold() != name.casefold() for c in cases), "Duplicate case name")
            edits = scenario.get("terms", {})
            require(isinstance(edits, dict), "Expected scenario terms keyed by field name")
            stress = int(validate_model_input("scenario_id", scenario["stress"]))
            overrides = {"scenario_id": stress}
            changes = {}
            for key, term in (base | edits).items():
                require(key in fields, "Unknown, calculated or reserved input. See fields.")
                shape(term, "value unit source date kind")
                field = fields[key]
                value = normalize(term["value"], term["unit"], field["unit"])
                if key == "commit_rate_override_hr":
                    require(value > 0, "Enter a positive chip-hour rate. Omit the override to use catalog pricing.")
                overrides[key] = validate_model_input(key, value)
                changes[key] = dict(**term, age=evidence(term, as_of), normalized=overrides[key], scenario=key in edits)
            inputs = resolve_inputs(overrides, deal_id=deal)
            mode = inputs["operating_mode"]
            for key in changes.keys() | set(required):
                require(mode in fields[key]["modes"], f"{key} is inactive in mode {mode}")
            cases.append(
                dict(
                    name=name,
                    stress=stress,
                    terms=changes,
                    inputs=inputs,
                    missing=[k for k in required if k not in changes or changes[k]["kind"] in ("sample", "estimate")],
                )
            )
        comparisons = []
        for quote in request.get("benchmarks", []):
            shape(quote, "key low high unit source date kind scope comparable")
            key = text(quote["key"])
            text(quote["scope"])
            require(
                key in fields and cases[0]["inputs"]["operating_mode"] in fields[key]["modes"],
                "Unknown or inactive benchmark",
            )
            require(type(quote["comparable"]) is bool, "State whether the benchmark is comparable")
            unit = fields[key]["unit"]
            low, high = (normalize(quote[k], quote["unit"], unit) for k in ("low", "high"))
            require(low <= high, "Reversed benchmark interval")
            if quote["comparable"]:
                for bound in (low, high):
                    validate_model_input(key, bound)
            comparisons.append(quote | dict(key=key, low=low, high=high, unit=unit, age=evidence(quote, as_of)))
        return dict(fields=fields, years=window, cases=cases, benchmarks=comparisons)

    def write(self, target: Path, case: Record, plan: Record) -> dict[tuple[str, str], Any]:
        """Patch only approved numeric literals and recalculate all saved formula results."""
        changes = {("Inputs", plan["fields"][key]["cell"]): term["normalized"] for key, term in case["terms"].items()}
        for name, value in zip(
            ("inputs.active_deal_id", "inputs.scenario_id", "debt.dscr_start_year", "debt.dscr_end_year"),
            (case["inputs"]["active_deal_id"], case["stress"], *plan["years"]),
            strict=True,
        ):
            ref = self.metrics[name].ref
            changes[ref.sheet, ref.coord] = value
        require_digest(ORIGINAL, DIGEST)
        with ZipFile(ORIGINAL) as z:
            parts = {key: z.read(key) for key in z.namelist()}
        parser = ET.XMLParser(resolve_entities=False, load_dtd=False, no_network=True)
        sheets = _worksheet_parts(
            ET.fromstring(parts["xl/workbook.xml"], parser), ET.fromstring(parts["xl/_rels/workbook.xml.rels"], parser)
        )
        todo = dict(changes)
        for part, sheet in sheets.items():
            if not any(s == sheet for s, _ in todo):
                continue
            root = ET.fromstring(parts[part], parser)
            for cell in root.iter(MAIN_NS + "c"):
                addr = sheet, cell.get("r")
                if addr in todo:
                    require(
                        cell.find(MAIN_NS + "f") is None and cell.get("t", "n") == "n", "Refusing to replace a formula"
                    )
                    cell.find(MAIN_NS + "v").text = str(todo.pop(addr))
            parts[part] = ET.tostring(root, encoding="UTF-8")
        require(not todo and not target.exists(), "Incomplete mappings or occupied destination")
        write_deterministic_zip(target, parts)
        values = evaluate_and_inject_cached_values(target)
        audit_workbook_privacy(target, enforce_synthetic_inputs=False)
        book = load_workbook(target, data_only=True)
        try:
            verify_metric_caches(book, self.metrics, values)
            for (sheet, addr), value in changes.items():
                require(book[sheet][addr].value == value, "Source edit failed to persist")
        finally:
            book.close()
        return values
