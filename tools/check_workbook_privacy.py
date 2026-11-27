"""Enterprise privacy, zip-safety, metadata, hyperlink, and content gate for .xlsx, .pdf, and .png artifacts."""

from __future__ import annotations

import argparse
import math
from pathlib import Path, PurePosixPath
from posixpath import normpath
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any
from zipfile import BadZipFile, ZipFile
import zlib

from lxml import etree as ET
from openpyxl.utils.cell import coordinate_from_string, get_column_letter, range_boundaries

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from contracts import DEAL_PRESETS, PRENTP_INPUT_KEYS  # noqa: E402
from model_data import DEFAULT_INPUTS, SCENARIOS  # noqa: E402


ROOT = Path(__file__).resolve().parents[1]
ALLOWED_WORKBOOKS: frozenset[str] = frozenset({"workbook/datacenter-neocloud-model.xlsx"})
ALLOWED_PDFS: frozenset[str] = frozenset({"docs/examples/datacenter-ic-example.pdf"})
ALLOWED_PNG_CHUNKS: frozenset[str] = frozenset({"IHDR", "IDAT", "IEND"})
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_PNG_BYTES = 25 * 1024 * 1024  # 25 MB
SPREADSHEET_EXTENSIONS: frozenset[str] = frozenset({".xlsx", ".xlsm", ".xlsb", ".xls", ".ods"})

MAX_ZIP_ENTRIES = 200
MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # 50 MB
MAX_SINGLE_ENTRY_BYTES = 25 * 1024 * 1024  # 25 MB
MAX_COMPRESSION_RATIO = 100.0

MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
EXT_PROPS_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/extended-properties}"

SAFE_XML_PARSER = ET.XMLParser(
    resolve_entities=False,
    load_dtd=False,
    no_network=True,
    huge_tree=False,
)

FORBIDDEN_EXACT_PARTS: frozenset[str] = frozenset(
    {
        "xl/vbaProject.bin",
        "xl/connections.xml",
        "xl/calcChain.xml",
        "docProps/custom.xml",
    }
)

FORBIDDEN_PART_PREFIXES: tuple[str, ...] = (
    "xl/externalLinks/",
    "xl/embeddings/",
    "xl/pivotCache/",
    "xl/printerSettings/",
    "xl/comments",
    "xl/threadedComments/",
    "xl/persons/",
    "xl/revisions/",
    "xl/queryTables/",
    "customXml/",
    "docMetadata/",
)

FORBIDDEN_SHEET_PROTECTION_ATTRS: tuple[str, ...] = (
    "password",
    "hashValue",
    "saltValue",
    "algorithmName",
    "spinCount",
)

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_LOCAL_PATH_RE = re.compile(
    r"(?:/users/|/home/|/private/var/|/var/folders/|[a-z]:[\\/]|macintosh hd|"
    r"onedrive|sharepoint|dropbox|file://|\\\\[a-z0-9_.-]+\\)",
    re.IGNORECASE,
)
_SECRET_RE = re.compile(
    r"(?:sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|"
    r"github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|"
    r"xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"\bBearer\s+[A-Za-z0-9._-]{20,}|"
    r"\b(?:api[_-]?key|secret[_-]?key|access[_-]?token|password)\s*[:=]\s*\S+)",
    re.IGNORECASE,
)
_CONFIDENTIAL_RE = re.compile(
    r"(?:\b(?:CONFIDENTIAL|NON-PUBLIC|UNDER NDA|PROPRIETARY DEAL)\b|"
    r"\b(?:CLIENT|COUNTERPARTY)\s*:\s*\S+)",
    re.IGNORECASE,
)

# Hex-encoded prohibited attribution tokens so literal tool names never appear in repository source
_ENCODED_TOOL_TOKENS: tuple[str, ...] = (
    "636f2d617574686f7265642d6279",
    "636c61756465",
    "616e7468726f706963",
    "6f70656e6169",
    "63686174677074",
    "636f70696c6f74",
    "67656d696e69",
    "636f646578",
    "77696e6473757266",
    "646565707365656b",
    "6865726d6573",
    "6770742d34",
)
_TOOL_ATTRIBUTION_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(bytes.fromhex(h).decode("ascii")) for h in _ENCODED_TOOL_TOKENS) + r")\b",
    re.IGNORECASE,
)

_REVISION_ATTRS: tuple[str, ...] = (
    "{http://schemas.microsoft.com/office/spreadsheetml/2014/revision}uid",
    "{http://schemas.microsoft.com/office/spreadsheetml/2015/revision2}uid",
    "{http://schemas.microsoft.com/office/spreadsheetml/2016/revision3}uid",
)


class PrivacyAuditError(ValueError):
    """Raised when a workbook, PDF, or PNG artifact violates privacy, security, or metadata policy."""


def _parse_safe_xml(raw: bytes, context: str) -> ET._Element:
    upper_head = raw[:4096].upper()
    if b"<!DOCTYPE" in upper_head or b"<!ENTITY" in upper_head:
        raise PrivacyAuditError(f"Forbidden DTD or entity declaration in {context}")
    try:
        return ET.fromstring(raw, SAFE_XML_PARSER)
    except ET.XMLSyntaxError as exc:
        raise PrivacyAuditError(f"Malformed XML in {context}: {exc}") from exc


def _scan_text_value(text: str, location: str) -> None:
    if not text:
        return
    if "@" in text and _EMAIL_RE.search(text):
        raise PrivacyAuditError(f"Email address detected in {location}")
    if _LOCAL_PATH_RE.search(text):
        raise PrivacyAuditError(f"Local filesystem or cloud-sync path detected in {location}")
    if _SECRET_RE.search(text):
        raise PrivacyAuditError(f"Secret token or credential pattern detected in {location}")
    if _CONFIDENTIAL_RE.search(text):
        raise PrivacyAuditError(f"Confidential or non-synthetic deal marker detected in {location}")
    if _TOOL_ATTRIBUTION_RE.search(text):
        raise PrivacyAuditError(f"Prohibited tool-attribution token detected in {location}")


def _validate_zip_safety(zin: ZipFile) -> list[str]:
    infos = zin.infolist()
    if not infos:
        raise PrivacyAuditError("Workbook zip archive is empty")
    if len(infos) > MAX_ZIP_ENTRIES:
        raise PrivacyAuditError(f"Workbook zip contains {len(infos)} entries (max {MAX_ZIP_ENTRIES})")

    seen_names: set[str] = set()
    total_uncompressed = 0
    for info in infos:
        name = info.filename
        if name in seen_names:
            raise PrivacyAuditError(f"Duplicate zip entry {name!r}")
        seen_names.add(name)

        if (
            not name
            or name.startswith(("/", "\\"))
            or "\\" in name
            or ":" in name
            or any(seg in ("", ".", "..") for seg in name.split("/"))
            or any(ord(ch) < 32 for ch in name)
        ):
            raise PrivacyAuditError(f"Unsafe zip entry path {name!r}")

        if info.file_size < 0 or info.file_size > MAX_SINGLE_ENTRY_BYTES:
            raise PrivacyAuditError(f"Zip entry {name!r} exceeds single-entry size limit ({info.file_size} bytes)")
        total_uncompressed += info.file_size
        if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
            raise PrivacyAuditError(f"Total uncompressed zip size exceeds {MAX_UNCOMPRESSED_BYTES} bytes")

        if info.file_size > 1024:
            comp_sz = max(1, info.compress_size)
            if info.file_size / comp_sz > MAX_COMPRESSION_RATIO:
                raise PrivacyAuditError(
                    f"Suspicious zip compression ratio ({info.file_size / comp_sz:.1f}x) on {name!r}"
                )

    return [i.filename for i in infos]


def _check_forbidden_parts(names: list[str]) -> None:
    exact_lower = {p.lower() for p in FORBIDDEN_EXACT_PARTS}
    prefixes_lower = tuple(p.lower() for p in FORBIDDEN_PART_PREFIXES)
    for name in names:
        lower = name.lower()
        if lower in exact_lower or lower.startswith(prefixes_lower):
            raise PrivacyAuditError(f"Forbidden OOXML part present in archive: {name}")
        if lower.endswith(".bin"):
            raise PrivacyAuditError(f"Forbidden binary part present in archive: {name}")


def _audit_rels_part(part_name: str, rels_root: ET._Element, archive_names: set[str]) -> None:
    base_dir = PurePosixPath(part_name).parent.parent
    for rel in rels_root:
        mode = rel.get("TargetMode", "Internal")
        target = rel.get("Target", "")
        rel_type = rel.get("Type", "")
        if mode != "Internal":
            raise PrivacyAuditError(f"External relationship TargetMode={mode!r} in {part_name} ({target!r})")
        lower_t = target.lower()
        if lower_t.startswith(("http://", "https://", "mailto:", "ftp://", "file:", "\\\\")):
            raise PrivacyAuditError(f"External URI relationship {target!r} in {part_name}")
        if any(
            rel_type.endswith(suffix)
            for suffix in ("/hyperlink", "/externalLink", "/vbaProject", "/printerSettings", "/connections")
        ):
            raise PrivacyAuditError(f"Forbidden relationship type {rel_type!r} in {part_name}")
        if target:
            resolved = target.lstrip("/") if target.startswith("/") else normpath(str(base_dir / target))
            if resolved.startswith("../") or resolved == "..":
                raise PrivacyAuditError(f"Relationship target escapes package root in {part_name}: {target!r}")
            if resolved not in archive_names:
                raise PrivacyAuditError(f"Dangling internal relationship {target!r} in {part_name}")


def _validate_hyperlink_location(loc: str, valid_sheets: set[str], origin: str) -> None:
    if not loc or "!" not in loc or loc.startswith("#"):
        raise PrivacyAuditError(f"Invalid internal hyperlink location {loc!r} at {origin}")
    sh_raw, coord_part = loc.split("!", 1)
    if sh_raw.startswith("'") and sh_raw.endswith("'"):
        sh_name = sh_raw[1:-1].replace("''", "'")
    else:
        sh_name = sh_raw
    if sh_name not in valid_sheets:
        raise PrivacyAuditError(f"Hyperlink at {origin} targets unknown sheet {sh_name!r}")
    try:
        c1, r1, c2, r2 = range_boundaries(coord_part)
        if c1 is None or r1 is None or c2 is None or r2 is None:
            raise ValueError("Unbounded cell coordinate")
    except Exception as exc:
        raise PrivacyAuditError(f"Hyperlink at {origin} targets invalid coordinate {coord_part!r}") from exc


def _audit_styles_protection(styles_root: ET._Element) -> None:
    for coll_tag in ("cellStyleXfs", "cellXfs"):
        coll = styles_root.find(MAIN_NS + coll_tag)
        if coll is None:
            continue
        for idx, xf in enumerate(coll.findall(MAIN_NS + "xf")):
            prot = xf.find(MAIN_NS + "protection")
            if prot is None or prot.get("hidden") != "0":
                raise PrivacyAuditError(
                    f"xl/styles.xml {coll_tag}[{idx}] must carry <protection hidden='0'/> (hidden formulas forbidden)"
                )
    for prot in styles_root.iter(MAIN_NS + "protection"):
        if prot.get("hidden") in ("1", "true") or prot.get("hidden") != "0":
            raise PrivacyAuditError(
                f"xl/styles.xml <protection> element has disallowed hidden={prot.get('hidden')!r}; require hidden='0'"
            )


def _decode_xml_cell(c_el: ET._Element, shared_strings: list[str], sheet_name: str) -> tuple[bool, str, Any]:
    """Return (has_formula, formula_text, literal_value) from a worksheet <c> node."""
    coord = c_el.get("r", "?")
    f_el = c_el.find(MAIN_NS + "f")
    if f_el is not None:
        return True, (f_el.text or "").strip().lstrip("="), None

    cell_t = c_el.get("t")
    v_el = c_el.find(MAIN_NS + "v")
    v_txt = v_el.text if v_el is not None else None
    if cell_t == "s":
        if v_txt is None or not v_txt.isdigit() or int(v_txt) >= len(shared_strings):
            raise PrivacyAuditError(f"Invalid sharedString reference at {sheet_name}!{coord}")
        return False, "", shared_strings[int(v_txt)]
    if cell_t == "inlineStr":
        is_el = c_el.find(MAIN_NS + "is")
        return False, "", "" if is_el is None else "".join(is_el.itertext())
    if cell_t == "str":
        return False, "", v_txt or ""
    if cell_t == "b":
        return False, "", v_txt in ("1", "true")
    if cell_t == "e":
        raise PrivacyAuditError(f"Excel error cell at {sheet_name}!{coord}: {v_txt!r}")
    if v_el is not None and v_txt is not None and v_txt != "":
        try:
            num = float(v_txt)
        except ValueError as exc:
            raise PrivacyAuditError(f"Invalid numeric literal at {sheet_name}!{coord}: {v_txt!r}") from exc
        if not math.isfinite(num):
            raise PrivacyAuditError(f"Non-finite numeric literal at {sheet_name}!{coord}: {v_txt!r}")
        return False, "", num
    return False, "", None


def _audit_synthetic_inputs_sheet(sroot: ET._Element, shared_strings: list[str]) -> None:
    """Verify Inputs!C4==1, C5==1, Cols E:I deal presets == DEFAULT_INPUTS+DEAL_PRESETS, and Cols E:H == SCENARIOS."""
    cells: dict[str, tuple[bool, str, Any]] = {}
    for c_el in sroot.iter(MAIN_NS + "c"):
        coord = c_el.get("r")
        if coord:
            cells[coord.upper()] = _decode_xml_cell(c_el, shared_strings, "Inputs")

    def _require_literal_num(coord: str, expected: float, desc: str) -> None:
        has_f, _, val = cells.get(coord, (False, "", None))
        if has_f or not isinstance(val, (int, float)) or isinstance(val, bool) or abs(float(val) - expected) > 1e-12:
            raise PrivacyAuditError(
                f"Non-synthetic Inputs!{coord} ({desc}): expected {expected!r}, found {val!r}; "
                "save deal-specific workbooks under ignored private/ or pass --allow-custom-inputs locally."
            )

    def _require_literal_str(coord: str, expected: str, desc: str) -> None:
        has_f, _, val = cells.get(coord, (False, "", None))
        if has_f or not isinstance(val, str) or val != expected:
            raise PrivacyAuditError(
                f"Non-synthetic Inputs!{coord} ({desc}): expected {expected!r}, found {val!r}; "
                "save deal-specific workbooks under ignored private/ or pass --allow-custom-inputs locally."
            )

    _require_literal_num("C4", 1.0, "active_deal_id selector")
    _require_literal_num("C5", 1.0, "scenario_id selector")

    for d_idx, dp in enumerate(DEAL_PRESETS):
        col_l = get_column_letter(5 + d_idx)
        _require_literal_str(f"{col_l}6", dp.short_label, f"Deal {dp.deal_id} header")

    deal_keys = [k for k in DEFAULT_INPUTS if k not in ("active_deal_id", "scenario_id") and k not in PRENTP_INPUT_KEYS]
    inp_rows: list[int] = []
    scen_rows: list[int] = []
    for coord, (has_f, f_txt, _) in cells.items():
        if not has_f:
            continue
        col_s, row_i = coordinate_from_string(coord)
        if col_s == "C":
            if f"INDEX(E{row_i}:I{row_i},1," in f_txt and "$C$4" in f_txt:
                inp_rows.append(row_i)
            elif f"INDEX(E{row_i}:H{row_i},1," in f_txt and "$C$5" in f_txt:
                scen_rows.append(row_i)

    inp_rows.sort()
    scen_rows.sort()

    if len(inp_rows) != len(deal_keys):
        raise PrivacyAuditError(
            f"Inputs deal parameter row count mismatch: expected {len(deal_keys)} canonical rows, found {len(inp_rows)}"
        )
    for key, r_num in zip(deal_keys, inp_rows, strict=True):
        for d_idx, dp in enumerate(DEAL_PRESETS):
            col_l = get_column_letter(5 + d_idx)
            raw_exp = dp.overrides[key] if key in dp.overrides else DEFAULT_INPUTS[key]
            _require_literal_num(f"{col_l}{r_num}", float(raw_exp), f"{key} (Deal {dp.deal_id})")

    expected_scen_vectors: list[tuple[str, list[float]]] = [
        ("scen_price_mult", [float(s.price_mult) for s in SCENARIOS]),
        ("scen_util_delta", [float(s.spot_util_delta) for s in SCENARIOS]),
        ("scen_capex_mult", [float(s.capex_mult) for s in SCENARIOS]),
        ("scen_delay_qtrs", [float(s.delay_quarters) for s in SCENARIOS]),
        ("scen_power_mult", [float(s.power_price_mult) for s in SCENARIOS]),
        ("scen_spread_bps", [float(s.debt_spread_delta_bps) for s in SCENARIOS]),
        ("scen_retain_delta", [float(s.post_contract_retain_delta) for s in SCENARIOS]),
    ]
    if len(scen_rows) != len(expected_scen_vectors):
        raise PrivacyAuditError(
            f"Inputs stress matrix row count mismatch: expected {len(expected_scen_vectors)} rows, found {len(scen_rows)}"
        )

    scen_hdr_r = scen_rows[0] - 1
    for s_idx, sc in enumerate(SCENARIOS):
        col_l = get_column_letter(5 + s_idx)
        _require_literal_str(f"{col_l}{scen_hdr_r}", f"{sc.scen_id}: {sc.name}", f"Scenario {sc.scen_id} header")

    for r_num, (skey, exp_vec) in zip(scen_rows, expected_scen_vectors, strict=True):
        for s_idx, exp_sv in enumerate(exp_vec):
            col_l = get_column_letter(5 + s_idx)
            _require_literal_num(f"{col_l}{r_num}", exp_sv, f"{skey} (Scenario {s_idx + 1})")
        has_f_i, _, val_i = cells.get(f"I{r_num}", (False, "", None))
        if has_f_i or val_i not in (None, ""):
            raise PrivacyAuditError(f"Unexpected non-empty cell at Inputs!I{r_num}: {val_i!r}")

    navigation_labels = {"E3": "Deal pricing", "F3": "Lender targets"}
    allowed_ei_rows = {6, scen_hdr_r, *inp_rows, *scen_rows}
    for coord, (has_f, _, val) in cells.items():
        col_s, row_i = coordinate_from_string(coord)
        if col_s in ("E", "F", "G", "H", "I") and not has_f and val not in (None, ""):
            if row_i not in allowed_ei_rows and val != navigation_labels.get(coord):
                raise PrivacyAuditError(f"Unexpected custom literal value on Inputs!{coord}: {val!r}")


def _audit_synthetic_prentp_sheet(sroot: ET._Element, shared_strings: list[str]) -> None:
    """Verify Pre-NTP & Queue Security!E:I deal columns match canonical DEFAULT_INPUTS + DEAL_PRESETS."""
    cells: dict[str, tuple[bool, str, Any]] = {}
    for c_el in sroot.iter(MAIN_NS + "c"):
        coord = c_el.get("r")
        if coord:
            cells[coord.upper()] = _decode_xml_cell(c_el, shared_strings, "Pre-NTP & Queue Security")

    pr_rows: list[int] = []
    for coord, (has_f, f_txt, _) in cells.items():
        if not has_f:
            continue
        col_s, row_i = coordinate_from_string(coord)
        if col_s == "D" and f"INDEX(E{row_i}:I{row_i},1," in f_txt:
            pr_rows.append(row_i)
    pr_rows.sort()

    if len(pr_rows) != len(PRENTP_INPUT_KEYS):
        raise PrivacyAuditError(
            f"Pre-NTP & Queue Security deal parameter row count mismatch: expected {len(PRENTP_INPUT_KEYS)}, found {len(pr_rows)}"
        )
    for key, r_num in zip(PRENTP_INPUT_KEYS, pr_rows, strict=True):
        for d_idx, dp in enumerate(DEAL_PRESETS):
            col_l = get_column_letter(5 + d_idx)
            raw_exp = dp.overrides[key] if key in dp.overrides else DEFAULT_INPUTS[key]
            has_f, _, val = cells.get(f"{col_l}{r_num}", (False, "", None))
            if (
                has_f
                or not isinstance(val, (int, float))
                or isinstance(val, bool)
                or abs(float(val) - float(raw_exp)) > 1e-12
            ):
                raise PrivacyAuditError(
                    f"Non-synthetic Pre-NTP & Queue Security!{col_l}{r_num} ({key} Deal {dp.deal_id}): "
                    f"expected {float(raw_exp)!r}, found {val!r}"
                )


def audit_workbook_privacy(
    xlsx_path: Path | str,
    *,
    enforce_synthetic_inputs: bool = True,
) -> dict[str, Any]:
    """Audit an .xlsx package for zip safety, scrubbed metadata, protection posture, and synthetic inputs."""
    path = Path(xlsx_path)
    if not path.is_file():
        raise PrivacyAuditError(f"Workbook file not found: {path}")

    try:
        zin_ctx = ZipFile(path, "r")
    except BadZipFile as exc:
        raise PrivacyAuditError(f"Invalid zip archive: {path}") from exc

    with zin_ctx as zin:
        names = _validate_zip_safety(zin)
        name_set = set(names)
        _check_forbidden_parts(names)

        for req in (
            "[Content_Types].xml",
            "_rels/.rels",
            "xl/workbook.xml",
            "xl/_rels/workbook.xml.rels",
            "xl/styles.xml",
        ):
            if req not in name_set:
                raise PrivacyAuditError(f"Missing required OOXML part {req}")

        # 1. Content Types check (must be standard macro-free .xlsx)
        ct_root = _parse_safe_xml(zin.read("[Content_Types].xml"), "[Content_Types].xml")
        wb_override = next(
            (el for el in ct_root if el.get("PartName") == "/xl/workbook.xml"),
            None,
        )
        expected_ct = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"
        if wb_override is None or wb_override.get("ContentType") != expected_ct:
            raise PrivacyAuditError("Workbook must use standard macro-free .xlsx ContentType")

        # 2. Styles protection check (require hidden="0" across all protection elements)
        styles_root = _parse_safe_xml(zin.read("xl/styles.xml"), "xl/styles.xml")
        _audit_styles_protection(styles_root)

        # 3. docProps/core.xml must be present and completely empty
        if "docProps/core.xml" not in name_set:
            raise PrivacyAuditError("Missing docProps/core.xml")
        core_root = _parse_safe_xml(zin.read("docProps/core.xml"), "docProps/core.xml")
        if len(core_root) > 0 or (core_root.text and core_root.text.strip()):
            tags = [ET.QName(ch).localname for ch in core_root]
            raise PrivacyAuditError(f"docProps/core.xml contains unscrubbed metadata elements: {tags}")

        # 4. docProps/app.xml must contain strictly HeadingPairs & TitlesOfParts
        if "docProps/app.xml" in name_set:
            app_root = _parse_safe_xml(zin.read("docProps/app.xml"), "docProps/app.xml")
            allowed_app = {EXT_PROPS_NS + "HeadingPairs", EXT_PROPS_NS + "TitlesOfParts"}
            extra_app = [ET.QName(ch).localname for ch in app_root if ch.tag not in allowed_app]
            if extra_app:
                raise PrivacyAuditError(f"docProps/app.xml contains extended properties: {extra_app}")
            for txt in app_root.itertext():
                _scan_text_value(txt, "docProps/app.xml")

        # 5. Audit all .rels manifests
        for part in names:
            if part.endswith(".rels"):
                rels_root = _parse_safe_xml(zin.read(part), part)
                _audit_rels_part(part, rels_root, name_set)

        # 6. Audit workbook.xml, sheets, workbookProtection, and definedNames
        wb_root = _parse_safe_xml(zin.read("xl/workbook.xml"), "xl/workbook.xml")
        wb_rels = _parse_safe_xml(zin.read("xl/_rels/workbook.xml.rels"), "xl/_rels/workbook.xml.rels")
        for el in wb_root.iter():
            if any(attr in el.attrib for attr in _REVISION_ATTRS):
                raise PrivacyAuditError("xl/workbook.xml contains revision tracking UIDs")
        if wb_root.find(MAIN_NS + "externalReferences") is not None:
            raise PrivacyAuditError("xl/workbook.xml contains externalReferences")
        if wb_root.find(MAIN_NS + "fileSharing") is not None:
            raise PrivacyAuditError("xl/workbook.xml contains fileSharing metadata")
        if wb_root.find(MAIN_NS + "workbookProtection") is not None:
            raise PrivacyAuditError("xl/workbook.xml contains workbookProtection")

        rel_targets = {r.get("Id"): r.get("Target", "") for r in wb_rels}
        sheet_part_to_name: dict[str, str] = {}
        valid_sheets: set[str] = set()
        sheets_el = wb_root.find(MAIN_NS + "sheets")
        if sheets_el is None or len(sheets_el) == 0:
            raise PrivacyAuditError("xl/workbook.xml has no worksheets")
        for s_el in sheets_el:
            sh_name = s_el.get("name", "")
            _scan_text_value(sh_name, "xl/workbook.xml sheet/@name")
            valid_sheets.add(sh_name)
            rid = s_el.get(REL_NS + "id")
            tgt = rel_targets.get(rid, "")
            part = tgt.lstrip("/") if tgt.startswith("/") else normpath(f"xl/{tgt}")
            sheet_part_to_name[part] = sh_name

        for dn in wb_root.findall(f"{MAIN_NS}definedNames/{MAIN_NS}definedName"):
            dn_name = dn.get("name", "")
            dn_body = dn.text or ""
            _scan_text_value(dn_name, f"definedName {dn_name!r}")
            _scan_text_value(dn_body, f"definedName {dn_name!r} formula")

        # 7. SharedStrings audit
        shared_strings: list[str] = []
        has_ss = "xl/sharedStrings.xml" in name_set
        if has_ss:
            ss_root = _parse_safe_xml(zin.read("xl/sharedStrings.xml"), "xl/sharedStrings.xml")
            for idx, si in enumerate(ss_root.findall(MAIN_NS + "si")):
                s_val = "".join(si.itertext())
                _scan_text_value(s_val, f"xl/sharedStrings.xml[{idx}]")
                shared_strings.append(s_val)

        # 8. Worksheets audit
        used_ss_indices: set[int] = set()
        hyperlink_count = 0
        scanned_cells = 0
        inputs_root: ET._Element | None = None
        prentp_root: ET._Element | None = None

        for part, sh_name in sorted(sheet_part_to_name.items()):
            sroot = _parse_safe_xml(zin.read(part), part)
            if sh_name == "Inputs":
                inputs_root = sroot
            elif sh_name == "Pre-NTP & Queue Security":
                prentp_root = sroot

            for el in sroot.iter():
                if any(attr in el.attrib for attr in _REVISION_ATTRS):
                    raise PrivacyAuditError(f"{sh_name} ({part}) contains revision tracking UIDs")

            for sp in sroot.iter(MAIN_NS + "sheetProtection"):
                for pw_attr in FORBIDDEN_SHEET_PROTECTION_ATTRS:
                    if pw_attr in sp.attrib:
                        raise PrivacyAuditError(
                            f"{sh_name} sheetProtection contains forbidden password/hash attribute {pw_attr!r}"
                        )

            for c_el in sroot.iter(MAIN_NS + "c"):
                scanned_cells += 1
                coord = c_el.get("r", "?")
                loc_label = f"{sh_name}!{coord}"
                f_el = c_el.find(MAIN_NS + "f")
                if f_el is not None:
                    if sh_name == "Start Here":
                        raise PrivacyAuditError(f"Start Here!{coord} must not contain formulas")
                    _scan_text_value(f_el.text or "", f"{loc_label} formula")

                if c_el.get("t") == "s":
                    v_txt = c_el.findtext(MAIN_NS + "v")
                    if v_txt is None or not v_txt.isdigit() or int(v_txt) >= len(shared_strings):
                        raise PrivacyAuditError(f"Invalid sharedString reference at {loc_label}")
                    used_ss_indices.add(int(v_txt))
                else:
                    v_txt = c_el.findtext(MAIN_NS + "v")
                    if v_txt:
                        _scan_text_value(v_txt, loc_label)
                    is_el = c_el.find(MAIN_NS + "is")
                    if is_el is not None:
                        _scan_text_value("".join(is_el.itertext()), loc_label)

            # DataValidations prompts/errors/formulas
            for dv in sroot.iter(MAIN_NS + "dataValidation"):
                sqref = dv.get("sqref", "?")
                for attr_k in ("errorTitle", "error", "promptTitle", "prompt"):
                    _scan_text_value(dv.get(attr_k, ""), f"{sh_name} dataValidation({sqref})/@{attr_k}")
                for f_tag in ("formula1", "formula2"):
                    f_node = dv.find(MAIN_NS + f_tag)
                    if f_node is not None and f_node.text:
                        _scan_text_value(f_node.text, f"{sh_name} dataValidation({sqref})/{f_tag}")

            # Header/Footer strings
            hf = sroot.find(MAIN_NS + "headerFooter")
            if hf is not None:
                for child in hf:
                    _scan_text_value(child.text or "", f"{sh_name} {ET.QName(child).localname}")

            # Hyperlinks must be strictly internal (no r:id, valid sheet!coord)
            for hl in sroot.iter(MAIN_NS + "hyperlink"):
                ref_c = hl.get("ref", "?")
                if hl.get(REL_NS + "id") is not None:
                    raise PrivacyAuditError(f"External hyperlink relationship id at {sh_name}!{ref_c}")
                loc = hl.get("location", "")
                _scan_text_value(loc, f"{sh_name}!{ref_c} hyperlink")
                _validate_hyperlink_location(loc, valid_sheets, f"{sh_name}!{ref_c}")
                hyperlink_count += 1

        if has_ss and used_ss_indices != set(range(len(shared_strings))):
            raise PrivacyAuditError("xl/sharedStrings.xml contains unused or orphaned strings")

        if enforce_synthetic_inputs and inputs_root is not None:
            _audit_synthetic_inputs_sheet(inputs_root, shared_strings)
        if enforce_synthetic_inputs and prentp_root is not None:
            # Synthetic test fixture workbooks may omit full 20-row Pre-NTP block unless Col D INDEX rows exist
            has_pr_idx = any("INDEX(E" in (c.findtext(MAIN_NS + "f") or "") for c in prentp_root.iter(MAIN_NS + "c"))
            if has_pr_idx:
                _audit_synthetic_prentp_sheet(prentp_root, shared_strings)

        # 9. Charts, drawings, and any remaining XML parts
        for part in names:
            if (
                not part.endswith(".xml")
                or part in sheet_part_to_name
                or part
                in (
                    "[Content_Types].xml",
                    "docProps/core.xml",
                    "docProps/app.xml",
                    "xl/workbook.xml",
                    "xl/sharedStrings.xml",
                    "xl/styles.xml",
                )
            ):
                continue
            xroot = _parse_safe_xml(zin.read(part), part)
            for el in xroot.iter():
                if el.text and el.text.strip():
                    _scan_text_value(el.text, part)
                for attr_name in ("name", "descr", "title", "macro", "textlink"):
                    val = el.get(attr_name)
                    if val:
                        if attr_name == "macro":
                            raise PrivacyAuditError(f"Macro action attribute found in {part}")
                        _scan_text_value(val, f"{part} @{attr_name}")

    return {
        "sheets": len(valid_sheets),
        "scanned_cells": scanned_cells,
        "hyperlinks": hyperlink_count,
        "zip_entries": len(names),
    }


def audit_pdf_privacy(pdf_path: Path | str) -> None:
    """Audit a PDF artifact for clean metadata, zero XMP/URI/JS objects, and privacy-clean streams/text."""
    from pypdf import PdfReader
    from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, StreamObject, TextStringObject

    path = Path(pdf_path)
    if not path.is_file():
        raise PrivacyAuditError(f"PDF file not found: {path}")

    reader = PdfReader(str(path))
    meta = dict(reader.metadata or {})
    allowed_meta = {"/Title", "/Subject", "/Producer"}
    extra_meta = set(meta.keys()) - allowed_meta
    if extra_meta:
        raise PrivacyAuditError(f"PDF metadata contains disallowed keys: {sorted(extra_meta)}")
    for k, v in meta.items():
        _scan_text_value(str(v), f"PDF /Info {k}")

    content_stream_ids: set[tuple[int, int]] = set()
    for page in reader.pages:
        raw_contents = page.raw_get("/Contents")
        if isinstance(raw_contents, IndirectObject):
            content_stream_ids.add((raw_contents.idnum, raw_contents.generation))
        elif isinstance(raw_contents, ArrayObject):
            for entry in raw_contents:
                if isinstance(entry, IndirectObject):
                    content_stream_ids.add((entry.idnum, entry.generation))

    forbidden_dict_keys = {
        "/Metadata",
        "/URI",
        "/JS",
        "/JavaScript",
        "/EmbeddedFiles",
        "/EF",
        "/AA",
        "/OpenAction",
        "/AcroForm",
    }
    forbidden_actions = {"/Launch", "/GoToR", "/JavaScript", "/SubmitForm", "/URI"}

    visited: set[tuple[int, int]] = set()
    queue: list[tuple[Any, tuple[int, int] | None]] = [(reader.trailer, None)]
    while queue:
        obj, ref_ident = queue.pop()
        if isinstance(obj, IndirectObject):
            ident = (obj.idnum, obj.generation)
            if ident not in visited:
                visited.add(ident)
                queue.append((obj.get_object(), ident))
        elif isinstance(obj, DictionaryObject):
            bad = set(obj.keys()) & forbidden_dict_keys
            if bad:
                raise PrivacyAuditError(f"Forbidden PDF dictionary key(s) present: {sorted(bad)}")
            if str(obj.get("/S", "")) in forbidden_actions:
                raise PrivacyAuditError(f"Forbidden PDF action /S {obj.get('/S')}")
            if str(obj.get("/Type", "")) == "/EmbeddedFile":
                raise PrivacyAuditError("Forbidden /EmbeddedFile in PDF")
            if isinstance(obj, StreamObject) and (ref_ident is None or ref_ident not in content_stream_ids):
                try:
                    payload = obj.get_data()
                except Exception as exc:
                    raise PrivacyAuditError(f"Unreadable PDF stream payload: {exc}") from exc
                _scan_text_value(payload.decode("utf-8", errors="replace"), "PDF non-content stream")
                _scan_text_value(payload.decode("latin1"), "PDF non-content stream")
            for val in obj.values():
                queue.append((val, None))
        elif isinstance(obj, ArrayObject):
            for item in obj:
                queue.append((item, None))
        elif isinstance(obj, TextStringObject):
            _scan_text_value(str(obj), "PDF string object")

    for idx, page in enumerate(reader.pages, start=1):
        _scan_text_value(page.extract_text() or "", f"PDF page {idx}")


def audit_png_privacy(png_path: Path | str) -> None:
    """Verify RFC-2083 PNG chunk hygiene: strictly IHDR, IDAT, and IEND with valid CRC32 checksums."""
    path = Path(png_path)
    if not path.is_file():
        raise PrivacyAuditError(f"PNG file not found: {path}")

    size = path.stat().st_size
    if size > MAX_PNG_BYTES:
        raise PrivacyAuditError(f"PNG file exceeds {MAX_PNG_BYTES} bytes: {path}")

    raw = path.read_bytes()
    if len(raw) < 20 or not raw.startswith(PNG_SIGNATURE):
        raise PrivacyAuditError(f"Invalid RFC-2083 PNG signature in {path}")

    pos = len(PNG_SIGNATURE)
    chunk_types: list[str] = []
    while pos < len(raw):
        if pos + 12 > len(raw):
            raise PrivacyAuditError(f"Truncated PNG chunk header in {path}")
        length = int.from_bytes(raw[pos : pos + 4], "big")
        type_bytes = raw[pos + 4 : pos + 8]
        try:
            ctype = type_bytes.decode("ascii")
        except UnicodeDecodeError as exc:
            raise PrivacyAuditError(f"Non-ASCII PNG chunk type in {path}") from exc
        end_data = pos + 8 + length
        if end_data + 4 > len(raw):
            raise PrivacyAuditError(f"Truncated PNG chunk {ctype!r} payload in {path}")

        expected_crc = int.from_bytes(raw[end_data : end_data + 4], "big")
        actual_crc = zlib.crc32(raw[pos + 4 : end_data]) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            raise PrivacyAuditError(f"Invalid CRC32 on PNG chunk {ctype!r} in {path}")

        if ctype not in ALLOWED_PNG_CHUNKS:
            raise PrivacyAuditError(
                f"Forbidden PNG metadata/ancillary chunk {ctype!r} in {path}; allowed chunks are strictly IHDR, IDAT, IEND"
            )

        chunk_types.append(ctype)
        pos = end_data + 4
        if ctype == "IEND":
            if pos != len(raw):
                raise PrivacyAuditError(f"Trailing bytes after IEND chunk in {path}")
            break

    if (
        not chunk_types
        or chunk_types[0] != "IHDR"
        or chunk_types[-1] != "IEND"
        or chunk_types.count("IHDR") != 1
        or chunk_types.count("IEND") != 1
        or "IDAT" not in chunk_types
    ):
        raise PrivacyAuditError(f"Malformed PNG chunk sequence in {path}: {chunk_types}")


def _git_bytes(*args: str, cwd: Path = ROOT) -> bytes:
    return subprocess.check_output(["git", *args], cwd=cwd)


def check_git_index(*, tracked: bool = False, repo_root: Path = ROOT) -> int:
    """Audit tracked (--tracked) or staged spreadsheet, PDF, PNG, and private/ files in git."""
    raw = (
        _git_bytes("ls-files", "--cached", "-z", cwd=repo_root)
        if tracked
        else _git_bytes("diff", "--cached", "--name-only", "--diff-filter=ACMRT", "--no-renames", "-z", cwd=repo_root)
    )
    rel_paths = sorted(p.decode("utf-8", errors="surrogateescape") for p in raw.split(b"\0") if p)

    if tracked and not ALLOWED_WORKBOOKS.issubset(set(rel_paths)):
        print(
            f"Missing required tracked workbook {sorted(ALLOWED_WORKBOOKS)} in git index.",
            file=sys.stderr,
        )
        return 1

    checked = 0
    for rel in rel_paths:
        norm_rel = rel.lstrip("./")
        try:
            if norm_rel == "private" or norm_rel.startswith("private/") or "/private/" in f"/{norm_rel}":
                raise PrivacyAuditError(
                    f"Forbidden file under private/ in git index: {rel!r}; private/ must never be tracked or staged."
                )

            suffix = Path(rel).suffix.lower()
            is_sheet = suffix in SPREADSHEET_EXTENSIONS
            is_pdf = suffix == ".pdf"
            is_docs_png = suffix == ".png" and norm_rel.startswith("docs/images/")
            if not is_sheet and not is_pdf and not is_docs_png:
                continue

            if is_sheet and rel not in ALLOWED_WORKBOOKS:
                raise PrivacyAuditError(
                    f"Unapproved spreadsheet {rel!r}; keep personal or deal-specific copies under ignored private/."
                )
            if is_pdf and rel not in ALLOWED_PDFS:
                raise PrivacyAuditError(f"Unapproved PDF {rel!r}; keep confidential reports under ignored private/.")

            stage_lines = _git_bytes("ls-files", "--stage", "--", rel, cwd=repo_root).splitlines()
            if len(stage_lines) != 1 or stage_lines[0].split(b" ", 1)[0] != b"100644":
                raise PrivacyAuditError(f"Expected regular 100644 git file mode for {rel}")

            blob = _git_bytes("show", f":{rel}", cwd=repo_root)
            with TemporaryDirectory(prefix="dc-privacy-audit-") as tmpdir:
                staged_file = Path(tmpdir) / Path(rel).name
                staged_file.write_bytes(blob)
                if is_sheet:
                    audit_workbook_privacy(staged_file, enforce_synthetic_inputs=True)
                elif is_pdf:
                    audit_pdf_privacy(staged_file)
                else:
                    audit_png_privacy(staged_file)
            checked += 1
        except Exception as exc:
            print(f"{rel}: {exc}", file=sys.stderr)
            return 1

    if tracked:
        print(f"Verified {checked} tracked artifact(s) with zero privacy or metadata findings.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tracked",
        action="store_true",
        help="Audit all tracked spreadsheet, PDF, and docs/images/*.png artifacts in the git index.",
    )
    parser.add_argument(
        "--allow-custom-inputs",
        action="store_true",
        help="Allow non-synthetic Inputs values when auditing an explicit local private .xlsx copy (forbidden with --tracked or git-staged mode).",
    )
    parser.add_argument(
        "files",
        nargs="*",
        type=Path,
        help="Optional explicit .xlsx, .pdf, or .png file paths to audit directly.",
    )
    args = parser.parse_args(argv)

    if args.allow_custom_inputs and (args.tracked or not args.files):
        print(
            "--allow-custom-inputs is only permitted when auditing explicit local file paths (never with --tracked or staged git mode).",
            file=sys.stderr,
        )
        return 1

    if args.files:
        if args.tracked:
            print("Cannot combine --tracked with explicit file paths.", file=sys.stderr)
            return 1
        for file_path in args.files:
            try:
                suffix = file_path.suffix.lower()
                if suffix == ".pdf":
                    audit_pdf_privacy(file_path)
                elif suffix == ".png":
                    audit_png_privacy(file_path)
                else:
                    audit_workbook_privacy(
                        file_path,
                        enforce_synthetic_inputs=not args.allow_custom_inputs,
                    )
            except Exception as exc:
                print(f"{file_path}: {exc}", file=sys.stderr)
                return 1
        return 0

    return check_git_index(tracked=args.tracked)


if __name__ == "__main__":
    raise SystemExit(main())
