"""End-to-end tests of private, reproducible analyst work."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import analyst  # noqa: E402
from analyst_model import ORIGINAL, Release, normalize, parse  # noqa: E402
from release_manifest import sha256_file  # noqa: E402


class AnalystTests(unittest.TestCase):
    def setUp(self) -> None:
        """Use a shortened study for the round-trip tests."""
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dest = Path(self.temp.name).resolve() / "case"
        sample = json.loads((ROOT / "examples/analyst/deal.json").read_bytes())
        sample["scenarios"] = sample["scenarios"][:1]
        self.raw = json.dumps(sample).encode()

    def test_run(self) -> None:
        """Verify the results, packet contents and refusal to accept altered copies."""
        before = sha256_file(ORIGINAL)
        analyst.run(self.raw, self.dest)
        self.assertEqual(before, sha256_file(ORIGINAL))
        packet = json.loads((self.dest / "analysis.json").read_text())
        self.assertEqual(packet["source"], before)
        self.assertEqual(packet["environment"]["tools"]["analyst.py"], sha256_file(ROOT / "tools/analyst.py"))
        self.assertEqual(packet["cases"][0]["metrics"]["price"], 6.10)
        stress = packet["cases"][1]
        self.assertAlmostEqual(stress["metrics"]["price"], 5.185)
        self.assertAlmostEqual(stress["metrics"]["equity_irr"], 0.420298, places=5)
        self.assertEqual(stress["metrics"]["low_quarter"], "Q1 2029")
        self.assertEqual(stress["differences"], [])
        self.assertIn("ADV-02", (self.dest / "audit.md").read_text())
        self.assertEqual(packet["benchmarks"][0]["low"], 60)
        self.assertIn("1.88x", (self.dest / "scenarios.md").read_text())
        self.assertIn("42.03%", (self.dest / "memo.md").read_text())
        self.assertIn("42.03%", (self.dest / "slides.html").read_text())
        copy = self.dest / stress["workbook"]
        book = load_workbook(copy, read_only=True, data_only=True)
        release = Release()
        for deal, rate in ((2, 6.10), (1, 0)):
            cell = release.fields(deal)["commit_rate_override_hr"]["cell"]
            self.assertEqual(book["Inputs"][cell].value, rate)
        ref = release.metrics["unit.active_price_hr"].ref
        self.assertAlmostEqual(book[ref.sheet][ref.coord].value, 5.185)
        book.close()
        analyst.verify(self.raw, self.dest)
        extra = self.dest / "case-98.xlsx"
        extra.write_bytes(b"stale")
        with self.assertRaises(ValueError):
            analyst.verify(self.raw, self.dest)
        extra.unlink()
        packet["cases"] = packet["cases"][:1]
        for required, heading in [(True, "Hold for review"), (False, "Continue diligence")]:
            if not required:
                packet["cases"][0]["missing"] = []
            output = analyst.reports(packet)
            for name in ["memo.md", "slides.html"]:
                self.assertIn(heading, output[name])
        with self.assertRaises(FileExistsError):
            analyst.run(self.raw, self.dest)
        stress["stress"] = 1
        stress["terms"]["commit_rate_override_hr"]["scenario"] = True
        stress["inputs"]["commit_rate_override_hr"] = 4
        packet["cases"].append(stress)
        self.assertIn("ranked by effect", analyst.reports(packet)["scenarios.md"])
        copy.write_bytes((self.dest / packet["cases"][0]["workbook"]).read_bytes())
        with self.assertRaises(ValueError):
            analyst.verify(self.raw, self.dest)

    def test_benchmarks(self) -> None:
        """Equivalent prices and rates remain inside at either endpoint."""
        from analyst_reports import benchmarks

        release = Release()
        for key, amount, unit, quote, source_unit in [
            ("grid_power_mwh", 64.2, "$/MWh", 0.0642, "$/kWh"),
            ("grid_power_mwh", 50.16, "$/MWh", 0.05016, "$/kWh"),
            ("base_sofr", 0.041, "fraction", 4.1, "%"),
        ]:
            request = parse(self.raw)
            request["terms"][key] = dict(request["terms"]["commit_rate_override_hr"], value=amount, unit=unit)
            row = request["benchmarks"][0]
            row.update(key=key, low=quote, high=quote, unit=source_unit)
            self.assertIn("Inside", benchmarks(release.prepare(request)))
            row.update(comparable=False)
            self.assertIn("Excluded", benchmarks(release.prepare(request)))

    def test_rollback(self) -> None:
        """Leave preexisting work alone and clean up a failed build."""
        with patch("analyst.build", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                analyst.run(self.raw, self.dest)
        self.assertFalse(self.dest.exists())
        self.dest.mkdir()
        marker = self.dest / "preserve"
        marker.write_text("untouched")
        with self.assertRaises(FileExistsError):
            analyst.run(self.raw, self.dest)
        self.assertEqual(marker.read_text(), "untouched")

    def test_inputs(self) -> None:
        """Reject ambiguous inputs and wrong dimensions."""
        for invalid, reason in [(b'"deal":1,"deal":2', "Duplicate field"), (b'"deal":NaN', "finite number")]:
            with self.assertRaisesRegex(ValueError, reason):
                parse(self.raw.replace(b'"deal": 2', invalid))
        self.assertEqual(normalize(0.06, "$/kWh", "$ / MWh"), 60)
        self.assertEqual(normalize(30, "%", "%"), 0.30)
        self.assertEqual(normalize(1200, "$/kW-yr", "$/kW-mo"), 100)
        for value, unit in ((True, "%"), (float("inf"), "%"), (0.4, "MW")):
            with self.assertRaises(ValueError):
                normalize(value, unit, "%")

    def test_reject_bad_case(self) -> None:
        """Reject reserved cells, inactive terms and invalid modes."""
        release = Release()
        for key, value, unit in (
            ("total_campus_mw", 1, "MW"),
            ("active_deal_id", 1, "Deal ID"),
            ("scenario_id", 3, "Scenario ID"),
            ("propco_max_ltc", 50, "%"),
            ("gpu_useful_life_yrs", 19, "Years"),
            ("grid_power_mwh", 0.06, "$/kW"),
        ):
            request = parse(self.raw)
            request["terms"][key] = dict(request["terms"]["commit_rate_override_hr"], value=value, unit=unit)
            with self.subTest(key=key), self.assertRaises(ValueError):
                release.prepare(request)

    def test_private_path(self) -> None:
        """Prevent writes into the project, including aliases of its checkout."""
        root = self.dest.parent / "model"
        root.mkdir()
        alias = root.with_name("MODEL")
        link = root.parent / "link"
        link.symlink_to(root)
        with patch.object(analyst, "ROOT", root), patch.object(analyst, "build") as build:
            for entry in [root, link] + ([alias] if alias.exists() else []):
                with self.subTest(entry=entry), self.assertRaises(ValueError):
                    analyst.run(self.raw, entry / "site" / "test")
            build.assert_not_called()

    def test_verify_rejects_linked_parent(self) -> None:
        """Verification and generation require the same direct study path."""
        self.dest.mkdir()
        link = self.dest.parent / "linked-parent"
        link.symlink_to(self.dest.parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symlinks"):
            analyst.verify(self.raw, link / self.dest.name)

    def test_publish_failure(self) -> None:
        """Roll back partially transferred files if the receipt cannot be linked."""
        import os

        link = os.link

        def fixture(raw: bytes, folder: Path) -> None:
            """Produce a partial study for fault injection."""
            (folder / "request.json").write_bytes(raw)
            (folder / "receipt.json").write_text("{}")

        def fail(src: Path, dst: Path) -> None:
            """Simulate a write interruption after the first file."""
            if dst.name == "receipt.json":
                self.assertTrue((dst.parent / "request.json").exists())
                raise OSError("interrupted")
            link(src, dst)

        with patch.object(analyst, "build", fixture), patch("analyst.os.link", fail), self.assertRaises(OSError):
            analyst.run(self.raw, self.dest)
        self.assertFalse(self.dest.exists())
