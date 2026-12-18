"""Emit schema-valid OOXML <dataValidations> from WorkbookRegistry editable ranges."""

from __future__ import annotations

from collections import OrderedDict
from lxml import etree as ET
from openpyxl.utils.cell import get_column_letter, range_boundaries

from contracts import ValidationRule, WorkbookRegistry


MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
ERROR_TITLE = "Check this input"

_VALID_KINDS = frozenset({"whole", "decimal", "list", "custom", "textLength", "date", "time"})

_AFTER_DATA_VALIDATIONS = (
    "hyperlinks",
    "printOptions",
    "pageMargins",
    "pageSetup",
    "headerFooter",
    "rowBreaks",
    "colBreaks",
    "customProperties",
    "cellWatches",
    "ignoredErrors",
    "smartTags",
    "drawing",
    "legacyDrawing",
    "legacyDrawingHF",
    "drawingHF",
    "picture",
    "oleObjects",
    "controls",
    "webPublishItems",
    "tableParts",
    "extLst",
)


def expand_sqref(sqref: str) -> list[str]:
    """Expand a space-separated Excel sqref string into individual cell coordinates."""
    coords: list[str] = []
    for part in sqref.split():
        c1, r1, c2, r2 = range_boundaries(part)
        if c1 is None or r1 is None or c2 is None or r2 is None:
            raise ValueError(f"Expected bounded cell range in sqref, got {part!r}")
        for row in range(r1, r2 + 1):
            for col in range(c1, c2 + 1):
                coords.append(f"{get_column_letter(col)}{row}")
    return coords


def _normalize_formula(expr: str, *, kind: str, is_first: bool) -> str:
    cleaned = expr.strip()
    if cleaned.startswith("="):
        cleaned = cleaned[1:].strip()
    if (
        is_first
        and kind == "list"
        and not (cleaned.startswith('"') and cleaned.endswith('"'))
        and "!" not in cleaned
        and ":" not in cleaned
        and not cleaned.startswith("$")
    ):
        cleaned = f'"{cleaned}"'
    return cleaned


def apply_validations(sheet_name: str, sroot: ET._Element, reg: WorkbookRegistry) -> int:
    """Emit schema-valid <dataValidations> on sroot for all rules registered on sheet_name."""
    for existing in sroot.findall(MAIN_NS + "dataValidations"):
        sroot.remove(existing)

    cell_rules: dict[str, ValidationRule] = {}
    coalesced: OrderedDict[ValidationRule, list[str]] = OrderedDict()
    custom_entries: list[tuple[str, ValidationRule]] = []

    for sh, sqref, rule in reg.editable_ranges:
        if sh != sheet_name or rule is None:
            continue
        if rule.kind not in _VALID_KINDS:
            raise ValueError(f"Unsupported validation kind {rule.kind!r} on {sheet_name}!{sqref}")
        if not rule.error_msg or not rule.error_msg.strip():
            raise ValueError(f"Validation rule on {sheet_name}!{sqref} requires a plain-English error message")

        kept_parts: list[str] = []
        for part in sqref.split():
            part_coords = expand_sqref(part)
            new_coords: list[str] = []
            for coord in part_coords:
                prev = cell_rules.get(coord)
                if prev is not None:
                    if prev != rule:
                        raise ValueError(f"Conflicting validation rules registered at {sheet_name}!{coord}")
                else:
                    cell_rules[coord] = rule
                    new_coords.append(coord)
            if len(new_coords) == len(part_coords):
                kept_parts.append(part)
            elif new_coords:
                kept_parts.extend(new_coords)

        if not kept_parts:
            continue
        joined = " ".join(kept_parts)
        if rule.kind == "custom":
            custom_entries.append((joined, rule))
        else:
            coalesced.setdefault(rule, []).append(joined)

    ordered_specs: list[tuple[str, ValidationRule]] = [
        (" ".join(parts), rule) for rule, parts in coalesced.items()
    ] + custom_entries

    if not ordered_specs:
        return 0

    validations = ET.Element(MAIN_NS + "dataValidations", count=str(len(ordered_specs)))
    following = next(
        (node for node in sroot if ET.QName(node).localname in _AFTER_DATA_VALIDATIONS),
        None,
    )
    if following is None:
        sroot.append(validations)
    else:
        following.addprevious(validations)

    for sqref_str, rule in ordered_specs:
        attrs: dict[str, str] = {
            "type": rule.kind,
            "allowBlank": "1" if rule.allow_blank else "0",
            "showInputMessage": "1",
            "showErrorMessage": "1",
            "errorStyle": "stop",
            "errorTitle": ERROR_TITLE,
            "error": rule.error_msg.strip(),
        }
        if rule.operator and rule.kind not in ("list", "custom"):
            attrs["operator"] = rule.operator
        if rule.prompt_title:
            attrs["promptTitle"] = rule.prompt_title
        if rule.prompt_msg:
            attrs["prompt"] = rule.prompt_msg
        attrs["sqref"] = sqref_str

        dv = ET.SubElement(validations, MAIN_NS + "dataValidation", **attrs)
        f1 = ET.SubElement(dv, MAIN_NS + "formula1")
        f1.text = _normalize_formula(rule.formula1, kind=rule.kind, is_first=True)
        if rule.formula2 is not None:
            f2 = ET.SubElement(dv, MAIN_NS + "formula2")
            f2.text = _normalize_formula(rule.formula2, kind=rule.kind, is_first=False)

    validations.set("count", str(len(validations)))
    return len(validations)


def _cell_guard_term(ref: str, rule: ValidationRule) -> str | None:
    """Build an exact 0/1 violation indicator expression for a single cell coordinate."""
    f1 = _normalize_formula(rule.formula1, kind=rule.kind, is_first=True)
    f2 = _normalize_formula(rule.formula2, kind=rule.kind, is_first=False) if rule.formula2 is not None else None
    if rule.kind == "list" and f1.startswith('"') and f1.endswith('"'):
        opts = [o.strip() for o in f1[1:-1].split(",") if o.strip()]
        ors = ",".join(f"{ref}={o}" if o.lstrip("-").replace(".", "", 1).isdigit() else f'{ref}="{o}"' for o in opts)
        cond = f"OR({ors})"
        if "0" in opts:
            cond = f"AND(NOT(ISBLANK({ref})),{cond})"
    elif rule.kind == "textLength" and rule.operator == "between" and f2 is not None:
        cond = f"AND(ISTEXT({ref}),LEN(TRIM({ref}))>={f1},LEN({ref})<={f2})"
    elif rule.kind in ("whole", "decimal", "date"):
        parts = [f"ISNUMBER({ref})"]
        if rule.kind in ("whole", "date"):
            parts.append(f"{ref}=INT({ref})")
        op = rule.operator or "between"
        if op == "between":
            if f2 is None:
                raise ValueError(f"ValidationRule 'between' requires formula2 for {ref}")
            parts.append(f"{ref}>={f1}")
            parts.append(f"{ref}<={f2}")
        elif op == "notBetween":
            if f2 is None:
                raise ValueError(f"ValidationRule 'notBetween' requires formula2 for {ref}")
            parts.append(f"OR({ref}<{f1},{ref}>{f2})")
        elif op == "equal":
            parts.append(f"{ref}={f1}")
        elif op == "notEqual":
            parts.append(f"{ref}<>{f1}")
        elif op == "greaterThan":
            parts.append(f"{ref}>{f1}")
        elif op == "greaterThanOrEqual":
            parts.append(f"{ref}>={f1}")
        elif op == "lessThan":
            parts.append(f"{ref}<{f1}")
        elif op == "lessThanOrEqual":
            parts.append(f"{ref}<={f1}")
        else:
            raise ValueError(f"Unsupported numeric validation operator {op!r} for {ref}")
        cond = f"AND({','.join(parts)})"
    else:
        return None
    if rule.allow_blank:
        cond = f"OR(ISBLANK({ref}),{cond})"
    return f"IF(IFERROR({cond},FALSE()),0,1)"


def _collect_sheet_guard_terms(
    reg: WorkbookRegistry,
    sheet_name: str,
    *,
    include_inputs_active_col: bool = False,
) -> list[str]:
    """Collect compact Excel violation-count terms covering 100% of editable_ranges on sheet_name."""
    escaped = sheet_name.replace("'", "''")
    prefix = f"'{escaped}'!"
    terms: list[str] = []
    seen: set[str] = set()
    active_col_rules: list[tuple[str, ValidationRule]] = []

    evidence_counted = False
    for sh, sqref, rule in reg.editable_ranges:
        if sh != sheet_name or rule is None:
            continue
        if rule.evidence:
            # Evidence uses row-level checks. Column C here is the live term, not another editable source.
            if not evidence_counted:
                terms.append(reg.cell("review", "invalid_metadata").abs_ref)
                evidence_counted = True
            continue
        for part in sqref.split():
            part_coords = expand_sqref(part)
            unseen = [c for c in part_coords if c not in seen]
            if not unseen:
                continue
            for c in unseen:
                seen.add(c)

            if include_inputs_active_col and sheet_name == "Inputs":
                c1, r1, _c2, r2 = range_boundaries(part)
                if c1 is not None and r1 is not None and r2 is not None and c1 >= 5 and r1 == r2:
                    c_coord = f"C{r1}"
                    if c_coord not in seen:
                        active_col_rules.append((c_coord, rule))

            if (
                len(unseen) == len(part_coords)
                and len(part_coords) > 1
                and rule.kind == "decimal"
                and not rule.allow_blank
            ):
                rng = f"{prefix}{part}"
                n = len(part_coords)
                f1 = _normalize_formula(rule.formula1, kind=rule.kind, is_first=True)
                f2 = (
                    _normalize_formula(rule.formula2, kind=rule.kind, is_first=False)
                    if rule.formula2 is not None
                    else None
                )
                op = rule.operator or "between"
                if op == "between" and f2 is not None:
                    terms.append(f'IFERROR({n}-COUNT({rng})+COUNTIF({rng},"<"&({f1}))+COUNTIF({rng},">"&({f2})),{n})')
                    continue
                if op == "greaterThanOrEqual":
                    terms.append(f'IFERROR({n}-COUNTIF({rng},">="&({f1})),{n})')
                    continue
                if op == "greaterThan":
                    terms.append(f'IFERROR({n}-COUNTIF({rng},">"&({f1})),{n})')
                    continue
                if op == "lessThanOrEqual":
                    terms.append(f'IFERROR({n}-COUNTIF({rng},"<="&({f1})),{n})')
                    continue
                if op == "lessThan":
                    terms.append(f'IFERROR({n}-COUNTIF({rng},"<"&({f1})),{n})')
                    continue

            for coord in unseen:
                term = _cell_guard_term(f"{prefix}{coord}", rule)
                if term is not None:
                    terms.append(term)

    if include_inputs_active_col and sheet_name == "Inputs":
        for c_coord, rule in active_col_rules:
            if c_coord in seen:
                continue
            seen.add(c_coord)
            term = _cell_guard_term(f"{prefix}{c_coord}", rule)
            if term is not None:
                terms.append(term)

    return terms


def build_checks_guard_formula(reg: WorkbookRegistry, sheet_name: str = "Inputs") -> str:
    """Build an Excel formula counting cells on sheet_name that violate their ValidationRule."""
    terms = _collect_sheet_guard_terms(reg, sheet_name, include_inputs_active_col=False)
    if not terms:
        return "=0"
    return "=" + "+".join(terms)


def build_checks_guard_chunks(
    reg: WorkbookRegistry,
    *,
    sheet_names: tuple[str, ...] | None = None,
    include_inputs_active_col: bool = True,
    max_len: int = 1600,
) -> list[tuple[str, str]]:
    """Pack 100% of WorkbookRegistry.editable_ranges guard terms into <=max_len sub-check formulas."""
    if sheet_names is None:
        ordered_sheets: list[str] = []
        for sh, _sq, rule in reg.editable_ranges:
            if rule is not None and sh not in ordered_sheets:
                ordered_sheets.append(sh)
    else:
        ordered_sheets = list(sheet_names)

    chunks: list[tuple[str, str]] = []
    for sh in ordered_sheets:
        terms = _collect_sheet_guard_terms(
            reg,
            sh,
            include_inputs_active_col=(include_inputs_active_col and sh == "Inputs"),
        )
        if not terms:
            continue
        sh_chunks: list[list[str]] = []
        cur: list[str] = []
        cur_len = 1  # leading '='
        for term in terms:
            add_len = len(term) + (1 if cur else 0)
            if cur and cur_len + add_len > max_len:
                sh_chunks.append(cur)
                cur = [term]
                cur_len = 1 + len(term)
            else:
                cur.append(term)
                cur_len += add_len
        if cur:
            sh_chunks.append(cur)

        total_parts = len(sh_chunks)
        for idx, part_terms in enumerate(sh_chunks, start=1):
            lbl = f"{sh} Bounds Guard ({idx}/{total_parts})" if total_parts > 1 else f"{sh} Bounds Guard"
            chunks.append((lbl, "=" + "+".join(part_terms)))

    return chunks
