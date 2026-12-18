"""Comprehensive positive and adversarial tests for the 4-page Tagged PDF 1.7 & PNG renderer (see README.md)."""

from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
import hashlib
import math
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
from threading import Event
from unicodedata import normalize
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from lxml import etree as ET
from openpyxl import Workbook, load_workbook
from openpyxl.utils.cell import get_column_letter
import pdfplumber
from PIL import Image
from pypdf import PdfReader
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, TextStringObject

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "tools", ROOT / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from build_workbook import build_model_workbook  # noqa: E402
from check_workbook_privacy import PrivacyAuditError, audit_pdf_privacy, audit_png_privacy  # noqa: E402
from excel_eval import evaluate_and_inject_cached_values  # noqa: E402
from render_ic_report import (  # noqa: E402
    C_AMBER,
    C_NAVY,
    C_TEAL,
    FOOTER_LEFT_TEXT,
    PAGE_PNG_NAMES,
    ChartSpec,
    _ContentStream,
    _build_social_preview_pdf,
    _draw_chart_panel,
    _extract_charts,
    _matches_formula_display,
    _parse_summary_pages,
    _promote_report_bundle,
    _read_summary_structure,
    format_cell_display,
    render_ic_pdf_and_previews,
)
from test_workbook_layout import (  # noqa: E402
    integrated_release_workbook,
)
from workbook_layout import MAIN_NS, REL_NS, SAFE_XML_PARSER  # noqa: E402


@dataclass(frozen=True)
class _ExpectedChartData:
    categories: tuple[str, ...]
    bar_series: tuple[tuple[float | None, ...], ...]
    stacked: bool = False
    line_values: tuple[float, ...] = ()
    floor: float | None = None


def _tokens(text: str) -> list[str]:
    return re.findall(r"[\w$%]+|[^\w\s]", normalize("NFKC", text))


def _independent_axis_max(raw_max: float) -> float:
    if raw_max <= 0:
        return 4.0
    target = raw_max * 1.08
    exp = math.floor(math.log10(target))
    base = 10.0**exp
    for mult in (1.0, 1.2, 1.6, 2.0, 2.4, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0):
        if mult * base >= target:
            return mult * base
    return 16.0 * base


def _find_exact_or_prefix_row(ws, exact: str, prefix: str | None = None) -> int:
    for r in range(1, ws.max_row + 1):
        val = ws.cell(r, 1).value
        if not isinstance(val, str):
            continue
        s = val.strip()
        if s == exact or (prefix is not None and s.startswith(prefix)):
            return r
    raise AssertionError(f"Missing expected row {exact!r} on {ws.title}")


def _cell_float(ws, r: int, c: int) -> float:
    v = ws.cell(r, c).value
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        raise AssertionError(f"Expected numeric value at {ws.title}!R{r}C{c}, got {v!r}")
    return float(v)


def _independent_workbook_charts(xlsx_path: Path) -> tuple[_ExpectedChartData, _ExpectedChartData, _ExpectedChartData]:
    """Extract expected chart series directly via openpyxl without calling render_ic_report._extract_charts."""
    with xlsx_path.open("rb") as fh:
        wb = load_workbook(fh, data_only=True)
        try:
            ws_ts = wb["Three Statements"]
            r_rev = _find_exact_or_prefix_row(ws_ts, "Total Revenue")
            r_ebitda = _find_exact_or_prefix_row(ws_ts, "Adjusted EBITDA")
            fy = tuple(ws_ts.cell(4, i).value for i in range(5, 15))
            rev_s = tuple(_cell_float(ws_ts, r_rev, 5 + i) for i in range(10))
            eb_s = tuple(_cell_float(ws_ts, r_ebitda, 5 + i) for i in range(10))
            c1 = _ExpectedChartData(fy, (rev_s, eb_s))

            ws_ue = wb["Unit Economics"]
            hdr_map = {str(ws_ue.cell(5, c).value or "").strip(): c for c in range(1, ws_ue.max_column + 1)}
            c_hw = hdr_map["HW D&A ($/hr)"]
            c_fp = hdr_map["Fac+Pwr+Ops ($/hr)"]
            c_in = hdr_map["Debt Int ($/hr)"]
            c_rt = hdr_map["Commit Rate ($/hr)"]
            hw_s = tuple(_cell_float(ws_ue, 6 + i, c_hw) for i in range(9))
            fp_s = tuple(_cell_float(ws_ue, 6 + i, c_fp) for i in range(9))
            in_s = tuple(_cell_float(ws_ue, 6 + i, c_in) for i in range(9))
            rt_s = tuple(_cell_float(ws_ue, 6 + i, c_rt) for i in range(9))
            skus = ("H200", "B200", "GB200", "GB300", "Rubin", "MI355X", "Helios", "TPU v7", "Trainium3")
            c2 = _ExpectedChartData(skus, (hw_s, fp_s, in_s), stacked=True, line_values=rt_s)

            ws_debt = wb["Debt & Preferred"]
            debt_years = tuple(ws_debt.cell(4, i).value for i in range(5, 15))
            dscr_row = _find_exact_or_prefix_row(ws_debt, "Consolidated Debt Service Coverage Ratio (DSCR)")
            service_row = _find_exact_or_prefix_row(ws_debt, "Total Cash Debt Service (P + I)")
            dscr = tuple(
                _cell_float(ws_debt, dscr_row, col) if _cell_float(ws_debt, service_row, col) > 0.05 else None
                for col in range(5, 15)
            )
            inputs = wb["Inputs"]
            floor_row = _find_exact_or_prefix_row(inputs, "Lender Minimum DSCR Covenant & Sizing Target")
            coverage_years = tuple(
                year + ("+" if 2 <= index <= 5 else "") + ("*" if ratio is None else "")
                for index, (year, ratio) in enumerate(zip(debt_years, dscr, strict=True))
            )
            c3 = _ExpectedChartData(coverage_years, (dscr,), floor=_cell_float(inputs, floor_row, 3))
            return c1, c2, c3
        finally:
            wb.close()


def verify_pdf_and_workbook_reconciliation(xlsx_path: Path, pdf_path: Path) -> None:
    """Assert full Tagged PDF 1.7 structure, security hygiene, cell-for-cell Summary parity, and <0.5pt bar/line geometry."""
    audit_pdf_privacy(pdf_path)

    reader = PdfReader(str(pdf_path))
    if len(reader.pages) != 4:
        raise AssertionError(f"Expected 4 PDF pages, got {len(reader.pages)}")
    if set(reader.metadata or {}) != {"/Title", "/Subject", "/Producer"}:
        raise AssertionError(f"Unexpected PDF /Info keys: {set(reader.metadata or {})}")

    root_obj = reader.root_object
    if root_obj.get("/Lang") != "en-US":
        raise AssertionError("PDF /Catalog missing /Lang (en-US)")
    mark_info = root_obj.get("/MarkInfo")
    if not mark_info or not mark_info.get("/Marked"):
        raise AssertionError("PDF /Catalog missing /MarkInfo << /Marked true >>")
    if "/StructTreeRoot" not in root_obj:
        raise AssertionError("PDF /Catalog missing /StructTreeRoot")
    if len(reader.outline) != 4:
        raise AssertionError(f"Expected 4 /Outlines bookmarks, got {len(reader.outline)}")

    for index, bookmark in enumerate(reader.outline):
        if reader.get_destination_page_number(bookmark) != index:
            raise AssertionError(f"Bookmark {index + 1} does not target its page")

    tree = root_obj["/StructTreeRoot"]
    sections = tree["/K"][0].get_object()["/K"]
    parents = tree["/ParentTree"]["/Nums"]
    for index, (page, node) in enumerate(zip(reader.pages, sections, strict=True)):
        roles = ("/H1", "/Table", "/Figure") if index < 3 else ("/H1", "/Table")
        children = node.get_object()["/K"]
        if page["/StructParents"] != index or parents[2 * index] != index or parents[2 * index + 1] != children:
            raise AssertionError(f"Page {index + 1} has inconsistent tagged-content parent references")
        stream = page.get_contents().get_data()
        for mcid, (role, ref) in enumerate(zip(roles, children, strict=True)):
            item = ref.get_object()
            if item["/S"] != role or item["/K"] != mcid or item.raw_get("/Pg") != page.indirect_reference:
                raise AssertionError(f"Page {index + 1} has an invalid reading-order entry for {role}")
            if f"{role} <</MCID {mcid}>> BDC".encode("ascii") not in stream:
                raise AssertionError(f"Page {index + 1} is missing marked content for {role}")

    # Walk full PDF object graph to verify structure tags (/Document, /Sect, /Table, /Figure /Alt) & forbidden keys
    struct_roles: Counter[str] = Counter()
    figure_alts: list[str] = []
    visited: set[tuple[int, int]] = set()
    queue = [reader.trailer]
    while queue:
        obj = queue.pop()
        if isinstance(obj, IndirectObject):
            key = (obj.idnum, obj.generation)
            if key not in visited:
                visited.add(key)
                queue.append(obj.get_object())
        elif isinstance(obj, DictionaryObject):
            forbidden = set(obj.keys()) & {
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
            if forbidden:
                raise AssertionError(f"Forbidden PDF dictionary keys found: {forbidden}")
            if obj.get("/Type") == "/StructElem":
                s_role = str(obj.get("/S", ""))
                struct_roles[s_role] += 1
                if s_role == "/Figure":
                    alt = str(obj.get("/Alt", "")).strip()
                    if not alt:
                        raise AssertionError("Tagged /Figure missing /Alt description")
                    figure_alts.append(alt)
            queue.extend(obj.values())
        elif isinstance(obj, ArrayObject):
            queue.extend(obj)
        elif isinstance(obj, TextStringObject):
            pass

    if (
        struct_roles["/Document"] != 1
        or struct_roles["/Sect"] != 4
        or struct_roles["/Table"] < 4
        or len(figure_alts) != 3
    ):
        raise AssertionError(
            f"Incomplete Tagged PDF structure tree: roles={dict(struct_roles)}, alts={len(figure_alts)}"
        )

    # Reconcile Summary B2:I<last_row> cell-for-cell & check vector chart geometry (< 0.5 pt bars, < 0.25 pt lines)
    breaks, last_row, merges, _ = _read_summary_structure(xlsx_path)
    merge_covered: set[tuple[int, int]] = set()
    for c1, r1, c2, r2 in merges:
        if c2 < 2 or c1 > 9:
            continue
        mc1 = max(2, c1)
        mc2 = min(9, c2)
        for rr in range(r1, r2 + 1):
            start_c = mc1 + 1 if (rr == r1 and c1 >= 2) else mc1
            for cc in range(start_c, mc2 + 1):
                merge_covered.add((rr, cc))

    with xlsx_path.open("rb") as fh:
        wb = load_workbook(fh, data_only=True)
        try:
            ws_sum = wb["Summary"]
            max_pop = last_row
            for rr in range(2, max(last_row, ws_sum.max_row) + 1):
                if any(ws_sum.cell(rr, cc).value not in (None, "") for cc in range(2, 10)):
                    max_pop = max(max_pop, rr)
            eff_last = max(last_row, min(max_pop, last_row + 20))
            slices = [
                (2, breaks[0]),
                (breaks[0] + 1, breaks[1]),
                (breaks[1] + 1, breaks[2]),
                (breaks[2] + 1, eff_last),
            ]
        finally:
            wb.close()

    expected_charts = _independent_workbook_charts(xlsx_path)

    with pdfplumber.open(str(pdf_path)) as doc:
        for p_idx, page in enumerate(doc.pages):
            page_num = p_idx + 1
            if (round(float(page.width)), round(float(page.height))) != (612, 792):
                raise AssertionError(f"Page {page_num} size {(page.width, page.height)} != 612x792 Letter")

            full_lines = (page.extract_text(x_tolerance=1) or "").splitlines()
            if not full_lines:
                raise AssertionError(f"Page {page_num} extracted empty text")
            footer_line = full_lines[-1]
            if not (footer_line.startswith(FOOTER_LEFT_TEXT) and footer_line.endswith(f"Page {page_num} of 4")):
                raise AssertionError(f"Unexpected Page {page_num} footer: {footer_line!r}")

            full_body = "\n".join(full_lines[:-1])
            for err_tok in ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "Err:"):
                if err_tok in full_body:
                    raise AssertionError(f"Excel error token {err_tok} rendered on Page {page_num}")

            # Expected tokens from cached Summary cells on this page slice
            r_start, r_end = slices[p_idx]
            with xlsx_path.open("rb") as fh2:
                wb2 = load_workbook(fh2, data_only=True)
                try:
                    ws_s = wb2["Summary"]
                    expected_strings: list[str] = []
                    for rr in range(r_start, r_end + 1):
                        for cc in range(2, 10):
                            if (rr, cc) in merge_covered:
                                continue
                            cell = ws_s.cell(rr, cc)
                            disp = format_cell_display(cell.value, cell.number_format)
                            if disp != "":
                                expected_strings.append(disp)
                finally:
                    wb2.close()

            expected_counter = Counter(tok for s in expected_strings for tok in _tokens(s))

            # Locate the chart panel geometrically, separately from the report body above it.
            chart_top = 760.0
            if p_idx < 3:
                panels = [
                    rect
                    for rect in page.rects
                    if (round(float(rect["x0"])), round(float(rect["x1"])), round(float(rect["bottom"])))
                    == (28, 584, 754)
                    and float(rect["height"]) >= 150.0
                ]
                if len(panels) != 1:
                    raise AssertionError(f"Page {page_num} should have one chart panel above the footer")
                chart_top = float(panels[0]["top"])
            tbl_bottom_top = chart_top - 1.0
            tbl_text = page.crop((0, 0, 612, tbl_bottom_top)).extract_text(x_tolerance=1) or ""
            actual_tbl_counter = Counter(_tokens(tbl_text))
            missing = expected_counter - actual_tbl_counter
            extra = actual_tbl_counter - expected_counter
            if missing or extra:
                raise AssertionError(
                    f"Page {page_num} Summary cell token mismatch: missing={dict(missing)}, extra={dict(extra)}"
                )

            # Verify vector chart geometry (< 0.5 pt bar accuracy & < 0.25 pt polyline accuracy) on Pages 1..3
            if p_idx < 3:
                spec = expected_charts[p_idx]
                chart_crop = page.crop((0, chart_top - 0.5, 612, 756))
                # Plot horizontal gridlines are lines wider than 400 pt inside the chart plot box
                h_lines = [
                    ln for ln in chart_crop.lines if 400.0 <= float(ln["width"]) <= 530.0 and float(ln["height"]) < 0.05
                ]
                grid_tops = sorted({round(float(ln["top"]), 3) for ln in h_lines})
                if len(grid_tops) != 5:
                    raise AssertionError(f"Expected 5 horizontal chart gridlines on Page {page_num}, got {grid_tops}")

                y_top_grid = grid_tops[0]  # max tick (top of plot in pdfplumber top-down coords)
                y_zero_grid = grid_tops[-1]  # 0 baseline (bottom of plot in pdfplumber top-down coords)
                plot_h = y_zero_grid - y_top_grid
                plot_x0 = float(min(ln["x0"] for ln in h_lines))
                plot_x1 = float(max(ln["x1"] for ln in h_lines))
                count = len(spec.categories)
                slot_w = (plot_x1 - plot_x0) / count
                chart_words = chart_crop.extract_text() or ""
                for label in spec.categories:
                    if label not in chart_words:
                        raise AssertionError(f"Page {page_num} is missing chart category {label!r}")

                if spec.stacked:
                    raw_max = max(sum(s[i] or 0.0 for s in spec.bar_series) for i in range(count))
                else:
                    raw_max = max((v for option in spec.bar_series for v in option if v is not None), default=0.0)
                y_max = _independent_axis_max(max(raw_max, max(spec.line_values, default=0.0), spec.floor or 0.0))

                curves = [c["pts"] for c in chart_crop.curves if len(c["pts"]) == count]
                if len(curves) != int(bool(spec.line_values)):
                    raise AssertionError(f"Page {page_num} has an unexpected {count}-point vector polyline")
                if spec.line_values:
                    pts = curves[0]
                    max_line_delta = max(
                        abs(float(pts[i][1]) - (y_zero_grid - spec.line_values[i] / y_max * plot_h))
                        for i in range(count)
                    )
                    if max_line_delta >= 0.25:
                        raise AssertionError(f"Page {page_num} polyline delta {max_line_delta:.4f} pt >= 0.25 pt")

                if spec.floor is not None:
                    floor_y = y_zero_grid - spec.floor / y_max * plot_h
                    floor_segments = [
                        seg
                        for seg in chart_crop.lines
                        if abs(float(seg["top"]) - floor_y) < 0.25 and 4.5 <= float(seg["width"]) <= 5.1
                    ]
                    if len(floor_segments) < 10:
                        raise AssertionError(f"Page {page_num} has no dashed floor at the active value {spec.floor}")
                # Check EVERY vector bar rectangle height and vertical span inside the plot area
                bar_rects = [
                    rc
                    for rc in chart_crop.rects
                    if float(rc["width"]) < 60.0
                    and float(rc["height"]) > 0.01
                    and float(rc["x0"]) >= plot_x0 - 1.0
                    and float(rc["x1"]) <= plot_x1 + 1.0
                    and float(rc["top"]) >= y_top_grid - 0.5
                    and float(rc["bottom"]) <= y_zero_grid + 0.5
                ]
                expected_bar_count = sum(1 for vals in spec.bar_series for v in vals if v is not None and v > 0)
                if len(bar_rects) != expected_bar_count:
                    raise AssertionError(
                        f"Page {page_num} bar rect count {len(bar_rects)} != expected {expected_bar_count}"
                    )

                by_slot: dict[int, list[dict[str, float]]] = {i: [] for i in range(count)}
                for rc in bar_rects:
                    cx = 0.5 * (float(rc["x0"]) + float(rc["x1"]))
                    slot_i = int((cx - plot_x0) / slot_w)
                    if not 0 <= slot_i < count:
                        raise AssertionError(f"Page {page_num} bar rect center {cx:.2f} outside plot slots")
                    by_slot[slot_i].append(rc)

                for cat_i in range(count):
                    exp_pos = [vals[cat_i] for vals in spec.bar_series if vals[cat_i] is not None and vals[cat_i] > 0]
                    slot_rects = by_slot[cat_i]
                    if len(slot_rects) != len(exp_pos):
                        raise AssertionError(
                            f"Page {page_num} category {cat_i} bar count {len(slot_rects)} != expected {len(exp_pos)}"
                        )
                    if not exp_pos:
                        continue

                    if spec.stacked:
                        # Bottom-to-top in PDF = largest 'bottom' first in top-down pdfplumber coordinates
                        ordered_rects = sorted(slot_rects, key=lambda r: float(r["bottom"]), reverse=True)
                        cum_h = 0.0
                        for seg_idx, (rc, val) in enumerate(zip(ordered_rects, exp_pos, strict=True)):
                            exp_h = (val / y_max) * plot_h
                            exp_bottom = y_zero_grid - cum_h
                            exp_top = y_zero_grid - (cum_h + exp_h)
                            if abs(float(rc["height"]) - exp_h) > 0.5:
                                raise AssertionError(
                                    f"Page {page_num} stacked bar height mismatch at cat {cat_i} seg {seg_idx}: "
                                    f"actual={float(rc['height']):.3f} pt != expected={exp_h:.3f} pt"
                                )
                            if abs(float(rc["bottom"]) - exp_bottom) > 0.5 or abs(float(rc["top"]) - exp_top) > 0.5:
                                raise AssertionError(
                                    f"Page {page_num} stacked bar vertical span mismatch at cat {cat_i} seg {seg_idx}: "
                                    f"actual=({float(rc['top']):.3f}, {float(rc['bottom']):.3f}) != "
                                    f"expected=({exp_top:.3f}, {exp_bottom:.3f})"
                                )
                            cum_h += exp_h
                        actual_stack_span = y_zero_grid - float(ordered_rects[-1]["top"])
                        if abs(actual_stack_span - cum_h) > 0.5:
                            raise AssertionError(
                                f"Page {page_num} total stacked bar span mismatch at cat {cat_i}: "
                                f"{actual_stack_span:.3f} pt != {cum_h:.3f} pt"
                            )
                    else:
                        ordered_rects = sorted(slot_rects, key=lambda r: float(r["x0"]))
                        for s_idx, (rc, val) in enumerate(zip(ordered_rects, exp_pos, strict=True)):
                            exp_h = (val / y_max) * plot_h
                            if abs(float(rc["height"]) - exp_h) > 0.5:
                                raise AssertionError(
                                    f"Page {page_num} clustered bar height mismatch at cat {cat_i} series {s_idx}: "
                                    f"actual={float(rc['height']):.3f} pt != expected={exp_h:.3f} pt"
                                )
                            if abs(float(rc["bottom"]) - y_zero_grid) > 0.5:
                                raise AssertionError(
                                    f"Page {page_num} clustered bar baseline mismatch at cat {cat_i} series {s_idx}"
                                )
                            if abs(float(rc["top"]) - (y_zero_grid - exp_h)) > 0.5:
                                raise AssertionError(
                                    f"Page {page_num} clustered bar top mismatch at cat {cat_i} series {s_idx}"
                                )


class ExamplePDFAndPreviewsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = TemporaryDirectory(prefix="dc-pdf-test-")
        base = Path(cls._tmpdir.name)
        cls.xlsx_path = base / "synthetic-model.xlsx"
        cls.pdf_path = base / "datacenter-ic-example.pdf"
        cls.images_dir = base / "images"
        build_model_workbook(cls.xlsx_path)
        render_ic_pdf_and_previews(cls.xlsx_path, cls.pdf_path, cls.images_dir)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmpdir.cleanup()

    def test_four_page_tagged_pdf_reconciles_with_summary_and_vector_charts(self) -> None:
        verify_pdf_and_workbook_reconciliation(self.xlsx_path, self.pdf_path)

        # Auto-discover tracked release workbook & PDF once integrated
        rel_xlsx = integrated_release_workbook()
        rel_pdf = ROOT / "docs" / "examples" / "datacenter-ic-example.pdf"
        if rel_xlsx is not None and rel_pdf.is_file():
            verify_pdf_and_workbook_reconciliation(rel_xlsx, rel_pdf)

    def test_pdf_keeps_air_and_engineering_reviews_visible(self) -> None:
        """Keep the air advisory and both engineering reviews on the same report page."""
        with TemporaryDirectory() as temporary:
            folder = Path(temporary)
            cases = (
                (
                    "custom-lease",
                    {"C4": 2, "C5": 3, "F51": 6.10},
                    {},
                    {},
                    ("Custom assumptions", "$5.185 / $5.185", "override $6.10"),
                ),
                (
                    "lease",
                    {"C4": 2, "F9": 1, "F10": 5, "F11": 1, "F15": 1, "F62": 40},
                    {},
                    {},
                    (
                        "Site air review required. Get emissions data from the host.",
                        "Cooling: Gen-2 from Q22",
                        "Slab: Gen-2 from Q22",
                        "Slab: REVIEW HOST",
                    ),
                ),
                (
                    "owned",
                    {"C4": 1, "E9": 5, "E10": 7, "E11": 1, "E15": 1, "E23": 200, "E25": 200, "E27": 200},
                    {"E12": 2, "E13": 1.5, "E14": 500},
                    {},
                    (
                        f"Site air review required. NOx {600000 * 1.5 * 500 * 6.4 / 907184.74:.2f} tpy vs 250.00 synthetic. At or over.",
                        "Cooling: Gen-1 from Q3 / Gen-2 from Q23",
                        "Slab: Gen-1 from Q3 / Gen-2 from Q23",
                    ),
                ),
                (
                    "unsupported-cooling",
                    {"C4": 1, "E9": 1, "E10": 1, "E11": 1, "E15": 1},
                    {},
                    {"F6": 1800.01, "Q6": 50000, "R6": 100},
                    (
                        "Site air review required. NOx 3.69 tpy",
                        "Cooling: Rack exceeds modeled CDU rating. Gen-1 from Q3 / Gen-2 from Q23",
                        "Slab: Gen-1 from Q3 / Gen-2 from Q23",
                        "Cooling sizing failure",
                    ),
                ),
                (
                    "tenant",
                    {"C4": 4, "H9": 5, "H11": 1, "H24": 2},
                    {},
                    {},
                    ("Site air review required.", "Cooling: Tenant design from Q2", "Tenant cooling review"),
                ),
            )
            for name, inputs, air_inputs, chip_inputs, expected in cases:
                with self.subTest(case=name):
                    workbook_path, pdf_path = folder / f"{name}.xlsx", folder / f"{name}.pdf"
                    workbook = load_workbook(self.xlsx_path)
                    try:
                        for address, value in inputs.items():
                            workbook["Inputs"][address] = value
                        for address, value in air_inputs.items():
                            workbook["Pre-NTP & Queue Security"][address] = value
                        for address, value in chip_inputs.items():
                            workbook["Chip & Cooling Specs"][address] = value
                        workbook.save(workbook_path)
                    finally:
                        workbook.close()
                    evaluate_and_inject_cached_values(workbook_path)
                    render_ic_pdf_and_previews(workbook_path, pdf_path, folder / f"{name}-previews")
                    reader = PdfReader(pdf_path)
                    self.assertEqual(len(reader.pages), 4)
                    if name == "custom-lease":
                        decision = " ".join(reader.pages[0].extract_text().split())
                        for text in (
                            "Downside Case",
                            "$5.185",
                            "84.86%",
                            "42.03%",
                            "-42.83 pp",
                            "$791.0M",
                            "$1,242.1M",
                            "+$451.0M",
                            "3.12x",
                            "2.39x",
                            "2.38x in Q1 2030",
                            "1.88x in Q1 2029",
                            "REVIEW HOST",
                            "emissions",
                            "confirm rack and floor limits",
                            "before rounding",
                        ):
                            self.assertIn(text, decision)
                        for report_page in reader.pages:
                            self.assertIn("Custom assumptions", report_page.extract_text())
                    page = " ".join(reader.pages[3].extract_text().split())
                    for detail in expected:
                        self.assertIn(detail, page)

    def test_covenant_chart_title_and_reference_use_the_active_floor(self) -> None:
        """A changed floor stays a reference on the annual chart, with no implied covenant verdict."""
        from report_spec import REPORT_CHARTS, SOURCE_COL

        workbook = load_workbook(self.xlsx_path, data_only=True)
        try:
            summary = workbook["Summary"]
            definition = REPORT_CHARTS[2]
            for col in range(SOURCE_COL, SOURCE_COL + definition.count):
                summary.cell(definition.row + 1, col).value = None
                summary.cell(definition.row + 2, col).value = 6.25
            summary.cell(definition.row + 1, SOURCE_COL).value = 0.0
            for col in range(SOURCE_COL + 1, SOURCE_COL + definition.count):
                summary.cell(definition.row, col).value += "*"
            chart = _extract_charts(workbook, None)[2]
            self.assertEqual(chart.title, definition.title)
            self.assertEqual(chart.ref_line_val, 6.25)
            self.assertEqual(chart.bar_series[0][1], (0.0, *(None for _ in range(definition.count - 1))))
            stream = _ContentStream()
            _draw_chart_panel(stream, chart)
            self.assertTrue(any(op.startswith("0.950 w") for op in stream.ops), "Missing dashed floor on the plot")
            summary.cell(definition.row + 1, SOURCE_COL).value = None
            with self.assertRaisesRegex(ValueError, "Annual DSCR.*Summary!N17"):
                _extract_charts(workbook, None)
            summary.cell(definition.row + 1, SOURCE_COL).value = 0.0
            summary.cell(definition.row + 2, SOURCE_COL).value = 6.30
            with self.assertRaisesRegex(ValueError, "floor"):
                _extract_charts(workbook, None)
        finally:
            workbook.close()

    def test_png_previews_and_social_card_dimensions_colors_legend_and_metadata_stripping(self) -> None:
        dirs_to_check = [self.images_dir]
        rel_imgs = ROOT / "docs" / "images"
        if (ROOT / "docs" / "examples" / "datacenter-ic-example.pdf").is_file() and rel_imgs.is_dir():
            dirs_to_check.append(rel_imgs)

        for img_dir in dirs_to_check:
            for png_name in PAGE_PNG_NAMES:
                png_file = img_dir / png_name
                self.assertTrue(png_file.is_file(), f"Missing {png_file}")
                audit_png_privacy(png_file)
                with Image.open(png_file) as im:
                    self.assertEqual(im.format, "PNG")
                    self.assertEqual(im.mode, "RGB")
                    self.assertEqual(im.size, (1160, 1500))
                    self.assertEqual(im.info, {}, f"Unstripped PNG metadata in {png_name}: {im.info}")
                    extrema = im.getextrema()
                    self.assertTrue(
                        any(isinstance(b, tuple) and b[0] < b[1] for b in extrema),
                        f"Blank image {png_name}",
                    )

            social_file = img_dir / "social-preview.png"
            self.assertTrue(social_file.is_file())
            audit_png_privacy(social_file)
            with Image.open(social_file) as sim:
                self.assertEqual(sim.format, "PNG")
                self.assertEqual(sim.mode, "RGB")
                self.assertEqual(sim.size, (1280, 640))
                self.assertEqual(sim.info, {})
                # Top-left background pixel must match #122d36 = (18, 45, 54)
                self.assertEqual(sim.getpixel((4, 4)), (0x12, 0x2D, 0x36))
                extrema = sim.getextrema()
                self.assertTrue(all(isinstance(b, tuple) and b[1] > 200 for b in extrema))

        # Verify social preview vector card carries two-swatch inline legend (GAAP Revenue + Adjusted EBITDA)
        breaks, last_row, merges, _ = _read_summary_structure(self.xlsx_path)
        with self.xlsx_path.open("rb") as fh:
            wb = load_workbook(fh, data_only=True)
            try:
                _, _, summary_pages = _parse_summary_pages(wb, None, breaks, last_row, merges)
            finally:
                wb.close()
        exp_c1 = _independent_workbook_charts(self.xlsx_path)[0]
        chart = ChartSpec(
            title="10-Year Financial Profile ($M)",
            subtitle="",
            alt_text="",
            categories=exp_c1.categories,
            bar_series=(
                ("GAAP Revenue", exp_c1.bar_series[0], C_NAVY),
                ("Adjusted EBITDA", exp_c1.bar_series[1], C_TEAL),
            ),
            stacked=False,
            y_prefix="$",
            y_suffix="M",
        )
        social_pdf = _build_social_preview_pdf(summary_pages, chart)
        with TemporaryDirectory() as tmpdir:
            sp_pdf = Path(tmpdir) / "social.pdf"
            sp_pdf.write_bytes(social_pdf)
            s_text = PdfReader(str(sp_pdf)).pages[0].extract_text() or ""
            self.assertIn("Data center investment model", s_text)
            self.assertIn("Compare returns, equity needs and peak debt", s_text)
            self.assertNotRegex(s_text.lower(), r"\b\d+[- ]tabs?\b")
            self.assertIn("GB300 Self-Build", s_text)
            first_page = list(summary_pages[0])
            label = next(i for i, row in enumerate(first_page) if row.kind == "kicker")
            header = first_page[label]
            leased = replace(header.spans[0], text="1 / Decision and returns • 2: GB300 Leased-Colo • Downside Case")
            first_page[label] = replace(header, spans=(leased,))
            sp_pdf.write_bytes(_build_social_preview_pdf([first_page], chart))
            edited = PdfReader(str(sp_pdf)).pages[0].extract_text() or ""
            self.assertIn("GB300 Leased-Colo", edited)
            self.assertIn("Downside Case", edited)
            self.assertNotIn("self-build", edited.lower())
            self.assertIn("GAAP Revenue", s_text)
            self.assertIn("Adjusted EBITDA", s_text)

    def test_byte_for_byte_pdf_sha256_determinism(self) -> None:
        with TemporaryDirectory() as tmpdir:
            pdf2 = Path(tmpdir) / "second.pdf"
            imgs2 = Path(tmpdir) / "imgs"
            render_ic_pdf_and_previews(self.xlsx_path, pdf2, imgs2)
            self.assertEqual(
                hashlib.sha256(self.pdf_path.read_bytes()).hexdigest(),
                hashlib.sha256(pdf2.read_bytes()).hexdigest(),
            )

    def test_adversarial_mutated_chart_bar_value_fails_reconciliation(self) -> None:
        # Mutate FY28E GAAP Revenue (Three Statements!F7, not shown in Summary's FY27/FY29/FY31 table!)
        with TemporaryDirectory() as tmpdir:
            drifted_bar_xlsx = Path(tmpdir) / "drifted_bar.xlsx"
            with ZipFile(self.xlsx_path, "r") as zin:
                entries = {i.filename: zin.read(i) for i in zin.infolist()}
            wb_xml = ET.fromstring(entries["xl/workbook.xml"], SAFE_XML_PARSER)
            rels_xml = ET.fromstring(entries["xl/_rels/workbook.xml.rels"], SAFE_XML_PARSER)
            rt = {r.get("Id"): r.get("Target", "") for r in rels_xml}
            ts_tgt = next(
                rt[s.get(REL_NS + "id")] for s in wb_xml.find(MAIN_NS + "sheets") if s.get("name") == "Three Statements"
            )
            ts_part = ts_tgt.lstrip("/") if ts_tgt.startswith("/") else f"xl/{ts_tgt}"
            sroot = ET.fromstring(entries[ts_part], SAFE_XML_PARSER)
            f7_v = sroot.find(f".//{MAIN_NS}c[@r='F7']/{MAIN_NS}v")
            self.assertIsNotNone(f7_v)
            assert f7_v is not None
            f7_v.text = "25.0"
            entries[ts_part] = ET.tostring(sroot, encoding="UTF-8", xml_declaration=True)
            with ZipFile(drifted_bar_xlsx, "w") as zout:
                for k, v in sorted(entries.items()):
                    zout.writestr(k, v)

            with self.assertRaisesRegex(AssertionError, "bar height mismatch"):
                verify_pdf_and_workbook_reconciliation(drifted_bar_xlsx, self.pdf_path)

    def test_preview_generation_failure_preserves_previous_bundle(self) -> None:
        """A renderer error leaves all earlier report files intact."""
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            pdf = directory / "report.pdf"
            pdf.write_bytes(b"prior pdf")
            images = directory / "images"
            images.mkdir()
            (images / "summary.png").write_bytes(b"prior preview")

            with patch("render_ic_report._save_clean_png", side_effect=OSError("preview failed")):
                with self.assertRaisesRegex(OSError, "preview failed"):
                    render_ic_pdf_and_previews(self.xlsx_path, pdf, images)
            self.assertEqual(pdf.read_bytes(), b"prior pdf")
            self.assertEqual((images / "summary.png").read_bytes(), b"prior preview")
            self.assertEqual({item.name for item in directory.iterdir()}, {"images", "report.pdf"})

    def test_report_bundle_promotion_restores_previous_outputs(self) -> None:
        """A write failure after replacement restores the full prior generation."""
        with TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            pdf = directory / "report.pdf"
            images = directory / "images"
            images.mkdir()
            previous = {pdf: b"old pdf", images / "summary.png": b"old preview"}
            for destination, raw in previous.items():
                destination.write_bytes(raw)
            original_replace = os.replace

            def fail_on_second_preview(source: Path, destination: Path) -> None:
                """Fault after the existing summary preview has been replaced."""
                if destination == images / PAGE_PNG_NAMES[1]:
                    raise OSError("simulated promotion failure")
                original_replace(source, destination)

            with patch("render_ic_report.os.replace", side_effect=fail_on_second_preview):
                with self.assertRaisesRegex(OSError, "simulated promotion failure"):
                    render_ic_pdf_and_previews(self.xlsx_path, pdf, images)
            self.assertEqual({path: path.read_bytes() for path in previous}, previous)
            self.assertEqual(list(images.iterdir()), [images / "summary.png"])
            self.assertEqual({item.name for item in directory.iterdir()}, {"images", "report.pdf"})

    def test_report_bundle_promotion_recovers_rename_completed_before_interrupt(self) -> None:
        """Restore all prior bytes when an interrupt follows a completed rename."""
        with TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            pdf = directory / "report.pdf"
            images = directory / "images"
            images.mkdir()
            preview_names = (*PAGE_PNG_NAMES, "social-preview.png")
            previous = {path: path.name.encode() for path in (pdf, *(images / name for name in preview_names))}
            for destination, raw in previous.items():
                destination.write_bytes(raw)
            original_replace = os.replace

            def interrupt_after_rename(source: Path, destination: Path) -> None:
                original_replace(source, destination)
                if destination == images / PAGE_PNG_NAMES[1] and source.parent.name.startswith(".preview-staging-"):
                    raise KeyboardInterrupt("interrupted after rename")

            with patch("render_ic_report.os.replace", side_effect=interrupt_after_rename):
                with self.assertRaisesRegex(KeyboardInterrupt, "interrupted after rename"):
                    render_ic_pdf_and_previews(self.xlsx_path, pdf, images)
            for destination, raw in previous.items():
                self.assertTrue(destination.read_bytes() == raw, destination.name)
            self.assertEqual({item.name for item in images.iterdir()}, set(preview_names))
            self.assertEqual({item.name for item in directory.iterdir()}, {"images", "report.pdf"})

    def test_report_bundle_releases_claim_after_lock_acquisition_interrupt(self) -> None:
        """An interrupt after either lock is acquired must leave the bundle available to retry."""
        for lock_relative in (".report.pdf.publish-lock", "images/.preview-publish-lock"):
            with self.subTest(lock=lock_relative), TemporaryDirectory() as temporary:
                directory = Path(temporary).resolve()
                images = directory / "images"
                previews = directory / "previews"
                pdf = directory / "report.pdf"
                staged_pdf = directory / "staged.pdf"
                lock = directory / lock_relative
                preview_names = (*PAGE_PNG_NAMES, "social-preview.png")
                for location, raw in ((images, b"prior"), (previews, b"next")):
                    location.mkdir()
                    for name in preview_names:
                        (location / name).write_bytes(raw)
                pdf.write_bytes(b"prior")
                staged_pdf.write_bytes(b"next")
                original_mkdir = Path.mkdir
                original_rename = Path.rename

                def interrupt_after_mkdir(path: Path, *args: object, **kwargs: object) -> None:
                    original_mkdir(path, *args, **kwargs)
                    if path == lock:
                        raise KeyboardInterrupt("interrupted after claim")

                def interrupt_after_rename(path: Path, destination: Path) -> Path:
                    result = original_rename(path, destination)
                    if destination == lock:
                        raise KeyboardInterrupt("interrupted after claim")
                    return result

                with (
                    patch("pathlib.Path.mkdir", new=interrupt_after_mkdir),
                    patch("pathlib.Path.rename", new=interrupt_after_rename),
                    self.assertRaisesRegex(KeyboardInterrupt, "interrupted after claim"),
                ):
                    _promote_report_bundle(pdf, images, staged_pdf, previews)

                self.assertEqual(pdf.read_bytes(), b"prior")
                self.assertEqual({path.name for path in images.iterdir()}, set(preview_names))
                self.assertEqual({(images / name).read_bytes() for name in preview_names}, {b"prior"})
                self.assertEqual(
                    {path.name for path in directory.iterdir()}, {"images", "previews", "report.pdf", "staged.pdf"}
                )
                _promote_report_bundle(pdf, images, staged_pdf, previews)
                self.assertEqual(pdf.read_bytes(), b"next")
                self.assertEqual({path.name for path in images.iterdir()}, set(preview_names))
                self.assertEqual({(images / name).read_bytes() for name in preview_names}, {b"next"})

    def test_report_bundle_rejects_overlapping_preview_publication(self) -> None:
        """A concurrent publisher cannot change shared previews while a writer holds its lock."""
        with TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            images = directory / "images"
            images.mkdir()
            pdf = directory / "report.pdf"
            competing_pdf = directory / "competing.pdf"
            preview_names = (*PAGE_PNG_NAMES, "social-preview.png")
            owner_staging = directory / "owner"
            contender_staging = directory / "contender"
            for location, raw in ((images, b"prior"), (owner_staging, b"owner"), (contender_staging, b"contender")):
                location.mkdir(exist_ok=True)
                for name in preview_names:
                    (location / name).write_bytes(raw)
            pdf.write_bytes(b"prior")
            owner_pdf = owner_staging / "report.pdf"
            owner_pdf.write_bytes(b"owner")
            contender_pdf = contender_staging / "report.pdf"
            contender_pdf.write_bytes(b"contender")
            shared_lock = images / ".preview-publish-lock"
            at_first_rename = Event()
            allow_rename = Event()
            original_exists = Path.exists
            original_replace = os.replace

            def pause_before_rename(source: Path, destination: Path) -> None:
                if source == owner_staging / PAGE_PNG_NAMES[0]:
                    at_first_rename.set()
                    if not allow_rename.wait(timeout=5):
                        raise TimeoutError("publication was not released")
                original_replace(source, destination)

            def miss_owner_in_preflight(path: Path) -> bool:
                """Force the contender into the actual atomic claim race."""
                return path != shared_lock and original_exists(path)

            with (
                patch("render_ic_report.os.replace", side_effect=pause_before_rename),
                ThreadPoolExecutor(max_workers=1) as executor,
            ):
                owner = executor.submit(_promote_report_bundle, pdf, images, owner_pdf, owner_staging)
                try:
                    self.assertTrue(at_first_rename.wait(timeout=5))
                    owner_marker = {marker.name for marker in shared_lock.iterdir()}
                    self.assertEqual(len(owner_marker), 1)
                    with (
                        patch("pathlib.Path.exists", new=miss_owner_in_preflight),
                        self.assertRaisesRegex(RuntimeError, "Report output is busy"),
                    ):
                        _promote_report_bundle(competing_pdf, images, contender_pdf, contender_staging)
                    self.assertEqual({marker.name for marker in shared_lock.iterdir()}, owner_marker)
                    self.assertEqual(pdf.read_bytes(), b"prior")
                    self.assertEqual({(images / name).read_bytes() for name in preview_names}, {b"prior"})
                    self.assertFalse(competing_pdf.exists())
                finally:
                    allow_rename.set()
                owner.result(timeout=5)

            self.assertEqual(pdf.read_bytes(), b"owner")
            self.assertEqual(
                {path.name: path.read_bytes() for path in images.iterdir()}, dict.fromkeys(preview_names, b"owner")
            )
            self.assertEqual(
                {item.name for item in directory.iterdir()}, {"images", "report.pdf", "owner", "contender"}
            )

    def test_report_bundle_promotion_rejects_missing_staged_file_before_replacement(self) -> None:
        """A staged file must exist before a missing source can indicate a completed rename."""
        with TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            images = directory / "images"
            previews = directory / "previews"
            for location in (images, previews):
                location.mkdir()
                for name in (*PAGE_PNG_NAMES, "social-preview.png"):
                    (location / name).write_bytes(b"preview")
            pdf = directory / "report.pdf"
            pdf.write_bytes(b"prior")
            staged_pdf = directory / "staged.pdf"
            with self.assertRaisesRegex(FileNotFoundError, "Missing staged report file"):
                _promote_report_bundle(pdf, images, staged_pdf, previews)
            self.assertEqual(pdf.read_bytes(), b"prior")
            self.assertEqual(len(list(images.iterdir())), 5)
            self.assertEqual(len(list(previews.iterdir())), 5)
            self.assertEqual({item.name for item in directory.iterdir()}, {"images", "previews", "report.pdf"})

    def test_committed_report_reports_cleanup_problem_without_failing_publication(self) -> None:
        """A housekeeping fault after commit reports recovery details and keeps the new generation."""
        with TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            pdf = directory / "report.pdf"
            pdf.write_bytes(b"old pdf")
            images = directory / "images"
            original_rmtree = shutil.rmtree

            def deny_recovery_cleanup(path: Path, *args: object, **kwargs: object) -> None:
                """Fail cleanup only for the renderer's recovery directory."""
                if Path(path).name.startswith(".report-recovery-"):
                    raise PermissionError("cleanup denied")
                original_rmtree(path, *args, **kwargs)

            with (
                patch("render_ic_report.shutil.rmtree", side_effect=deny_recovery_cleanup),
                self.assertLogs("render_ic_report", level="WARNING") as receipt,
            ):
                render_ic_pdf_and_previews(self.xlsx_path, pdf, images)
            self.assertTrue(pdf.read_bytes().startswith(b"%PDF-1.7"))
            self.assertEqual({item.name for item in images.iterdir()}, {*PAGE_PNG_NAMES, "social-preview.png"})
            self.assertIn("cleanup denied", " ".join(receipt.output))

    def test_numeric_text_display_preserves_numeric_identity(self) -> None:
        """Accept equivalent formatting without changing value or sign."""
        formula = '=TEXT(Inputs!C29,"#,##0.#")&" MW"'
        self.assertTrue(_matches_formula_display("1,000 MW", "1,000.0 MW", formula))
        self.assertTrue(_matches_formula_display("1,000. MW", "1,000.0 MW", formula))
        self.assertFalse(_matches_formula_display("1,000.1 MW", "1,000.0 MW", formula))
        self.assertFalse(_matches_formula_display("100 MW", "100.0 MW", '=TEXT(Inputs!C29,"0.0")&" MW"'))
        currency = '=TEXT(G19,"$#,##0.0")&"M"'
        self.assertTrue(_matches_formula_display("-$36.0M", "$-36.0M", currency))
        self.assertFalse(_matches_formula_display("$36.0M", "$-36.0M", currency))
        self.assertFalse(_matches_formula_display("-$36.1M", "$-36.0M", currency))

    def test_saved_rate_change_with_old_formula_caches_preserves_previous_report(self) -> None:
        """Reject a stale saved scenario before overwriting any report or preview."""
        with TemporaryDirectory() as temp:
            base = Path(temp)
            stale = base / "stale.xlsx"
            pdf = base / "report.pdf"
            pdf.write_bytes(b"prior pdf")
            images = base / "images"
            images.mkdir()
            (images / "summary.png").write_bytes(b"prior preview")
            with ZipFile(self.xlsx_path) as source:
                entries = {name: source.read(name) for name in source.namelist()}
            workbook = ET.fromstring(entries["xl/workbook.xml"], SAFE_XML_PARSER)
            relationships = ET.fromstring(entries["xl/_rels/workbook.xml.rels"], SAFE_XML_PARSER)
            targets = {rel.get("Id"): rel.get("Target", "") for rel in relationships}
            inputs = next(sheet for sheet in workbook.find(MAIN_NS + "sheets") if sheet.get("name") == "Inputs")
            target = targets[inputs.get(REL_NS + "id")]
            part = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
            root = ET.fromstring(entries[part], SAFE_XML_PARSER)
            rate = root.find(f".//{MAIN_NS}c[@r='E51']/{MAIN_NS}v")
            assert rate is not None
            rate.text = "1.25"
            entries[part] = ET.tostring(root, encoding="UTF-8", xml_declaration=True)
            with ZipFile(stale, "w") as destination:
                for name, data in entries.items():
                    destination.writestr(name, data)

            with self.assertRaisesRegex(ValueError, r"Calculation cache mismatch at Summary!.*Recalculate and save"):
                render_ic_pdf_and_previews(stale, pdf, images)
            self.assertEqual(pdf.read_bytes(), b"prior pdf")
            self.assertEqual(
                {file.name: file.read_bytes() for file in images.iterdir()}, {"summary.png": b"prior preview"}
            )

    def test_adversarial_renderer_fails_closed_on_errors_missing_sheets_missing_rows_and_uncached_summary(self) -> None:
        with TemporaryDirectory() as tmpdir:
            td = Path(tmpdir)

            # 1. #REF! error token in Summary!E9 raises ValueError and leaves no partial PDF
            err_xlsx = td / "err_ref.xlsx"
            with ZipFile(self.xlsx_path, "r") as zin:
                entries = {i.filename: zin.read(i) for i in zin.infolist()}
            wb_xml = ET.fromstring(entries["xl/workbook.xml"], SAFE_XML_PARSER)
            rels_xml = ET.fromstring(entries["xl/_rels/workbook.xml.rels"], SAFE_XML_PARSER)
            rt = {r.get("Id"): r.get("Target", "") for r in rels_xml}
            sum_tgt = next(
                rt[s.get(REL_NS + "id")] for s in wb_xml.find(MAIN_NS + "sheets") if s.get("name") == "Summary"
            )
            sum_part = sum_tgt.lstrip("/") if sum_tgt.startswith("/") else f"xl/{sum_tgt}"
            sroot = ET.fromstring(entries[sum_part], SAFE_XML_PARSER)
            c_e9 = sroot.find(f".//{MAIN_NS}c[@r='E9']")
            self.assertIsNotNone(c_e9)
            assert c_e9 is not None
            c_e9.set("t", "e")
            v_e9 = c_e9.find(MAIN_NS + "v")
            assert v_e9 is not None
            v_e9.text = "#REF!"
            mut_entries = dict(entries)
            mut_entries[sum_part] = ET.tostring(sroot, encoding="UTF-8", xml_declaration=True)
            with ZipFile(err_xlsx, "w") as zout:
                for k, v in sorted(mut_entries.items()):
                    zout.writestr(k, v)

            bad_out_pdf = td / "should_not_exist.pdf"
            with self.assertRaisesRegex(ValueError, "#REF!|error"):
                render_ic_pdf_and_previews(err_xlsx, bad_out_pdf, td / "imgs_err")
            self.assertFalse(bad_out_pdf.exists())

            # 2. Non-finite float (NaN / Inf) in format_cell_display raises ValueError
            with self.assertRaisesRegex(ValueError, "Non-finite"):
                format_cell_display(float("nan"), "0.0")
            with self.assertRaisesRegex(ValueError, "Non-finite"):
                format_cell_display(float("inf"), "$#,##0")

            # 3. Missing required worksheet raises ValueError (no dummy fallback charts)
            blank_xlsx = td / "blank_1sheet.xlsx"
            wb_blank = Workbook()
            wb_blank.active["B2"] = "Hello"
            wb_blank.save(blank_xlsx)
            wb_blank.close()
            with self.assertRaisesRegex(ValueError, "Missing required worksheet"):
                render_ic_pdf_and_previews(blank_xlsx, td / "blank.pdf", td / "imgs_blank")

            # 4. Missing chart source is a named error rather than a default series.
            from report_spec import REPORT_CHARTS, SOURCE_COL

            no_ebitda_xlsx = td / "no_ebitda.xlsx"
            mut_no_eb = dict(entries)
            sroot = ET.fromstring(entries[sum_part], SAFE_XML_PARSER)
            target = sroot.find(f".//{MAIN_NS}c[@r='{get_column_letter(SOURCE_COL)}{REPORT_CHARTS[0].row + 2}']")
            assert target is not None
            target.getparent().remove(target)
            mut_no_eb[sum_part] = ET.tostring(sroot, encoding="UTF-8", xml_declaration=True)
            with ZipFile(no_ebitda_xlsx, "w") as zout:
                for k, v in sorted(mut_no_eb.items()):
                    zout.writestr(k, v)
            with self.assertRaisesRegex(ValueError, "Adjusted EBITDA.+Summary!"):
                render_ic_pdf_and_previews(no_ebitda_xlsx, td / "no_eb.pdf", td / "imgs_no_eb")

            # 5. Uncached Summary raises ValueError unless allow_uncached_fallback=True
            uncached_xlsx = td / "uncached.xlsx"
            uncached = load_workbook(self.xlsx_path)
            uncached.save(uncached_xlsx)
            uncached.close()
            with self.assertRaisesRegex(ValueError, "missing cached <v>"):
                render_ic_pdf_and_previews(uncached_xlsx, td / "uncached.pdf", td / "imgs_uncached")
            render_ic_pdf_and_previews(
                uncached_xlsx,
                td / "uncached_ok.pdf",
                td / "imgs_uncached_ok",
                allow_uncached_fallback=True,
            )
            self.assertTrue((td / "uncached_ok.pdf").is_file())

    def test_adversarial_injected_uri_or_js_in_pdf_and_altered_summary_figure_fail(self) -> None:
        from pypdf import PdfWriter
        from pypdf.generic import NameObject, TextStringObject as PdfText

        # 1. Inject /OpenAction << /S /JavaScript /JS (app.alert(1)) >> via valid xref PDF
        with TemporaryDirectory() as tmpdir:
            w_js = PdfWriter(clone_from=str(self.pdf_path))
            w_js._root_object[NameObject("/OpenAction")] = DictionaryObject(
                {
                    NameObject("/S"): NameObject("/JavaScript"),
                    NameObject("/JS"): PdfText("app.alert(1)"),
                }
            )
            bad_js = Path(tmpdir) / "bad_js.pdf"
            with bad_js.open("wb") as fh:
                w_js.write(fh)
            with self.assertRaisesRegex(PrivacyAuditError, "OpenAction|JS|JavaScript"):
                audit_pdf_privacy(bad_js)

        # 2. Inject /URI external link action into Page 1 via valid xref PDF
        with TemporaryDirectory() as tmpdir:
            w_uri = PdfWriter(clone_from=str(self.pdf_path))
            w_uri.pages[0][NameObject("/AA")] = DictionaryObject(
                {
                    NameObject("/O"): DictionaryObject(
                        {
                            NameObject("/S"): NameObject("/URI"),
                            NameObject("/URI"): PdfText("https://example.com"),
                        }
                    )
                }
            )
            bad_uri = Path(tmpdir) / "bad_uri.pdf"
            with bad_uri.open("wb") as fh:
                w_uri.write(fh)
            with self.assertRaisesRegex(PrivacyAuditError, "AA|URI"):
                audit_pdf_privacy(bad_uri)

        # 3. Alter a cached figure on Summary without re-rendering PDF -> reconciliation must fail!
        with TemporaryDirectory() as tmpdir:
            drifted_xlsx = Path(tmpdir) / "drifted.xlsx"
            drifted_xlsx.write_bytes(self.xlsx_path.read_bytes())

            with ZipFile(drifted_xlsx, "r") as zin:
                entries = {i.filename: zin.read(i) for i in zin.infolist()}
            wb_xml = ET.fromstring(entries["xl/workbook.xml"], SAFE_XML_PARSER)
            rels_xml = ET.fromstring(entries["xl/_rels/workbook.xml.rels"], SAFE_XML_PARSER)
            rt = {r.get("Id"): r.get("Target", "") for r in rels_xml}
            raw_tgt = next(
                rt[s.get(REL_NS + "id")] for s in wb_xml.find(MAIN_NS + "sheets") if s.get("name") == "Summary"
            )
            sum_part = raw_tgt.lstrip("/") if raw_tgt.startswith("/") else f"xl/{raw_tgt}"
            sroot = ET.fromstring(entries[sum_part], SAFE_XML_PARSER)
            target_v = sroot.find(f".//{MAIN_NS}c[@r='E9']/{MAIN_NS}v")
            self.assertIsNotNone(target_v)
            assert target_v is not None
            target_v.text = "777.7"
            entries[sum_part] = ET.tostring(sroot, encoding="UTF-8", xml_declaration=True)
            with ZipFile(drifted_xlsx, "w") as zout:
                for k, v in entries.items():
                    zout.writestr(k, v)

            with self.assertRaisesRegex(AssertionError, "Summary cell token mismatch"):
                verify_pdf_and_workbook_reconciliation(drifted_xlsx, self.pdf_path)

    def test_negative_multisection_formats_and_signed_chart_bars(self) -> None:
        """Multi-section negative formats without parens keep '-' and negative chart bars render below zero."""
        self.assertEqual(format_cell_display(-12.34, '#,##0.0;-#,##0.0;"-"'), "-12.3")
        self.assertEqual(format_cell_display(-12.34, "0.00;-0.00"), "-12.34")
        self.assertEqual(format_cell_display(-12.34, '$#,##0.0;-$#,##0.0;"-"'), "-$12.3")
        self.assertEqual(format_cell_display(-12.34, '$#,##0.0;($#,##0.0);"-"'), "($12.3)")

        neg_spec = ChartSpec(
            title="Signed Ramp Profile ($M)",
            subtitle="Negative FY1 EBITDA rendered below zero axis",
            alt_text="Signed bar chart test.",
            categories=("FY27", "FY28"),
            bar_series=(
                ("GAAP Revenue", (20.0, 120.0), C_NAVY),
                ("Adjusted EBITDA", (-30.0, 80.0), C_TEAL),
            ),
            stacked=False,
            line_label="Burdened GP",
            line_values=(-15.0, 60.0),
            line_color=C_AMBER,
            y_prefix="$",
            y_suffix="M",
        )
        cs = _ContentStream()
        _draw_chart_panel(cs, neg_spec)
        raw_ops = cs.encode().decode("latin1")
        self.assertIn("-$", raw_ops, "Signed y-axis must include negative tick label")
        rects = [
            (float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)))
            for m in re.finditer(r"([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)\s+re\s+f", raw_ops)
        ]
        # Exclude panel background & legend swatches (width == 8.0 or height > 120)
        plot_bars = [rc for rc in rects if 8.5 < rc[2] < 200.0 and rc[3] < 120.0]
        self.assertEqual(len(plot_bars), 4, f"Expected 4 non-zero bars (incl. negative FY27 EBITDA), got {plot_bars}")
        # Negative FY27 EBITDA bar must start strictly lower than positive FY27 Revenue bar
        fy27_rev_bar, fy27_eb_bar = plot_bars[0], plot_bars[1]
        self.assertLess(fy27_eb_bar[1], fy27_rev_bar[1])


if __name__ == "__main__":
    unittest.main()
