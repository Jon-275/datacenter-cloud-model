"""Check source mappings and reconciliation beyond the published examples."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from xl_styles import q_col  # noqa: E402
from analyst_audit import reconcile  # noqa: E402
from analyst_model import ORIGINAL, Release, parse  # noqa: E402
from excel_eval import compile_workbook, load_workbook_cells  # noqa: E402


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        """Load the same formula graph once for challenging several inputs."""
        cls.release = Release()
        cls.literals, formulas, sizes = load_workbook_cells(ORIGINAL)
        cls.graph = compile_workbook(formulas, sizes)
        cls.raw = (ROOT / "examples/analyst/deal.json").read_bytes()

    def test_guardrails(self) -> None:
        """Fail closed on invalid sources, dates, versions and selectors."""
        request = parse(self.raw)
        quote = request["benchmarks"][0]
        for change in [
            dict(version="v0.4.0"),
            dict(deal=True),
            dict(deal=6),
            dict(years=[6, 3]),
            dict(scenarios=[dict(name="base", stress=2)]),
            dict(scenarios=[dict(name="High", stress=5)]),
            dict(required=["grid_power_mwh"] * 2),
            dict(benchmarks=[quote | {"low": 2}]),
            dict(benchmarks=[quote | {"comparable": "yes"}]),
            dict(benchmarks=[quote | {"date": "2099-01-01"}]),
            dict(benchmarks=[quote | {"key": "propco_max_ltc"}]),
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.release.prepare(parse(json.dumps(request | change).encode()))
        with patch("analyst_model.ORIGINAL", ROOT / "README.md"), self.assertRaises((ValueError, RuntimeError)):
            Release()

    def test_unconfirmed(self) -> None:
        """An explicit example and a stress cannot fill a diligence gap."""
        plan = self.release.prepare(parse(self.raw))
        for case in plan["cases"]:
            self.assertIn("commit_rate_override_hr", case["missing"])
        self.assertEqual(plan["cases"][0]["terms"]["commit_rate_override_hr"]["normalized"], 6.10)

    def test_required_evidence_follows_the_effective_case(self) -> None:
        """A scenario can change evidence for that case alone."""
        request = parse(self.raw)
        key = "commit_rate_override_hr"
        request["required"] = [key]
        for base, change, gaps in (
            ("contract", "estimate", [[], [], [], [], [key]]),
            ("sample", "quoted", [[key], [key], [key], [key], []]),
        ):
            with self.subTest(base=base, change=change):
                request["terms"][key]["kind"] = base
                request["scenarios"][-1]["terms"][key]["kind"] = change
                self.assertEqual([case["missing"] for case in self.release.prepare(request)["cases"]], gaps)

    def test_evidence(self) -> None:
        """Never confuse a catalog fallback with an actual zero quote."""
        request = parse(self.raw)
        request["terms"]["commit_rate_override_hr"].update(value=0, kind="quoted")
        with self.assertRaises(ValueError):
            self.release.prepare(request)
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            parse(self.raw.replace(b"2026-12-16", b"sensitive"))
        for key in ("propco_underwriting_owner_cost_m_mw_yr", "propco_underwriting_reserve_m_mw_yr"):
            self.assertEqual(self.release.fields(1)[key]["unit"], "$M/MW-yr")

    def test_credit(self) -> None:
        """Cover debt-free, uneconomic sales, and a nonstandard test period."""
        for deal, overrides in [
            (1, dict(propco_max_ltc=0, ddtl_advance_rate=0)),
            (2, dict(commit_rate_override_hr=0.01)),
            (3, {}),
        ]:
            with self.subTest(deal=deal):
                fields = self.release.fields(deal)
                terms = {
                    k: dict(value=v, unit=fields[k]["unit"], kind="quoted", source="Fixture", date="2026-12-10")
                    for k, v in overrides.items()
                }
                plan = self.release.prepare(dict(deal=deal, terms=terms, as_of="2026-12-16", years=[2, 4]))
                case = plan["cases"][0]
                edits = {("Inputs", fields[k]["cell"]): v for k, v in overrides.items()}
                for name, v in (
                    ("inputs.active_deal_id", deal),
                    ("debt.dscr_start_year", 2),
                    ("debt.dscr_end_year", 4),
                ):
                    ref = self.release.metrics[name].ref
                    edits[ref.sheet, ref.coord] = v
                values = self.graph.evaluate(self.literals | edits)
                reconcile(self.release, case, values)
                self.assertEqual(case["differences"], [])
                if deal == 1:
                    self.assertEqual(case["metrics"]["peak_debt"], 0)
                    self.assertEqual(case["metrics"]["low_quarter"], "N/A")
                ref = self.release.metrics["debt.tot_debt_end"].ref
                values[ref.sheet, q_col(1) + str(ref.row)] += 1
                reconcile(self.release, case, values)
                self.assertIn("Debt at", case["differences"][0])
