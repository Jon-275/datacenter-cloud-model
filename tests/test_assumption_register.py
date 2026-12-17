"""Tie the assumption register to model units, provenance and financial terms."""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from contracts import ACCOUNTING, PHYSICS  # noqa: E402
from corporate_engine import HoldCoConfig  # noqa: E402
from model_data import CHIP_CATALOG, COOLING_TIERS, DEFAULT_INPUTS, resolve_pue  # noqa: E402

GUIDE = (ROOT / "docs/requirements-and-benchmarks.md").read_text(encoding="utf-8")


def table(header: str) -> list[list[str]]:
    """Read one uniquely identified Markdown table."""
    parts = GUIDE.split(f"| {header} |")
    if len(parts) != 2:
        raise AssertionError(f"Expected one register headed {header}")
    lines = parts[1].split("\n\n", 1)[0].splitlines()[2:]
    return [[field.strip() for field in line.strip("|").split("|")] for line in lines]


class AssumptionRegisterTests(unittest.TestCase):
    """Review chip, cooling and finance assumptions."""

    def test_silicon(self) -> None:
        """Tie every peak value and hourly rate to an individual chip or rack."""
        rows = table("Workbook SKU")
        for chip, row in zip(CHIP_CATALOG, rows, strict=True):
            with self.subTest(sku=chip.code):
                self.assertEqual(row[0], chip.name)
                self.assertEqual(
                    [float(x) for x in row[1:-1]],
                    [
                        chip.hbm_gb_chip,
                        chip.hbm_bw_tbs_chip,
                        chip.fp8_pf_chip,
                        chip.fp4_pf_chip,
                        chip.chips_per_rack,
                        chip.rack_it_kw,
                        chip.rack_peak_kw,
                        chip.committed_rate_hr,
                        chip.ondemand_rate_hr,
                    ],
                )
                if chip.code == "HELIOS_MI455X":
                    self.assertEqual(float(row[2]), 23.3)
                    self.assertIn("amd.com/en/products/accelerators/instinct/mi400/mi455x.html", row[-1])
                else:
                    self.assertIn("Planning input", row[-1])
        self.assertIn("TB/s per chip", GUIDE)
        self.assertIn("$/chip-hour", GUIDE)
        self.assertRegex(GUIDE, r"Register date .*\d{4}-\d{2}-\d{2}")

    def test_thermal_screen(self) -> None:
        """PUE changes only below the warm-water threshold for liquid-cooled hardware."""
        for tier, row in zip(COOLING_TIERS, table("Cooling option"), strict=True):
            self.assertEqual([float(x) for x in row[1:]], [tier.base_pue, tier.max_rack_kw_native, tier.slab_rating_kg])
        self.assertIn(f"below {PHYSICS.w45_min_inlet_c:g}°C", GUIDE)
        self.assertIn(f"+{PHYSICS.w45_trim_chiller_pue_penalty:.2f}", GUIDE)
        self.assertIn("screening assumptions", GUIDE)
        w45 = COOLING_TIERS[-1]
        self.assertAlmostEqual(resolve_pue(CHIP_CATALOG[2], w45)[0], 1.20)
        self.assertAlmostEqual(resolve_pue(CHIP_CATALOG[5], w45)[0], 1.14)

    def test_financial_inputs(self) -> None:
        """Check campus assumptions separately from the portfolio overlay."""
        d = DEFAULT_INPUTS
        h = HoldCoConfig()
        values = {row[0]: row[1] for row in table("Assumption")}
        self.assertEqual(values["Construction"], f"{d['build_quarters']} quarters")
        self.assertEqual(
            values["Electricity"], f"${d['grid_power_mwh']:g}/MWh grid and ${d['btm_power_mwh']:g}/MWh on site"
        )
        self.assertEqual(
            values["Rentals"], f"{d['committed_share']:.0%} committed for {d['contract_term_qtrs']} quarters"
        )
        self.assertEqual(values["Project returns"], f"{d['wacc']:.1%} discount rate")
        self.assertEqual(values["Campus taxes"], f"{d['corp_tax_rate']:.0%} tax rate")
        self.assertEqual(values["Holding company taxes"], f"{h.nol_offset_cap_pct:.0%} loss offset limit")
        self.assertEqual(h.nol_offset_cap_pct, ACCOUNTING.irc172_nol_offset_cap)
        self.assertEqual(
            values["Compute exit"], f"{d['exit_ebitda_mult']:.1f}x campus and {h.corp_exit_ebitda_mult:.1f}x portfolio"
        )
        self.assertEqual(values["Preferred equity"], f"{d['pref_moic_floor']:.2f}x minimum payoff")
        self.assertIn("straight-line", GUIDE)
        self.assertNotIn("s-curve", GUIDE.lower())
