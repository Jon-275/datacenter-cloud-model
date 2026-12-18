"""Five-pillar verifier for documentation links, tab sequence, Inputs parity, prose hygiene, and numerical claims."""

from __future__ import annotations

from dataclasses import dataclass, replace
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from openpyxl import load_workbook
from openpyxl.workbook.workbook import Workbook

ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from build_site import SITE_HTML_FILES, build_from_source, guide_html_files  # noqa: E402
from contracts import TAB_ORDER  # noqa: E402
from excel_eval import CompiledWorkbook, compile_workbook, load_workbook_cells  # noqa: E402
from export_web_fixtures import (  # noqa: E402
    ModelFixtures,
    extract_inputs_rows_from_xlsx,
    load_canonical_fixtures,
)
from model_data import CHIP_CATALOG, COOLING_TIERS, DEFAULT_INPUTS  # noqa: E402
from release_manifest import MANIFEST_NAME, markdown_anchors, read_manifest, sha256_file  # noqa: E402
from web_templates import render_deal_answer_key_markdown, render_explorer_html, render_inputs_dictionary_markdown  # noqa: E402

XLSX_PATH = ROOT / "workbook" / "datacenter-neocloud-model.xlsx"

# Explicit named devloop CI / framework configuration files allowed to name automated review runners.
DEVLOOP_FRAMEWORK_REFS: frozenset[str] = frozenset(
    {
        "devloop.toml",
        ".github/workflows/model-reviews.yml",
    }
)

LEGACY_V1_SHEETS: tuple[str, ...] = (
    "00_Cover_Checks",
    "01_Dashboard_IC",
    "02_Assumptions",
    "03_Chip_Cooling_Specs",
    "04_Capacity_Space_Power",
    "05_CapEx_Depreciation",
    "06_Unit_Economics_Tokens",
    "07_Revenue_RPO",
    "08_OpEx_Leases",
    "09_Debt_Preferred",
    "10_Three_Statements",
    "11_Valuation_Returns",
    "12_Sensitivities",
)


class _HtmlIdAndLinkParser(HTMLParser):
    """Extract element IDs and href/src references from an HTML file."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for k, v in attrs:
            if v is None:
                continue
            kl = k.lower()
            if kl == "id" and v:
                self.ids.add(v)
            elif kl in ("href", "src"):
                self.links.append((tag.lower(), v))


@dataclass(frozen=True)
class ClaimContract:
    """Declarative binding between a documented figure and its evaluated model value."""

    doc_path: str
    section_hint: str
    expected_text: str


def _strip_code_and_comments(md_text: str) -> str:
    """Remove fenced code blocks, HTML comments, and inline code spans while preserving headings/links."""
    no_comments = re.sub(r"<!--.*?-->", "", md_text, flags=re.DOTALL)
    no_fences = re.sub(r"^(?:```|~~~).*?^(?:```|~~~)\s*$", "", no_comments, flags=re.MULTILINE | re.DOTALL)
    return re.sub(r"`[^`\n]+`", "code", no_fences)


def collect_markdown_anchors(md_path: Path) -> set[str]:
    """Read the Markdown file for the same anchor parser used by the pinned site."""
    return markdown_anchors(md_path.read_text(encoding="utf-8"))


def _extract_markdown_links(md_path: Path) -> list[str]:
    """Extract Markdown and inline HTML link/image targets outside code spans."""
    cleaned = _strip_code_and_comments(md_path.read_text(encoding="utf-8"))
    md_targets = [m.group(1).strip() for m in re.finditer(r"!?\[[^\]]*\]\(([^)\n]*)\)", cleaned)]
    html_targets = [
        m.group(1).strip()
        for m in re.finditer(r'<(?:a|img)\b[^>]*?\b(?:href|src)=["\']([^"\']*)["\']', cleaned, flags=re.IGNORECASE)
    ]
    return md_targets + html_targets


def _parse_md_table_under_heading(md_path: Path, heading_text: str) -> list[list[str]]:
    """Return data rows of the first pipe-delimited Markdown table under `heading_text`."""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    in_sec = False
    table_lines: list[str] = []
    for line in lines:
        if line.startswith("## "):
            if line.strip() == heading_text:
                in_sec = True
                continue
            if in_sec:
                break
        if in_sec:
            s = line.strip()
            if s.startswith("|") and s.endswith("|"):
                table_lines.append(s)
            elif table_lines:
                break
    if len(table_lines) < 3:
        return []
    rows: list[list[str]] = []
    for tline in table_lines[2:]:
        cells = [re.sub(r"[*`]", "", c.strip()) for c in tline.strip("|").split("|")]
        rows.append(cells)
    return rows


def _parse_numeric_default(raw_str: str) -> float | None:
    """Parse formatted `Inputs` default string (`$25.0`, `85.0%`, `1.25x`, `4`) to float."""
    s = raw_str.strip()
    if not s or s == "-":
        return None
    is_pct = s.endswith("%")
    s_clean = s.rstrip("%xX").lstrip("$").replace(",", "").strip()
    val = float(s_clean)
    return val / 100.0 if is_pct else val


class DocsAndClaimsTests(unittest.TestCase):
    """Five-pillar automated audit of documentation, links, Inputs bijection, hygiene, and claims."""

    wb_formulas: Workbook
    wb_values: Workbook
    is_15tab_workbook: bool
    literals: dict[tuple[str, str], Any]
    compiled: CompiledWorkbook
    fixtures: ModelFixtures

    @classmethod
    def setUpClass(cls) -> None:
        cls.wb_formulas = load_workbook(XLSX_PATH, data_only=False)
        cls.wb_values = load_workbook(XLSX_PATH, data_only=True)
        cls.is_15tab_workbook = cls.wb_values.sheetnames == TAB_ORDER
        cls.literals, formulas, valid_sheets = load_workbook_cells(XLSX_PATH)
        cls.compiled = compile_workbook(formulas, valid_sheets)
        cls.fixtures = load_canonical_fixtures(XLSX_PATH)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.wb_formulas.close()
        cls.wb_values.close()

    def test_example_tables_and_monthly_rent(self) -> None:
        """Keep comparisons readable and the loan input consistent with the workbook units."""
        examples = render_deal_answer_key_markdown(self.fixtures)
        for deal in self.fixtures.deals:
            rows = [line for line in examples.splitlines() if line.startswith(f"| **{deal.short_label}**")]
            self.assertEqual(len(rows), 3)
            self.assertIn(f"{deal.unlev_irr_pct:.1%} / {deal.lev_irr_pct:.1%}", rows[0])
            self.assertIn(f"${deal.peak_debt_m:,.1f}M", rows[0])
            self.assertIn(f"{deal.y3_gaap_gm_pct:.1%}", rows[1])
            self.assertIn(deal.cooling_short, rows[2])
        for row in examples.splitlines():
            if row.startswith("|"):
                self.assertLessEqual(row.count("|"), 5, row)
        self.assertEqual(self.wb_values["Inputs"]["B137"].value, "$/kW-mo")
        rent = next(
            row for row in render_inputs_dictionary_markdown(self.fixtures).splitlines() if row.startswith("| 137 |")
        )
        self.assertIn("monthly rent per kW", rent)
        self.assertNotIn("annualized rent", rent)

    def test_walkthrough_uses_all_in_chip_costs(self) -> None:
        """Cross-check exported deal and useful-life costs against the report's all-in metric."""
        summary = self.wb_values["Summary"]
        self.assertAlmostEqual(self.fixtures.deals[0].tco_chip_hr, summary["E10"].value)
        probes = self.fixtures.probes
        for life, fixture in ((4, probes.life_4yr_tco_hr), (6, probes.life_6yr_tco_hr)):
            expected = self.compiled.evaluate(self.literals | {("Inputs", "E12"): life})
            self.assertAlmostEqual(fixture, expected[("Summary", "E10")])

    def _repo_files_by_suffix(self, suffixes: set[str]) -> list[Path]:
        """Return sorted tracked + owned untracked repository files matching `suffixes`."""
        found: set[Path] = set()
        proc = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            for rel in proc.stdout.splitlines():
                p = (ROOT / rel).resolve()
                if p.is_file() and p.suffix in suffixes:
                    found.add(p)
        for sub in ("docs", "tests", "tools", "site", ".github"):
            base = ROOT / sub
            if base.is_dir():
                for p in base.rglob("*"):
                    if p.is_file() and p.suffix in suffixes:
                        found.add(p.resolve())
        readme = (ROOT / "README.md").resolve()
        if readme.is_file() and ".md" in suffixes:
            found.add(readme)
        return sorted(found)

    def test_public_copy_uses_direct_actions_and_verified_scope(self) -> None:
        """Keep reader-facing lede, download labels, and compatibility guidance clear."""
        paths = (
            "README.md",
            *(
                f"docs/{name}.md"
                for name in (
                    "README",
                    "getting-started",
                    "model-guide",
                    "glossary",
                    "input-reference",
                    "model-methods",
                    "requirements-and-benchmarks",
                    "workbook-schedules",
                )
            ),
            "site/index.html",
            "site/explorer.html",
        )
        for relative in paths:
            with self.subTest(path=relative):
                copy = (ROOT / relative).read_text(encoding="utf-8")
                self.assertNotRegex(copy, r"(?i)\b17[- ](?:tab|sheet)|windows[^.]*unverified|released download")
                if relative in ("README.md", "docs/README.md", "site/index.html", "site/explorer.html"):
                    self.assertIn("Download the workbook", copy)
                    self.assertIn("View the summary (PDF)", copy)
        for relative in ("README.md", "docs/README.md"):
            self.assertIn("Review the website", (ROOT / relative).read_text(encoding="utf-8"))
        guide = (ROOT / "docs/model-guide.md").read_text(encoding="utf-8")
        self.assertIn('id="desktop-verification-v031"', guide)
        manifest = read_manifest((ROOT / "site" / MANIFEST_NAME).read_bytes())
        for path in ("README.md", "docs/model-guide.md"):
            content = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn("desktop Excel", content)
            if "Validated on Mac." in content:
                self.assertIn("excel_macos", manifest.verified_builds)
                self.assertEqual(manifest.artifacts[f"downloads/{XLSX_PATH.name}"], sha256_file(XLSX_PATH))
        self.assertNotIn("follows the workbook's tab order", guide)
        self.assertNotIn("Plain-English", (ROOT / "docs/glossary.md").read_text(encoding="utf-8"))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("candidate workbook", readme.lower())
        self.assertIn(
            "[five-minute walkthrough](https://jon-275.github.io/datacenter-cloud-model/guides/getting-started.html)",
            readme,
        )
        self.assertIn("[workbook guide](docs/model-guide.md)", readme)
        self.assertIn("[matching walkthrough](docs/getting-started.md)", readme)
        self.assertIn("[workbook](workbook/datacenter-neocloud-model.xlsx)", readme)
        self.assertIn('src="docs/images/summary.png"', readme)
        self.assertIn('href="docs/examples/datacenter-ic-example.pdf"', readme)
        inputs = (ROOT / "docs/input-reference.md").read_text(encoding="utf-8")
        tariff = next(line for line in inputs.splitlines() if line.startswith("| `Inputs!E75:I75`"))
        self.assertIn("Changes grid electricity costs and unit margins.", tariff)
        glossary = (ROOT / "docs/glossary.md").read_text(encoding="utf-8")
        self.assertIn("| Stabilized yield on cost minus the assumed exit cap rate. |", glossary)

    def test_model_guide_distinguishes_engineering_responsibility(self) -> None:
        """Preserve physical review and ownership distinctions in the public guide."""
        guide = (ROOT / "docs" / "model-guide.md").read_text(encoding="utf-8")
        self.assertIn("tenant cooling review", guide)
        self.assertIn("host slab review", guide)
        self.assertIn("first affected quarter", guide)

    def test_walkthrough_follows_start_here_actions_in_workbook_order(self) -> None:
        """Keep the five walkthrough headings aligned with the labels analysts can click."""
        walkthrough = (ROOT / "docs" / "getting-started.md").read_text(encoding="utf-8")
        tasks = re.findall(r"^## (\d\. .+)$", walkthrough, flags=re.MULTILINE)
        start = self.wb_values["Start Here"]
        self.assertEqual(tasks, [start[f"B{row}"].value for row in (6, 8, 10, 12, 14)])
        exceptions = walkthrough.split("## 4. Review open items", 1)[1].split("## 5. Export Summary", 1)[0]
        for address in ("B21", "B23"):
            self.assertIn(f"**{self.wb_values['Checks'][address].value}**", exceptions)
        self.assertIn("**Back to open reviews**", exceptions)

    def test_walkthrough_returns_to_summary_and_restores_deal(self) -> None:
        """Let the reader continue from Checks and return all edited cells to their sample values."""
        walkthrough = (ROOT / "docs" / "getting-started.md").read_text(encoding="utf-8")
        compare = walkthrough.split("## 3. Compare scenarios", 1)[1].split("## 4. Review open items", 1)[0]
        self.assertRegex(compare, r"\*\*Compare cases\*\*.*\*\*Live scenario comparison\*\*")
        reset = walkthrough.split("## 5. Export Summary", 1)[1].split("## Worked examples", 1)[0]
        for coordinate in ("Inputs!F51", "Inputs!C4", "Inputs!C5"):
            self.assertIn(f"`{coordinate}`", reset)
        self.assertIn("[View the summary (PDF)](examples/datacenter-ic-example.pdf)", walkthrough)

    def test_walkthrough_explains_the_price_override_and_live_delta(self) -> None:
        """Bind the guided case to the displayed rate and the signed comparison."""
        guide = (ROOT / "docs" / "getting-started.md").read_text(encoding="utf-8")
        inputs = self.literals | {("Inputs", "C4"): 2, ("Inputs", "C5"): 3, ("Inputs", "F51"): 6.10}
        case = self.compiled.evaluate(inputs)
        factor = case[("Inputs", "G120")]
        rate = case[("Summary", "E11")]
        live = case[("Sensitivities", "D94")]
        reference = case[("Sensitivities", "B94")]
        delta = case[("Sensitivities", "D102")]
        coverage = guide.split("## 4. Review open items", 1)[1].split("## 5.", 1)[0]
        self.assertIn(f"({case['Summary', 'E88']:.2f}x)", coverage)
        self.assertIn(f"({case['Debt & Preferred', 'C54']:.2f}x in {case['Debt & Preferred', 'B54']})", coverage)
        self.assertIn("**Edit case** on Summary", guide)
        self.assertIn("`Inputs!G120`", guide)
        self.assertEqual(case["Inputs", "D158"], "Changed")
        self.assertIn(f"**{case['Inputs', 'D158']}** in `D158`", guide)
        self.assertAlmostEqual(case["Inputs", "B154"], 6.10)
        self.assertAlmostEqual(case["Inputs", "D154"], rate)
        self.assertIn(f"`$6.10 × {factor:.2f} = ${rate:.3f}`", guide)
        self.assertIn(
            f"Sponsor equity IRR falls from `{reference:.2%}` in Base to `{live:.2%}` in Downside.",
            guide,
        )
        self.assertIn(f"The {abs(delta):.2f} percentage-point gap uses unrounded values", guide)
        self.assertIn("Both cases use the same offer", guide)
        comparison = guide.split("## 3. Compare scenarios", 1)[1].split("## 4.", 1)[0]
        for row, label in (
            (96, "Sponsor common equity"),
            (97, "Peak quarter-end debt"),
            (98, "Combined debt service coverage ratio (DSCR)"),
        ):
            base, downside = (case["Sensitivities", f"{col}{row}"] for col in ("B", "D"))
            amounts = f"{base:.2f}x | {downside:.2f}x" if row == 98 else f"${base:,.1f}M | ${downside:,.1f}M"
            self.assertIn(f"| {label} | {amounts} |", comparison)
        self.assertIn(f"${case['Sensitivities', 'D104']:,.1f}M", comparison)

        for row, label in ((17, "Project IRR"), (20, "First quarter at peak debt"), (22, "Weakest quarterly DSCR")):
            pair = [case["Summary", f"{col}{row}"] for col in "DF"]
            if row == 17:
                pair = [f"{value:.2%}" for value in pair]
            self.assertIn(f"| {label} | {pair[0]} | {pair[1]} |", comparison)
        self.assertIn(f"{case['Inputs', 'C176']:.0f} key terms", guide)
        for rank in (125, 126):
            self.assertIn(case["Sensitivities", f"A{rank}"], comparison)

    def test_guide_points_to_active_terms_thresholds_and_parent_cash(self) -> None:
        """Keep the controls and ownership example in sync with the workbook a reader opens."""
        guide = (ROOT / "docs" / "model-guide.md").read_text(encoding="utf-8")
        inputs = self.wb_values["Inputs"]
        self.assertEqual(inputs["D6"].value, "Show")
        self.assertEqual(inputs["D51"].value, "Key")
        self.assertEqual(inputs["D83"].value, "Advanced")
        for cell in (
            "D6",
            "E178:I178",
            "C176",
            "B121",
            "B144",
            "D144",
            "F144",
            "A155:G163",
            "B152",
            "B153",
            "H2",
            "N232",
        ):
            self.assertIn(f"`{cell}`", guide)
        for addr in ("B121", "B144"):
            self.assertIn(self.wb_values["Sensitivities"][addr].value, guide)
        portfolio = self.wb_values["Corporate Roll-Up"]
        walk = (ROOT / "docs" / "model-methods.md").read_text(encoding="utf-8").split("### Review a portfolio", 1)[1]
        self.assertIn(f"-${abs(portfolio['N232'].value):,.0f}M", walk)
        self.assertIn(f"{portfolio['L9'].value:,.0f} MW", walk)
        self.assertIn("Wholly owned", walk)
        self.assertIn("Equity-method JV", walk)

    def test_debt_schedule_explains_construction_interest(self) -> None:
        """Check the senior loan explanation names the balance and capacity share."""
        schedules = (ROOT / "docs" / "workbook-schedules.md").read_text(encoding="utf-8")
        senior_loan = next(line for line in schedules.splitlines() if line.startswith("- **PropCo senior loan"))
        self.assertIn(
            "The model adds interest on the opening loan balance to project cost in proportion to the share "
            "of planned capacity that has yet to come online.",
            senior_loan,
        )

    def test_pillar1_markdown_and_site_links_and_anchors(self) -> None:
        """Verify 100% of Markdown and HTML relative links and `#fragment` targets resolve."""
        self._assert_markdown_and_site_links()

    def _assert_markdown_and_site_links(self) -> None:
        """Check documentation and the approved public site as one surface."""
        self.assertTrue(self.is_15tab_workbook, "Expected canonical 15-tab workbook")
        md_files = self._repo_files_by_suffix({".md"})
        src_html_files = [ROOT / "site" / "index.html", ROOT / "site" / "explorer.html"]
        for hf in src_html_files:
            self.assertTrue(hf.is_file(), f"Missing static site page: {hf}")

        md_anchor_cache: dict[Path, set[str]] = {p: collect_markdown_anchors(p) for p in md_files}

        def check_target(
            source_file: Path, raw_target: str, root_bound: Path, html_cache: dict[Path, _HtmlIdAndLinkParser]
        ) -> None:
            rel_label = source_file.relative_to(root_bound)
            self.assertTrue(raw_target, f"{rel_label}: empty link target")
            low = raw_target.lower()
            for bad in ("todo", "tbd", "<slug>", "example.com", "file://", "/users/"):
                self.assertNotIn(bad, low, f"{rel_label}: placeholder/local link {raw_target!r}")

            url = urlsplit(raw_target.split()[0])
            if url.scheme or url.netloc:
                gh_prefix = "https://github.com/Jon-275/datacenter-cloud-model/"
                if raw_target.startswith(gh_prefix):
                    sub_path = url.path.removeprefix("/Jon-275/datacenter-cloud-model/")
                    self.assertFalse(
                        sub_path.startswith("releases"),
                        f"{rel_label}: dead GitHub Releases link {raw_target!r} (use ?raw=1 repo path)",
                    )
                    if sub_path.startswith("blob/main/"):
                        repo_rel = unquote(sub_path.removeprefix("blob/main/"))
                        gh_target = (ROOT / repo_rel).resolve()
                        self.assertTrue(
                            gh_target.exists(),
                            f"{rel_label}: broken GitHub blob link {raw_target!r} -> {repo_rel}",
                        )
                        if url.fragment and gh_target.suffix == ".md":
                            gh_anchors = md_anchor_cache.setdefault(gh_target, collect_markdown_anchors(gh_target))
                            self.assertIn(
                                url.fragment,
                                gh_anchors,
                                f"{rel_label}: missing #{url.fragment} in GitHub link {repo_rel}",
                            )
                return

            if url.path in ("./", "."):
                target = (source_file.parent / "index.html").resolve()
            elif url.path:
                target = (source_file.parent / unquote(url.path)).resolve()
            else:
                target = source_file.resolve()

            self.assertTrue(
                target.is_relative_to(root_bound.resolve()),
                f"{rel_label}: link escapes root: {raw_target!r}",
            )
            rel_posix = target.relative_to(root_bound.resolve()).as_posix()
            if not target.exists():
                self.fail(f"{rel_label}: broken relative link {raw_target!r} -> {rel_posix}")

            if url.fragment:
                if target.suffix == ".md":
                    anchors = md_anchor_cache.setdefault(target, collect_markdown_anchors(target))
                    self.assertIn(
                        url.fragment,
                        anchors,
                        f"{rel_label}: missing #{url.fragment} in {rel_posix} (available: {sorted(anchors)})",
                    )
                elif target.suffix == ".html":
                    hp = html_cache.get(target)
                    if hp is None:
                        hp = _HtmlIdAndLinkParser()
                        hp.feed(target.read_text(encoding="utf-8"))
                        html_cache[target] = hp
                    self.assertIn(
                        url.fragment,
                        hp.ids,
                        f"{rel_label}: missing #{url.fragment} in {rel_posix} (available: {sorted(hp.ids)})",
                    )

        empty_html_cache: dict[Path, _HtmlIdAndLinkParser] = {}
        for md_p in md_files:
            for tgt in _extract_markdown_links(md_p):
                check_target(md_p, tgt, ROOT, empty_html_cache)

        with tempfile.TemporaryDirectory() as tmp:
            staged_dir = (Path(tmp) / "site").resolve()
            build_from_source(staged_dir, ROOT / "site" / MANIFEST_NAME, root=ROOT)
            staged_html = tuple(staged_dir / name for name in (*SITE_HTML_FILES, *guide_html_files(staged_dir)))
            html_cache: dict[Path, _HtmlIdAndLinkParser] = {}
            for hf in staged_html:
                hp = _HtmlIdAndLinkParser()
                hp.feed(hf.read_text(encoding="utf-8"))
                html_cache[hf.resolve()] = hp
            for html_p in staged_html:
                for _tag, tgt in html_cache[html_p].links:
                    check_target(html_p, tgt, staged_dir, html_cache)

    def test_active_site_claims_accept_pending_candidate(self) -> None:
        """Run claims QA after replacing a candidate artifact while the active release is pinned."""
        active = ROOT / "site" / MANIFEST_NAME
        source = read_manifest(active.read_bytes()).source_commit
        with tempfile.TemporaryDirectory() as tmp:
            checkout = (Path(tmp) / "candidate").resolve()
            subprocess.run(
                ["git", "clone", "--quiet", "--shared", "--no-checkout", str(ROOT), str(checkout)],
                check=True,
                timeout=20,
            )
            subprocess.run(
                ["git", "-C", str(checkout), "checkout", "--quiet", "--detach", source], check=True, timeout=20
            )
            shutil.copyfile(active, checkout / "site" / MANIFEST_NAME)
            (checkout / "docs/examples/datacenter-ic-example.pdf").write_bytes(b"pending synthetic candidate")
            with patch(f"{__name__}.ROOT", checkout):
                self._assert_markdown_and_site_links()

    def test_schedule_and_glossary_separate_air_review_from_accounting(self) -> None:
        """Keep synthetic air screening and statutory site review distinct from CHK-12."""
        schedules = (ROOT / "docs" / "workbook-schedules.md").read_text(encoding="utf-8")
        rows = schedules.splitlines()
        accounting = next(row for row in rows if row.startswith("| `CHK-12`"))
        advisory = next((row for row in rows if row.startswith("| `ADV-02`")), "")
        with self.subTest(surface="accounting check"):
            self.assertIn("utility escrow", accounting.lower())
            self.assertIn("transformer deposits", accounting.lower())
            self.assertNotIn("emissions", accounting.lower())
        with self.subTest(surface="site air review"):
            self.assertIn("site air review", advisory.lower())
            self.assertIn("synthetic", advisory.lower())
            self.assertNotIn("permits, grid queue deposits, and transformer slots cleared", schedules.lower())
        glossary = (ROOT / "docs" / "glossary.md").read_text(encoding="utf-8").splitlines()
        for term in ("pbr", "psd"):
            with self.subTest(term=term):
                definition = next(row for row in glossary if f'id="{term}"' in row)
                self.assertRegex(definition, r"(?i)(site|jurisdiction|permitting authority)")
                self.assertNotRegex(definition, r"(?i)(quarter|month|250)")

    def test_pillar2_documented_tabs_match_workbook_order(self) -> None:
        """Verify documented tab tables, guide sections, and schedule sections match `TAB_ORDER`."""
        self.assertEqual(len(TAB_ORDER), 17)
        app_idx = TAB_ORDER.index("Appendix")
        if self.is_15tab_workbook:
            self.assertEqual(self.wb_values.sheetnames, TAB_ORDER)

        guide_text = (ROOT / "docs" / "model-guide.md").read_text(encoding="utf-8")
        guide_h2 = [m.group(1).strip() for m in re.finditer(r"^##\s+(.+?)\s*$", guide_text, flags=re.MULTILINE)]
        self.assertIn("Items to estimate separately", guide_h2)
        cutoff = guide_h2.index("Items to estimate separately")
        self.assertEqual(guide_h2[:cutoff], TAB_ORDER[: app_idx + 1])

        sched_text = (ROOT / "docs" / "workbook-schedules.md").read_text(encoding="utf-8")
        sched_h2 = [m.group(1).strip() for m in re.finditer(r"^##\s+(.+?)\s*$", sched_text, flags=re.MULTILINE)]
        self.assertEqual(sched_h2[0], "Find the right schedule by question")
        sched_tab_prefixes = [h.split(":", 1)[0].strip() for h in sched_h2[1:]]
        self.assertEqual(sched_tab_prefixes, TAB_ORDER[app_idx + 1 :])

        # Keep the front page focused on workbook use.
        readme_text = (ROOT / "README.md").read_text(encoding="utf-8")
        raw_words = len(readme_text.split())
        self.assertLessEqual(raw_words, 420, f"README.md exceeds 420-word budget: {raw_words} words")
        above_dev = readme_text.split("## Development", 1)[0]
        for cli_tok in ("uv sync", "pytest", "unittest", "git clone", ".venv/bin"):
            self.assertNotIn(cli_tok, above_dev)

        # Zero legacy V1 sheet names across active user/maintainer docs and site HTML
        active_docs = [
            ROOT / "README.md",
            ROOT / "docs" / "README.md",
            ROOT / "docs" / "glossary.md",
            ROOT / "docs" / "getting-started.md",
            ROOT / "docs" / "model-guide.md",
            ROOT / "docs" / "input-reference.md",
            ROOT / "docs" / "model-methods.md",
            ROOT / "docs" / "workbook-schedules.md",
            ROOT / "docs" / "publishing.md",
            ROOT / "docs" / "requirements-and-benchmarks.md",
            ROOT / "tests" / "README.md",
            ROOT / "site" / "index.html",
            ROOT / "site" / "explorer.html",
        ]
        for doc_p in active_docs:
            txt = doc_p.read_text(encoding="utf-8")
            for legacy in LEGACY_V1_SHEETS:
                self.assertNotIn(legacy, txt, f"{doc_p.relative_to(ROOT)} references legacy V1 tab {legacy!r}")

        # Verify all 37 [1]..[37] inline citations and numbered-list ## Sources entries remain intact in requirements-and-benchmarks.md
        req_text = (ROOT / "docs" / "requirements-and-benchmarks.md").read_text(encoding="utf-8")
        self.assertIn("## Sources", req_text)
        req_body, req_sources = req_text.split("## Sources", 1)
        expected_cites = list(range(1, 38))
        inline_cites = sorted({int(m) for m in re.findall(r"\[(\d+)\]", req_body)})
        source_cites = [
            int(m) for m in re.findall(r"^(\d+)\.\s+\[.+?\]\(https?://[^)\s]+\)\s*$", req_sources, flags=re.MULTILINE)
        ]
        self.assertEqual(inline_cites, expected_cites, "Broken or missing inline [1]..[37] citations")
        self.assertEqual(
            source_cites,
            expected_cites,
            "## Sources in requirements-and-benchmarks.md must be a 1..37 Markdown numbered list with one [Title](url) per line",
        )
        self.assertNotIn("Unless you want any adjustments", req_text)

    def test_pillar3_input_reference_matches_inputs_sheet_cells(self) -> None:
        """Verify monotonic row order and 1:1 row/label/unit/default bijection on `docs/input-reference.md`."""
        ir_path = ROOT / "docs" / "input-reference.md"
        lines = ir_path.read_text(encoding="utf-8").splitlines()
        parsed_rows: list[tuple[int, str, str, str, str, str, str]] = []
        in_param_table = False

        for line in lines:
            s = line.strip()
            if s.startswith("| Row | Parameter |"):
                in_param_table = True
                continue
            if in_param_table:
                if s.startswith("| ---:"):
                    continue
                if s.startswith("|") and s.endswith("|"):
                    parts = [p.replace("\\|", "|").strip() for p in s.strip("|").split("|")]
                    self.assertEqual(len(parts), 7, f"Malformed parameter row in input-reference.md: {s}")
                    parsed_rows.append((int(parts[0]), parts[1], parts[2], parts[3], parts[4], parts[5], parts[6]))
                else:
                    in_param_table = False

        self.assertGreaterEqual(len(parsed_rows), 80, "Expected full Inputs parameter dictionary")

        # Strictly monotonic row numbers and valid mode codes
        prev_r = 0
        valid_modes = {"All", "M1", "M2", "M3", "M4"}
        for r_num, lbl, unit, def_s, bnd_s, mode_s, note_s in parsed_rows:
            self.assertGreater(r_num, prev_r, f"Non-monotonic row number {r_num} after {prev_r}")
            prev_r = r_num
            self.assertTrue(lbl and unit and def_s and bnd_s and mode_s and note_s)
            for m_tok in [x.strip() for x in mode_s.split(",")]:
                self.assertIn(m_tok, valid_modes, f"Invalid mode token {m_tok!r} on row {r_num}")

        doc_by_row = {r[0]: r for r in parsed_rows}
        ir_full_text = ir_path.read_text(encoding="utf-8")
        self.assertIn("## Capital markets, loan sizing, tax & valuation parameters", ir_full_text)
        self.assertIn('id="capital-markets-4-way-lender-covenants-tax-and-valuation-parameters"', ir_full_text)
        self.assertIn("## Scenario drivers shared across all deals", ir_full_text)

        sheet_rows = extract_inputs_rows_from_xlsx(self.wb_formulas, self.wb_values)

        # Zero duplicate param_key mappings and 100% DEFAULT_INPUTS coverage
        seen_keys: dict[str, list[int]] = {}
        for sr in sheet_rows:
            seen_keys.setdefault(sr.param_key, []).append(sr.row_num)
        dup_keys = {k: rows for k, rows in seen_keys.items() if len(rows) > 1}
        self.assertEqual(dup_keys, {}, f"Duplicate param_key mappings on Inputs sheet: {dup_keys}")

        from contracts import PRENTP_INPUT_KEYS

        sheet_key_set = set(seen_keys.keys())
        for dk in DEFAULT_INPUTS:
            if dk not in PRENTP_INPUT_KEYS:
                self.assertIn(dk, sheet_key_set, f"DEFAULT_INPUTS key {dk!r} missing from extracted Inputs rows")
        for calc_k in ("eff_g1_commit_rate_hr", "eff_g2_commit_rate_hr"):
            self.assertIn(calc_k, sheet_key_set, f"Calculated row key {calc_k!r} missing from extracted Inputs rows")

        sr_by_key = {sr.param_key: sr for sr in sheet_rows}
        self.assertEqual(sr_by_key["propco_spread_bps"].modes_display, "M1, M3, M4")
        self.assertEqual(sr_by_key["ddtl_spread_bps"].modes_display, "M1, M2, M3")
        self.assertEqual(sr_by_key["eff_g1_commit_rate_hr"].modes_display, "M1, M2, M3")
        self.assertEqual(sr_by_key["eff_g2_commit_rate_hr"].modes_display, "M1, M2, M3")

        # These events follow the phase contract and sale date, which vary by case.
        self.assertIn("each phase", sr_by_key["refresh_chip_id"].note)
        self.assertIn("row 55", sr_by_key["refresh_chip_id"].note)
        self.assertIn("either generation", sr_by_key["secondary_rate_retain"].note)
        self.assertIn("20% to 95%", sr_by_key["secondary_rate_retain"].note)
        self.assertIn("at sale", sr_by_key["unpaid_capex_ap_pct"].note)

        sheet_input_nums = [sr.row_num for sr in sheet_rows if sr.row_kind == "INPUT"]
        for r_in in sheet_input_nums:
            self.assertIn(r_in, doc_by_row, f"Editable Inputs row {r_in} missing from docs/input-reference.md")

        for sr in sheet_rows:
            self.assertIn(sr.row_num, doc_by_row, f"Sheet row {sr.row_num} ({sr.label}) missing from docs")
            _, d_lbl, d_unit, d_def, d_bnd, d_mode, d_note = doc_by_row[sr.row_num]
            self.assertEqual(d_lbl, sr.label, f"Row {sr.row_num} label mismatch")
            self.assertEqual(d_unit, sr.unit, f"Row {sr.row_num} unit mismatch")
            self.assertEqual(d_mode, sr.modes_display, f"Row {sr.row_num} modes mismatch")
            self.assertEqual(d_note, sr.note, f"Row {sr.row_num} note mismatch")
            if sr.row_kind == "INPUT" and isinstance(sr.default_val, (int, float)):
                parsed_v = _parse_numeric_default(d_def)
                self.assertIsNotNone(parsed_v, f"Row {sr.row_num} default {d_def!r} failed numeric parse")
                self.assertAlmostEqual(
                    float(parsed_v or 0.0),
                    float(sr.default_val),
                    places=6,
                    msg=f"Row {sr.row_num} default mismatch: doc={d_def!r} vs sheet={sr.default_val!r}",
                )
                self.assertEqual(d_bnd, sr.bounds_display, f"Row {sr.row_num} bounds mismatch")

    def test_lender_inputs_explain_sizing_and_decision_roles(self) -> None:
        """Keep loan sizing, required DSCR, and the debt yield advisory distinct."""
        inputs = self.wb_formulas["Inputs"]
        advisory_label = "Debt Yield Sizing and Advisory Target"
        advisory_note = "Loan sizing and the Year 3 Q4 advisory target."
        required_note = "Loan sizing and DSCR floor. The test defaults to Years 3–6."
        with self.subTest(surface="workbook"):
            self.assertEqual(inputs["A97"].value, advisory_label)
            self.assertEqual(inputs["J97"].value, advisory_note)
            self.assertEqual(inputs["J96"].value, required_note)

        for surface, text in (
            ("generated dictionary", render_inputs_dictionary_markdown(self.fixtures)),
            ("checked-in reference", (ROOT / "docs" / "input-reference.md").read_text(encoding="utf-8")),
        ):
            with self.subTest(surface=surface):
                rows = {line.split("|")[1].strip(): line for line in text.splitlines() if line.startswith("| ")}
                self.assertIn(advisory_label, rows["97"])
                self.assertIn(advisory_note, rows["97"])
                self.assertIn(required_note, rows["96"])

    def test_pillar4_zero_banned_attribution_and_slop_patterns(self) -> None:
        """Verify zero coding-assistant attribution, chatbot slop, curly quotes, or emojis in repo & `.xlsx`."""
        brand_tokens = [
            "".join(parts)
            for parts in (
                ("cl", "aude"),
                ("co", "dex"),
                ("chat", "gpt"),
                ("gem", "ini"),
                ("copi", "lot"),
                ("wind", "surf"),
                ("her", "mes"),
            )
        ]
        cur_cap = "".join(("Cur", "sor"))
        cur_low = "".join(("cur", "sor"))
        brand_re = re.compile(
            r"\b(?:"
            + "|".join(f"(?i:{tok})" for tok in brand_tokens)
            + rf"|{cur_cap}"
            + rf"|(?i:{cur_low})(?:\.(?:sh|com)|\s+(?:ide|ai|agent|editor))"
            + r")\b"
        )
        attr_re = re.compile(
            r"(?i)\b("
            r"(?:generated|written|authored|created|powered|mapped|built|assisted)\s+(?:by|with)\s+"
            r"(?:ai|an?\s+llm|an?\s+agent|an?\s+assistant)"
            r"|llm[- ]generated|ai[- ]generated|ai[- ]assisted"
            r"|co-authored-by:.*(?:noreply@anthropic|copilot|cursor|bot)"
            r")\b"
        )
        slop_re = re.compile(
            r"(?i)\b("
            r"i hope this helps|let me know if you(?:'d| would) like"
            r"|as of my last (?:training|knowledge) update"
            r"|delve into|testament to|pivotal moment|evolving landscape|game-changer"
            r")\b"
        )
        curly_re = re.compile("[\u2018\u2019\u201c\u201d]")
        emoji_re = re.compile("[\U0001f300-\U0001faff\u2600-\u27bf]")

        self_path = Path(__file__).resolve()
        text_suffixes = {".md", ".html", ".css", ".svg", ".yml", ".yaml", ".toml", ".py", ".sh"}
        prose_suffixes = {".md", ".html", ".css", ".svg"}

        hits: list[str] = []
        framework_brand_count = 0

        for path in self._repo_files_by_suffix(text_suffixes):
            if path == self_path:
                continue
            rel = path.relative_to(ROOT).as_posix()
            if rel.startswith((".claude/", ".agents/", ".github/skills/", ".gemini/", "devloop/lenses/")):
                continue

            for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                if m_b := brand_re.search(line):
                    if rel in DEVLOOP_FRAMEWORK_REFS:
                        framework_brand_count += 1
                    else:
                        hits.append(f"{rel}:{line_no}: banned tool token {m_b.group(0)!r}")
                if m_a := attr_re.search(line):
                    hits.append(f"{rel}:{line_no}: banned attribution phrase {m_a.group(0)!r}")
                if path.suffix in prose_suffixes:
                    if m_s := slop_re.search(line):
                        hits.append(f"{rel}:{line_no}: banned slop phrase {m_s.group(0)!r}")
                    if curly_re.search(line):
                        hits.append(f"{rel}:{line_no}: curly quote character forbidden")
                    if emoji_re.search(line):
                        hits.append(f"{rel}:{line_no}: emoji character forbidden")

        # Scan every XML entry inside workbook/datacenter-neocloud-model.xlsx
        with ZipFile(XLSX_PATH, "r") as zf:
            for zname in zf.namelist():
                if not zname.endswith(".xml"):
                    continue
                xml_txt = zf.read(zname).decode("utf-8", errors="replace")
                if m_b := brand_re.search(xml_txt):
                    hits.append(f"xlsx:{zname}: banned tool token {m_b.group(0)!r}")
                if m_a := attr_re.search(xml_txt):
                    hits.append(f"xlsx:{zname}: banned attribution phrase {m_a.group(0)!r}")
                if curly_re.search(xml_txt):
                    hits.append(f"xlsx:{zname}: curly quote character forbidden")
                if emoji_re.search(xml_txt):
                    hits.append(f"xlsx:{zname}: emoji character forbidden")

        self.assertEqual(hits, [], "Standing prose/attribution violations:\n" + "\n".join(hits))
        self.assertGreaterEqual(framework_brand_count, 0)

    def test_cooling_claims_explain_when_the_tier_1_fallback_fails(self) -> None:
        """Document the cooling limit in both the schedule guide and static explorer."""
        schedules = (ROOT / "docs" / "workbook-schedules.md").read_text(encoding="utf-8")
        sizing = next((row for row in schedules.splitlines() if row.startswith("| `CHK-08` |")), "")
        with self.subTest(surface="schedule guide"):
            self.assertIn("`FAIL`", sizing)
            self.assertIn("1,800 kW", sizing)
            self.assertIn("tenant cooling review", sizing)
            slab = next(row for row in schedules.splitlines() if row.startswith("| `CHK-09` |"))
            self.assertIn("host slab review", slab)
        explorer = (ROOT / "site" / "explorer.html").read_text(encoding="utf-8")
        with self.subTest(surface="site explorer"):
            self.assertIn("<code>CHK-08 = FAIL</code>", explorer)
            self.assertIn("1,800 kW", explorer)
            self.assertNotIn("Deploying a rack above the hall's native kW limit sets", explorer)
            self.assertIn("host slab review", explorer)

    def test_tenant_cooling_review_reads_as_plain_language_in_public_exports(self) -> None:
        """Preserve the tenant review flag in both candidate landing surfaces."""
        deals = tuple(
            replace(deal, cooling_flag="REVIEW TENANT COOLING") if deal.mode_id == 4 else deal
            for deal in self.fixtures.deals
        )
        fixture = replace(self.fixtures, deals=deals)
        for render in (render_deal_answer_key_markdown, render_explorer_html):
            with self.subTest(renderer=render.__name__):
                public = render(fixture)
                self.assertIn("Tenant cooling review", public)
                self.assertNotIn("REVIEW TENANT COOLING", public)

    def test_pillar5_numerical_claims_match_workbook_cells(self) -> None:
        """Verify 50+ bound numerical claims and ensure zero unregistered numbers in answer keys."""
        fx = self.fixtures
        d1, d2, d3, d4, d5 = fx.deals
        p = fx.probes

        # Structural invariants
        self.assertEqual(fx.tab_count, 17)
        self.assertEqual(len(fx.deals), 5)
        self.assertEqual(len(fx.chips), len(CHIP_CATALOG))
        self.assertEqual(len(fx.cooling_tiers), len(COOLING_TIERS))

        ev_base = self.compiled.evaluate({**self.literals, ("Inputs", "C4"): 1, ("Inputs", "C5"): 1})
        baseline = (ROOT / "docs/getting-started.md").read_text(encoding="utf-8").split("## 2.", 1)[0]
        self.assertIn(f"{ev_base['Summary', 'I46']:.1%} to {ev_base['Summary', 'I48']:.1%}", baseline)
        methods = (ROOT / "docs/model-methods.md").read_text(encoding="utf-8")
        coverage = methods.split("**Deal 1 example (Debt & Preferred).**", 1)[1].split("\n", 1)[0]
        available, service, quarter, low = (ev_base["Debt & Preferred", cell] for cell in ("C49", "D49", "B54", "C54"))
        self.assertIn(f"${available:,.1f}M", coverage)
        self.assertIn(f"${service:,.1f}M", coverage)
        self.assertIn(f"{available / service:.2f}x", coverage)
        self.assertIn(f"{low:.2f}x in {quarter}", coverage)
        for sheet, heading, cells in (
            ("Three Statements", "**Deal 1 example (Summary page 2).**", ("G7", "G10", "G12")),
            ("Valuation & Returns", "**Deal 1 example.**", ("D12", "D13", "D14")),
        ):
            example = methods.split(heading, 1)[1].split("\n", 1)[0]
            for cell in cells:
                self.assertIn(f"${abs(ev_base[sheet, cell]):,.1f}M", example)
        ev_uc3_cash = self.compiled.evaluate(
            {**self.literals, ("Inputs", "C4"): 1, ("Inputs", "C5"): 1, ("Pre-NTP & Queue Security", "E23"): 0.0}
        )
        ev_uc3_lc = self.compiled.evaluate(
            {**self.literals, ("Inputs", "C4"): 1, ("Inputs", "C5"): 1, ("Pre-NTP & Queue Security", "E23"): 1.0}
        )
        ev_uc4_m1 = self.compiled.evaluate(
            {**self.literals, ("Corporate Roll-Up", "I9"): 1, ("Corporate Roll-Up", "J9"): 1.0}
        )

        contracts: list[ClaimContract] = [
            # README & Structural counts
            ClaimContract("README.md", "intro", "No macros required"),
            ClaimContract("README.md", "intro", "a single site to a portfolio"),
            ClaimContract("README.md", "intro", "over 10 years"),
            ClaimContract("docs/model-guide.md", "sensitivities", "five formula-driven grids are screening estimates"),
            # UC-3 Pre-NTP & UC-4 Corporate Roll-Up walkthroughs in docs/model-methods.md
            ClaimContract(
                "docs/model-methods.md",
                "UC3 GrossSec",
                f"${float(ev_base[('Pre-NTP & Queue Security', 'O36')]):,.1f}M",
            ),
            ClaimContract(
                "docs/model-methods.md",
                "UC3 LCPosted",
                f"${float(ev_base[('Pre-NTP & Queue Security', 'O37')]):,.1f}M",
            ),
            ClaimContract(
                "docs/model-methods.md",
                "UC3 RestCash",
                f"${float(ev_base[('Pre-NTP & Queue Security', 'O38')]):,.1f}M",
            ),
            ClaimContract("docs/model-methods.md", "UC3 BaseEq", f"${float(ev_base[('Summary', 'I12')]):,.1f}M"),
            ClaimContract("docs/model-methods.md", "UC3 CashEq", f"${float(ev_uc3_cash[('Summary', 'I12')]):,.1f}M"),
            ClaimContract("docs/model-methods.md", "UC3 CashIRR", f"{float(ev_uc3_cash[('Summary', 'I10')]):.1%}"),
            ClaimContract("docs/model-methods.md", "UC3 LCEq", f"${float(ev_uc3_lc[('Summary', 'I12')]):,.1f}M"),
            ClaimContract("docs/model-methods.md", "UC3 LCIRR", f"{float(ev_uc3_lc[('Summary', 'I10')]):.1%}"),
            ClaimContract(
                "docs/model-methods.md", "UC4 ManagedMW", f"{float(ev_base[('Corporate Roll-Up', 'D29')]):,.0f} MW"
            ),
            ClaimContract(
                "docs/model-methods.md", "UC4 ConsolMW", f"{float(ev_base[('Corporate Roll-Up', 'D30')]):,.0f} MW"
            ),
            ClaimContract(
                "docs/model-methods.md",
                "UC4 RunwayMW",
                f"`{float(ev_base[('Corporate Roll-Up', 'D31')]):,.0f} MW` of total capacity",
            ),
            ClaimContract(
                "docs/model-methods.md",
                "UC4 PreNTPPipelineMW",
                f"`{float(ev_base[('Corporate Roll-Up', 'L11')]):,.0f} MW` of planned capacity",
            ),
            ClaimContract(
                "docs/model-methods.md", "UC4 BaseRev", f"${float(ev_base[('Corporate Roll-Up', 'D38')]):,.1f}M"
            ),
            ClaimContract(
                "docs/model-methods.md", "UC4 ConsolRev", f"${float(ev_uc4_m1[('Corporate Roll-Up', 'D38')]):,.1f}M"
            ),
            # Deal-1 worked checks in docs/model-methods.md
            ClaimContract(
                "docs/model-methods.md", "GB300 CritMW", f"{float(ev_base[('Unit Economics', 'E9')]):.2f} MW"
            ),
            ClaimContract(
                "docs/model-methods.md",
                "GB300 Billable",
                f"{int(round(float(ev_base[('Unit Economics', 'H9')]))):,} billable GPUs",
            ),
            ClaimContract(
                "docs/model-methods.md", "GB300 HwDA", f"${float(ev_base[('Unit Economics', 'J9')]):.2f}/chip-hr"
            ),
            ClaimContract(
                "docs/model-methods.md",
                "GB300 Joules",
                f"{float(ev_base[('Unit Economics', 'C28')]):.3f} Joules / Token",
            ),
            ClaimContract(
                "docs/model-methods.md",
                "GB300 ServeTCO",
                f"${float(ev_base[('Unit Economics', 'C30')]):.2f} / 1M blended tokens",
            ),
            # Deal 1..5 in docs/model-methods.md answer key
            ClaimContract("docs/model-methods.md", "Deal 1", f"${(d1.tco_chip_hr or 0.0):.2f}/chip-hr TCO"),
            ClaimContract("docs/model-methods.md", "Deal 1", f"${(d1.committed_rate_hr or 0.0):.3f}/hr rate"),
            ClaimContract(
                "docs/model-methods.md",
                "Deal 1",
                f"{d1.y3_gaap_gm_pct:.1%} GAAP / {d1.y3_burdened_gm_pct:.1%} burdened compute",
            ),
            ClaimContract(
                "docs/model-methods.md",
                "Deal 1",
                f"{d1.unlev_irr_pct:.1%} / {d1.lev_irr_pct:.1%} ({d1.lev_moic_x:.2f}x MOIC)",
            ),
            ClaimContract("docs/model-methods.md", "Deal 1", f"${d1.peak_debt_m:,.1f}M / {d1.avg_dscr:.2f}x"),
            ClaimContract("docs/model-methods.md", "Deal 2", f"${(d2.tco_chip_hr or 0.0):.2f}/chip-hr TCO"),
            ClaimContract("docs/model-methods.md", "Deal 2", f"${(d2.committed_rate_hr or 0.0):.3f}/hr rate"),
            ClaimContract(
                "docs/model-methods.md",
                "Deal 2",
                f"{d2.y3_gaap_gm_pct:.1%} GAAP / {d2.y3_burdened_gm_pct:.1%} burdened compute",
            ),
            ClaimContract(
                "docs/model-methods.md",
                "Deal 2",
                f"{d2.unlev_irr_pct:.1%} / {d2.lev_irr_pct:.1%} ({d2.lev_moic_x:.2f}x MOIC)",
            ),
            ClaimContract("docs/model-methods.md", "Deal 2", f"${d2.peak_debt_m:,.1f}M / {d2.avg_dscr:.2f}x"),
            ClaimContract("docs/model-methods.md", "Deal 3", f"${(d3.tco_per_mtok or 0.0):.2f}/1M tok TCO"),
            ClaimContract("docs/model-methods.md", "Deal 3", f"${d3.api_rev_per_mtok:.2f}/1M tok API"),
            ClaimContract(
                "docs/model-methods.md",
                "Deal 3",
                f"{d3.y3_gaap_gm_pct:.1%} GAAP / {d3.y3_burdened_gm_pct:.1%} burdened compute",
            ),
            ClaimContract(
                "docs/model-methods.md",
                "Deal 3",
                f"{d3.unlev_irr_pct:.1%} / {d3.lev_irr_pct:.1%} ({d3.lev_moic_x:.2f}x MOIC)",
            ),
            ClaimContract("docs/model-methods.md", "Deal 3", f"${d3.peak_debt_m:,.1f}M / {d3.avg_dscr:.2f}x"),
            ClaimContract("docs/model-methods.md", "Deal 4", f"${d4.propco_lease_kw_mo:.0f}/kW-mo NNN"),
            ClaimContract(
                "docs/model-methods.md",
                "Deal 4",
                f"{d4.y3_gaap_gm_pct:.1%} property GAAP",
            ),
            ClaimContract(
                "docs/model-methods.md",
                "Deal 4",
                f"{d4.unlev_irr_pct:.1%} / {d4.lev_irr_pct:.1%} ({d4.lev_moic_x:.2f}x MOIC)",
            ),
            ClaimContract("docs/model-methods.md", "Deal 4", f"${d4.peak_debt_m:,.1f}M / {d4.avg_dscr:.2f}x"),
            ClaimContract("docs/model-methods.md", "Deal 5", f"${(d5.tco_chip_hr or 0.0):.2f}/chip-hr TCO"),
            ClaimContract("docs/model-methods.md", "Deal 5", f"${(d5.committed_rate_hr or 0.0):.3f}/hr rate"),
            ClaimContract(
                "docs/model-methods.md",
                "Deal 5",
                f"{d5.y3_gaap_gm_pct:.1%} GAAP / {d5.y3_burdened_gm_pct:.1%} burdened compute",
            ),
            ClaimContract(
                "docs/model-methods.md",
                "Deal 5",
                f"{d5.unlev_irr_pct:.1%} / {d5.lev_irr_pct:.1%} ({d5.lev_moic_x:.2f}x MOIC)",
            ),
            ClaimContract("docs/model-methods.md", "Deal 5", f"${d5.peak_debt_m:,.1f}M / {d5.avg_dscr:.2f}x"),
            ClaimContract("docs/model-methods.md", "Deal 5 flags", "AUTO-RETROFIT"),
            ClaimContract("docs/model-methods.md", "Deal 5 flags", "SLAB-UPGRADED"),
            # Probes in docs/model-methods.md
            ClaimContract("docs/model-methods.md", "Stress 4", f"{p.delay_stress_u_irr_pct:.1%}"),
            ClaimContract("docs/model-methods.md", "Stress 4", f"{p.delay_stress_l_irr_pct:.1%}"),
            ClaimContract("docs/model-methods.md", "Stress 4", f"${p.delay_stress_eq_m:,.1f}M"),
            ClaimContract("docs/model-methods.md", "Stress 4", f"{p.delay_stress_dscr_x:.2f}x"),
            ClaimContract("docs/model-methods.md", "Life 4y", f"${p.life_4yr_tco_hr:.2f}/chip-hr"),
            ClaimContract("docs/model-methods.md", "Life 4y", f"{p.life_4yr_burd_gm_pct:.1%}"),
            ClaimContract("docs/model-methods.md", "Life 6y", f"${p.life_6yr_tco_hr:.2f}/chip-hr"),
            ClaimContract("docs/model-methods.md", "Life 6y", f"{p.life_6yr_burd_gm_pct:.1%}"),
            # site/index.html hero & report gallery claims
            ClaimContract(
                "site/index.html",
                "hero",
                f"{d1.unlev_irr_pct:.1%} project IRR · {d1.lev_irr_pct:.1%} sponsor equity IRR",
            ),
            ClaimContract("site/index.html", "hero", f"${(d1.tco_chip_hr or 0.0):.2f} per chip-hour"),
            ClaimContract("site/index.html", "hero", f"${(d1.committed_rate_hr or 0.0):.3f} per chip-hour"),
            ClaimContract("site/index.html", "hero", f"${(d1.tco_per_mtok or 0.0):.2f}/1M tokens"),
            ClaimContract("site/index.html", "hero", f"{d1.avg_dscr:.2f}x combined DSCR"),
            ClaimContract("site/index.html", "page2", f"GAAP gross margin is {d1.y3_gaap_gm_pct:.1%}"),
            ClaimContract("site/index.html", "page2", f"depreciation lowers it to {d1.y3_burdened_gm_pct:.1%}"),
            ClaimContract("site/index.html", "page3", f"${d1.sources_uses.total_m:,.1f}M"),
            ClaimContract("site/index.html", "page3", f"{d1.avg_dscr:.2f}x against a {d1.min_dscr:.2f}x minimum"),
        ]
        self.assertGreaterEqual(len(contracts), 45)

        doc_texts: dict[str, str] = {}
        for cc in contracts:
            txt = doc_texts.setdefault(cc.doc_path, (ROOT / cc.doc_path).read_text(encoding="utf-8"))
            self.assertIn(
                cc.expected_text,
                txt,
                f"{cc.doc_path} ({cc.section_hint}): missing reconciled figure {cc.expected_text!r}",
            )

        # Mechanism B: Unregistered numeric token audit on answer-key block and site/index.html hero/report cards
        num_tok_re = re.compile(r"\$\d[\d,]*(?:\.\d+)?M?|\b\d+\.\d+%|\b\d+\.\d+x\b")
        registered_blob = " ".join(cc.expected_text for cc in contracts)
        registered_tokens = set(num_tok_re.findall(registered_blob))

        examples = doc_texts["docs/model-methods.md"]
        ak_body = examples.split("<!-- BEGIN SYNC:DEAL_ANSWER_KEY -->", 1)[1].split(
            "<!-- END SYNC:DEAL_ANSWER_KEY -->", 1
        )[0]
        for tok in num_tok_re.findall(ak_body):
            self.assertIn(tok, registered_tokens, f"Unregistered numeric token {tok!r} in worked examples")

        idx_text = doc_texts["site/index.html"]
        hero_and_report = idx_text.split('<section id="start"', 1)[0]
        for tok in num_tok_re.findall(hero_and_report):
            self.assertIn(tok, registered_tokens, f"Unregistered numeric token {tok!r} in site/index.html hero/report")

        # Mechanism C: Cell-by-cell reconciliation of site/explorer.html tables against .xlsx cells
        class _ExplorerTableParser(HTMLParser):
            def __init__(self) -> None:
                super().__init__(convert_charrefs=True)
                self.tables: list[list[list[str]]] = []
                self._cur_t: list[list[str]] | None = None
                self._cur_r: list[str] | None = None
                self._cur_c: list[str] | None = None

            def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
                if tag == "table":
                    self._cur_t = []
                elif tag == "tr" and self._cur_t is not None:
                    self._cur_r = []
                elif tag in ("th", "td") and self._cur_r is not None:
                    self._cur_c = []

            def handle_data(self, data: str) -> None:
                if self._cur_c is not None:
                    self._cur_c.append(data)

            def handle_endtag(self, tag: str) -> None:
                if tag in ("th", "td") and self._cur_c is not None and self._cur_r is not None:
                    self._cur_r.append(" ".join("".join(self._cur_c).split()))
                    self._cur_c = None
                elif tag == "tr" and self._cur_r is not None and self._cur_t is not None:
                    if self._cur_r:
                        self._cur_t.append(self._cur_r)
                    self._cur_r = None
                elif tag == "table" and self._cur_t is not None:
                    self.tables.append(self._cur_t)
                    self._cur_t = None

        ep = _ExplorerTableParser()
        ep.feed((ROOT / "site" / "explorer.html").read_text(encoding="utf-8"))
        self.assertEqual(len(ep.tables), 4)
        t_deals, t_su, t_chips, t_cool = ep.tables
        deals_map = {r[0]: r[2:] for r in t_deals[1:] if len(r) == 7}
        su_map = {r[0]: r[2:] for r in t_su[1:] if len(r) == 7}

        for d_idx in range(1, 6):
            ev = self.compiled.evaluate({**self.literals, ("Inputs", "C4"): d_idx, ("Inputs", "C5"): 1})
            ci = d_idx - 1
            self.assertEqual(deals_map["Unlevered Project IRR"][ci], f"{float(ev[('Summary', 'I8')]):.1%}")
            self.assertEqual(deals_map["Unlevered Project NPV (@ WACC)"][ci], f"${float(ev[('Summary', 'I9')]):,.1f}M")
            self.assertEqual(deals_map["Levered Sponsor Equity IRR"][ci], f"{float(ev[('Summary', 'I10')]):.1%}")
            self.assertEqual(deals_map["Levered Sponsor MOIC"][ci], f"{float(ev[('Summary', 'I11')]):.2f}x")
            self.assertEqual(deals_map["Sponsor Common Equity"][ci], f"${float(ev[('Summary', 'I12')]):,.1f}M")
            self.assertEqual(deals_map["Combined DSCR (Years 3–6)"][ci], f"{float(ev[('Summary', 'I13')]):.2f}x")
            self.assertEqual(deals_map["Year-3 Total Revenue"][ci], f"${float(ev[('Summary', 'H42')]):,.1f}M")
            is_property = d_idx == 4
            self.assertEqual(
                deals_map["Year-3 GAAP Gross Margin"][ci],
                f"{float(ev[('Summary', 'I46')]):.1%}" + (" (property)" if is_property else ""),
            )
            self.assertEqual(
                deals_map["Year-3 Burdened Compute GM"][ci],
                "N/A" if is_property else f"{float(ev[('Summary', 'I48')]):.1%}",
            )
            self.assertEqual(deals_map["Year-3 Adjusted EBITDA Margin"][ci], f"{float(ev[('Summary', 'I49')]):.1%}")
            self.assertEqual(deals_map["Year-3 Annualized Debt Yield"][ci], f"{float(ev[('Summary', 'G89')]):.1%}")
            self.assertEqual(deals_map["Year-3 REIT / PropCo AFFO"][ci], f"${float(ev[('Summary', 'G92')]):,.1f}M")
            self.assertEqual(deals_map["Effective Facility PUE"][ci], f"{float(ev[('Summary', 'E118')]):.2f}")
            self.assertEqual(
                su_map["Total 10-Year Capital Sources (= Uses)"][ci], f"${float(ev[('Summary', 'D84')]):,.1f}M"
            )
            self.assertEqual(
                su_map["Facility Land, Shell, MEP & IDC CapEx"][ci], f"${float(ev[('Summary', 'H78')]):,.1f}M"
            )

        def _fcell(ws_name: str, r_idx: int, c_idx: int) -> float:
            raw: Any = self.wb_values[ws_name].cell(r_idx, c_idx).value
            return float(raw)

        for sku_idx in range(1, 10):
            ev_sku = self.compiled.evaluate(
                {**self.literals, ("Inputs", "C4"): 1, ("Inputs", "C5"): 1, ("Inputs", "E9"): sku_idx}
            )
            r_cells = t_chips[sku_idx]
            ue_r = 5 + sku_idx
            sp_r = 5 + sku_idx
            self.assertEqual(r_cells[0], f"{sku_idx}. {self.wb_values['Chip & Cooling Specs'].cell(sp_r, 3).value}")
            self.assertEqual(r_cells[4], f"{float(ev_sku[('Unit Economics', f'D{ue_r}')]):.2f}")
            self.assertEqual(r_cells[8], f"${float(ev_sku[('Unit Economics', f'I{ue_r}')]):,.1f}M")
            self.assertEqual(r_cells[9], f"${float(ev_sku[('Unit Economics', f'M{ue_r}')]):.2f}")
            self.assertEqual(r_cells[12], f"{float(ev_sku[('Unit Economics', 'C28')]):.3f}")
            self.assertEqual(r_cells[13], f"${float(ev_sku[('Unit Economics', f'P{ue_r}')]):.2f}")

        for t_idx in range(1, 5):
            r_cool = t_cool[t_idx]
            sp_r = 18 + t_idx
            self.assertEqual(r_cool[0], f"Tier {t_idx}: {self.wb_values['Chip & Cooling Specs'].cell(sp_r, 2).value}")
            self.assertEqual(r_cool[2], f"{_fcell('Chip & Cooling Specs', sp_r, 4):.2f}")
            self.assertEqual(r_cool[3], f"{_fcell('Chip & Cooling Specs', sp_r, 8):.0f} kW")
            self.assertEqual(r_cool[4], f"{_fcell('Chip & Cooling Specs', sp_r, 9):,.0f} kg")

    def test_pillar6_glossary_clarity_audience_and_tab7_9_bijection(self) -> None:
        """Verify glossary completeness, audience boundaries, sentence clarity, and Tab 7/9 input parity."""
        # 1. Glossary structure, unique anchors, and concise plain-English definitions
        gl_path = ROOT / "docs" / "glossary.md"
        self.assertTrue(gl_path.is_file(), "Missing docs/glossary.md")
        gl_text = gl_path.read_text(encoding="utf-8")
        gl_h2 = [m.group(1).strip() for m in re.finditer(r"^##\s+(.+?)\s*$", gl_text, flags=re.MULTILINE)]
        self.assertEqual(
            gl_h2,
            [
                "Business models and commercial contracts",
                "Site permitting, power grid and pre-construction",
                "Data center power, space and cooling",
                "AI chips, cluster hardware and token economics",
                "Project finance, credit covenants and returns",
                "Accounting standards, REIT metrics and tax",
                "Workbook audit and provenance codes",
            ],
        )

        anchor_ids = re.findall(r'<a\s+id=["\']([^"\']+)["\']></a>', gl_text)
        self.assertGreaterEqual(len(anchor_ids), 155, f"Expected >= 155 glossary entries, found {len(anchor_ids)}")
        self.assertEqual(len(anchor_ids), len(set(anchor_ids)), "Duplicate <a id> anchors in docs/glossary.md")

        for line_no, line in enumerate(gl_text.splitlines(), start=1):
            s = line.strip()
            if '<a id="' in s and s.startswith("|") and s.endswith("|"):
                cols = [c.strip() for c in s.strip("|").split("|")]
                meaning_col = cols[2] if len(cols) == 4 else cols[1]
                meaning_words = len(re.sub(r"`[^`]+`", "code", meaning_col).split())
                self.assertLessEqual(
                    meaning_words,
                    30,
                    f"docs/glossary.md:{line_no}: glossary definition exceeds 30-word plain-language cap ({meaning_words}w)",
                )

        # 2. 100% domain acronym coverage across user and methodology docs
        glossary_tokens = set(re.findall(r"\b[A-Z][A-Z0-9/-]{1,12}\b", gl_text))
        allowed_non_domain = {
            "ALL",
            "AND",
            "FOR",
            "NOT",
            "THE",
            "VIA",
            "MIN",
            "MAX",
            "SUM",
            "INDEX",
            "CHOOSE",
            "ISBLANK",
            "CEILING",
            "TEXT",
            "IF",
            "OR",
            "PASS",
            "CHECK",
            "CHECKS",
            "OK",
            "YES",
            "NO",
            "BEGIN",
            "END",
            "SYNC",
            "HTML",
            "CSS",
            "PNG",
            "PDF",
            "XML",
            "URL",
            "CLI",
            "UTF",
            "II",
            "III",
            "IV",
            "VI",
            "STATES",
            "UNITED",
            "CORP",
            "INC",
            "NV",
            "LTD",
            "NVIDIA",
            "AMD",
            "AWS",
            "SHARED",
            "VARIES",
            "REVIEW",
            "FAIL",
            "WATCH",
            "AUDIT",
            "DEAL",
            "SCEN",
            "CODE",
            "PROF",
            "TIER",
            "USD",
            "VBA",
            "SHA",
            "LICENSE",
            "README",
            "ADV",
            "AUTO",
            "BB",
            "CHK",
            "CTX",
            "EV",
            "GS",
            "PG",
            "RETROFIT",
            "SIG",
            "SLAB",
            "UPGRADED",
        }
        user_and_method_docs = (
            "README.md",
            "docs/README.md",
            "docs/getting-started.md",
            "docs/model-guide.md",
            "docs/input-reference.md",
            "docs/workbook-schedules.md",
            "docs/model-methods.md",
        )
        missing_acronyms: list[str] = []
        for rel in user_and_method_docs:
            clean_txt = re.sub(r"https?://\S+", " ", (ROOT / rel).read_text(encoding="utf-8"))
            clean_txt = re.sub(r"<!--.*?-->", " ", clean_txt, flags=re.DOTALL)
            for tok in sorted(set(re.findall(r"\b[A-Z]{2,8}\b", clean_txt))):
                singular = tok[:-1] if tok.endswith("S") and len(tok) > 3 else tok
                if (
                    tok not in glossary_tokens
                    and singular not in glossary_tokens
                    and tok not in allowed_non_domain
                    and singular not in allowed_non_domain
                ):
                    missing_acronyms.append(f"{rel}: {tok}")
        self.assertEqual(
            missing_acronyms, [], f"Undefined domain acronyms missing from docs/glossary.md: {missing_acronyms}"
        )

        # 3. Audience boundary: zero Python file paths or developer CLI tokens in spreadsheet user guides
        user_surfaces: list[tuple[str, str]] = [
            (
                "README.md (above ## Development)",
                (ROOT / "README.md").read_text(encoding="utf-8").split("## Development", 1)[0],
            ),
            (
                "docs/README.md (above ## Maintain)",
                (ROOT / "docs" / "README.md").read_text(encoding="utf-8").split("## Maintain", 1)[0],
            ),
            ("docs/glossary.md", gl_text),
            ("docs/getting-started.md", (ROOT / "docs" / "getting-started.md").read_text(encoding="utf-8")),
            ("docs/model-guide.md", (ROOT / "docs" / "model-guide.md").read_text(encoding="utf-8")),
            ("docs/input-reference.md", (ROOT / "docs" / "input-reference.md").read_text(encoding="utf-8")),
            ("docs/workbook-schedules.md", (ROOT / "docs" / "workbook-schedules.md").read_text(encoding="utf-8")),
        ]
        dev_leak_tokens = ("tools/", ".py", ".venv/", "uv sync", "pytest", "unittest", "git clone")
        for label, body in user_surfaces:
            for bad_tok in dev_leak_tokens:
                self.assertNotIn(bad_tok, body, f"{label}: developer token {bad_tok!r} leaked into user guide")

        # 4. Plain-language sentence length budgets across all 14 documentation files
        remediation_hint = (
            "Remediation: split multi-clause sentences (>42w) and link acronyms to docs/glossary.md "
            "(see docs/publishing.md#visual-report-and-dashboard-design-standards)."
        )
        doc_budgets: tuple[tuple[str, float], ...] = (
            ("README.md", 23.5),
            ("docs/README.md", 23.5),
            ("docs/glossary.md", 23.5),
            ("docs/getting-started.md", 23.5),
            ("docs/model-guide.md", 23.5),
            ("docs/input-reference.md", 23.5),
            ("docs/workbook-schedules.md", 24.5),
            ("docs/model-methods.md", 25.5),
            ("docs/requirements-and-benchmarks.md", 25.5),
            ("docs/publishing.md", 25.5),
            ("docs/development/enterprise-operations.md", 25.5),
            ("docs/development/model-contracts.md", 25.5),
            ("tests/README.md", 25.5),
        )
        for rel, max_avg in doc_budgets:
            raw_md = (ROOT / rel).read_text(encoding="utf-8").split("## Sources", 1)[0]
            no_code = re.sub(r"^(?:```|~~~).*?^(?:```|~~~)\s*$", "", raw_md, flags=re.MULTILINE | re.DOTALL)
            sent_lengths: list[int] = []
            for ln_no, ln in enumerate(no_code.splitlines(), start=1):
                if not ln.strip() or ln.strip().startswith(("|", "#", "<!--", "<a ", "> ")):
                    continue
                clean_ln = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", ln)
                clean_ln = re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", clean_ln)
                for s in re.split(r"(?<=[.!?])\s+", clean_ln):
                    wc = len(s.split())
                    if wc >= 4:
                        self.assertLessEqual(
                            wc,
                            45,
                            f"{rel}:{ln_no}: prose sentence exceeds 45-word cap ({wc}w): {s!r}. {remediation_hint}",
                        )
                        sent_lengths.append(wc)
            avg_wc = sum(sent_lengths) / max(1, len(sent_lengths))
            self.assertLessEqual(
                avg_wc,
                max_avg,
                f"{rel}: average sentence length {avg_wc:.1f}w exceeds {max_avg}w. {remediation_hint}",
            )

        # 5. Full Tab 9 (Pre-NTP) and Tab 7 (Corporate Roll-Up) row/cell bijection on docs/input-reference.md
        ir_lines = (ROOT / "docs" / "input-reference.md").read_text(encoding="utf-8").splitlines()
        prentp_rows: dict[int, tuple[str, str, str]] = {}
        holdco_cells: dict[str, tuple[str, str, str]] = {}
        mode = ""
        for ln in ir_lines:
            s = ln.strip()
            if s.startswith("| Pre-NTP row |"):
                mode = "prentp"
                continue
            if s.startswith("| Cell | Parameter |"):
                mode = "holdco"
                continue
            if mode and (s.startswith("| ---:") or s.startswith("| --- |")):
                continue
            if mode and s.startswith("|") and s.endswith("|"):
                parts = [p.strip().strip("`") for p in s.strip("|").split("|")]
                if mode == "prentp":
                    prentp_rows[int(parts[0])] = (parts[1], parts[2], parts[3])
                elif mode == "holdco":
                    holdco_cells[parts[0]] = (parts[1], parts[2], parts[3])
            else:
                mode = ""

        self.assertEqual(sorted(prentp_rows), list(range(8, 33)), "Expected Pre-NTP rows 8..32 in input-reference.md")
        ws_pre = self.wb_values["Pre-NTP & Queue Security"]
        for r_idx in range(8, 33):
            d_lbl, d_unit, d_def = prentp_rows[r_idx]
            self.assertEqual(d_lbl, ws_pre.cell(r_idx, 1).value, f"Pre-NTP row {r_idx} label mismatch")
            self.assertEqual(d_unit, ws_pre.cell(r_idx, 2).value, f"Pre-NTP row {r_idx} unit mismatch")
            active = ws_pre.cell(r_idx, 4).value
            if d_unit == "Result":
                self.assertEqual(d_def, active, f"Pre-NTP row {r_idx} default")
            else:
                parsed_pre = _parse_numeric_default(d_def)
                self.assertIsNotNone(parsed_pre)
                self.assertAlmostEqual(
                    float(parsed_pre or 0.0),
                    float(active),
                    places=2 if d_unit == "Short tpy" else 1,
                    msg=f"Pre-NTP row {r_idx} default",
                )

        expected_holdco = [f"D{r}" for r in range(14, 22)] + [f"J{r}" for r in range(14, 22)]
        self.assertEqual(
            sorted(holdco_cells), sorted(expected_holdco), "Expected all 16 HoldCo cells D14:D21 & J14:J21"
        )
        ws_corp = self.wb_values["Corporate Roll-Up"]
        for coord, (d_lbl, d_unit, d_def) in holdco_cells.items():
            r_idx = int(coord[1:])
            lbl_col, unit_col, val_col = (1, 2, 4) if coord.startswith("D") else (5, 9, 10)
            self.assertEqual(d_lbl, ws_corp.cell(r_idx, lbl_col).value, f"Corporate {coord} label mismatch")
            self.assertEqual(d_unit, ws_corp.cell(r_idx, unit_col).value, f"Corporate {coord} unit mismatch")
            parsed_hc = _parse_numeric_default(d_def)
            self.assertIsNotNone(parsed_hc)
            self.assertAlmostEqual(
                float(parsed_hc or 0.0),
                float(ws_corp.cell(r_idx, val_col).value),
                places=4,
                msg=f"Corporate {coord} default",
            )

    def test_pillar7_storytelling_cognitive_and_visual_standards(self) -> None:
        """Enforce cognitive chunking, Top-10 discrimination, working GitHub downloads, and natural prose."""
        std_hint = "Remediation: see docs/publishing.md#visual-report-and-dashboard-design-standards."

        # 1. The public walkthrough and repository guides lead to their matching workbook.
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://jon-275.github.io/datacenter-cloud-model/guides/getting-started.html", readme)
        self.assertIn(
            "https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-neocloud-model.xlsx", readme
        )
        for name in ("docs/README.md", "docs/getting-started.md", "docs/model-guide.md"):
            self.assertIn(
                "(../workbook/datacenter-neocloud-model.xlsx)",
                (ROOT / name).read_text(encoding="utf-8"),
                f"{name} must link to the workbook at the same repository revision. {std_hint}",
            )
        self.assertFalse(
            (ROOT / "docs" / "development" / "enhancement-plan.md").exists(),
            "Historical architecture record must stay removed from user documentation.",
        )

        hub = (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
        for guide in ("getting-started", "model-guide", "input-reference", "workbook-schedules", "glossary"):
            self.assertIn(f"]({guide}.md)", hub)

        # 2. Key assumptions shortlist on docs/input-reference.md
        top_rows = _parse_md_table_under_heading(
            ROOT / "docs" / "input-reference.md", "## Key assumptions (start here)"
        )
        self.assertEqual(
            len(top_rows),
            10,
            f"docs/input-reference.md must surface the 10 key inputs up front (found {len(top_rows)}). {std_hint}",
        )

        # 3. 4-mode Operating Models table & 4-branch Return-Driver Tree in docs/model-guide.md
        mg_text = (ROOT / "docs" / "model-guide.md").read_text(encoding="utf-8")
        self.assertIn(
            "### Four operating models at a glance", mg_text, f"Missing 4-mode table in model-guide.md. {std_hint}"
        )
        self.assertIn(
            "### What drives returns",
            mg_text,
            f"Missing return-driver tree in model-guide.md. {std_hint}",
        )

        # 4. Keep advanced examples in the reference and link to them from the short walkthrough.
        guide = (ROOT / "docs/getting-started.md").read_text(encoding="utf-8")
        mm_text = (ROOT / "docs/model-methods.md").read_text(encoding="utf-8")
        self.assertNotIn("SYNC:DEAL_ANSWER_KEY", guide)
        for section in ("worked-examples", "review-air-and-collateral", "review-a-portfolio"):
            self.assertIn(f"(model-methods.md#{section})", guide)
        self.assertIn("### What these comparisons reveal", mm_text)
        self.assertIn(
            "## Facts and assumptions to test",
            mm_text,
            f"Missing facts/assumptions table in model-methods.md. {std_hint}",
        )
        self.assertGreaterEqual(
            mm_text.count("**Deal 1 example"),
            4,
            f"docs/model-methods.md must anchor formulas with >= 4 '**Deal 1 example' checks. {std_hint}",
        )

        # 5. Zero retired buzzwords or robotic template labels across user & methodology docs
        retired_doc_phrases = (
            "choose your path",
            "the ic report",
            "ic report",
            "underwriting",
            "underwrite",
            "non-circular",
            "executive verdict",
            "safari",
            "executive / ic",
            "deal desk",
            "deal-desk",
            "[top 10]",
            "top 10",
            "top-10",
            "benchmark website",
            "zero macros",
            "**intuition:**",
            "**decision supported:**",
            "**decision takeaway:**",
            "**core thesis:**",
        )
        for doc_rel in (
            "README.md",
            "docs/README.md",
            "docs/getting-started.md",
            "docs/model-guide.md",
            "docs/input-reference.md",
            "docs/workbook-schedules.md",
            "docs/model-methods.md",
        ):
            low_doc = (ROOT / doc_rel).read_text(encoding="utf-8").lower()
            for phrase in retired_doc_phrases:
                self.assertNotIn(
                    phrase,
                    low_doc,
                    f"{doc_rel} contains retired phrase or robotic heading {phrase!r}. {std_hint}",
                )

        # 6. Visual, report, and dashboard design standards + QA checklist in docs/publishing.md
        pub_text = (ROOT / "docs" / "publishing.md").read_text(encoding="utf-8")
        self.assertIn(
            "## Visual, report and dashboard design standards",
            pub_text,
            f"Missing visual standards section. {std_hint}",
        )
        self.assertGreaterEqual(
            pub_text.count("- [ ] "), 6, f"Expected >= 6 visual/story QA checklist items in publishing.md. {std_hint}"
        )


if __name__ == "__main__":
    unittest.main()
