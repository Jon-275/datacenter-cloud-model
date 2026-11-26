"""Consolidated single-pass OOXML post-save layout, navigation, print, validation, and protection pipeline."""

from __future__ import annotations

from pathlib import Path, PurePosixPath
from posixpath import normpath
from typing import Any
from zipfile import ZipFile

from lxml import etree as ET
from openpyxl.utils.cell import column_index_from_string, coordinate_from_string, get_column_letter, range_boundaries

from contracts import TAB_COLORS, TAB_ORDER, WorkbookRegistry, qsheet
from excel_eval import write_deterministic_zip
import input_validation
from workbook_protection import WorksheetProtector


MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PKG_REL_NS = "{http://schemas.openxmlformats.org/package/2006/relationships}"
EXT_PROPS_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/extended-properties}"
VT_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes}"
CT_NS = "{http://schemas.openxmlformats.org/package/2006/content-types}"

SAFE_XML_PARSER = ET.XMLParser(
    resolve_entities=False,
    load_dtd=False,
    no_network=True,
    huge_tree=False,
)

APPENDIX_IDX: int = TAB_ORDER.index("Appendix")
READER_WORKING_TABS: frozenset[str] = frozenset(TAB_ORDER[: APPENDIX_IDX + 1])
WORKING_NAV_TABS: tuple[str, ...] = (
    "Inputs",
    "Summary",
    "Unit Economics",
    "Chip & Cooling Specs",
    "Sensitivities",
    "Corporate Roll-Up",
)
SCHEDULE_OUTLINE_TABS: frozenset[str] = frozenset(t for t in TAB_ORDER[APPENDIX_IDX + 1 :] if t != "Checks")
POST_APPENDIX_TABS: frozenset[str] = frozenset(TAB_ORDER[APPENDIX_IDX + 1 :])

DEFAULT_SUMMARY_PRINT_AREA = "'Summary'!$B$2:$I$148"
DEFAULT_SUMMARY_BREAKS: tuple[int, ...] = (36, 72, 108)
SUMMARY_ODD_FOOTER = '&L&"Arial,Regular"&9Synthetic 100 MW reference benchmark&R&"Arial,Regular"&9Page &P of &N'

DISCARDED_EXACT_PARTS: frozenset[str] = frozenset(
    {
        "xl/calcChain.xml",
        "docProps/custom.xml",
    }
)
DISCARDED_PREFIXES: tuple[str, ...] = (
    "xl/printerSettings/",
    "docMetadata/",
)

_REVISION_NAMESPACES = (
    "http://schemas.microsoft.com/office/spreadsheetml/2014/revision",
    "http://schemas.microsoft.com/office/spreadsheetml/2015/revision2",
    "http://schemas.microsoft.com/office/spreadsheetml/2016/revision3",
)

CT_SHEETPR_ORDER: tuple[str, ...] = (
    "tabColor",
    "outlinePr",
    "pageSetUpPr",
)

CT_SHEETVIEW_ORDER: tuple[str, ...] = (
    "pane",
    "selection",
    "pivotSelection",
    "extLst",
)

CT_WORKBOOK_ORDER: tuple[str, ...] = (
    "fileVersion",
    "fileSharing",
    "workbookPr",
    "workbookProtection",
    "bookViews",
    "sheets",
    "functionGroups",
    "externalReferences",
    "definedNames",
    "calcPr",
    "oleSize",
    "customWorkbookViews",
    "pivotCaches",
    "smartTagPr",
    "smartTagTypes",
    "webPublishing",
    "fileRecoveryPr",
    "webPublishObjects",
    "extLst",
)

CT_WORKSHEET_ORDER: tuple[str, ...] = (
    "sheetPr",
    "dimension",
    "sheetViews",
    "sheetFormatPr",
    "cols",
    "sheetData",
    "sheetCalcPr",
    "sheetProtection",
    "protectedRanges",
    "scenarios",
    "autoFilter",
    "sortState",
    "dataConsolidate",
    "customSheetViews",
    "mergeCells",
    "phoneticPr",
    "conditionalFormatting",
    "dataValidations",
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


def _pack_xml(root: ET._Element) -> bytes:
    return ET.tostring(root, encoding="UTF-8", xml_declaration=True)


def _strip_revision_uids(root: ET._Element) -> None:
    for el in root.iter():
        for ns in _REVISION_NAMESPACES:
            el.attrib.pop(f"{{{ns}}}uid", None)


def _order_children(parent: ET._Element, order: tuple[str, ...]) -> None:
    rank = {name: idx for idx, name in enumerate(order)}
    fallback = len(order)
    indexed = list(enumerate(parent))
    indexed.sort(key=lambda item: (rank.get(ET.QName(item[1]).localname, fallback), item[0]))
    parent[:] = [el for _, el in indexed]


def _install_nav_styles(styles_root: ET._Element) -> dict[str, str]:
    """Add compact navigation header, link, and caption styles to xl/styles.xml."""
    fonts = styles_root.find(MAIN_NS + "fonts")
    fills = styles_root.find(MAIN_NS + "fills")
    xfs = styles_root.find(MAIN_NS + "cellXfs")
    if fonts is None or fills is None or xfs is None:
        return {"header": "0", "link": "0", "caption": "0"}

    def _add_font(*, size: str, rgb: str, bold: bool = False, underline: bool = False) -> str:
        f_el = ET.SubElement(fonts, MAIN_NS + "font")
        if bold:
            ET.SubElement(f_el, MAIN_NS + "b")
        if underline:
            ET.SubElement(f_el, MAIN_NS + "u")
        ET.SubElement(f_el, MAIN_NS + "sz", val=size)
        ET.SubElement(f_el, MAIN_NS + "color", rgb="FF" + rgb)
        ET.SubElement(f_el, MAIN_NS + "name", val="Arial")
        ET.SubElement(f_el, MAIN_NS + "family", val="2")
        fonts.set("count", str(len(fonts)))
        return str(len(fonts) - 1)

    def _add_fill(rgb: str) -> str:
        fill_el = ET.SubElement(fills, MAIN_NS + "fill")
        pat = ET.SubElement(fill_el, MAIN_NS + "patternFill", patternType="solid")
        ET.SubElement(pat, MAIN_NS + "fgColor", rgb="FF" + rgb)
        ET.SubElement(pat, MAIN_NS + "bgColor", indexed="64")
        fills.set("count", str(len(fills)))
        return str(len(fills) - 1)

    def _add_xf(*, font_id: str, fill_id: str = "0", wrap: bool = False) -> str:
        xf_el = ET.SubElement(
            xfs,
            MAIN_NS + "xf",
            numFmtId="0",
            fontId=font_id,
            fillId=fill_id,
            borderId="0",
            xfId="0",
            applyFont="1",
            applyFill="1" if fill_id != "0" else "0",
            applyAlignment="1",
        )
        align = ET.SubElement(xf_el, MAIN_NS + "alignment", horizontal="left", vertical="center")
        if wrap:
            align.set("wrapText", "1")
        xfs.set("count", str(len(xfs)))
        return str(len(xfs) - 1)

    hdr_fill = _add_fill("EDF4F7")
    return {
        "header": _add_xf(font_id=_add_font(size="10", rgb="182C42", bold=True), fill_id=hdr_fill),
        "link": _add_xf(font_id=_add_font(size="10", rgb="135A9C", bold=True, underline=True)),
        "caption": _add_xf(font_id=_add_font(size="9", rgb="455A6C"), wrap=True),
    }


def _cell_has_content(c_el: ET._Element | None) -> bool:
    if c_el is None:
        return False
    if c_el.find(MAIN_NS + "f") is not None:
        return True
    v_txt = c_el.findtext(MAIN_NS + "v")
    if v_txt not in (None, ""):
        return True
    is_el = c_el.find(MAIN_NS + "is")
    return is_el is not None and bool("".join(is_el.itertext()))


def _cell_text(c_el: ET._Element, shared_strings: list[str]) -> str:
    t_attr = c_el.get("t")
    if t_attr == "s":
        idx_str = c_el.findtext(MAIN_NS + "v")
        if idx_str is not None and idx_str.isdigit():
            idx = int(idx_str)
            if 0 <= idx < len(shared_strings):
                return shared_strings[idx]
    is_el = c_el.find(MAIN_NS + "is")
    if is_el is not None:
        return "".join(is_el.itertext())
    return c_el.findtext(MAIN_NS + "v") or ""


def _ensure_cell(sheet_data: ET._Element, coord: str) -> tuple[ET._Element, ET._Element]:
    col_str, row_num = coordinate_from_string(coord)
    col_idx = column_index_from_string(col_str)
    row_el = sheet_data.find(f"{MAIN_NS}row[@r='{row_num}']")
    if row_el is None:
        row_el = ET.SubElement(sheet_data, MAIN_NS + "row", r=str(row_num))
        sheet_data[:] = sorted(sheet_data, key=lambda r: int(r.get("r")))
    c_el = row_el.find(f"{MAIN_NS}c[@r='{coord}']")
    if c_el is None:
        c_el = ET.Element(MAIN_NS + "c", r=coord)
        following = next(
            (
                other
                for other in row_el.findall(MAIN_NS + "c")
                if column_index_from_string(coordinate_from_string(other.get("r"))[0]) > col_idx
            ),
            None,
        )
        if following is None:
            row_el.append(c_el)
        else:
            following.addprevious(c_el)
    return row_el, c_el


def _set_inline_str(sheet_data: ET._Element, coord: str, text: str, style_id: str, *, min_ht: float = 20.0) -> None:
    row_el, c_el = _ensure_cell(sheet_data, coord)
    for child in list(c_el):
        c_el.remove(child)
    c_el.set("t", "inlineStr")
    c_el.set("s", style_id)
    t_el = ET.SubElement(ET.SubElement(c_el, MAIN_NS + "is"), MAIN_NS + "t")
    t_el.text = text
    cur_ht = float(row_el.get("ht", "0") or 0.0)
    if cur_ht < min_ht:
        row_el.set("ht", f"{min_ht:g}")
        row_el.set("customHeight", "1")


def _normalize_location(raw_loc: str, valid_sheets: set[str]) -> str | None:
    loc = raw_loc.strip().lstrip("#")
    if not loc or "!" not in loc:
        return None
    sh_raw, target_cell = loc.split("!", 1)
    if sh_raw.startswith("'") and sh_raw.endswith("'"):
        sh_name = sh_raw[1:-1].replace("''", "'")
    else:
        sh_name = sh_raw
    if sh_name not in valid_sheets:
        return None
    clean_cell = target_cell.strip() or "A1"
    return f"{qsheet(sh_name)}!{clean_cell}"


def _upsert_hyperlinks(sroot: ET._Element, links_map: dict[str, str], valid_sheets: set[str]) -> None:
    links_el = sroot.find(MAIN_NS + "hyperlinks")
    ordered_existing: dict[str, str] = {}
    if links_el is not None:
        for hl in list(links_el):
            ref_coord = hl.get("ref")
            loc = hl.get("location")
            if ref_coord and loc:
                norm_loc = _normalize_location(loc, valid_sheets)
                if norm_loc:
                    ordered_existing[ref_coord.upper()] = norm_loc
        sroot.remove(links_el)

    for ref_coord, loc in links_map.items():
        norm_loc = _normalize_location(loc, valid_sheets)
        if norm_loc:
            ordered_existing[ref_coord.upper()] = norm_loc

    if not ordered_existing:
        return

    new_links_el = ET.SubElement(sroot, MAIN_NS + "hyperlinks")
    for ref_coord, norm_loc in ordered_existing.items():
        ET.SubElement(new_links_el, MAIN_NS + "hyperlink", ref=ref_coord, location=norm_loc)


def _expand_cols_map(sroot: ET._Element) -> dict[int, dict[str, str]]:
    cols_el = sroot.find(MAIN_NS + "cols")
    col_map: dict[int, dict[str, str]] = {}
    if cols_el is None:
        return col_map
    for col in cols_el.findall(MAIN_NS + "col"):
        c_min = int(col.get("min", "1"))
        c_max = int(col.get("max", str(c_min)))
        attrs = {k: v for k, v in col.attrib.items() if k not in ("min", "max")}
        for idx in range(c_min, min(c_max, 16384) + 1):
            col_map[idx] = dict(attrs)
    return col_map


def _write_cols_map(sroot: ET._Element, col_map: dict[int, dict[str, str]]) -> None:
    for prev in sroot.findall(MAIN_NS + "cols"):
        sroot.remove(prev)
    if not col_map:
        return
    cols_el = ET.SubElement(sroot, MAIN_NS + "cols")
    sorted_indices = sorted(col_map.keys())
    run_start = sorted_indices[0]
    run_end = run_start
    run_attrs = col_map[run_start]

    def _emit(c1: int, c2: int, attrs: dict[str, str]) -> None:
        ET.SubElement(cols_el, MAIN_NS + "col", min=str(c1), max=str(c2), **attrs)

    for idx in sorted_indices[1:]:
        attrs = col_map[idx]
        if idx == run_end + 1 and attrs == run_attrs:
            run_end = idx
        else:
            _emit(run_start, run_end, run_attrs)
            run_start = run_end = idx
            run_attrs = attrs
    _emit(run_start, run_end, run_attrs)


def _set_col_width(col_map: dict[int, dict[str, str]], col_idx: int, width: float) -> None:
    entry = col_map.setdefault(col_idx, {})
    entry["width"] = f"{width:g}"
    entry["customWidth"] = "1"


def _apply_working_navigation(
    sheet_name: str,
    sroot: ET._Element,
    reg: WorkbookRegistry,
    ref: dict[str, Any],
    valid_sheets: set[str],
    nav_styles: dict[str, str],
    shared_strings: list[str],
    col_map: dict[int, dict[str, str]],
) -> None:
    sheet_data = sroot.find(MAIN_NS + "sheetData")
    if sheet_data is None:
        return

    explicit_links: dict[str, str] = {}
    raw_hl = ref.get("hyperlinks", {}).get(sheet_name)
    if isinstance(raw_hl, dict):
        explicit_links.update(raw_hl)
    if sheet_name == "Start Here" and isinstance(ref.get("start_here"), dict):
        sh_links = ref["start_here"].get("links")
        if isinstance(sh_links, dict):
            explicit_links.update(sh_links)
    if sheet_name == "Appendix" and isinstance(ref.get("appendix"), dict):
        ap_links = ref["appendix"].get("links")
        if isinstance(ap_links, dict):
            explicit_links.update(ap_links)

    if sheet_name in ("Start Here", "Appendix"):
        existing_hl = sroot.find(MAIN_NS + "hyperlinks")
        if (existing_hl is None or len(existing_hl) == 0) and not explicit_links:
            target_candidates = (
                [("Inputs", "C4"), ("Summary", "B3"), ("Appendix", "B3")]
                if sheet_name == "Start Here"
                else [(sh, "A1") for sh in TAB_ORDER[APPENDIX_IDX + 1 :]] + [("Summary", "B3"), ("Inputs", "C4")]
            )
            matched_targets: set[str] = set()
            for c_el in sheet_data.iter(MAIN_NS + "c"):
                txt = _cell_text(c_el, shared_strings)
                if not txt:
                    continue
                coord = c_el.get("r", "")
                for tgt_sheet, tgt_cell in target_candidates:
                    if tgt_sheet in valid_sheets and tgt_sheet not in matched_targets and tgt_sheet in txt:
                        explicit_links[coord] = f"{qsheet(tgt_sheet)}!{tgt_cell}"
                        matched_targets.add(tgt_sheet)
                        break
        _upsert_hyperlinks(sroot, explicit_links, valid_sheets)
        return

    if sheet_name in POST_APPENDIX_TABS:
        row3 = sheet_data.find(f"{MAIN_NS}row[@r='3']")
        existing_r3_text: dict[str, str] = {}
        if row3 is not None:
            for c_el in row3.findall(MAIN_NS + "c"):
                if _cell_has_content(c_el):
                    existing_r3_text[c_el.get("r", "")] = _cell_text(c_el, shared_strings)

        if "Summary" in valid_sheets:
            sum_cell = next((coord for coord, txt in existing_r3_text.items() if "Summary" in txt), None)
            if sum_cell is None:
                sum_cell = "A3" if "A3" not in existing_r3_text else "D3"
                if sum_cell not in existing_r3_text:
                    _set_inline_str(sheet_data, sum_cell, "Back to Summary", nav_styles["link"], min_ht=20.0)
            explicit_links[sum_cell] = "'Summary'!B3"

        if "Appendix" in valid_sheets:
            app_cell = next((coord for coord, txt in existing_r3_text.items() if "Appendix" in txt), None)
            if app_cell is None:
                app_cell = "C3" if "C3" not in existing_r3_text else ("B3" if "B3" not in existing_r3_text else "E3")
                if app_cell not in existing_r3_text:
                    _set_inline_str(sheet_data, app_cell, "Back to Appendix", nav_styles["link"], min_ht=20.0)
            explicit_links[app_cell] = "'Appendix'!B3"

        _upsert_hyperlinks(sroot, explicit_links, valid_sheets)
        return

    if sheet_name not in WORKING_NAV_TABS:
        _upsert_hyperlinks(sroot, explicit_links, valid_sheets)
        return

    # Check if an 'On this sheet' block already exists on the worksheet
    existing_nav_coord: str | None = None
    for c_el in sheet_data.iter(MAIN_NS + "c"):
        if _cell_text(c_el, shared_strings).strip().lower() == "on this sheet":
            existing_nav_coord = c_el.get("r")
            break

    if sheet_name == "Summary":
        nav_col_idx = 11  # Column K (outside Print_Area B2:I148)
        start_row = 3
    else:
        default_min_col = {
            "Inputs": 12,
            "Unit Economics": 18,
            "Chip & Cooling Specs": 34,
            "Sensitivities": 12,
            "Corporate Roll-Up": 16,
        }[sheet_name]
        max_used_col = 1
        for c_el in sheet_data.iter(MAIN_NS + "c"):
            if _cell_has_content(c_el):
                col_s, _ = coordinate_from_string(c_el.get("r"))
                max_used_col = max(max_used_col, column_index_from_string(col_s))
        for merge in sroot.iter(MAIN_NS + "mergeCell"):
            m_ref = merge.get("ref")
            if m_ref:
                _, _, mc2, _ = range_boundaries(m_ref)
                if mc2 is not None:
                    max_used_col = max(max_used_col, mc2)
        nav_col_idx = max(default_min_col, max_used_col + 2)
        start_row = 4

    if existing_nav_coord is not None:
        nav_col_ltr, nav_r = coordinate_from_string(existing_nav_coord)
        nav_col_idx = column_index_from_string(nav_col_ltr)
        _set_col_width(col_map, nav_col_idx, 30.0)
        # Ensure primary back-link exists if not already linked
        existing_hl_el = sroot.find(MAIN_NS + "hyperlinks")
        has_any_hl = existing_hl_el is not None and len(existing_hl_el) > 0
        if not has_any_hl and not explicit_links:
            nxt_coord = f"{nav_col_ltr}{nav_r + 1}"
            nxt_cell = sheet_data.find(f"{MAIN_NS}row[@r='{nav_r + 1}']/{MAIN_NS}c[@r='{nxt_coord}']")
            if nxt_cell is None or not _cell_has_content(nxt_cell):
                if sheet_name == "Summary" and "Inputs" in valid_sheets:
                    _set_inline_str(sheet_data, nxt_coord, "Edit Inputs", nav_styles["link"])
                    explicit_links[nxt_coord] = "'Inputs'!C4"
                elif "Summary" in valid_sheets:
                    _set_inline_str(sheet_data, nxt_coord, "Back to Summary", nav_styles["link"])
                    explicit_links[nxt_coord] = "'Summary'!B3"
        _upsert_hyperlinks(sroot, explicit_links, valid_sheets)
        return

    nav_col_ltr = get_column_letter(nav_col_idx)
    if nav_col_idx > 1:
        _set_col_width(col_map, nav_col_idx - 1, 3.0)
    _set_col_width(col_map, nav_col_idx, 30.0)

    cur_r = start_row
    _set_inline_str(sheet_data, f"{nav_col_ltr}{cur_r}", "On this sheet", nav_styles["header"], min_ht=21.0)
    cur_r += 1

    if sheet_name == "Summary":
        if "Inputs" in valid_sheets:
            _set_inline_str(sheet_data, f"{nav_col_ltr}{cur_r}", "Edit Assumptions (Inputs)", nav_styles["link"])
            explicit_links[f"{nav_col_ltr}{cur_r}"] = "'Inputs'!C4"
            cur_r += 1
        breaks = tuple(ref.get("summary", {}).get("page_breaks", DEFAULT_SUMMARY_BREAKS))
        page_targets = [
            ("Page 1: Executive Verdict", 3),
            ("Page 2: Unit Economics", breaks[0] + 1 if len(breaks) >= 1 else 37),
            ("Page 3: Capital & Covenants", breaks[1] + 1 if len(breaks) >= 2 else 73),
            ("Page 4: Input Decisions Record", breaks[2] + 1 if len(breaks) >= 3 else 109),
        ]
        for label, tgt_row in page_targets:
            _set_inline_str(sheet_data, f"{nav_col_ltr}{cur_r}", label, nav_styles["link"])
            explicit_links[f"{nav_col_ltr}{cur_r}"] = f"'Summary'!B{tgt_row}"
            cur_r += 1
        for label, tgt_sh, tgt_c in (
            ("Unit Economics Benchmark", "Unit Economics", "A1"),
            ("Schedule Index (Appendix)", "Appendix", "B3"),
            ("Master Audit Checks", "Checks", "A1"),
        ):
            if tgt_sh in valid_sheets:
                _set_inline_str(sheet_data, f"{nav_col_ltr}{cur_r}", label, nav_styles["link"])
                explicit_links[f"{nav_col_ltr}{cur_r}"] = f"{qsheet(tgt_sh)}!{tgt_c}"
                cur_r += 1
        _set_inline_str(
            sheet_data,
            f"{nav_col_ltr}{cur_r + 1}",
            "Print Active Sheets for the 4-page Letter IC package.",
            nav_styles["caption"],
            min_ht=26.0,
        )
    else:
        if "Summary" in valid_sheets:
            _set_inline_str(sheet_data, f"{nav_col_ltr}{cur_r}", "Back to Summary", nav_styles["link"])
            explicit_links[f"{nav_col_ltr}{cur_r}"] = "'Summary'!B3"
            cur_r += 1
        if sheet_name != "Inputs" and "Inputs" in valid_sheets:
            _set_inline_str(sheet_data, f"{nav_col_ltr}{cur_r}", "Edit Assumptions (Inputs)", nav_styles["link"])
            explicit_links[f"{nav_col_ltr}{cur_r}"] = "'Inputs'!C4"
            cur_r += 1

        sections = list(reg.sections.get(sheet_name, []))
        if not sections:
            # Discover numbered section rows in Col A (e.g., '1. ...', '2. ...')
            for row_el in sheet_data.findall(MAIN_NS + "row"):
                r_idx = int(row_el.get("r"))
                a_cell = row_el.find(f"{MAIN_NS}c[@r='A{r_idx}']")
                if a_cell is not None:
                    a_txt = _cell_text(a_cell, shared_strings).strip()
                    if len(a_txt) >= 4 and a_txt[0].isdigit() and a_txt[1:3] in (". ", ") "):
                        short_lbl = a_txt[:36].rstrip()
                        sections.append((short_lbl, r_idx))

        for sec_title, sec_row in sections[:8]:
            _set_inline_str(sheet_data, f"{nav_col_ltr}{cur_r}", sec_title, nav_styles["link"])
            explicit_links[f"{nav_col_ltr}{cur_r}"] = f"{qsheet(sheet_name)}!A{sec_row}"
            cur_r += 1

        if "Appendix" in valid_sheets:
            _set_inline_str(sheet_data, f"{nav_col_ltr}{cur_r}", "Schedule Index (Appendix)", nav_styles["link"])
            explicit_links[f"{nav_col_ltr}{cur_r}"] = "'Appendix'!B3"
            cur_r += 1

        note_txt = (
            "Blue cells are editable inputs; active values update Summary."
            if reg.entry_cells(sheet_name)
            else "All outputs update automatically from Inputs."
        )
        _set_inline_str(sheet_data, f"{nav_col_ltr}{cur_r + 1}", note_txt, nav_styles["caption"], min_ht=26.0)

    _upsert_hyperlinks(sroot, explicit_links, valid_sheets)


def _apply_freeze_pane(
    sheet_name: str,
    view_el: ET._Element,
    reg: WorkbookRegistry,
    ref: dict[str, Any],
) -> None:
    explicit_freeze = ref.get("freeze_panes", {}).get(sheet_name)
    existing_pane = view_el.find(MAIN_NS + "pane")

    if sheet_name in ("Start Here", "Summary", "Appendix") and not explicit_freeze:
        for child in list(view_el):
            if child.tag in (MAIN_NS + "pane", MAIN_NS + "selection"):
                view_el.remove(child)
        ET.SubElement(view_el, MAIN_NS + "selection", activeCell="B3", sqref="B3")
        return

    target_coord: str | None = None
    if isinstance(explicit_freeze, str) and explicit_freeze:
        target_coord = explicit_freeze
    elif sheet_name in reg.ts_q_idx_row:
        target_coord = f"E{reg.ts_q_idx_row[sheet_name] + 1}"
    elif sheet_name == "Inputs" and isinstance(ref.get("assump"), dict) and "deal_header_row" in ref["assump"]:
        target_coord = f"D{int(ref['assump']['deal_header_row']) + 1}"
    elif existing_pane is not None and existing_pane.get("topLeftCell"):
        target_coord = existing_pane.get("topLeftCell")
    else:
        defaults = {
            "Inputs": "D7",
            "Unit Economics": "C6",
            "Chip & Cooling Specs": "D6",
            "Sensitivities": "C5",
            "Corporate Roll-Up": "E6",
            "Checks": "A6",
        }
        target_coord = defaults.get(sheet_name, "E6" if sheet_name in SCHEDULE_OUTLINE_TABS else None)

    for child in list(view_el):
        if child.tag in (MAIN_NS + "pane", MAIN_NS + "selection"):
            view_el.remove(child)

    if not target_coord:
        ET.SubElement(view_el, MAIN_NS + "selection", activeCell="A1", sqref="A1")
        return

    col_str, row_num = coordinate_from_string(target_coord)
    x_split = column_index_from_string(col_str) - 1
    y_split = max(0, row_num - 1)
    if x_split > 0 and y_split > 0:
        ET.SubElement(
            view_el,
            MAIN_NS + "pane",
            xSplit=str(x_split),
            ySplit=str(y_split),
            topLeftCell=target_coord,
            activePane="bottomRight",
            state="frozen",
        )
        ET.SubElement(view_el, MAIN_NS + "selection", pane="topRight", activeCell=f"{col_str}1", sqref=f"{col_str}1")
        ET.SubElement(view_el, MAIN_NS + "selection", pane="bottomLeft", activeCell=f"A{row_num}", sqref=f"A{row_num}")
        ET.SubElement(view_el, MAIN_NS + "selection", pane="bottomRight", activeCell=target_coord, sqref=target_coord)
    elif y_split > 0:
        top_cell = f"A{row_num}"
        ET.SubElement(
            view_el,
            MAIN_NS + "pane",
            ySplit=str(y_split),
            topLeftCell=top_cell,
            activePane="bottomLeft",
            state="frozen",
        )
        ET.SubElement(view_el, MAIN_NS + "selection", pane="bottomLeft", activeCell=top_cell, sqref=top_cell)
    else:
        ET.SubElement(view_el, MAIN_NS + "selection", activeCell="A1", sqref="A1")


def _apply_outlines(
    sheet_name: str,
    sroot: ET._Element,
    sheet_pr: ET._Element,
    sheet_fmt: ET._Element,
    reg: WorkbookRegistry,
    col_map: dict[int, dict[str, str]],
) -> None:
    row_groups = reg.row_groups.get(sheet_name, [])
    has_col_outline = sheet_name in SCHEDULE_OUTLINE_TABS

    if not row_groups and not has_col_outline:
        return

    outline_pr = sheet_pr.find(MAIN_NS + "outlinePr")
    if outline_pr is None:
        outline_pr = ET.SubElement(sheet_pr, MAIN_NS + "outlinePr")
    outline_pr.set("summaryBelow", "0")
    outline_pr.set("summaryRight", "0")
    outline_pr.set("showOutlineSymbols", "1")

    if row_groups:
        sheet_data = sroot.find(MAIN_NS + "sheetData")
        if sheet_data is not None:
            rows_by_num = {int(r_el.get("r")): r_el for r_el in sheet_data.findall(MAIN_NS + "row")}
            created = False
            for start_r, end_r in row_groups:
                if start_r - 1 in rows_by_num:
                    rows_by_num[start_r - 1].attrib.pop("collapsed", None)
                for r_num in range(start_r, end_r + 1):
                    r_el = rows_by_num.get(r_num)
                    if r_el is None:
                        r_el = ET.SubElement(sheet_data, MAIN_NS + "row", r=str(r_num), ht="18.5", customHeight="1")
                        rows_by_num[r_num] = r_el
                        created = True
                    r_el.set("outlineLevel", "1")
                    r_el.attrib.pop("hidden", None)
                    r_el.attrib.pop("collapsed", None)
            if created:
                sheet_data[:] = sorted(sheet_data, key=lambda r: int(r.get("r")))
        sheet_fmt.set("outlineLevelRow", "1")

    if has_col_outline:
        # Quarterly columns O..BB (columns 15..54), expanded by default
        for c_idx in range(15, 55):
            entry = col_map.setdefault(c_idx, {"width": "11.5", "customWidth": "1"})
            entry["outlineLevel"] = "1"
            entry.pop("hidden", None)
            entry.pop("collapsed", None)
        if 14 in col_map:
            col_map[14].pop("collapsed", None)
        sheet_fmt.set("outlineLevelCol", "1")


def _apply_summary_print_setup(
    sroot: ET._Element,
    sheet_pr: ET._Element,
    wb_root: ET._Element,
    summary_sheet_idx: int,
    ref: dict[str, Any],
) -> None:
    summary_cfg = ref.get("summary", {}) if isinstance(ref.get("summary"), dict) else {}
    raw_pa = str(summary_cfg.get("print_area", DEFAULT_SUMMARY_PRINT_AREA)).strip()
    if "!" in raw_pa:
        _, rng_part = raw_pa.split("!", 1)
        norm_pa = f"'Summary'!{rng_part}"
    else:
        norm_pa = DEFAULT_SUMMARY_PRINT_AREA

    defined_names = wb_root.find(MAIN_NS + "definedNames")
    if defined_names is None:
        defined_names = ET.SubElement(wb_root, MAIN_NS + "definedNames")
    idx_str = str(summary_sheet_idx)
    for dn in list(defined_names):
        if dn.get("name") == "_xlnm.Print_Area" and dn.get("localSheetId") == idx_str:
            defined_names.remove(dn)
    pa_el = ET.SubElement(defined_names, MAIN_NS + "definedName", name="_xlnm.Print_Area", localSheetId=idx_str)
    pa_el.text = norm_pa

    page_setup_pr = sheet_pr.find(MAIN_NS + "pageSetUpPr")
    if page_setup_pr is None:
        page_setup_pr = ET.SubElement(sheet_pr, MAIN_NS + "pageSetUpPr")
    page_setup_pr.attrib.clear()
    page_setup_pr.set("fitToPage", "1")

    for tag in ("printOptions", "pageMargins", "pageSetup", "headerFooter", "rowBreaks"):
        for prev in sroot.findall(MAIN_NS + tag):
            sroot.remove(prev)

    ET.SubElement(sroot, MAIN_NS + "printOptions", horizontalCentered="1", gridLines="0")
    ET.SubElement(
        sroot,
        MAIN_NS + "pageMargins",
        left="0.35",
        right="0.35",
        top="0.40",
        bottom="0.42",
        header="0.22",
        footer="0.24",
    )
    ET.SubElement(
        sroot,
        MAIN_NS + "pageSetup",
        paperSize="1",
        orientation="portrait",
        fitToWidth="1",
        fitToHeight="0",
    )
    hf = ET.SubElement(sroot, MAIN_NS + "headerFooter")
    odd_footer = ET.SubElement(hf, MAIN_NS + "oddFooter")
    odd_footer.text = SUMMARY_ODD_FOOTER

    breaks = tuple(int(b) for b in summary_cfg.get("page_breaks", DEFAULT_SUMMARY_BREAKS))
    if breaks:
        rb = ET.SubElement(
            sroot,
            MAIN_NS + "rowBreaks",
            count=str(len(breaks)),
            manualBreakCount=str(len(breaks)),
        )
        for brk_row in breaks:
            ET.SubElement(rb, MAIN_NS + "brk", id=str(brk_row), min="0", max="16383", man="1")


def _validate_merges_and_sync_dimension(sheet_name: str, sroot: ET._Element) -> None:
    sheet_data = sroot.find(MAIN_NS + "sheetData")
    if sheet_data is None:
        return

    # Sort rows and cells deterministically and ensure populated rows have explicit height
    rows = sheet_data.findall(MAIN_NS + "row")
    rows.sort(key=lambda r_el: int(r_el.get("r")))
    sheet_data[:] = rows

    cells_by_coord: dict[str, ET._Element] = {}
    max_row = 1
    max_col = 1
    for r_el in rows:
        r_num = int(r_el.get("r"))
        c_list = r_el.findall(MAIN_NS + "c")
        c_list.sort(key=lambda c: column_index_from_string(coordinate_from_string(c.get("r"))[0]))
        r_el[:] = c_list
        if c_list and r_el.get("ht") is None:
            r_el.set("ht", "18.5")
            r_el.set("customHeight", "1")
        for c_el in c_list:
            coord = c_el.get("r")
            cells_by_coord[coord] = c_el
            col_s, _ = coordinate_from_string(coord)
            max_col = max(max_col, column_index_from_string(col_s))
            max_row = max(max_row, r_num)

    merge_container = sroot.find(MAIN_NS + "mergeCells")
    if merge_container is not None:
        seen_coords: set[str] = set()
        unique_refs: list[str] = []
        seen_refs: set[str] = set()
        for m_el in list(merge_container):
            m_ref = m_el.get("ref")
            if not m_ref or m_ref in seen_refs:
                merge_container.remove(m_el)
                continue
            seen_refs.add(m_ref)
            unique_refs.append(m_ref)
            c1, r1, c2, r2 = range_boundaries(m_ref)
            if c1 is None or r1 is None or c2 is None or r2 is None:
                raise ValueError(f"Unbounded mergeCell {sheet_name}!{m_ref}")
            max_col = max(max_col, c2)
            max_row = max(max_row, r2)
            top_left = f"{get_column_letter(c1)}{r1}"
            for r_idx in range(r1, r2 + 1):
                for c_idx in range(c1, c2 + 1):
                    addr = f"{get_column_letter(c_idx)}{r_idx}"
                    if addr in seen_coords:
                        raise ValueError(f"Overlapping mergeCell range {m_ref} at {sheet_name}!{addr}")
                    seen_coords.add(addr)
                    if addr != top_left and _cell_has_content(cells_by_coord.get(addr)):
                        raise ValueError(f"Merged range {sheet_name}!{m_ref} covers populated cell {sheet_name}!{addr}")
        if unique_refs:
            merge_container.set("count", str(len(unique_refs)))
        else:
            sroot.remove(merge_container)

    dim = sroot.find(MAIN_NS + "dimension")
    if dim is None:
        dim = ET.SubElement(sroot, MAIN_NS + "dimension")
    dim.set("ref", f"A1:{get_column_letter(max_col)}{max_row}")


def _build_clean_app_xml(ordered_names: list[str]) -> bytes:
    nsmap = {
        None: "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties",
        "vt": "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes",
    }
    props = ET.Element(EXT_PROPS_NS + "Properties", nsmap=nsmap)
    hp = ET.SubElement(props, EXT_PROPS_NS + "HeadingPairs")
    hp_vec = ET.SubElement(hp, VT_NS + "vector", size="2", baseType="variant")
    v_lbl = ET.SubElement(hp_vec, VT_NS + "variant")
    ET.SubElement(v_lbl, VT_NS + "lpstr").text = "Worksheets"
    v_cnt = ET.SubElement(hp_vec, VT_NS + "variant")
    ET.SubElement(v_cnt, VT_NS + "i4").text = str(len(ordered_names))

    tp = ET.SubElement(props, EXT_PROPS_NS + "TitlesOfParts")
    tp_vec = ET.SubElement(tp, VT_NS + "vector", size=str(len(ordered_names)), baseType="lpstr")
    for name in ordered_names:
        ET.SubElement(tp_vec, VT_NS + "lpstr").text = name
    return _pack_xml(props)


def _compact_shared_strings(entries: dict[str, bytes], sheet_parts: list[str]) -> set[str]:
    """Compact xl/sharedStrings.xml to strictly referenced entries or drop it if unused."""
    ss_path = "xl/sharedStrings.xml"
    if ss_path not in entries:
        return set()

    ss_root = ET.fromstring(entries[ss_path], SAFE_XML_PARSER)
    si_nodes = ss_root.findall(MAIN_NS + "si")

    parsed_sheets: list[tuple[str, ET._Element, list[ET._Element]]] = []
    used_indices: set[int] = set()
    total_refs = 0

    for part in sheet_parts:
        raw = entries[part]
        if b't="s"' not in raw and b"t='s'" not in raw:
            continue
        sroot = ET.fromstring(raw, SAFE_XML_PARSER)
        v_nodes = sroot.findall(f".//{MAIN_NS}c[@t='s']/{MAIN_NS}v")
        if v_nodes:
            parsed_sheets.append((part, sroot, v_nodes))
            for v_el in v_nodes:
                if v_el.text is not None:
                    used_indices.add(int(v_el.text))
                    total_refs += 1

    if not used_indices:
        entries.pop(ss_path, None)
        return {ss_path}

    remap = {old_i: new_i for new_i, old_i in enumerate(sorted(used_indices))}
    if len(remap) != len(si_nodes) or list(remap.keys()) != list(range(len(si_nodes))):
        ss_root[:] = [si_nodes[old_i] for old_i in sorted(used_indices)]
        for part, sroot, v_nodes in parsed_sheets:
            for v_el in v_nodes:
                if v_el.text is not None:
                    v_el.text = str(remap[int(v_el.text)])
            entries[part] = _pack_xml(sroot)

    ss_root.set("count", str(total_refs))
    ss_root.set("uniqueCount", str(len(remap)))
    entries[ss_path] = _pack_xml(ss_root)
    return set()


def apply_post_save_layout(xlsx_path: Path, ref: dict[str, Any]) -> None:
    """Apply single-pass OOXML layout, navigation, outlines, print setup, validations, and protection."""
    xlsx_path = Path(xlsx_path)
    reg = ref.get("reg")
    if not isinstance(reg, WorkbookRegistry):
        reg = WorkbookRegistry()

    raw_entries: dict[str, bytes] = {}
    with ZipFile(xlsx_path, "r") as zin:
        for info in zin.infolist():
            name = info.filename
            if name in DISCARDED_EXACT_PARTS or name.startswith(DISCARDED_PREFIXES):
                continue
            raw_entries[name] = zin.read(info)

    wb_root = ET.fromstring(raw_entries["xl/workbook.xml"], SAFE_XML_PARSER)
    wb_rels_root = ET.fromstring(raw_entries["xl/_rels/workbook.xml.rels"], SAFE_XML_PARSER)
    styles_root = ET.fromstring(raw_entries["xl/styles.xml"], SAFE_XML_PARSER)
    content_types_root = ET.fromstring(raw_entries["[Content_Types].xml"], SAFE_XML_PARSER)
    pkg_rels_root = ET.fromstring(raw_entries["_rels/.rels"], SAFE_XML_PARSER)

    _strip_revision_uids(wb_root)
    for bad_tag in (
        "{http://schemas.microsoft.com/office/spreadsheetml/2014/revision}revisionPtr",
        MAIN_NS + "fileSharing",
        MAIN_NS + "workbookProtection",
    ):
        for node in wb_root.findall(bad_tag):
            wb_root.remove(node)

    # Extract sharedStrings list if present for navigation text inspection
    shared_strings: list[str] = []
    if "xl/sharedStrings.xml" in raw_entries:
        ss_tree = ET.fromstring(raw_entries["xl/sharedStrings.xml"], SAFE_XML_PARSER)
        shared_strings = ["".join(si.itertext()) for si in ss_tree.findall(MAIN_NS + "si")]

    # 1. Reorder <sheets> per TAB_ORDER and update localSheetId on <definedNames>
    sheets_el = wb_root.find(MAIN_NS + "sheets")
    if sheets_el is None or len(sheets_el) == 0:
        raise ValueError("Workbook contains no <sheets> entries")

    orig_sheets = list(sheets_el)
    orig_names = [s.get("name", "") for s in orig_sheets]
    rank_map = {t_name: idx for idx, t_name in enumerate(TAB_ORDER)}
    ordered_pairs = sorted(
        enumerate(orig_sheets),
        key=lambda pair: (rank_map.get(pair[1].get("name", ""), len(TAB_ORDER)), pair[0]),
    )
    sheets_el[:] = [s_el for _, s_el in ordered_pairs]
    for s_el in sheets_el:
        s_el.attrib.pop("state", None)

    ordered_names = [s_el.get("name", "") for s_el in sheets_el]
    new_idx_by_name = {name: idx for idx, name in enumerate(ordered_names)}
    valid_sheets = set(ordered_names)

    for dn in wb_root.findall(f"{MAIN_NS}definedNames/{MAIN_NS}definedName"):
        local_id = dn.get("localSheetId")
        if local_id is not None and local_id.isdigit():
            old_idx = int(local_id)
            if 0 <= old_idx < len(orig_names):
                dn.set("localSheetId", str(new_idx_by_name[orig_names[old_idx]]))

    book_views = wb_root.find(MAIN_NS + "bookViews")
    if book_views is None:
        book_views = ET.SubElement(wb_root, MAIN_NS + "bookViews")
    wb_view = book_views.find(MAIN_NS + "workbookView")
    if wb_view is None:
        wb_view = ET.SubElement(book_views, MAIN_NS + "workbookView")
    active_idx = str(new_idx_by_name.get("Start Here", 0))
    wb_view.set("activeTab", active_idx)
    wb_view.set("firstSheet", active_idx)
    wb_view.attrib.pop("showSheetTabs", None)

    # Map sheet names to zip part paths
    rel_targets = {rel.get("Id"): rel.get("Target", "") for rel in wb_rels_root}
    sheet_part_by_name: dict[str, str] = {}
    for s_el in sheets_el:
        rid = s_el.get(REL_NS + "id")
        tgt = rel_targets.get(rid, "")
        part = tgt.lstrip("/") if tgt.startswith("/") else normpath(f"xl/{tgt}")
        sheet_part_by_name[s_el.get("name", "")] = part

    # Install navigation styles BEFORE WorksheetProtector locks all base cellXfs
    nav_styles = _install_nav_styles(styles_root)
    protector = WorksheetProtector(styles_root)

    # 2. Process every worksheet in single lxml pass
    selected_sheet_name = "Start Here" if "Start Here" in valid_sheets else ordered_names[0]
    for sh_idx, sh_name in enumerate(ordered_names):
        part_path = sheet_part_by_name[sh_name]
        sroot = ET.fromstring(raw_entries[part_path], SAFE_XML_PARSER)
        _strip_revision_uids(sroot)

        sheet_pr = sroot.find(MAIN_NS + "sheetPr")
        if sheet_pr is None:
            sheet_pr = ET.SubElement(sroot, MAIN_NS + "sheetPr")

        # Tab color
        for old_tc in sheet_pr.findall(MAIN_NS + "tabColor"):
            sheet_pr.remove(old_tc)
        if sh_name in TAB_COLORS:
            hex6 = TAB_COLORS[sh_name].lstrip("#")[-6:].upper()
            ET.SubElement(sheet_pr, MAIN_NS + "tabColor", rgb=f"FF{hex6}")

        # SheetViews & Gridlines & tabSelected
        views_el = sroot.find(MAIN_NS + "sheetViews")
        if views_el is None:
            views_el = ET.SubElement(sroot, MAIN_NS + "sheetViews")
        view_el = views_el.find(MAIN_NS + "sheetView")
        if view_el is None:
            view_el = ET.SubElement(views_el, MAIN_NS + "sheetView", workbookViewId="0")
        view_el.set("workbookViewId", "0")
        if sh_name == selected_sheet_name:
            view_el.set("tabSelected", "1")
        else:
            view_el.attrib.pop("tabSelected", None)
        view_el.set("showGridLines", "0" if sh_name in READER_WORKING_TABS else "1")

        # SheetFormatPr
        sheet_fmt = sroot.find(MAIN_NS + "sheetFormatPr")
        if sheet_fmt is None:
            sheet_fmt = ET.SubElement(sroot, MAIN_NS + "sheetFormatPr", defaultRowHeight="18.5")
        elif sheet_fmt.get("defaultRowHeight") is None:
            sheet_fmt.set("defaultRowHeight", "18.5")

        # Strip external hyperlink/printerSettings rels from sheet rels if present
        p_posix = PurePosixPath(part_path)
        srel_path = str(p_posix.parent / "_rels" / f"{p_posix.name}.rels")
        if srel_path in raw_entries:
            srel_root = ET.fromstring(raw_entries[srel_path], SAFE_XML_PARSER)
            for rel_node in list(srel_root):
                r_type = rel_node.get("Type", "")
                r_mode = rel_node.get("TargetMode", "")
                if r_mode == "External" or r_type.endswith(("/hyperlink", "/printerSettings")):
                    srel_root.remove(rel_node)
            if len(srel_root) == 0:
                raw_entries.pop(srel_path, None)
            else:
                raw_entries[srel_path] = _pack_xml(srel_root)

        # Strip printerSettings r:id from existing pageSetup if any
        ps_existing = sroot.find(MAIN_NS + "pageSetup")
        if ps_existing is not None:
            ps_existing.attrib.pop(REL_NS + "id", None)

        col_map = _expand_cols_map(sroot)

        # Navigation captions + internal hyperlinks
        _apply_working_navigation(
            sh_name,
            sroot,
            reg,
            ref,
            valid_sheets,
            nav_styles,
            shared_strings,
            col_map,
        )

        # Freeze panes & collapsible row/column outlines
        _apply_freeze_pane(sh_name, view_el, reg, ref)
        _apply_outlines(sh_name, sroot, sheet_pr, sheet_fmt, reg, col_map)
        _write_cols_map(sroot, col_map)

        # Summary 4-page Letter portrait print setup
        if sh_name == "Summary":
            _apply_summary_print_setup(sroot, sheet_pr, wb_root, sh_idx, ref)

        # Merge hygiene, DataValidation, and Passwordless SheetProtection
        _validate_merges_and_sync_dimension(sh_name, sroot)
        input_validation.apply_validations(sh_name, sroot, reg)
        protector.apply(sh_name, sroot, reg)

        # Enforce strict ECMA-376 child ordering
        if len(sheet_pr) > 0:
            _order_children(sheet_pr, CT_SHEETPR_ORDER)
        _order_children(view_el, CT_SHEETVIEW_ORDER)
        _order_children(sroot, CT_WORKSHEET_ORDER)
        raw_entries[part_path] = _pack_xml(sroot)

    # 3. Clean workbook.xml, styles.xml, core.xml, app.xml, and manifests
    dn_block = wb_root.find(MAIN_NS + "definedNames")
    if dn_block is not None and len(dn_block) == 0:
        wb_root.remove(dn_block)
    _order_children(wb_root, CT_WORKBOOK_ORDER)
    raw_entries["xl/workbook.xml"] = _pack_xml(wb_root)
    raw_entries["xl/styles.xml"] = _pack_xml(styles_root)

    # Scrub docProps/core.xml completely (0 child elements)
    if "docProps/core.xml" in raw_entries:
        core_root = ET.fromstring(raw_entries["docProps/core.xml"], SAFE_XML_PARSER)
        for child in list(core_root):
            core_root.remove(child)
        core_root.text = None
        raw_entries["docProps/core.xml"] = _pack_xml(core_root)
    else:
        cp_ns = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
        core_root = ET.Element(f"{{{cp_ns}}}coreProperties", nsmap={"cp": cp_ns})
        raw_entries["docProps/core.xml"] = _pack_xml(core_root)

    # Sync docProps/app.xml TitlesOfParts
    raw_entries["docProps/app.xml"] = _build_clean_app_xml(ordered_names)

    # Compact sharedStrings (or drop if unused)
    dropped_ss = _compact_shared_strings(raw_entries, list(sheet_part_by_name.values()))
    discarded_all = set(DISCARDED_EXACT_PARTS) | dropped_ss

    for rel_node in list(pkg_rels_root):
        tgt = (rel_node.get("Target") or "").lstrip("/")
        if tgt in discarded_all or tgt.startswith(DISCARDED_PREFIXES) or rel_node.get("TargetMode") == "External":
            pkg_rels_root.remove(rel_node)
    raw_entries["_rels/.rels"] = _pack_xml(pkg_rels_root)

    for rel_node in list(wb_rels_root):
        raw_tgt = rel_node.get("Target") or ""
        tgt = raw_tgt.lstrip("/") if raw_tgt.startswith("/") else normpath(f"xl/{raw_tgt}")
        if tgt in discarded_all or tgt.startswith(DISCARDED_PREFIXES) or rel_node.get("TargetMode") == "External":
            wb_rels_root.remove(rel_node)
    raw_entries["xl/_rels/workbook.xml.rels"] = _pack_xml(wb_rels_root)

    for ct_node in list(content_types_root):
        part_name = (ct_node.get("PartName") or "").lstrip("/")
        if part_name in discarded_all or part_name.startswith(DISCARDED_PREFIXES):
            content_types_root.remove(ct_node)
        elif ct_node.get("Extension") == "bin":
            content_types_root.remove(ct_node)
    raw_entries["[Content_Types].xml"] = _pack_xml(content_types_root)

    write_deterministic_zip(xlsx_path, raw_entries)
