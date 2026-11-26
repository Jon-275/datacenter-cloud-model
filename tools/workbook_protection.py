"""Passwordless worksheet protection keeping formulas 100% visible while unlocking entry cells."""

from __future__ import annotations

from copy import deepcopy
from lxml import etree as ET
from openpyxl.utils.cell import column_index_from_string, coordinate_from_string, get_column_letter, range_boundaries

from contracts import WorkbookRegistry


MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _ensure_protection_node(xf: ET._Element, *, locked: str, hidden: str) -> ET._Element:
    prot = xf.find(MAIN_NS + "protection")
    if prot is None:
        prot = ET.Element(MAIN_NS + "protection")
        ext_lst = xf.find(MAIN_NS + "extLst")
        if ext_lst is not None:
            ext_lst.addprevious(prot)
        else:
            xf.append(prot)
    prot.set("locked", locked)
    prot.set("hidden", hidden)
    return prot


class WorksheetProtector:
    """Enforce locked='1' hidden='0' defaults and unlock strictly registered entry cells."""

    def __init__(self, styles_root: ET._Element) -> None:
        self.styles_root = styles_root
        self.xfs = styles_root.find(MAIN_NS + "cellXfs")
        if self.xfs is None or len(self.xfs) == 0:
            raise ValueError("Workbook styles.xml must define at least one cellXfs entry before applying protection.")
        self._variants: dict[str, str] = {}

        cell_style_xfs = styles_root.find(MAIN_NS + "cellStyleXfs")
        if cell_style_xfs is not None:
            for xf in cell_style_xfs.findall(MAIN_NS + "xf"):
                _ensure_protection_node(xf, locked="1", hidden="0")

        for xf in self.xfs.findall(MAIN_NS + "xf"):
            _ensure_protection_node(xf, locked="1", hidden="0")
            xf.set("applyProtection", "1")
        self.xfs.set("count", str(len(self.xfs)))

    def _unlocked_style(self, source_idx: str) -> str:
        if source_idx not in self._variants:
            idx_num = int(source_idx)
            if idx_num < 0 or idx_num >= len(self.xfs):
                raise ValueError(f"Invalid cell style index s={source_idx!r} in worksheet XML")
            cloned = deepcopy(self.xfs[idx_num])
            cloned.set("applyProtection", "1")
            _ensure_protection_node(cloned, locked="0", hidden="0")
            new_idx = str(len(self.xfs))
            self._variants[source_idx] = new_idx
            self.xfs.append(cloned)
            self.xfs.set("count", str(len(self.xfs)))
        return self._variants[source_idx]

    def apply(
        self,
        sheet_name: str,
        sroot: ET._Element,
        reg: WorkbookRegistry | set[str] | None = None,
    ) -> set[str]:
        """Unlock entry cells (including merged entry ranges) and apply passwordless sheetProtection."""
        sheet_data = sroot.find(MAIN_NS + "sheetData")
        if sheet_data is None:
            raise ValueError(f"Worksheet {sheet_name!r} is missing <sheetData>")

        if isinstance(reg, WorkbookRegistry):
            entries = {coord.upper() for coord in reg.entry_cells(sheet_name)}
        elif isinstance(reg, set):
            entries = {coord.upper() for coord in reg}
        else:
            entries = set()

        merge_origin_for_cell: dict[str, str] = {}
        if entries or sroot.find(MAIN_NS + "mergeCells") is not None:
            for merge in sroot.iter(MAIN_NS + "mergeCell"):
                ref_str = merge.get("ref")
                if not ref_str:
                    continue
                c1, r1, c2, r2 = range_boundaries(ref_str)
                if c1 is None or r1 is None or c2 is None or r2 is None:
                    raise ValueError(f"Invalid unbounded mergeCell {sheet_name}!{ref_str}")
                top_left = f"{get_column_letter(c1)}{r1}"
                constituents = {f"{get_column_letter(c)}{r}" for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)}
                if top_left in entries:
                    entries.update(constituents)
                    for member in constituents:
                        merge_origin_for_cell[member] = top_left
                elif entries & constituents:
                    raise ValueError(
                        f"Merged range {sheet_name}!{ref_str} partially overlaps editable cells without unlocking {top_left}"
                    )

        if entries:
            rows_by_num: dict[int, ET._Element] = {
                int(row.get("r")): row for row in sheet_data.findall(MAIN_NS + "row")
            }
            created_row = False

            def _sort_key(addr: str) -> tuple[int, int]:
                col_s, row_n = coordinate_from_string(addr)
                return row_n, column_index_from_string(col_s)

            # Cache styles of existing top-left cells for merged entry ranges
            origin_styles: dict[str, str] = {}
            for origin in set(merge_origin_for_cell.values()):
                _, orig_r = coordinate_from_string(origin)
                orig_row = rows_by_num.get(orig_r)
                if orig_row is not None:
                    orig_c = orig_row.find(f"{MAIN_NS}c[@r='{origin}']")
                    if orig_c is not None:
                        origin_styles[origin] = orig_c.get("s", "0")

            for address in sorted(entries, key=_sort_key):
                col_str, row_num = coordinate_from_string(address)
                col_idx = column_index_from_string(col_str)
                row_el = rows_by_num.get(row_num)
                if row_el is None:
                    row_el = ET.SubElement(sheet_data, MAIN_NS + "row", r=str(row_num))
                    rows_by_num[row_num] = row_el
                    created_row = True

                cell_el = row_el.find(f"{MAIN_NS}c[@r='{address}']")
                if cell_el is None:
                    default_s = origin_styles.get(merge_origin_for_cell.get(address, ""), "0")
                    cell_el = ET.Element(MAIN_NS + "c", r=address)
                    if default_s != "0":
                        cell_el.set("s", default_s)
                    following = next(
                        (
                            other
                            for other in row_el.findall(MAIN_NS + "c")
                            if column_index_from_string(coordinate_from_string(other.get("r"))[0]) > col_idx
                        ),
                        None,
                    )
                    if following is None:
                        row_el.append(cell_el)
                    else:
                        following.addprevious(cell_el)

                if cell_el.find(MAIN_NS + "f") is not None:
                    raise ValueError(f"Formula overlaps an editable cell at {sheet_name}!{address}")

                cell_el.set("s", self._unlocked_style(cell_el.get("s", "0")))

            if created_row:
                sheet_data[:] = sorted(sheet_data, key=lambda r_el: int(r_el.get("r")))

        for prev in sroot.findall(MAIN_NS + "sheetProtection"):
            sroot.remove(prev)

        protection = ET.Element(
            MAIN_NS + "sheetProtection",
            sheet="1",
            objects="1",
            scenarios="1",
            selectLockedCells="0",
            selectUnlockedCells="0",
            autoFilter="0",
            formatRows="0",
            formatColumns="0",
        )
        anchor = sroot.find(MAIN_NS + "sheetCalcPr")
        (sheet_data if anchor is None else anchor).addnext(protection)
        return entries


WorksheetProtection = WorksheetProtector
