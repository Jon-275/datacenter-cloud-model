"""Verify static showcase site (`site/index.html`) and W1 Explorer (`site/explorer.html`, reconciled with `docs/getting-started.md`) compliance & parity."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from openpyxl import Workbook, load_workbook  # noqa: E402

from build_site import EXPECTED_REPORT_PNGS, SITE_MARKER, build, build_from_source, sha256_file, verify_site_html  # noqa: E402
from excel_eval import compile_workbook, evaluate_and_inject_cached_values, load_workbook_cells  # noqa: E402
from export_web_fixtures import _atomic_write_text, _build_deal_from_python, export_all, load_canonical_fixtures  # noqa: E402
from release_manifest import ARTIFACT_SOURCES, MANIFEST_NAME, WORKBOOK, read_manifest  # noqa: E402
from web_templates import render_deal_answer_key_markdown, render_explorer_html, render_index_html  # noqa: E402


@dataclass
class _ParsedTable:
    """Parsed summary of an HTML table for accessibility and numerical parity checks."""

    caption: str = ""
    col_headers: int = 0
    row_headers: int = 0
    rows: list[list[str]] = field(default_factory=list)


class _AccessibilityParser(HTMLParser):
    """Inspect landmarks, headings, images, links, and accessible data tables in site HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: str = ""
        self.first_anchor: tuple[str, str] | None = None
        self.main_ids: list[str] = []
        self.has_header = False
        self.has_footer = False
        self.nav_labels: list[str] = []
        self.headings: list[int] = []
        self.images: list[dict[str, str]] = []
        self.tables: list[_ParsedTable] = []
        self.table_scroll_regions: int = 0
        self._in_table: _ParsedTable | None = None
        self._in_caption = False
        self._caption_buf: list[str] = []
        self._current_row: list[str] | None = None
        self._cell_buf: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        amap = {k.lower(): ("" if v is None else v) for k, v in attrs}

        if t == "html":
            self.html_lang = amap.get("lang", "")
        elif t == "header":
            self.has_header = True
        elif t == "footer":
            self.has_footer = True
        elif t == "main" and "id" in amap:
            self.main_ids.append(amap["id"])
        elif t == "nav":
            self.nav_labels.append(amap.get("aria-label", ""))
        elif t == "a" and self.first_anchor is None:
            self.first_anchor = (amap.get("class", ""), amap.get("href", ""))
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append(int(t[1]))
        elif t == "img":
            self.images.append(amap)
        elif t == "div" and "table-scroll" in amap.get("class", "").split():
            if (
                amap.get("tabindex") == "0"
                and amap.get("role") == "region"
                and (amap.get("aria-labelledby") or amap.get("aria-label"))
            ):
                self.table_scroll_regions += 1
        elif t == "table":
            self._in_table = _ParsedTable()
        elif t == "caption" and self._in_table is not None:
            self._in_caption = True
            self._caption_buf = []
        elif t == "tr" and self._in_table is not None:
            self._current_row = []
        elif t in ("th", "td") and self._in_table is not None:
            if t == "th":
                sc = amap.get("scope", "")
                if sc == "col":
                    self._in_table.col_headers += 1
                elif sc == "row":
                    self._in_table.row_headers += 1
            self._cell_buf = []

    def handle_data(self, data: str) -> None:
        if self._in_caption:
            self._caption_buf.append(data)
        if self._cell_buf is not None:
            self._cell_buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "caption" and self._in_table is not None:
            self._in_caption = False
            self._in_table.caption = "".join(self._caption_buf).strip()
        elif t in ("th", "td") and self._cell_buf is not None and self._current_row is not None:
            self._current_row.append(" ".join("".join(self._cell_buf).split()))
            self._cell_buf = None
        elif t == "tr" and self._in_table is not None and self._current_row is not None:
            if self._current_row:
                self._in_table.rows.append(self._current_row)
            self._current_row = None
        elif t == "table" and self._in_table is not None:
            self.tables.append(self._in_table)
            self._in_table = None


class SiteAndExplorerTests(unittest.TestCase):
    """Verify zero-JS/tracker posture, WCAG 2.2 AA structure, SHA-256 download parity, and 1:1 Explorer figures."""

    def test_homepage_opens_the_workbook_workflow_and_describes_the_report(self) -> None:
        """Keep the primary route, sequence, and preview captions aligned with the workbook."""
        home = (ROOT / "site/index.html").read_text(encoding="utf-8")
        guide = "https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/getting-started.md"
        self.assertIn(f'<a href="{guide}">Getting Started</a>', home)
        workflow = home.split('<ol class="steps">', 1)[1].split("</ol>", 1)[0]
        self.assertEqual(
            re.findall(r"<h3>([^<]+)</h3>", workflow),
            [
                "Review the baseline",
                "Set up the deal",
                "Compare scenarios",
                "Review open items",
                "Export Summary",
            ],
        )
        self.assertIn("Compare Base and Downside on Summary.", workflow)
        self.assertIn("The PDF and Explorer show fixed, fictional examples.", home)
        self.assertIn("nine-accelerator cost and rate chart", home)
        self.assertIn("Combined debt coverage for Years 3–6", home)
        self.assertIn(">Follow the walkthrough</a>", home)
        self.assertNotIn("Open the walkthrough to edit a case, check results, and save a summary.", home)
        self.assertNotIn("listing every active", home)
        self.assertNotIn(".steps li::before", (ROOT / "site/styles.css").read_text(encoding="utf-8"))

    def test_python_fallback_reports_only_active_engineering_exceptions(self) -> None:
        """Export the same Gen-2 and hosted slab decisions in the explicit Python fallback."""
        refresh = {
            "primary_chip_id": 1,
            "refresh_chip_id": 5,
            "cooling_tier_id": 1,
            "enable_yr6_refresh": 1,
        }

        def fixture(overrides: dict):
            return _build_deal_from_python(1, "Fixture", "Fixture", "", refresh | overrides)

        deployed = fixture({})
        self.assertEqual((deployed.cooling_flag, deployed.slab_flag), ("AUTO-RETROFIT", "SLAB-UPGRADED"))
        deferred = fixture({"contract_term_qtrs": 40})
        self.assertEqual((deferred.cooling_flag, deferred.slab_flag), ("PASS", "PASS"))
        host = fixture({"active_deal_id": 2, "colo_lease_term_qtrs": 40})
        self.assertEqual((host.cooling_flag, host.slab_flag), ("AUTO-RETROFIT", "REVIEW HOST SLAB"))

    def test_zero_js_zero_external_fonts_forms_and_trackers(self) -> None:
        """Ensure HTML/CSS/SVG contain zero scripts, forms, external web fonts, or analytics."""
        for name in ("index.html", "explorer.html"):
            txt = (ROOT / "site" / name).read_text(encoding="utf-8")
            low = txt.lower()
            for forbidden in (
                "<script",
                "javascript:",
                "<form",
                "<input",
                "<textarea",
                "<select",
                "<iframe",
                "<object",
                "<embed",
                "googletagmanager",
                "google-analytics",
                "plausible",
                "posthog",
                "fonts.googleapis.com",
                "fonts.gstatic.com",
            ):
                self.assertNotIn(forbidden, low, f"site/{name} contains forbidden token {forbidden!r}")
            self.assertIsNone(
                re.search(r"\bon[a-z]+\s*=", low),
                f"site/{name} contains inline event handler attribute",
            )

        css = (ROOT / "site" / "styles.css").read_text(encoding="utf-8")
        self.assertNotIn("@font-face", css.lower())
        self.assertNotIn("@import", css.lower())
        self.assertIsNone(re.search(r"url\(\s*['\"]?https?:", css, flags=re.IGNORECASE))

        svg = (ROOT / "site" / "favicon.svg").read_text(encoding="utf-8")
        self.assertNotIn("<script", svg.lower())

    def test_wcag_22_aa_landmarks_headings_focus_and_tables(self) -> None:
        """Verify WCAG 2.2 AA landmarks, skip links, heading hierarchy, CSS contrast/target tokens, and table scope."""
        for name in ("index.html", "explorer.html"):
            ap = _AccessibilityParser()
            ap.feed((ROOT / "site" / name).read_text(encoding="utf-8"))

            self.assertEqual(ap.html_lang, "en")
            self.assertEqual(ap.first_anchor, ("skip", "#main"))
            self.assertEqual(ap.main_ids, ["main"])
            self.assertTrue(ap.has_header and ap.has_footer)
            self.assertTrue(all(lbl.strip() for lbl in ap.nav_labels), f"Unlabeled <nav> in {name}")

            # Exactly one h1 and no skipped heading levels
            self.assertEqual(ap.headings.count(1), 1, f"{name} must have exactly one <h1>")
            for prev_h, curr_h in zip(ap.headings, ap.headings[1:], strict=False):
                self.assertLessEqual(curr_h - prev_h, 1, f"Skipped heading level h{prev_h}->h{curr_h} in {name}")

            for img in ap.images:
                self.assertTrue(img.get("alt", "").strip(), f"Image missing alt text in {name}: {img}")
                self.assertTrue(img.get("width") and img.get("height"), f"Image missing dimensions in {name}: {img}")

            if ap.tables:
                self.assertEqual(
                    ap.table_scroll_regions,
                    len(ap.tables),
                    f"Every table in {name} must be wrapped in a keyboard-accessible .table-scroll region",
                )
                for tbl in ap.tables:
                    self.assertTrue(tbl.caption.strip(), f"Table missing <caption> in {name}")
                    self.assertGreater(tbl.col_headers, 0)
                    self.assertGreater(tbl.row_headers, 0)

        css = (ROOT / "site" / "styles.css").read_text(encoding="utf-8")
        self.assertNotIn("#91a7ab", css.lower())
        for token in (
            "--ink: #122d36",
            "--teal: #08766b",
            "3px solid #bd5a14",
            "1px solid #60787d",
            "min-height: 50px",
            "tabular-nums",
            "position: sticky",
            "prefers-reduced-motion",
            "@media (max-width: 650px)",
        ):
            self.assertIn(token, css, f"Missing required WCAG/design token {token!r} in site/styles.css")

    def test_build_site_marker_safety_and_sha256_parity(self) -> None:
        """Verify `.datacenter-model-site` safety check, strict SHA-256 parity, and link/script failure detection."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # 1. Refuses to delete non-empty directory lacking `.datacenter-model-site`
            unsafe_dir = tmp_path / "unsafe"
            unsafe_dir.mkdir()
            (unsafe_dir / "user_notes.txt").write_text("keep", encoding="utf-8")
            with self.assertRaises(ValueError):
                build(unsafe_dir, root=ROOT, allow_missing_pdf=True)
            self.assertTrue((unsafe_dir / "user_notes.txt").is_file())

            # 2. Build real repository site
            real_out = tmp_path / "real_site"
            active_manifest = ROOT / "site" / MANIFEST_NAME
            hashes = build_from_source(real_out, active_manifest, root=ROOT)
            self.assertTrue((real_out / SITE_MARKER).is_file())
            self.assertTrue((real_out / ".nojekyll").is_file())
            self.assertEqual(
                hashes["datacenter-neocloud-model.xlsx"],
                read_manifest(active_manifest.read_bytes()).artifacts[WORKBOOK],
            )

            # 3. Staged synthetic tree testing strict `allow_missing_pdf=False` + SHA-256 + negative HTML checks
            staged = tmp_path / "staged_repo"
            shutil.copytree(ROOT / "site", staged / "site")
            (staged / "workbook").mkdir(parents=True)
            shutil.copy2(
                ROOT / "workbook" / "datacenter-neocloud-model.xlsx",
                staged / "workbook" / "datacenter-neocloud-model.xlsx",
            )
            (staged / "docs" / "examples").mkdir(parents=True)
            (staged / "docs" / "images").mkdir(parents=True)
            (staged / "LICENSE").write_text("Apache License 2.0\n", encoding="utf-8")
            pdf_file = staged / "docs" / "examples" / "datacenter-ic-example.pdf"
            pdf_file.write_bytes(b"%PDF-1.7 synthetic fixture\n")
            for png_name in EXPECTED_REPORT_PNGS:
                (staged / "docs" / "images" / png_name).write_bytes(b"\x89PNG\r\n\x1a\nsynthetic")

            payload = json.loads(active_manifest.read_bytes())
            payload["artifacts"] = {name: sha256_file(staged / source) for name, source in ARTIFACT_SOURCES.items()}
            payload["platforms"] = {name: {"status": "unverified"} for name in payload["platforms"]}
            (staged / "site" / MANIFEST_NAME).write_text(json.dumps(payload), encoding="utf-8")
            strict_out = tmp_path / "strict_site"
            strict_hashes = build(strict_out, root=staged, allow_missing_pdf=False)
            self.assertEqual(
                set(strict_hashes.keys()),
                {"datacenter-neocloud-model.xlsx", "datacenter-ic-example.pdf", "LICENSE.txt"},
            )
            self.assertEqual(strict_hashes["datacenter-ic-example.pdf"], sha256_file(pdf_file))
            self.assertEqual(strict_hashes["LICENSE.txt"], sha256_file(staged / "LICENSE"))

            # Deleting PDF causes strict `allow_missing_pdf=False` to fail immediately
            pdf_file.unlink()
            with self.assertRaises(FileNotFoundError):
                build(tmp_path / "strict_fail", root=staged, allow_missing_pdf=False)

            # Injecting <script> or broken #fragment into built site fails `verify_site_html`
            orig_html = (strict_out / "index.html").read_text(encoding="utf-8")
            (strict_out / "index.html").write_text(
                orig_html.replace("#report", "#nonexistent-anchor"), encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                verify_site_html(strict_out)

            (strict_out / "index.html").write_text(
                orig_html.replace("</body>", "<script>alert(1)</script></body>"), encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                verify_site_html(strict_out)

    def test_public_edit_directions_point_at_unlocked_input_cells(self) -> None:
        """Direct readers to the actual editable selectors and driver rows."""
        home = (ROOT / "site/index.html").read_text(encoding="utf-8")
        methods = (ROOT / "docs/model-methods.md").read_text(encoding="utf-8")
        self.assertIn("Enter the offer in the highlighted column on Inputs.", home)
        self.assertIn("Check the effective price and record its source in Deal Setup.", home)
        reference = (ROOT / "docs/input-reference.md").read_text(encoding="utf-8")
        self.assertIn("Choose a deal in `Inputs!C4` and a scenario in `C5`", reference)
        self.assertIn("`Inputs!E8:I8`", reference)
        self.assertNotIn("Inputs!C8", home)
        self.assertIn("Inputs!E23:I28", methods)
        self.assertIn("Inputs!E51`, `E56", methods)
        self.assertIn("Inputs!E15`, `E58", methods)
        workbook = load_workbook(ROOT / "workbook/datacenter-neocloud-model.xlsx")
        try:
            inputs = workbook["Inputs"]
            for address in ("C4", "C5", "E8", "F8", "G8", "H8", "I8", "E15", "E28", "E51", "E56", "E58"):
                self.assertFalse(inputs[address].protection.locked, address)
            self.assertTrue(inputs["C8"].protection.locked)
            for row, term in ((28, "Phase 3"), (51, "Committed Rate"), (56, "Prepayment"), (58, "Retention")):
                self.assertIn(term, str(inputs[f"A{row}"].value))
        finally:
            workbook.close()

    def test_explorer_displays_independent_base_case_decisions(self) -> None:
        """Each decision and threshold comes from its owning row in each Base Case."""
        explorer = (ROOT / "site/explorer.html").read_text(encoding="utf-8")
        self.assertIn("Five Base Case snapshots", explorer)
        self.assertIn("per 1M tokens in serving cost", explorer)
        self.assertNotIn("Engineering &amp; Covenant Checks", explorer)
        site = _AccessibilityParser()
        site.feed(explorer)
        rows = {row[0]: row[2:] for row in site.tables[0].rows if len(row) == 7}

        workbook_path = ROOT / "workbook/datacenter-neocloud-model.xlsx"
        literals, formulas, sheets = load_workbook_cells(workbook_path)
        compiled = compile_workbook(formulas, sheets)
        workbook = load_workbook(workbook_path)
        try:
            checks = {row[0].value: row[0].row for row in workbook["Checks"].iter_rows(min_col=1, max_col=1)}
            inputs = {row[0].value: row[0].row for row in workbook["Inputs"].iter_rows(min_col=1, max_col=1)}
            dscr_min = next(row for label, row in inputs.items() if "Minimum DSCR" in str(label))
            dy_min = next(row for label, row in inputs.items() if "Debt Yield" in str(label))
        finally:
            workbook.close()
        for column in range(5):
            case = compiled.evaluate({**literals, ("Inputs", "C4"): column + 1, ("Inputs", "C5"): 1})
            dscr = case[("Checks", f"D{checks['CHK-10']}")]
            dy = case[("Checks", f"D{checks['ADV-01']}")]
            min_dscr = case[("Inputs", f"C{dscr_min}")]
            min_dy = case[("Inputs", f"C{dy_min}")]
            engineering = [case[("Checks", f"D{checks[key]}")] for key in ("CHK-08", "CHK-09")]
            public_labels = {
                "REVIEW HOST SLAB": "Host slab review",
                "REVIEW TENANT COOLING": "Tenant cooling review",
            }
            flags = [public_labels.get(flag, flag) for flag in engineering if flag != "PASS"]
            self.assertEqual(rows["Required DSCR (Years 3–6)"][column], f"{dscr} Min {min_dscr:.2f}x")
            self.assertEqual(rows["Debt yield advisory (Year 3 Q4)"][column], f"{dy} Target {min_dy:.2%}")
            self.assertEqual(rows["Engineering adjustments"][column], " ".join(flags) or "No adjustments")

    def test_dscr_exemption_does_not_mask_a_measured_zero_or_a_different_stress(self) -> None:
        """Only the exempt case should show N/A, even if both ratios have zero as their raw value."""
        fx = load_canonical_fixtures(Path("/nonexistent/model.xlsx"), allow_python_fallback=True)
        deal = replace(fx.deals[0], avg_dscr=0.0, dscr_flag="N/A")
        case = replace(fx, deals=(deal, *fx.deals[1:]))
        self.assertIn("N/A combined DSCR", render_index_html(case))
        delay = render_deal_answer_key_markdown(case).split("### Delay the opening", 1)[1].split("###", 1)[0]
        self.assertIn("Combined DSCR, Years 3–6", delay)
        self.assertTrue(delay.rstrip().endswith(f"| {fx.probes.delay_stress_dscr_x:.2f}x |"))
        zero = replace(case, probes=replace(fx.probes, delay_stress_dscr_x=0.0, delay_stress_dscr_flag="REVIEW"))
        delay_zero = render_deal_answer_key_markdown(zero).split("### Delay the opening", 1)[1].split("###", 1)[0]
        self.assertTrue(delay_zero.rstrip().endswith("| 0.00x |"))
        measured = replace(deal, dscr_flag="REVIEW")
        case = replace(case, deals=(measured, *fx.deals[1:]))
        self.assertIn("0.00x combined DSCR", render_index_html(case))
        self.assertIn(f"${measured.peak_debt_m:,.1f}M / 0.00x", render_deal_answer_key_markdown(case))

    def test_explorer_preserves_advisory_only_and_exempt_outcomes(self) -> None:
        """Keep lender states distinct even when the saved workbook uses another scenario."""
        source = ROOT / "workbook/datacenter-neocloud-model.xlsx"
        cases = (
            (
                {"C5": 3, "E120": 0.4, "E96": 0.90, "E97": 0.50},
                ("PASS Min 0.90x", "REVIEW Target 50.00%", "No adjustments"),
            ),
            ({"C5": 3, "E93": 0, "E102": 0}, ("N/A", "N/A", "No adjustments")),
        )
        with tempfile.TemporaryDirectory() as temporary:
            for i, (edits, expected) in enumerate(cases):
                with self.subTest(edits=edits):
                    copy = Path(temporary) / f"case-{i}.xlsx"
                    workbook = load_workbook(source)
                    try:
                        for address, value in edits.items():
                            workbook["Inputs"][address] = value
                        workbook.save(copy)
                    finally:
                        workbook.close()
                    saved = evaluate_and_inject_cached_values(copy)
                    literals, formulas, sheets = load_workbook_cells(copy)
                    base = compile_workbook(formulas, sheets).evaluate({**literals, ("Inputs", "C5"): 1})
                    fixtures = load_canonical_fixtures(copy)
                    self.assertNotEqual(saved[("Valuation & Returns", "D19")], base[("Valuation & Returns", "D19")])
                    self.assertEqual(fixtures.deals[0].unlev_irr_pct, base[("Valuation & Returns", "D19")])
                    html = _AccessibilityParser()
                    html.feed(render_explorer_html(fixtures))
                    rows = {row[0]: row[2] for row in html.tables[0].rows if len(row) == 7}
                    self.assertEqual(
                        tuple(
                            rows[label]
                            for label in (
                                "Required DSCR (Years 3–6)",
                                "Debt yield advisory (Year 3 Q4)",
                                "Engineering adjustments",
                            )
                        ),
                        expected,
                    )
                    if expected[0] == "N/A":
                        self.assertEqual(rows["Combined DSCR (Years 3–6)"], "N/A")
                        self.assertEqual(rows["Year-3 Annualized Debt Yield"], "N/A")
                        home = render_index_html(fixtures)
                        self.assertIn("N/A combined DSCR", home)
                        self.assertIn("Combined debt coverage for Years 3–6 is N/A", home)
                        self.assertNotIn("0.00x against", home)
                        key = render_deal_answer_key_markdown(fixtures)
                        self.assertIn("$0.0M / N/A", key)
                        delay = key.split("### Delay the opening", 1)[1].split("###", 1)[0]
                        self.assertIn("Combined DSCR, Years 3–6", delay)
                        self.assertTrue(delay.rstrip().endswith("| N/A |"))

    def test_explorer_reconciles_five_deals_nine_chips_and_four_cooling_tiers(self) -> None:
        """Verify zero drift on `export_web_fixtures.py --check --sync-docs` and 1:1 Explorer table reconciliation."""
        fx = export_all(sync_docs=True, check_only=True)
        fx_ref = load_canonical_fixtures()
        self.assertEqual(fx.workbook_sha256, fx_ref.workbook_sha256)

        ap = _AccessibilityParser()
        ap.feed((ROOT / "site" / "explorer.html").read_text(encoding="utf-8"))
        self.assertEqual(len(ap.tables), 4, "Expected Deals, Sources/Uses, 9-SKU Chips, and 4 Cooling Tiers tables")

        deals_rows = ap.tables[0].rows
        chips_rows = ap.tables[2].rows
        cool_rows = ap.tables[3].rows

        # Table 1 header contains all 5 Reference Deals in exact order
        self.assertEqual(deals_rows[0][2:], [d.short_label for d in fx.deals])

        row_map = {r[0]: r[2:] for r in deals_rows[1:] if len(r) == 7}
        self.assertEqual(row_map["Unlevered Project IRR"], [f"{d.unlev_irr_pct:.1%}" for d in fx.deals])
        self.assertEqual(row_map["Levered Sponsor Equity IRR"], [f"{d.lev_irr_pct:.1%}" for d in fx.deals])
        self.assertEqual(
            row_map["Year-3 Burdened Compute GM"],
            ["N/A" if d.mode_id == 4 else f"{d.y3_burdened_gm_pct:.1%}" for d in fx.deals],
        )
        self.assertEqual(
            row_map["Year-3 GAAP Gross Margin"],
            [f"{d.y3_gaap_gm_pct:.1%}" + (" (property)" if d.mode_id == 4 else "") for d in fx.deals],
        )
        self.assertEqual(row_map["Primary Commercial Rate"][1], f"${fx.deals[1].committed_rate_hr:.3f}/hr")
        self.assertEqual(
            row_map["Lowest quarterly DSCR"], [f"{d.lowest_dscr:.2f}x · Q{d.lowest_dscr_q}" for d in fx.deals]
        )
        self.assertEqual(row_map["Combined DSCR (Years 3–6)"], [f"{d.avg_dscr:.2f}x" for d in fx.deals])
        self.assertEqual(
            row_map["Air diligence"],
            ["Host review required" if d.mode_id == 2 else "Site air review required" for d in fx.deals],
        )
        self.assertEqual(row_map["Peak Senior + DDTL Debt"], [f"${d.peak_debt_m:,.1f}M" for d in fx.deals])

        # Table 3 contains all 9 Accelerator SKUs with exact $/hr TCO, Joules/Tok (Unit Economics!C28), and $/1M token TCO
        xlsx_path = ROOT / "workbook" / "datacenter-neocloud-model.xlsx"
        literals, formulas, valid_sheets = load_workbook_cells(xlsx_path)
        compiled = compile_workbook(formulas, valid_sheets)
        fx_py = load_canonical_fixtures(Path("/nonexistent/model.xlsx"), allow_python_fallback=True)

        self.assertEqual(len(chips_rows) - 1, 9)
        for idx, ch in enumerate(fx.chips, start=1):
            r_cells = chips_rows[idx]
            ev_sku = compiled.evaluate(
                {**literals, ("Inputs", "C4"): 1, ("Inputs", "C5"): 1, ("Inputs", "E9"): ch.sku_id}
            )
            ue_c28 = float(ev_sku[("Unit Economics", "C28")])
            self.assertEqual(r_cells[0], f"{ch.sku_id}. {ch.name}")
            self.assertEqual(r_cells[9], f"${ch.tco_chip_hr:.2f}")
            self.assertEqual(r_cells[12], f"{ch.joules_per_tok:.3f}")
            self.assertAlmostEqual(float(r_cells[12]), ue_c28, delta=1e-3)
            self.assertAlmostEqual(ch.joules_per_tok, ue_c28, delta=1e-9)
            self.assertAlmostEqual(fx_py.chips[idx - 1].joules_per_tok, ue_c28, delta=1e-9)
            self.assertEqual(r_cells[13], f"${ch.tco_per_mtok:.2f}")

        # Table 4 contains all 4 Cooling Tiers with exact Base PUE and Native kW Limit
        self.assertEqual(len(cool_rows) - 1, 4)
        for idx, ct in enumerate(fx.cooling_tiers, start=1):
            r_cells = cool_rows[idx]
            self.assertEqual(r_cells[0], f"Tier {ct.tier_id}: {ct.code}")
            self.assertEqual(r_cells[2], f"{ct.base_pue:.2f}")
            self.assertEqual(r_cells[3], f"{ct.max_rack_kw_native:.0f} kW")

        # Verify the Operating Models table and the Explorer callouts.
        idx_html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="canvas-heading"', idx_html)
        exp_html = (ROOT / "site" / "explorer.html").read_text(encoding="utf-8")
        self.assertEqual(exp_html.count('class="story-callout"'), 3)
        comparison = exp_html.split('class="story-callout">', 1)[1].split("</div>", 1)[0]
        leased, self_build = fx.deals[1], fx.deals[0]
        self.assertIn(
            f"The leased case shows ${leased.sources_uses.total_m / 1000:,.2f}B in 10-year capital uses"
            f" and a {leased.lev_irr_pct:.1%} sponsor equity IRR.",
            comparison,
        )
        self.assertIn(
            f"The self-build case shows ${self_build.sources_uses.total_m / 1000:,.2f}B"
            f" and {self_build.lev_irr_pct:.1%}.",
            comparison,
        )
        self.assertIn("The cases also differ in cooling, GPU life, and service timing.", comparison)
        self.assertIn("Compare how many tokens per second a site can serve with each chip type.", exp_html)
        chip_comparison = exp_html.split('class="story-callout">', 2)[2].split("</div>", 1)[0]
        h200, gb300 = fx.chips[0], fx.chips[3]
        self.assertIn(
            f"Modeled serving cost per million tokens is <strong>${gb300.tco_per_mtok:.2f}</strong> for the GB300 NVL72"
            f" and <strong>${h200.tco_per_mtok:.2f}</strong> for the H200.",
            chip_comparison,
        )
        self.assertNotIn("FP4", chip_comparison)
        self.assertNotIn("prefill/decode disaggregation", exp_html)
        self.assertIn("model-methods.md#token-throughput-pareto-speed-curves-and-joules-per-token", exp_html)
        self.assertIn('class="focal-row"', exp_html)
        self.assertIn("bar-cost", exp_html)

        for name, raw_html in (("index.html", idx_html), ("explorer.html", exp_html)):
            low_html = raw_html.lower()
            for banned_web in (
                "choose your path",
                "the ic report",
                "underwriting",
                "underwrite",
                "non-circular",
                "executive verdict",
                "safari",
                "executive / ic",
                "deal desk",
                "decision takeaway",
                "[top 10]",
                "top 10",
                "top-10",
                "benchmark website",
                "benchmark explorer",
                "zero macros",
                "zero vba",
                "/releases",
            ):
                self.assertNotIn(
                    banned_web,
                    low_html,
                    f"site/{name} contains retired phrase {banned_web!r}",
                )

    def test_export_web_fixtures_fail_closed_and_atomic_write(self) -> None:
        """Verify fail-closed workbook loading unless `--allow-python-fallback` is set, plus atomic writes."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            missing_xlsx = tmp_path / "missing.xlsx"
            with self.assertRaises(FileNotFoundError):
                load_canonical_fixtures(missing_xlsx)
            fx_fb = load_canonical_fixtures(missing_xlsx, allow_python_fallback=True)
            self.assertEqual(fx_fb.source_mode, "python_engine")

            wrong_xlsx = tmp_path / "blank_1sheet.xlsx"
            wb = Workbook()
            ws_act = wb.active
            assert ws_act is not None
            ws_act["A1"] = "Not 15 tabs"
            wb.save(wrong_xlsx)
            wb.close()
            with self.assertRaises(ValueError):
                load_canonical_fixtures(wrong_xlsx)
            fx_wrong_fb = load_canonical_fixtures(wrong_xlsx, allow_python_fallback=True)
            self.assertEqual(fx_wrong_fb.source_mode, "python_engine")

            target_file = tmp_path / "atomic.html"
            _atomic_write_text(target_file, "<p>v1</p>\n")
            _atomic_write_text(target_file, "<p>v2</p>\n")
            self.assertEqual(target_file.read_text(encoding="utf-8"), "<p>v2</p>\n")
            self.assertEqual([p.name for p in tmp_path.glob("*.tmp")], [])


if __name__ == "__main__":
    unittest.main()
