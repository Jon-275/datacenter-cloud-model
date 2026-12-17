"""Protect the Base identity, single-factor boundaries and unavailable results of a private study."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from analyst_model import Record  # noqa: E402
from analyst_reports import thresholds  # noqa: E402
from analyst_thresholds import analyze, boundary  # noqa: E402
from model_data import resolve_inputs, run_model  # noqa: E402


def study(deal: int, **changes: float) -> Record:
    """Construct an independent test case with a nonstandard credit window."""
    inputs = resolve_inputs(changes, deal_id=deal)
    m = run_model(inputs)
    service = sum(m["tot_debt_service"][4:16])
    metrics = dict(
        equity_irr=m["lev_irr"],
        equity=sum(m["common_eq_issued"]),
        dscr=sum(m["cfads"][4:16]) / service if service > 0.05 else "N/A",
        price={
            1: m["eff_g1_commit_rate_hr"],
            2: m["eff_g1_commit_rate_hr"],
            3: m["blended_tok_price"],
            4: inputs["propco_lease_kw_mo"],
        }[inputs["operating_mode"]],
    )
    return dict(
        cases=[dict(inputs=inputs, metrics=metrics, differences=[])],
        years=[2, 4],
        request=dict(hurdles=dict(equity_irr=0.2, dscr=1.5)),
    )


class ThresholdTests(unittest.TestCase):
    def test_price(self) -> None:
        """The passing bound meets the actual hurdle and its neighbor fails."""
        plan = study(2, commit_rate_override_hr=6.1)
        plan["cases"].append(dict(inputs={"scenario_id": 3}))
        output = thresholds(plan)
        rows = plan["thresholds"]["rows"]
        json.dumps(plan["thresholds"], allow_nan=False)
        self.assertIn("$/chip-hour", output)
        self.assertIn("Years 2", output)
        self.assertEqual(len(rows), 7)
        ranked = [abs(r["irr_pp"]) for r in rows if r["irr_pp"] is not None]
        self.assertEqual(ranked, sorted(ranked, reverse=True))
        price = rows[0]
        self.assertEqual(price["key"], "price_mult")
        self.assertAlmostEqual(price["shock"], 5.185)
        self.assertLess(price["irr_pp"], 0)
        bound = price["limits"]["equity_irr"]
        for key, passes in [("pass", True), ("fail", False)]:
            model = run_model(plan["cases"][0]["inputs"], sensitivity=("price_mult", bound[key] / 6.1))
            self.assertEqual(model["lev_irr"] >= 0.2, passes)
        self.assertLess(bound["pass"] - bound["fail"], 0.001)
        self.assertEqual(set(price["limits"]), {"equity_irr", "lender", "dscr"})

    def test_mode_and_credit(self) -> None:
        """Unsupported tests remain named, including missing equity and debt-free coverage."""
        plan = study(4, propco_max_ltc=0)
        plan["request"] = {}
        output = thresholds(plan)
        self.assertIn("No equity IRR hurdle", output)
        self.assertIn("Unsupported", output)
        rows = {r["key"]: r for r in plan["thresholds"]["rows"]}
        self.assertIsNone(rows["utilization"]["irr_pp"])
        self.assertEqual(rows["price_mult"]["limits"]["lender"]["status"], "Unavailable")
        self.assertNotIn("dscr", rows["price_mult"]["limits"])

    def test_clips(self) -> None:
        """Use the effective capped inference rate and distinguish cash from coverage."""
        plan = study(3, inference_fleet_util=0.95)
        rows = {r["key"]: r for r in analyze(plan)["rows"]}
        util = rows["utilization"]
        self.assertEqual(util["base"], 90)
        self.assertAlmostEqual(util["shock"], 85)
        model = run_model(plan["cases"][0]["inputs"] | {"inference_fleet_util": 0.85})
        baseline = plan["cases"][0]["metrics"]
        self.assertAlmostEqual(util["equity_delta"], sum(model["common_eq_issued"]) - baseline["equity"])
        self.assertAlmostEqual(
            util["dscr_delta"], sum(model["cfads"][4:16]) / sum(model["tot_debt_service"][4:16]) - baseline["dscr"]
        )
        self.assertEqual(rows["price_mult"]["unit"], "$/1M tokens")

    def test_guardrails(self) -> None:
        """Withhold a ranking on disagreement and reject cross-scenario overlays."""
        plan = study(1)
        plan["cases"][0]["metrics"]["dscr"] += 0.1
        self.assertIn("audit.md", thresholds(plan))
        self.assertEqual(plan["thresholds"]["rows"], [])
        for key, value in [("delay_quarters", 1.25), ("price_mult", -1), ("scenario_id", 4)]:
            with self.assertRaises(ValueError):
                run_model(sensitivity=(key, value))
        with self.assertRaises(ValueError):
            run_model({"scenario_id": 3}, sensitivity=("price_mult", 0.85))

    def test_boundaries(self) -> None:
        """Do not interpolate quarters, jump missing values or report false precision."""

        def result(values: list[float | None]) -> Record:
            """Evaluate a small discrete schedule in calendar order."""
            return boundary(dict(enumerate(values)), 1.5, None)

        self.assertEqual(result([2, 1, 2])["status"], "Nonmonotone")
        self.assertEqual(result([2, None, 1])["status"], "Unavailable")
        self.assertEqual(result([2, 1.5, 1])["pass"], 1)
        self.assertEqual(result([2, 1.5, 1])["fail"], 2)
        self.assertEqual(result([2, 2, 2])["status"], "All pass")
        self.assertEqual(result([1, 1, 1])["status"], "None pass")
