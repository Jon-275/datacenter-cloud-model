"""Positive and adversarial security/privacy tests for check_workbook_privacy.py."""

from __future__ import annotations

from collections.abc import Mapping
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile
import zlib

from lxml import etree as ET
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "tools", ROOT / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import check_workbook_privacy  # noqa: E402
from contracts import TAB_ORDER  # noqa: E402
from check_workbook_privacy import (  # noqa: E402
    EXT_PROPS_NS,
    MAIN_NS,
    PNG_SIGNATURE,
    REL_NS,
    SAFE_XML_PARSER,
    PrivacyAuditError,
    audit_pdf_privacy,
    audit_png_privacy,
    audit_workbook_privacy,
    check_git_index,
)
from test_workbook_layout import (  # noqa: E402
    build_synthetic_15tab_workbook,
    integrated_release_workbook,
)


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _inject_png_ancillary_chunk(src_png: Path, dst_png: Path, chunk_type: bytes, payload: bytes) -> None:
    raw = src_png.read_bytes()
    assert raw.startswith(PNG_SIGNATURE)
    iend_len_pos = len(raw) - 12
    assert raw[iend_len_pos + 4 : iend_len_pos + 8] == b"IEND"
    dst_png.write_bytes(raw[:iend_len_pos] + _png_chunk(chunk_type, payload) + raw[iend_len_pos:])


class WorkbookPrivacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = TemporaryDirectory(prefix="dc-priv-test-")
        cls.clean_xlsx = Path(cls._tmpdir.name) / "clean-model.xlsx"
        build_synthetic_15tab_workbook(cls.clean_xlsx)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmpdir.cleanup()

    def test_defined_name_comment_privacy(self) -> None:
        """Metric metadata is public even though a name is hidden from the grid."""
        with TemporaryDirectory() as tmpdir, ZipFile(self.clean_xlsx) as z:
            part = "xl/workbook.xml"
            root = ET.fromstring(z.read(part), SAFE_XML_PARSER)
            names = root.find(MAIN_NS + "definedNames")
            if names is None:
                names = ET.SubElement(root, MAIN_NS + "definedNames")
            ET.SubElement(
                names, MAIN_NS + "definedName", name="DCM.fin.rev", comment='["test@example.com","FY3","sum"]'
            ).text = "1"
            bad = self._mutate_zip(tmpdir, {part: ET.tostring(root)})
            with self.assertRaisesRegex(PrivacyAuditError, "Email address"):
                audit_workbook_privacy(bad, enforce_synthetic_inputs=False)

    def _mutate_zip(
        self,
        tmpdir: str,
        overrides: Mapping[str, bytes | None],
        *,
        src_xlsx: Path | None = None,
        name: str = "mutated.xlsx",
    ) -> Path:
        base_xlsx = src_xlsx or self.clean_xlsx
        mutable = dict(overrides)
        out = Path(tmpdir) / name
        with ZipFile(base_xlsx, "r") as zin, ZipFile(out, "w") as zout:
            for info in zin.infolist():
                if info.filename in mutable:
                    payload = mutable.pop(info.filename)
                    if payload is not None:
                        zout.writestr(info.filename, payload)
                else:
                    zout.writestr(info.filename, zin.read(info))
            for extra_name, payload in mutable.items():
                if payload is not None:
                    zout.writestr(extra_name, payload)
        return out

    def _sheet_part(self, sheet_name: str, *, src_xlsx: Path | None = None) -> tuple[str, ET._Element]:
        base_xlsx = src_xlsx or self.clean_xlsx
        with ZipFile(base_xlsx, "r") as zin:
            wb = ET.fromstring(zin.read("xl/workbook.xml"), SAFE_XML_PARSER)
            rels = ET.fromstring(zin.read("xl/_rels/workbook.xml.rels"), SAFE_XML_PARSER)
            rt = {r.get("Id"): r.get("Target", "") for r in rels}
            for s_el in wb.find(MAIN_NS + "sheets"):
                if s_el.get("name") == sheet_name:
                    tgt = rt[s_el.get(REL_NS + "id")]
                    part = tgt.lstrip("/") if tgt.startswith("/") else f"xl/{tgt}"
                    return part, ET.fromstring(zin.read(part), SAFE_XML_PARSER)
        raise KeyError(sheet_name)

    def _inject_cell_text(
        self,
        sheet_name: str,
        coord: str,
        text: str,
        *,
        as_formula: bool = False,
        src_xlsx: Path | None = None,
    ) -> dict[str, bytes]:
        part, sroot = self._sheet_part(sheet_name, src_xlsx=src_xlsx)
        sdata = sroot.find(MAIN_NS + "sheetData")
        row_num = "".join(ch for ch in coord if ch.isdigit())
        row_el = sdata.find(f"{MAIN_NS}row[@r='{row_num}']")
        if row_el is None:
            row_el = ET.SubElement(sdata, MAIN_NS + "row", r=row_num)
        c_el = row_el.find(f"{MAIN_NS}c[@r='{coord}']")
        if c_el is None:
            c_el = ET.SubElement(row_el, MAIN_NS + "c", r=coord)
        for ch in list(c_el):
            c_el.remove(ch)
        if as_formula:
            c_el.attrib.pop("t", None)
            ET.SubElement(c_el, MAIN_NS + "f").text = text
        else:
            c_el.set("t", "inlineStr")
            ET.SubElement(ET.SubElement(c_el, MAIN_NS + "is"), MAIN_NS + "t").text = text
        return {part: ET.tostring(sroot, encoding="UTF-8", xml_declaration=True)}

    def test_clean_synthetic_and_integrated_workbooks_pass_privacy_audit(self) -> None:
        summary = audit_workbook_privacy(self.clean_xlsx, enforce_synthetic_inputs=False)
        self.assertEqual(summary["sheets"], len(TAB_ORDER))
        self.assertGreater(summary["hyperlinks"], 15)
        self.assertEqual(check_workbook_privacy.main(["--allow-custom-inputs", str(self.clean_xlsx)]), 0)

        rel = integrated_release_workbook()
        self.assertIsNotNone(rel)
        assert rel is not None
        rel_summary = audit_workbook_privacy(rel, enforce_synthetic_inputs=True)
        self.assertEqual(rel_summary["sheets"], len(TAB_ORDER))
        self.assertEqual(check_workbook_privacy.main([str(rel)]), 0)

    def test_inputs_navigation_labels_do_not_allow_arbitrary_literals(self) -> None:
        rel = integrated_release_workbook()
        assert rel is not None
        with TemporaryDirectory() as tmpdir:
            bad = self._mutate_zip(
                tmpdir,
                self._inject_cell_text("Inputs", "E3", "Private campus pricing", src_xlsx=rel),
                src_xlsx=rel,
            )
            with self.assertRaisesRegex(PrivacyAuditError, "Non-synthetic Inputs!E3"):
                audit_workbook_privacy(bad, enforce_synthetic_inputs=True)

    def test_release_requires_synthetic_defaults_on_every_editable_sheet(self) -> None:
        """Changed numeric inputs fail release mode and remain valid in a private copy."""
        release = integrated_release_workbook()
        assert release is not None
        cases = (
            ("Inputs", "E132", "125"),
            ("Corporate Roll-Up", "F6", "101"),
            ("Chip & Cooling Specs", "F6", "33"),
            ("Sensitivities", "C17", "0.66"),
        )
        for sheet_name, coord, changed_value in cases:
            with self.subTest(sheet=sheet_name, coordinate=coord), TemporaryDirectory() as tmpdir:
                part, root = self._sheet_part(sheet_name, src_xlsx=release)
                literal = root.find(f".//{MAIN_NS}c[@r='{coord}']/{MAIN_NS}v")
                assert literal is not None
                self.assertNotEqual(literal.text, changed_value)
                literal.text = changed_value
                candidate = self._mutate_zip(tmpdir, {part: ET.tostring(root)}, src_xlsx=release)
                with self.assertRaisesRegex(PrivacyAuditError, f"Non-synthetic {sheet_name}!{coord}"):
                    audit_workbook_privacy(candidate)
                self.assertEqual(check_workbook_privacy.main(["--allow-custom-inputs", str(candidate)]), 0)

    def test_private_site_and_evidence_do_not_ship(self) -> None:
        """Both free text fields stay private even if the price is unchanged."""
        release = integrated_release_workbook()
        assert release is not None
        for addr in ("F178", "G183"):
            with self.subTest(addr=addr), TemporaryDirectory() as scratch:
                part, root = self._sheet_part("Inputs", src_xlsx=release)
                cell = root.find(f".//{MAIN_NS}c[@r='{addr}']")
                assert cell is not None
                cell.set("t", "inlineStr")
                ET.SubElement(ET.SubElement(cell, MAIN_NS + "is"), MAIN_NS + "t").text = "Private example"
                path = self._mutate_zip(scratch, {part: ET.tostring(root)}, src_xlsx=release)
                with self.assertRaisesRegex(PrivacyAuditError, f"Non-synthetic Inputs!{addr}"):
                    audit_workbook_privacy(path)

    def test_release_checks_editable_coordinates_against_the_reference(self) -> None:
        """Cell style changes cannot hide an edited value or introduce a new input."""
        release = integrated_release_workbook()
        assert release is not None
        sheet_name = "Corporate Roll-Up"
        for coord, copy_style_from, expected in (
            ("F6", "C6", "Missing editable cell"),
            ("C6", "F6", "Unexpected editable cell"),
        ):
            with self.subTest(coordinate=coord), TemporaryDirectory() as tmpdir:
                part, root = self._sheet_part(sheet_name, src_xlsx=release)
                cell = root.find(f".//{MAIN_NS}c[@r='{coord}']")
                style_source = root.find(f".//{MAIN_NS}c[@r='{copy_style_from}']")
                assert cell is not None and style_source is not None
                cell.set("s", style_source.get("s", "0"))
                candidate = self._mutate_zip(tmpdir, {part: ET.tostring(root)}, src_xlsx=release)
                with self.assertRaisesRegex(PrivacyAuditError, f"{expected}: {sheet_name}!{coord}"):
                    audit_workbook_privacy(candidate)

    def test_release_requires_the_canonical_active_input_formula(self) -> None:
        """A protected active value must continue to select its synthetic deal input."""
        release = integrated_release_workbook()
        assert release is not None
        with TemporaryDirectory() as tmpdir:
            part, root = self._sheet_part("Inputs", src_xlsx=release)
            formula = root.find(f".//{MAIN_NS}c[@r='C8']/{MAIN_NS}f")
            assert formula is not None
            self.assertNotEqual(formula.text, "1")
            formula.text = "1"
            candidate = self._mutate_zip(tmpdir, {part: ET.tostring(root)}, src_xlsx=release)
            with self.assertRaisesRegex(PrivacyAuditError, "Non-synthetic Inputs!C8"):
                audit_workbook_privacy(candidate)

    def test_adversarial_nonsynthetic_inputs_strings_numbers_and_selectors_rejected(self) -> None:
        rel = integrated_release_workbook()
        self.assertIsNotNone(rel)
        assert rel is not None

        # 1. Counterparty / deal string in Inputs!E6 (without @ or CONFIDENTIAL keyword)
        with TemporaryDirectory() as tmpdir:
            bad_str = self._mutate_zip(
                tmpdir,
                self._inject_cell_text(
                    "Inputs",
                    "E6",
                    "Acme Hyperscale Northern Virginia Term Sheet $187.50/kW-mo",
                    src_xlsx=rel,
                ),
                src_xlsx=rel,
            )
            with self.assertRaisesRegex(PrivacyAuditError, "Non-synthetic Inputs!E6"):
                audit_workbook_privacy(bad_str)

        # 2. Mutated numeric assumption in Inputs!E10 = 175.5 and Inputs!C4 = 4
        for coord, mutated_num in (("E10", "175.5"), ("C4", "4"), ("C5", "3")):
            with self.subTest(coord=coord), TemporaryDirectory() as tmpdir:
                part, sroot = self._sheet_part("Inputs", src_xlsx=rel)
                c_el = sroot.find(f".//{MAIN_NS}c[@r='{coord}']")
                self.assertIsNotNone(c_el)
                assert c_el is not None
                for ch in list(c_el):
                    if ch.tag != MAIN_NS + "v":
                        c_el.remove(ch)
                c_el.attrib.pop("t", None)
                v_el = c_el.find(MAIN_NS + "v")
                if v_el is None:
                    v_el = ET.SubElement(c_el, MAIN_NS + "v")
                v_el.text = mutated_num
                bad_num = self._mutate_zip(
                    tmpdir,
                    {part: ET.tostring(sroot, encoding="UTF-8", xml_declaration=True)},
                    src_xlsx=rel,
                )
                with self.assertRaisesRegex(PrivacyAuditError, rf"Non-synthetic Inputs!{coord}"):
                    audit_workbook_privacy(bad_num)
                err_num = StringIO()
                with redirect_stderr(err_num):
                    self.assertEqual(check_workbook_privacy.main([str(bad_num)]), 1)
                self.assertEqual(check_workbook_privacy.main(["--allow-custom-inputs", str(bad_num)]), 0)

        # 3. Mutated stress matrix cell on Inputs (Cols E:H)
        with TemporaryDirectory() as tmpdir:
            part, sroot = self._sheet_part("Inputs", src_xlsx=rel)
            mutated_stress_coord = None
            for c_el in sroot.iter(MAIN_NS + "c"):
                r_attr = c_el.get("r", "")
                f_el = c_el.find(MAIN_NS + "f")
                if (
                    r_attr.startswith("C")
                    and f_el is not None
                    and "INDEX(E" in (f_el.text or "")
                    and "$K$7" in (f_el.text or "")
                ):
                    row_digits = r_attr[1:]
                    mutated_stress_coord = f"F{row_digits}"
                    target_c = sroot.find(f".//{MAIN_NS}c[@r='{mutated_stress_coord}']/{MAIN_NS}v")
                    self.assertIsNotNone(target_c)
                    assert target_c is not None
                    target_c.text = "9.99"
                    break
            self.assertIsNotNone(mutated_stress_coord)
            bad_stress = self._mutate_zip(
                tmpdir,
                {part: ET.tostring(sroot, encoding="UTF-8", xml_declaration=True)},
                src_xlsx=rel,
            )
            with self.assertRaisesRegex(PrivacyAuditError, rf"Non-synthetic Inputs!{mutated_stress_coord}"):
                audit_workbook_privacy(bad_stress)

        # 4. --allow-custom-inputs is forbidden with --tracked and staged git mode
        err_buf = StringIO()
        with redirect_stderr(err_buf):
            self.assertEqual(check_workbook_privacy.main(["--tracked", "--allow-custom-inputs"]), 1)
            self.assertEqual(check_workbook_privacy.main(["--allow-custom-inputs"]), 1)

    def test_adversarial_password_protection_workbook_protection_and_hidden_formulas_rejected(self) -> None:
        # 1. sheetProtection password/hash attributes
        with TemporaryDirectory() as tmpdir:
            part, sroot = self._sheet_part("Inputs")
            sp = sroot.find(MAIN_NS + "sheetProtection")
            self.assertIsNotNone(sp)
            assert sp is not None
            sp.set("password", "83AF")
            sp.set("algorithmName", "SHA-512")
            sp.set("hashValue", "deadbeef==")
            bad_pw = self._mutate_zip(tmpdir, {part: ET.tostring(sroot, encoding="UTF-8", xml_declaration=True)})
            with self.assertRaisesRegex(PrivacyAuditError, "sheetProtection.*password|hashValue"):
                audit_workbook_privacy(bad_pw, enforce_synthetic_inputs=False)

        # 2. hidden="1" formula hiding in xl/styles.xml
        with TemporaryDirectory() as tmpdir, ZipFile(self.clean_xlsx, "r") as zin:
            styles = ET.fromstring(zin.read("xl/styles.xml"), SAFE_XML_PARSER)
            first_prot = next(styles.iter(MAIN_NS + "protection"))
            first_prot.set("hidden", "1")
            bad_hidden = self._mutate_zip(
                tmpdir,
                {"xl/styles.xml": ET.tostring(styles, encoding="UTF-8", xml_declaration=True)},
            )
            with self.assertRaisesRegex(PrivacyAuditError, "hidden"):
                audit_workbook_privacy(bad_hidden, enforce_synthetic_inputs=False)

        # 3. workbookProtection in xl/workbook.xml
        with TemporaryDirectory() as tmpdir, ZipFile(self.clean_xlsx, "r") as zin:
            wb_root = ET.fromstring(zin.read("xl/workbook.xml"), SAFE_XML_PARSER)
            ET.SubElement(wb_root, MAIN_NS + "workbookProtection", lockStructure="1")
            bad_wbp = self._mutate_zip(
                tmpdir,
                {"xl/workbook.xml": ET.tostring(wb_root, encoding="UTF-8", xml_declaration=True)},
            )
            with self.assertRaisesRegex(PrivacyAuditError, "workbookProtection"):
                audit_workbook_privacy(bad_wbp, enforce_synthetic_inputs=False)

    def test_adversarial_pdf_xmp_metadata_and_noncontent_stream_leaks_rejected(self) -> None:
        src_pdf = ROOT / "docs" / "examples" / "datacenter-ic-example.pdf"
        self.assertTrue(src_pdf.is_file())
        audit_pdf_privacy(src_pdf)

        def _clean_writer_clone() -> PdfWriter:
            writer = PdfWriter(clone_from=str(src_pdf))
            writer.add_metadata(
                {
                    "/Title": "Synthetic 100 MW Data Center & Neocloud IC Report",
                    "/Subject": "Four-page synthetic reference summary and assumption record",
                    "/Producer": "datacenter-cloud-model deterministic PDF writer",
                }
            )
            info_ref = writer._info
            info_obj = info_ref.get_object() if hasattr(info_ref, "get_object") else info_ref
            for k in list(info_obj.keys()):
                if str(k) not in ("/Title", "/Subject", "/Producer"):
                    del info_obj[k]
            return writer

        # 1. XMP /Metadata stream attached to /Catalog
        with TemporaryDirectory() as tmpdir:
            writer = _clean_writer_clone()
            xmp_stream = DecodedStreamObject()
            xmp_stream.set_data(
                b"<x:xmpmeta><dc:creator>analyst@private-equity-firm.com (/Users/analyst/OneDrive/secret.xlsx)</dc:creator></x:xmpmeta>"
            )
            xmp_stream[NameObject("/Type")] = NameObject("/Metadata")
            xmp_stream[NameObject("/Subtype")] = NameObject("/XML")
            writer._root_object[NameObject("/Metadata")] = writer._add_object(xmp_stream)
            bad_xmp = Path(tmpdir) / "xmp_leak.pdf"
            with bad_xmp.open("wb") as fh:
                writer.write(fh)
            with self.assertRaisesRegex(PrivacyAuditError, "Metadata"):
                audit_pdf_privacy(bad_xmp)

        # 2. Custom non-content StreamObject (under /PieceInfo, without /Metadata key) leaking path
        with TemporaryDirectory() as tmpdir:
            writer2 = _clean_writer_clone()
            custom_stream = DecodedStreamObject()
            custom_stream.set_data(b"Author workstation: /Users/analyst/Dropbox/proprietary-term-sheet.xlsx")
            writer2._root_object[NameObject("/PieceInfo")] = DictionaryObject(
                {NameObject("/PrivateBlob"): writer2._add_object(custom_stream)}
            )
            bad_stream = Path(tmpdir) / "stream_leak.pdf"
            with bad_stream.open("wb") as fh:
                writer2.write(fh)
            with self.assertRaisesRegex(PrivacyAuditError, "path"):
                audit_pdf_privacy(bad_stream)

    def test_adversarial_png_ancillary_chunks_rejected(self) -> None:
        src_png = ROOT / "docs" / "images" / "summary.png"
        self.assertTrue(src_png.is_file())
        audit_png_privacy(src_png)
        self.assertEqual(check_workbook_privacy.main([str(src_png)]), 0)

        with TemporaryDirectory() as tmpdir:
            bad_text_png = Path(tmpdir) / "with_text.png"
            _inject_png_ancillary_chunk(src_png, bad_text_png, b"tEXt", b"Author\x00analyst@firm.com")
            with self.assertRaisesRegex(PrivacyAuditError, "tEXt"):
                audit_png_privacy(bad_text_png)
            err_png = StringIO()
            with redirect_stderr(err_png):
                self.assertEqual(check_workbook_privacy.main([str(bad_text_png)]), 1)

            bad_time_png = Path(tmpdir) / "with_time.png"
            _inject_png_ancillary_chunk(src_png, bad_time_png, b"tIME", b"\x07\xea\x0b\x19\x0c\x00\x00")
            with self.assertRaisesRegex(PrivacyAuditError, "tIME"):
                audit_png_privacy(bad_time_png)

    def test_adversarial_paths_emails_secrets_confidential_and_tool_tokens_rejected(self) -> None:
        encoded_tool = bytes.fromhex("63686174677074").decode("ascii")
        cases = [
            ("unix_path", self._inject_cell_text("Inputs", "J8", "/Users/analyst/deals/quote.xlsx"), "path"),
            ("win_onedrive", self._inject_cell_text("Inputs", "J8", r"C:\Users\analyst\OneDrive\deal.xlsx"), "path"),
            (
                "formula_path",
                self._inject_cell_text("Inputs", "J8", '="/home/dealdesk/secret"', as_formula=True),
                "path",
            ),
            ("email", self._inject_cell_text("Summary", "B148", "Contact sponsor@private-equity-firm.com"), "Email"),
            (
                "api_secret",
                self._inject_cell_text("Inputs", "J8", "Bearer " + "s" + "k-live_99887766554433221100"),
                "Secret",
            ),
            ("confidential", self._inject_cell_text("Summary", "B148", "CONFIDENTIAL — UNDER NDA"), "Confidential"),
            (
                "tool_token",
                self._inject_cell_text("Summary", "B148", f"Authored with {encoded_tool}"),
                "tool-attribution",
            ),
        ]
        for label, patch_map, expected_msg in cases:
            with self.subTest(case=label), TemporaryDirectory() as tmpdir:
                bad_path = self._mutate_zip(tmpdir, patch_map)
                with self.assertRaisesRegex(PrivacyAuditError, expected_msg):
                    audit_workbook_privacy(bad_path, enforce_synthetic_inputs=False)

    def test_adversarial_forbidden_ooxml_parts_and_metadata_rejected(self) -> None:
        forbidden_parts = [
            ("vba", {"xl/vbaProject.bin": b"VBA"}, "Forbidden"),
            ("ext_link", {"xl/externalLinks/externalLink1.xml": b"<externalLink/>"}, "Forbidden"),
            ("printer", {"xl/printerSettings/printerSettings1.bin": b"\x00"}, "Forbidden"),
            ("comments", {"xl/comments1.xml": b"<comments/>"}, "Forbidden"),
            ("custom_props", {"docProps/custom.xml": b"<Properties/>"}, "Forbidden"),
            ("calc_chain", {"xl/calcChain.xml": b"<calcChain/>"}, "Forbidden"),
            ("mixed_case_ext", {"XL/EXTERNALlinks/ExternalLink1.XML": b"<externalLink/>"}, "Forbidden"),
            ("mixed_case_props", {"DOCPROPS/CUSTOM.XML": b"<Properties/>"}, "Forbidden"),
        ]
        for label, extra, msg in forbidden_parts:
            with self.subTest(part=label), TemporaryDirectory() as tmpdir:
                bad = self._mutate_zip(tmpdir, extra)
                with self.assertRaisesRegex(PrivacyAuditError, msg):
                    audit_workbook_privacy(bad, enforce_synthetic_inputs=False)

        # Non-empty docProps/core.xml
        with TemporaryDirectory() as tmpdir:
            dirty_core = (
                b'<?xml version="1.0" encoding="UTF-8"?>'
                b'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                b'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:creator>Analyst</dc:creator></cp:coreProperties>'
            )
            bad = self._mutate_zip(tmpdir, {"docProps/core.xml": dirty_core})
            with self.assertRaisesRegex(PrivacyAuditError, "core.xml"):
                audit_workbook_privacy(bad, enforce_synthetic_inputs=False)

        # Company property in docProps/app.xml
        with TemporaryDirectory() as tmpdir, ZipFile(self.clean_xlsx, "r") as zin:
            app_root = ET.fromstring(zin.read("docProps/app.xml"), SAFE_XML_PARSER)
            ET.SubElement(app_root, EXT_PROPS_NS + "Company").text = "Private Corp"
            bad = self._mutate_zip(
                tmpdir, {"docProps/app.xml": ET.tostring(app_root, encoding="UTF-8", xml_declaration=True)}
            )
            with self.assertRaisesRegex(PrivacyAuditError, "extended properties"):
                audit_workbook_privacy(bad, enforce_synthetic_inputs=False)

    def test_adversarial_external_hyperlinks_orphaned_strings_start_here_formula_and_xxe(self) -> None:
        # 1. External hyperlink relationship in sheet rels
        part, sroot = self._sheet_part("Inputs")
        hl_container = sroot.find(MAIN_NS + "hyperlinks")
        if hl_container is None:
            hl_container = ET.SubElement(sroot, MAIN_NS + "hyperlinks")
        ET.SubElement(hl_container, MAIN_NS + "hyperlink", ref="A1", attrib={REL_NS + "id": "rId99"})
        rels_xml = (
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            b'<Relationship Id="rId99" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" '
            b'Target="https://example.com" TargetMode="External"/></Relationships>'
        )
        rel_part = f"xl/worksheets/_rels/{Path(part).name}.rels"
        with TemporaryDirectory() as tmpdir:
            bad = self._mutate_zip(
                tmpdir,
                {
                    part: ET.tostring(sroot, encoding="UTF-8", xml_declaration=True),
                    rel_part: rels_xml,
                },
            )
            with self.assertRaisesRegex(PrivacyAuditError, "External"):
                audit_workbook_privacy(bad, enforce_synthetic_inputs=False)

        # 2. Unused / orphaned shared string
        ss_xml = (
            f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<sst xmlns="{MAIN_NS[1:-1]}" count="0" uniqueCount="1"><si><t>Hidden leftover note</t></si></sst>'
        ).encode("utf-8")
        with TemporaryDirectory() as tmpdir:
            bad = self._mutate_zip(tmpdir, {"xl/sharedStrings.xml": ss_xml})
            with self.assertRaisesRegex(PrivacyAuditError, "unused or orphaned"):
                audit_workbook_privacy(bad, enforce_synthetic_inputs=False)

        # 3. Formula injected on Start Here
        with TemporaryDirectory() as tmpdir:
            bad = self._mutate_zip(tmpdir, self._inject_cell_text("Start Here", "B15", "='Inputs'!C4", as_formula=True))
            with self.assertRaisesRegex(PrivacyAuditError, "Start Here!B15"):
                audit_workbook_privacy(bad, enforce_synthetic_inputs=False)

        # 4. Unsafe path traversal entry & XXE <!DOCTYPE declaration
        with TemporaryDirectory() as tmpdir:
            bad_trav = self._mutate_zip(tmpdir, {"../escape.xml": b"<x/>"})
            with self.assertRaisesRegex(PrivacyAuditError, "Unsafe zip entry"):
                audit_workbook_privacy(bad_trav, enforce_synthetic_inputs=False)

            xxe_core = b'<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe "secret">]><coreProperties/>'
            bad_xxe = self._mutate_zip(tmpdir, {"docProps/core.xml": xxe_core}, name="xxe.xlsx")
            with self.assertRaisesRegex(PrivacyAuditError, "DTD or entity"):
                audit_workbook_privacy(bad_xxe, enforce_synthetic_inputs=False)

    def test_git_tracked_and_staged_gate_rejects_extra_spreadsheets_private_files_and_dirty_pngs(self) -> None:
        rel = integrated_release_workbook()
        self.assertIsNotNone(rel)
        assert rel is not None
        rel_bytes = rel.read_bytes()
        clean_png_bytes = (ROOT / "docs" / "images" / "summary.png").read_bytes()

        # 1. Extra unapproved spreadsheet rejected
        def fake_git_extra(*args: str, cwd: Path = ROOT) -> bytes:
            if args[:2] == ("ls-files", "--cached"):
                return b"workbook/datacenter-neocloud-model.xlsx\0deal-copy.xlsx\0"
            if args[:2] == ("ls-files", "--stage"):
                return b"100644 e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 0\tworkbook/datacenter-neocloud-model.xlsx\n"
            if args[:1] == ("show",):
                return rel_bytes
            return b""

        err = StringIO()
        with patch.object(check_workbook_privacy, "_git_bytes", side_effect=fake_git_extra), redirect_stderr(err):
            rc = check_git_index(tracked=True)
        self.assertEqual(rc, 1)
        self.assertIn("Unapproved spreadsheet", err.getvalue())

        # 2. Staged file under private/ (even .txt or .docx) rejected
        def fake_git_private(*args: str, cwd: Path = ROOT) -> bytes:
            if args[:2] == ("diff", "--cached"):
                return b"private/customer-term-sheet.txt\0"
            return b""

        err_priv = StringIO()
        with (
            patch.object(check_workbook_privacy, "_git_bytes", side_effect=fake_git_private),
            redirect_stderr(err_priv),
        ):
            rc_priv = check_git_index(tracked=False)
        self.assertEqual(rc_priv, 1)
        self.assertIn("private/", err_priv.getvalue())

        # 3. Staged dirty PNG under docs/images/ rejected
        with TemporaryDirectory() as tmpdir:
            dirty_png = Path(tmpdir) / "summary.png"
            _inject_png_ancillary_chunk(ROOT / "docs" / "images" / "summary.png", dirty_png, b"tEXt", b"Comment\x00x")
            dirty_png_bytes = dirty_png.read_bytes()

        def fake_git_dirty_png(*args: str, cwd: Path = ROOT) -> bytes:
            if args[:2] == ("diff", "--cached"):
                return b"docs/images/summary.png\0"
            if args[:2] == ("ls-files", "--stage"):
                return b"100644 e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 0\tdocs/images/summary.png\n"
            if args[:1] == ("show",):
                return dirty_png_bytes
            return b""

        err_png = StringIO()
        with (
            patch.object(check_workbook_privacy, "_git_bytes", side_effect=fake_git_dirty_png),
            redirect_stderr(err_png),
        ):
            rc_png = check_git_index(tracked=False)
        self.assertEqual(rc_png, 1)
        self.assertIn("tEXt", err_png.getvalue())

        # 4. Clean tracked workbook + PNG pass
        def fake_git_clean(*args: str, cwd: Path = ROOT) -> bytes:
            if args[:2] == ("ls-files", "--cached"):
                return b"workbook/datacenter-neocloud-model.xlsx\0docs/images/summary.png\0README.md\0"
            if args[:2] == ("ls-files", "--stage"):
                target = args[-1]
                return f"100644 e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 0\t{target}\n".encode("utf-8")
            if args[:1] == ("show",):
                return clean_png_bytes if args[1].endswith(".png") else rel_bytes
            return b""

        with patch.object(check_workbook_privacy, "_git_bytes", side_effect=fake_git_clean):
            self.assertEqual(check_git_index(tracked=True), 0)


if __name__ == "__main__":
    unittest.main()
