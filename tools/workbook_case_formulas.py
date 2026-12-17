"""Project the live single-campus formula dependencies for specific deals or stresses."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

from openpyxl import Workbook
from openpyxl.utils.cell import absolute_coordinate, coordinate_to_tuple, get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from contracts import qsheet
from excel_eval import expand_range, norm_addr, split_sheet_ref, tokenize

CellKey = tuple[str, str]
FIRST_FORMULA_COLUMN = 4


@dataclass(frozen=True)
class CellReference:
    """A single source cell or a rectangular range in a source formula."""

    sheet: str
    first: str
    last: str | None

    def cells(self) -> tuple[CellKey, ...]:
        """List the source addresses in the same rectangle that Excel reads."""
        if self.last is None:
            return ((self.sheet, self.first),)
        return tuple(cell for row in expand_range(self.sheet, self.first, self.last) for cell in row)


def _formula_parts(sheet: str, formula: str) -> tuple[str | CellReference, ...]:
    """Keep operators, functions, and quoted text intact when rebasing references."""
    parts: list[str | CellReference] = []
    for kind, value in tokenize(formula):
        if kind in {"REF", "LOCALREF", "RANGE"}:
            ref_sheet, address = split_sheet_ref(value, sheet)
            first, separator, last = address.partition(":")
            parts.append(CellReference(ref_sheet, norm_addr(first), norm_addr(last) if separator else None))
        else:
            parts.append(value)
    return tuple(parts)


def _source_address(cell: CellKey) -> str:
    """Return an absolute locator for an original workbook cell."""
    return f"{qsheet(cell[0])}!{absolute_coordinate(cell[1])}"


def build_numbered_cases(
    workbook: Workbook,
    destination: Worksheet,
    roots: set[CellKey],
    *,
    selector: CellKey | None,
    start_row: int,
    deal_count: int,
    overrides: list[dict[CellKey, str]] | None = None,
    stress_names: tuple[str, ...] = (),
) -> tuple[dict[CellKey, str], ...]:
    """Write live case-specific dependencies and return locators for the requested outputs."""

    if selector is None and (not overrides or len(stress_names) != deal_count):
        raise ValueError("A stress comparison needs named driver bindings for every case")
    varying = {selector} if selector else set()
    if overrides:
        if len(overrides) != deal_count or any(set(case) != set(overrides[0]) for case in overrides):
            raise ValueError("Each projected campus must override the same sources")
        varying.update(overrides[0])

    @cache
    def parts(cell: CellKey) -> tuple[str | CellReference, ...]:
        """Read formula text from the schedule that owns the calculation."""
        source = workbook[cell[0]][cell[1]]
        return _formula_parts(cell[0], source.value) if source.data_type == "f" else ()

    @cache
    def varies(cell: CellKey) -> bool:
        """Identify source formulas that depend on any of the supplied inputs."""
        return cell in varying or any(
            varies(dependency) for part in parts(cell) if isinstance(part, CellReference) for dependency in part.cells()
        )

    @cache
    def use_projection(reference: CellReference) -> bool:
        """A range with any varying cell must stay intact in the projection."""
        return any(varies(cell) for cell in reference.cells())

    projected: set[CellKey] = set()
    pending = [root for root in roots if varies(root)]
    while pending:
        cell = pending.pop()
        if cell in projected:
            continue
        projected.add(cell)
        if cell not in varying and varies(cell):
            for part in parts(cell):
                if isinstance(part, CellReference) and use_projection(part):
                    pending.extend(part.cells())

    by_sheet: dict[str, list[tuple[int, int, CellKey]]] = {sheet: [] for sheet in workbook.sheetnames}
    for cell in sorted(projected):
        source_row, source_column = coordinate_to_tuple(cell[1])
        by_sheet[cell[0]].append((source_row, source_column, cell))

    title = "9. Trace sized campus calculations" if overrides else "7. Trace numbered deal calculations"
    destination.cell(start_row, 1, "Trace scenario calculations" if stress_names else title)
    destination.cell(start_row + 1, 1, "Live inputs and quarterly schedule formulas. Read-only calculation detail.")
    target_row = start_row + 3
    cases: list[dict[CellKey, str]] = []
    for deal in range(1, deal_count + 1):
        label = f"Slot {deal}" if overrides else f"Deal {deal}"
        destination.cell(target_row, 1, stress_names[deal - 1] if stress_names else label)
        target_row += 1
        positions: dict[CellKey, tuple[int, int]] = {}
        for sheet, coordinates in by_sheet.items():
            if not coordinates:
                continue
            first = min(row for row, _, _ in coordinates)
            last = max(row for row, _, _ in coordinates)
            destination.cell(target_row, 1, sheet)
            offset = target_row + 1 - first
            for row in sorted({row for row, _, _ in coordinates}):
                label = workbook[sheet].cell(row, 1).value
                destination.cell(row + offset, 1, f"Row {row}: {label}" if label is not None else f"Row {row}")
            positions.update(
                (key, (row + offset, column + FIRST_FORMULA_COLUMN - 1)) for row, column, key in coordinates
            )
            target_row += last - first + 3

        def address(cell: CellKey) -> str:
            """Name a projected cell in the current numbered case."""
            row, column = positions[cell]
            return f"${get_column_letter(column)}${row}"

        def reference_text(ref: CellReference) -> str:
            """Rebase both endpoints or leave the entire shared reference in its source sheet."""
            first = (ref.sheet, ref.first)
            if use_projection(ref):
                return f"{address(first)}:{address((ref.sheet, ref.last))}" if ref.last else address(first)
            suffix = f":{absolute_coordinate(ref.last)}" if ref.last else ""
            return f"{_source_address(first)}{suffix}"

        for source_key, (row, column) in positions.items():
            if overrides and source_key in varying:
                destination.cell(row, column, overrides[deal - 1][source_key])
                continue
            if source_key == selector:
                destination.cell(row, column, deal)
                continue
            source = workbook[source_key[0]][source_key[1]]
            if source.value is None:
                continue
            if varies(source_key):
                expression = "=" + "".join(
                    reference_text(part) if isinstance(part, CellReference) else part for part in parts(source_key)
                )
            else:
                expression = f"={_source_address(source_key)}"
            destination.cell(row, column, expression).number_format = source.number_format
        cases.append({cell: address(cell) if varies(cell) else _source_address(cell) for cell in roots})
        target_row += 1
    return tuple(cases)
