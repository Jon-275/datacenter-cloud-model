"""Verify devloop council cards, ADR coverage, and reviewer budgets have zero errors or warnings."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import shutil
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
COUNCIL_DIR = ROOT / "devloop" / "council"
DECISIONS_DIR = ROOT / "docs" / "decisions"


class CouncilHealthTests(unittest.TestCase):
    def test_build_timing_is_diagnostic(self) -> None:
        """Review output correctness independently of build duration."""
        card = (COUNCIL_DIR / "operability.md").read_text(encoding="utf-8")
        self.assertNotRegex(card.lower(), r"(?:5|five)[ -]?seconds?|runtime regression above budget")
        self.assertIn("diagnostic", card.lower())
        for safeguard in ("atomic", "SHA-256", "fullCalcOnLoad", "cached", "reproducible"):
            self.assertIn(safeguard, card)

    def test_review_scope_follows_model_and_release_risk(self) -> None:
        """Route both reviewers by risk while leaving routine edits to automated tests."""
        config = tomllib.loads((ROOT / "devloop.toml").read_text(encoding="utf-8"))
        required_provider = config["labels"]["wait_for"][0].removesuffix(" review").lower()
        expected_routes = {"1": [required_provider], "2": [required_provider], "3": []}
        self.assertEqual(config["review"].get("providers"), expected_routes)
        self.assertEqual(config["council"]["require_status"], [1, 2])
        for release_input in ("site/release-manifest.json", "site/content-revision.json", "uv.lock"):
            self.assertIn(release_input, config["review"]["files"])

        devloop = shutil.which("devloop") or Path.home() / ".local" / "bin" / "devloop"
        if not Path(devloop).is_file():
            return
        cases = (
            (3, ["README.md", "docs/getting-started.md", "tests/test_excel_eval.py"]),
            (1, ["docs/getting-started.md", "tools/model_data.py"]),
            (1, ["workbook/datacenter-neocloud-model.xlsx"]),
            (1, ["site/release-manifest.json"]),
            (1, ["site/content-revision.json"]),
            (1, ["tests/test_contracts_and_invariants.py"]),
            (1, ["tests/test_corporate_engine.py"]),
            (1, ["tests/test_release_manifest.py"]),
            (1, ["tests/test_workbook_privacy.py"]),
            (2, ["pyproject.toml", "uv.lock"]),
            (2, [".github/workflows/pages.yml"]),
            (2, ["unclassified-file"]),
        )
        for tier, paths in cases:
            with self.subTest(paths=paths):
                output = subprocess.check_output(
                    [devloop, "council", "plan", "--paths", *paths], cwd=ROOT, text=True, timeout=15
                )
                self.assertTrue(output.startswith(f"Tier {tier}:"), output)

    def test_ten_role_cards_and_four_decisions_exist_and_align(self) -> None:
        expected_cards = {
            "architect": ("core", [1, 2]),
            "test-quality": ("core", [1, 2]),
            "security": ("security", [1, 2]),
            "operability": ("operations", [1]),
            "claims-docs": ("claims", [1]),
            "editor": ("claims", [1]),
            "financial-accounting": ("domain", [1]),
            "datacenter-physics": ("domain", [1]),
            "frontend-ux": ("domain", [1]),
            "financial-modeling": ("domain", [1]),
        }
        actual_files = {p.stem for p in COUNCIL_DIR.glob("*.md")}
        self.assertEqual(actual_files, set(expected_cards.keys()))

        decisions_on_disk = {f"docs/decisions/{p.name}" for p in DECISIONS_DIR.glob("*.md")}
        self.assertGreaterEqual(len(decisions_on_disk), 4)
        enforced_decisions: set[str] = set()
        tier1_reviewers: set[str] = set()
        tier2_reviewers: set[str] = set()

        for stem, (exp_rev, exp_tiers) in expected_cards.items():
            text = (COUNCIL_DIR / f"{stem}.md").read_text(encoding="utf-8")
            lines = text.splitlines()
            self.assertEqual(lines[0], "---")
            end = lines.index("---", 1)
            meta: dict[str, object] = {}
            for line in lines[1:end]:
                k, _, v = line.partition(":")
                k, v = k.strip(), v.strip()
                meta[k] = json.loads(v) if v[:1] in '["' else v
            self.assertEqual(meta["name"], stem)
            self.assertEqual(meta["reviewer"], exp_rev)
            self.assertEqual(meta["tiers"], exp_tiers)
            if 1 in exp_tiers:
                tier1_reviewers.add(str(meta["reviewer"]))
            if 2 in exp_tiers:
                tier2_reviewers.add(str(meta["reviewer"]))
            for b_line in lines[end + 1 :]:
                if b_line.startswith("Decisions enforced:"):
                    refs = [r.strip() for r in b_line.partition(":")[2].split(",") if r.strip()]
                    for ref in refs:
                        self.assertTrue((ROOT / ref).is_file(), f"Missing decision file {ref} in {stem}.md")
                        enforced_decisions.add(ref)

        self.assertLessEqual(len(tier1_reviewers), 5)
        self.assertLessEqual(len(tier2_reviewers), 2)
        self.assertEqual(decisions_on_disk, enforced_decisions)

    def test_devloop_doctor_and_council_check_report_zero_warnings_when_installed(self) -> None:
        devloop_bin = shutil.which("devloop") or str(Path.home() / ".local" / "bin" / "devloop")
        if not Path(devloop_bin).is_file():
            return
        doc_proc = subprocess.run(
            [devloop_bin, "doctor", "--check"], cwd=ROOT, capture_output=True, text=True, check=False
        )
        self.assertEqual(doc_proc.returncode, 0, doc_proc.stdout + doc_proc.stderr)
        self.assertNotIn("warning", (doc_proc.stdout + doc_proc.stderr).lower())

        chk_proc = subprocess.run(
            [devloop_bin, "council", "check"], cwd=ROOT, capture_output=True, text=True, check=False
        )
        self.assertEqual(chk_proc.returncode, 0, chk_proc.stdout + chk_proc.stderr)
        self.assertNotIn("warning", (chk_proc.stdout + chk_proc.stderr).lower())


if __name__ == "__main__":
    unittest.main()
