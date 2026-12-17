"""Comprehensive 144-state & 20-deal-stress parity, physics, and financial invariant test suite."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import math
from pathlib import Path
import sys
import unittest
from typing import Any

import numpy as np
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from contracts import DEAL_PRESETS, PHYSICS, TAB_ORDER, ContractValidationError, WorkbookRegistry  # noqa: E402
from excel_eval import CompiledWorkbook, compile_workbook  # noqa: E402
import model_data  # noqa: E402
from sheets_corporate import build_corporate_rollup_sheet  # noqa: E402
from sheets_core import (  # noqa: E402
    build_assumptions_sheet,
    build_capacity_sheet,
    build_capex_sheet,
    build_chip_cooling_specs_sheet,
    build_unit_economics_sheet,
    finalize_capex_links,
)
from sheets_exec import (  # noqa: E402
    build_cover_checks_sheet,
    build_dashboard_sheet,
    build_sensitivities_sheet,
)
from sheets_finance import (  # noqa: E402
    build_debt_preferred_sheet,
    build_opex_leases_sheet,
    build_revenue_rpo_sheet,
    build_three_statements_sheet,
    build_valuation_sheet,
)
from sheets_prentp import build_prentp_sheet  # noqa: E402
from start_here import build_appendix_sheet, build_start_here_sheet  # noqa: E402
from workbook_billing_view import build_billing_view  # noqa: E402
from xl_styles import COLOR_LINK_GREEN, FONT_FAMILY, fy_col, q_col  # noqa: E402


def compile_core_finance_engine() -> tuple[
    Workbook,
    dict[str, Any],
    WorkbookRegistry,
    dict[tuple[str, str], Any],
    dict[tuple[str, str], str],
    CompiledWorkbook,
]:
    """Build all 10 core & finance sheets in memory and compile their complete formula DAG."""
    wb = Workbook()
    if wb.active is not None:
        wb.remove(wb.active)
    reg = WorkbookRegistry()
    ref: dict[str, Any] = {"reg": reg}

    build_assumptions_sheet(wb, ref)
    build_chip_cooling_specs_sheet(wb, ref)
    build_capacity_sheet(wb, ref)
    build_prentp_sheet(wb, ref)
    build_capex_sheet(wb, ref)
    build_unit_economics_sheet(wb, ref)

    build_opex_leases_sheet(wb, ref)
    build_revenue_rpo_sheet(wb, ref)
    build_debt_preferred_sheet(wb, ref)
    finalize_capex_links(wb, ref)
    build_three_statements_sheet(wb, ref)
    build_valuation_sheet(wb, ref)

    valid_sheets = set(wb.sheetnames)
    literals: dict[tuple[str, str], Any] = {}
    formulas: dict[tuple[str, str], str] = {}
    for sname in wb.sheetnames:
        ws = wb[sname]
        for row in ws.iter_rows():
            for cell in row:
                if cell.value is None:
                    continue
                key = (sname, cell.coordinate)
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    formulas[key] = cell.value
                else:
                    literals[key] = cell.value

    compiled = compile_workbook(formulas, valid_sheets)
    return wb, ref, reg, literals, formulas, compiled


def compile_full_15_tab_engine() -> tuple[
    Workbook,
    dict[str, Any],
    WorkbookRegistry,
    dict[tuple[str, str], Any],
    dict[tuple[str, str], str],
    CompiledWorkbook,
]:
    """Build all 15 canonical tabs in memory and compile their complete formula DAG."""
    wb = Workbook()
    if wb.active is not None:
        wb.remove(wb.active)
    reg = WorkbookRegistry()
    ref: dict[str, Any] = {"reg": reg}

    build_start_here_sheet(wb, ref)
    build_assumptions_sheet(wb, ref)
    build_chip_cooling_specs_sheet(wb, ref)
    build_capacity_sheet(wb, ref)
    build_prentp_sheet(wb, ref)
    build_capex_sheet(wb, ref)
    build_unit_economics_sheet(wb, ref)
    build_opex_leases_sheet(wb, ref)
    build_revenue_rpo_sheet(wb, ref)
    build_debt_preferred_sheet(wb, ref)
    finalize_capex_links(wb, ref)
    build_three_statements_sheet(wb, ref)
    build_valuation_sheet(wb, ref)
    build_corporate_rollup_sheet(wb, ref)
    build_cover_checks_sheet(wb, ref)
    build_billing_view(wb, ref)
    build_appendix_sheet(wb, ref)
    build_dashboard_sheet(wb, ref)
    build_sensitivities_sheet(wb, ref)
    wb._sheets = [wb[name] for name in TAB_ORDER]  # type: ignore[attr-defined]

    valid_sheets = set(wb.sheetnames)
    literals: dict[tuple[str, str], Any] = {}
    formulas: dict[tuple[str, str], str] = {}
    for sname in wb.sheetnames:
        ws = wb[sname]
        for row in ws.iter_rows():
            for cell in row:
                if cell.value is None:
                    continue
                key = (sname, cell.coordinate)
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    formulas[key] = cell.value
                else:
                    literals[key] = cell.value

    compiled = compile_workbook(formulas, valid_sheets)
    return wb, ref, reg, literals, formulas, compiled


def extract_q_vec(vals: dict[tuple[str, str], Any], sheet: str, row: int) -> np.ndarray:
    return np.array([float(vals[(sheet, f"{q_col(q)}{row}")]) for q in range(1, 41)], dtype=float)


def strip_ref_coord(abs_ref: str) -> tuple[str, str]:
    sh, addr = abs_ref.split("!", 1)
    if sh.startswith("'") and sh.endswith("'"):
        sh = sh[1:-1].replace("''", "'")
    return sh, addr.replace("$", "")


class EngineCoreAndInvariantsTests(unittest.TestCase):
    wb: Workbook
    ref: dict[str, Any]
    reg: WorkbookRegistry
    literals: dict[tuple[str, str], Any]
    formulas: dict[tuple[str, str], str]
    compiled: CompiledWorkbook

    @classmethod
    def setUpClass(cls) -> None:
        cls.wb, cls.ref, cls.reg, cls.literals, cls.formulas, cls.compiled = compile_core_finance_engine()
        cls.wb15, cls.ref15, cls.reg15, cls.literals15, cls.formulas15, cls.compiled15 = compile_full_15_tab_engine()

    def _assert_full_parity(
        self,
        vals: dict[tuple[str, str], Any],
        py: dict[str, Any],
        *,
        tol: float = 1e-8,
        ctx: str = "",
    ) -> None:
        c = self.ref["cap"]
        p = self.ref["prentp"]
        x = self.ref["capex"]
        rv = self.ref["rev"]
        o = self.ref["opex"]
        d = self.ref["debt"]
        f = self.ref["fin"]
        v = self.ref["val"]
        s = self.ref["specs"]
        u = self.ref["unit"]

        # 1. Quarterly Balance Sheet conservation < 1e-8 across all 40 quarters & 10 FYs
        bs_q = extract_q_vec(vals, "Three Statements", f["bs_check"])
        self.assertLess(float(np.max(np.abs(bs_q))), tol, f"BS quarterly check failed ({ctx})")
        self.assertLess(float(np.max(np.abs(py["bs_diff"]))), tol, f"Python BS check failed ({ctx})")
        for y in range(1, 11):
            bs_fy = abs(float(vals[("Three Statements", f"{fy_col(y)}{f['bs_check']}")]))
            self.assertLess(bs_fy, tol, f"BS FY{y} check failed ({ctx})")

        # 2. Vector-by-vector 40-quarter parity (< 1e-8) across all schedules (incl. Pre-NTP & Queue Security)
        vec_checks = [
            ("Pre-NTP & Queue Security", p["gross_sec"], py["gross_utility_sec_m"], "gross_utility_sec_m"),
            ("Pre-NTP & Queue Security", p["lc_posted"], py["lc_posted_m"], "lc_posted_m"),
            ("Pre-NTP & Queue Security", p["restr_cash_end"], py["restr_cash_end"], "restr_cash_end"),
            ("Pre-NTP & Queue Security", p["cfi_restr_cash"], py["cfi_restr_cash"], "cfi_restr_cash"),
            ("Pre-NTP & Queue Security", p["lc_fee"], py["lc_fee_m"], "lc_fee_m"),
            ("Pre-NTP & Queue Security", p["mpt_paid"], py["mpt_dep_paid"], "mpt_dep_paid"),
            ("Pre-NTP & Queue Security", p["mpt_app"], py["mpt_dep_applied"], "mpt_dep_applied"),
            ("Pre-NTP & Queue Security", p["mpt_end"], py["mpt_dep_end"], "mpt_dep_end"),
            ("Pre-NTP & Queue Security", p["prentp_exp"], py["prentp_exp_m"], "prentp_exp_m"),
            ("Pre-NTP & Queue Security", p["esa_add"], py["esa_intang_add"], "esa_intang_add"),
            ("Pre-NTP & Queue Security", p["esa_amort"], py["esa_intang_amort"], "esa_intang_amort"),
            ("Pre-NTP & Queue Security", p["esa_end"], py["esa_intang_end"], "esa_intang_end"),
            ("Pre-NTP & Queue Security", p["aro_init"], py["aro_init_add"], "aro_init_add"),
            ("Pre-NTP & Queue Security", p["aro_da"], py["aro_asset_da"], "aro_asset_da"),
            ("Pre-NTP & Queue Security", p["aro_acc"], py["aro_accretion"], "aro_accretion"),
            ("Pre-NTP & Queue Security", p["aro_liab_end"], py["aro_liab_end"], "aro_liab_end"),
            ("Capacity & Power", c["active_it_mw"], py["active_it_mw"], "active_it_mw"),
            ("Capacity & Power", c["utility_mw"], py["utility_mw"], "utility_mw"),
            ("Capacity & Power", c["compute_racks"], py["compute_racks"], "compute_racks"),
            ("Capacity & Power", c["cdus"], py["inrow_cdus"], "inrow_cdus"),
            ("Capacity & Power", c["whitespace_sqft"], py["whitespace_sqft"], "whitespace_sqft"),
            ("Capacity & Power", c["billable_chips"], py["billable_chips"], "billable_chips"),
            ("Capacity & Power", c["metered_mwh"], py["metered_mwh"], "metered_mwh"),
            ("Capacity & Power", c["tokens_bn"], py["tokens_bn_qtr"], "tokens_bn_qtr"),
            ("CapEx & D&A", x["tot_fac_capex"], py["tot_fac_cash_capex"], "tot_fac_cash_capex"),
            ("CapEx & D&A", x["cash_fac_capex"], py["cash_fac_capex"], "cash_fac_capex"),
            ("CapEx & D&A", x["cash_it_capex"], py["cash_it_capex"], "cash_it_capex"),
            ("CapEx & D&A", x["fac_book_da"], py["fac_book_da"], "fac_book_da"),
            ("CapEx & D&A", x["it_book_da"], py["it_book_da"], "it_book_da"),
            ("CapEx & D&A", x["tax_da"], py["tax_depr_m"], "tax_depr_m"),
            ("Revenue & RPO", rv["tot_rev"], py["total_rev_m"], "total_rev_m"),
            ("Revenue & RPO", rv["ex_pwr_rev"], py["ex_pwr_rev_m"], "ex_pwr_rev_m"),
            ("Revenue & RPO", rv["rpo_end"], py["rpo_end"], "rpo_end"),
            ("Revenue & RPO", rv["def_end"], py["def_rev_end"], "def_rev_end"),
            ("OpEx & Leases", o["colo_rent"], py["colo_rent_exp"], "colo_rent_exp"),
            ("OpEx & Leases", o["lease_liab_end"], py["lease_liab_end"], "lease_liab_end"),
            ("OpEx & Leases", o["rou_end"], py["rou_end"], "rou_end"),
            ("OpEx & Leases", o["cfo_lease_adj"], py["cfo_lease_adj"], "cfo_lease_adj"),
            ("Debt & Preferred", d["prop_end"], py["propco_debt_end"], "propco_debt_end"),
            ("Debt & Preferred", d["ddtl_end"], py["ddtl_end"], "ddtl_end"),
            ("Debt & Preferred", d["cfads"], py["cfads"], "cfads"),
            ("Debt & Preferred", d["dscr"], py["dscr"], "dscr"),
            ("Three Statements", f["gaap_gp"], py["gaap_gross_profit"], "gaap_gross_profit"),
            ("Three Statements", f["burd_gp"], py["burdened_compute_gp"], "burdened_compute_gp"),
            ("Three Statements", f["adj_ebitda"], py["adj_ebitda"], "adj_ebitda"),
            ("Three Statements", f["net_inc"], py["net_income"], "net_income"),
            ("Three Statements", f["cfo"], py["cfo"], "cfo"),
            ("Three Statements", f["cfi"], py["cfi"], "cfi"),
            ("Three Statements", f["cff"], py["cff"], "cff"),
            ("Three Statements", f["tot_assets"], py["tot_assets"], "tot_assets"),
            ("Three Statements", f["affo"], py["affo"], "affo"),
            ("Valuation & Returns", v["unlev_tot_cf"], py["unlev_cf_vec"], "unlev_cf_vec"),
            ("Valuation & Returns", v["lev_tot_cf"], py["lev_cf_vec"], "lev_cf_vec"),
        ]
        for sh, row_idx, py_arr, label in vec_checks:
            xl_arr = extract_q_vec(vals, sh, row_idx)
            max_diff = float(np.max(np.abs(xl_arr - py_arr)))
            self.assertLess(max_diff, tol, f"Vector parity mismatch on {label} ({ctx}): {max_diff:.3e}")

        # 3. Scalar & KPI parity (< 1e-8)
        scalar_checks = [
            (strip_ref_coord(p["nox_tpy"]), py["nox_tons_yr"], "nox_tons_yr"),
            (strip_ref_coord(p["nox_screen"]), py["nox_screen_tpy"], "nox_screen_tpy"),
            (strip_ref_coord(p["air_lead"]), py["air_lead_qtrs"], "air_lead_qtrs"),
            (strip_ref_coord(p["crit_lead"]), py["prentp_crit_lead_qtrs"], "prentp_crit_lead_qtrs"),
            (strip_ref_coord(s["eff_pue"]), py["eff_pue"], "eff_pue"),
            (strip_ref_coord(s["eff_propco_ltc"]), py["eff_propco_ltc"], "eff_propco_ltc"),
            (strip_ref_coord(u["active_tco_hr"]), py["active_tco_hr"], "active_tco_hr"),
            (strip_ref_coord(u["active_tco_mtok"]), py["active_tco_mtok"], "active_tco_mtok"),
            (strip_ref_coord(u["joules_per_tok"]), py["joules_per_tok"], "joules_per_tok"),
            (strip_ref_coord(v["unlev_npv"]), py["unlev_npv"], "unlev_npv"),
            (strip_ref_coord(v["unlev_moic"]), py["unlev_moic"], "unlev_moic"),
            (strip_ref_coord(v["lev_npv"]), py["lev_npv"], "lev_npv"),
            (strip_ref_coord(v["lev_moic"]), py["lev_moic"], "lev_moic"),
            (strip_ref_coord(v["lev_payback_yrs"]), py["lev_payback_yrs"], "lev_payback_yrs"),
            (strip_ref_coord(v["yield_on_cost"]), py["yield_on_cost"], "yield_on_cost"),
        ]
        self.assertEqual(vals[strip_ref_coord(p["nox_screen_result"])], py["nox_screen_result"], ctx)
        for label in ("unlev_irr", "lev_irr"):
            xl_irr = vals[strip_ref_coord(v[label])]
            py_irr = py[label]
            if py_irr is None:
                self.assertEqual(xl_irr, "N/A", f"Unavailable {label} ({ctx})")
            else:
                self.assertIsInstance(xl_irr, (int, float), f"Expected numeric {label} ({ctx})")
                self.assertLess(abs(float(xl_irr) - py_irr), tol, f"IRR parity mismatch on {label} ({ctx})")

        for cell_key, py_val, label in scalar_checks:
            if (
                py_val is None
                and py["advance_excess_m"] > 1e-8
                and label in ("lev_npv", "lev_moic", "unlev_npv", "unlev_moic", "lev_payback_yrs")
            ):
                self.assertEqual(vals[cell_key], "N/A", f"Unavailable {label} ({ctx})")
                continue
            xl_val = float(vals[cell_key])
            diff = abs(xl_val - float(py_val))
            self.assertLess(
                diff, tol, f"Scalar parity mismatch on {label} ({ctx}): xl={xl_val} py={py_val} diff={diff:.3e}"
            )

    def test_zero_demand_does_not_remove_powered_idle_load(self) -> None:
        """A valid zero input works even in an upside case, while equipment still draws power."""
        capacity = self.ref["cap"]
        revenue = self.ref["rev"]
        for deal, inputs, overrides, measure, python_key in (
            (1, {"E54": 0, "E57": 0}, {"committed_share": 0, "spot_base_util": 0}, "spot_rev", "spot_compute_rev_m"),
            (3, {"G72": 0}, {"inference_fleet_util": 0}, "token_rev", "token_api_rev_m"),
        ):
            with self.subTest(deal=deal):
                vals = self.compiled15.evaluate(
                    self.literals15
                    | {("Inputs", "C4"): deal, ("Inputs", "C5"): 2}
                    | {("Inputs", cell): value for cell, value in inputs.items()}
                )
                py = model_data.run_model(overrides | {"scenario_id": 2}, deal_id=deal)
                excel_billings = extract_q_vec(vals, "Revenue & RPO", revenue[measure])
                excel_power = extract_q_vec(vals, "Capacity & Power", capacity["metered_mwh"])
                np.testing.assert_allclose(excel_billings, 0, atol=1e-8)
                np.testing.assert_allclose(py[python_key], 0, atol=1e-8)
                self.assertGreater(float(excel_power.max()), 0)
                specs = self.ref["specs"]
                g1_mw = extract_q_vec(vals, "Capacity & Power", capacity["g1_tot_mw"])
                g2_mw = extract_q_vec(vals, "Capacity & Power", capacity["g2_tot_mw"])
                idle = (
                    0.25
                    * 2190
                    * (
                        g1_mw * vals[strip_ref_coord(specs["eff_pue"])]
                        + g2_mw * vals[strip_ref_coord(specs["eff_pue_g2"])]
                    )
                )
                np.testing.assert_allclose(excel_power, idle, atol=1e-8)
                np.testing.assert_allclose(excel_power, py["metered_mwh"], atol=1e-8)

                self.assertIsNone(py["active_tco_hr"])
                self.assertTrue(vals[("Summary", "B3")].endswith("No billable volume"))
                self.assertEqual(vals[("Summary", "B38")], "No billable volume in the active case")
                for address in ("E42", "E43", "E44", "E45", "E47", "E48", "G52"):
                    self.assertEqual(vals[("Summary", address)], "N/A", address)
                for address in ("C18", "I19", "I20", "I21", "I22", "I24", "I25"):
                    self.assertEqual(vals[("Unit Economics", address)], "N/A", address)
                self.assertGreater(vals[strip_ref_coord(self.ref["unit"]["active_fixed_slot_hr"])], 0)
                if deal == 3:
                    self.assertIsNone(py["active_tco_mtok"])
                    self.assertEqual(vals[("Summary", "I52")], "N/A")
                    self.assertEqual(vals[("Sensitivities", "C6")], "N/A")

    def test_half_megawatt_case_uses_its_own_unit_cost_capacity(self) -> None:
        """Keep small positive sites distinct from a zero-capacity case."""
        assumptions = self.ref["assump"]
        inputs = {
            ("Inputs", f"E{assumptions[f'phase{phase}_mw_row']}"): value
            for phase, value in enumerate((0.5, 0, 0), start=1)
        }
        small = self.compiled.evaluate(self.literals | inputs)
        self.assertGreater(small[("Unit Economics", "E9")], 0)
        self.assertLess(small[("Unit Economics", "E9")], 0.6)

    def test_payback_uses_the_first_quarter_after_the_last_deficit(self) -> None:
        """Include later reinvestment and preserve the never-recovered boundary."""
        sheet = "Valuation & Returns"
        val = self.ref["val"]
        payback = strip_ref_coord(val["lev_payback_yrs"])
        cumulative_cells = [(sheet, f"{q_col(q)}{val['cum_lev_cf']}") for q in range(1, 41)]
        synthetic = [0] * 2 + [-1] * 21 + [1] * 2 + [-1] + [1] * 2 + [-1] * 8 + [1] * 4
        flows = self.literals | dict(zip(cumulative_cells, synthetic, strict=True))
        formulas = {cell: formula for cell, formula in self.formulas.items() if cell not in cumulative_cells}
        revised = compile_workbook(formulas, set(self.wb.sheetnames)).evaluate(flows)
        self.assertEqual(revised[payback], 37 / 4)

        model = model_data.run_model({"commit_rate_override_hr": 3.75}, deal_id=1)
        active = self.compiled.evaluate(self.literals | {("Inputs", "E51"): 3.75})
        self.assertEqual(active[payback], model["lev_payback_yrs"])

    def test_styles_canonical_tabs_and_registry_contracts(self) -> None:
        self.assertEqual(FONT_FAMILY, "Arial")
        self.assertEqual(COLOR_LINK_GREEN, "006B3C")
        expected_11 = [
            "Inputs",
            "Chip & Cooling Specs",
            "Capacity & Power",
            "Pre-NTP & Queue Security",
            "CapEx & D&A",
            "Unit Economics",
            "OpEx & Leases",
            "Revenue & RPO",
            "Debt & Preferred",
            "Three Statements",
            "Valuation & Returns",
        ]
        self.assertEqual(self.wb.sheetnames, expected_11)
        self.assertEqual(len(self.compiled.topo_order), len(self.formulas))
        for f_str in self.formulas.values():
            self.assertLessEqual(len(f_str), 2048)

        # Verify Inputs C4/C5 + Cols E:I contract
        a = self.ref["assump"]
        self.assertEqual(self.reg.cell("inputs", "active_deal_id").coord, "C4")
        self.assertEqual(a["active_deal_id"], "'Inputs'!$K$6")
        self.assertEqual(a["active_deal_id_row"], 4)
        self.assertEqual(self.reg.cell("inputs", "scenario_id").coord, "C5")
        self.assertEqual(a["scenario_id"], "'Inputs'!$K$7")
        self.assertEqual(a["scenario_id_row"], 5)
        self.assertEqual(a["deal_header_row"], 6)
        self.assertIn("commit_rate_override_hr", a)
        self.assertIn("eff_g1_commit_rate_hr", a)
        self.assertIn("eff_g2_commit_rate_hr", a)
        self.assertIn("w45_trim_flag", self.ref["specs"])
        self.assertIn("slab_rating_knm2", self.ref["specs"])
        self.assertIn("floor_load_knm2", self.ref["specs"])
        self.assertIn("ex_pwr_rev", self.ref["rev"])
        self.assertIn("cfo_lease_adj", self.ref["opex"])
        self.assertIn("joules_per_tok", self.ref["unit"])

        # Zero unlocked cells overlap any formula cell
        for sname in self.wb.sheetnames:
            for coord in self.reg.entry_cells(sname):
                self.assertNotIn((sname, coord), self.formulas, f"Unlocked cell {sname}!{coord} contains formula")

    def test_all_20_deal_x_stress_combinations_parity_and_bs(self) -> None:
        for deal in DEAL_PRESETS:
            for scen_id in (1, 2, 3, 4):
                mut = dict(self.literals)
                mut[("Inputs", "C4")] = deal.deal_id
                mut[("Inputs", "C5")] = scen_id
                vals = self.compiled.evaluate(mut)
                py = model_data.run_model({"scenario_id": scen_id}, deal_id=deal.deal_id)
                self._assert_full_parity(vals, py, tol=1e-8, ctx=f"Deal={deal.deal_id},Scen={scen_id}")

    def test_all_144_chip_x_cooling_x_mode_combinations_parity(self) -> None:
        a = self.ref["assump"]
        r_mode = a["operating_mode_row"]
        r_chip = a["primary_chip_id_row"]
        r_cool = a["cooling_tier_id_row"]

        for mode in (1, 2, 3, 4):
            for chip_id in range(1, 10):
                for cool_id in range(1, 5):
                    mut = dict(self.literals)
                    mut[("Inputs", "C4")] = 1
                    mut[("Inputs", "C5")] = 1
                    mut[("Inputs", f"E{r_mode}")] = mode
                    mut[("Inputs", f"E{r_chip}")] = chip_id
                    mut[("Inputs", f"E{r_cool}")] = cool_id
                    vals = self.compiled.evaluate(mut)
                    py = model_data.run_model(
                        {"operating_mode": mode, "primary_chip_id": chip_id, "cooling_tier_id": cool_id}
                    )
                    self._assert_full_parity(vals, py, tol=1e-8, ctx=f"Mode={mode},Chip={chip_id},Cool={cool_id}")

    def test_ec01_annual_and_10yr_ratio_of_sums_rollups(self) -> None:
        vals = self.compiled.evaluate(self.literals)
        f = self.ref["fin"]
        d = self.ref["debt"]
        c = self.ref["cap"]

        # FY1 (Col E) has Q1..Q2 = $0 revenue and Q3..Q4 active; ratio must equal FY1_GP / FY1_Rev (~89%), never ~44.5%
        fy1_rev = float(vals[("Three Statements", f"E{f['rev']}")])
        fy1_gp = float(vals[("Three Statements", f"E{f['gaap_gp']}")])
        fy1_gm = float(vals[("Three Statements", f"E{f['gaap_gm_pct']}")])
        self.assertGreater(fy1_gm, 0.80)
        self.assertAlmostEqual(fy1_gm, fy1_gp / fy1_rev, places=11)

        # 10-Yr (Col D) Burdened GM% & EBITDA%
        d_rev = float(vals[("Three Statements", f"D{f['rev']}")])
        self.assertAlmostEqual(
            float(vals[("Three Statements", f"D{f['burd_gm_pct']}")]),
            float(vals[("Three Statements", f"D{f['burd_gp']}")]) / d_rev,
            places=11,
        )
        self.assertAlmostEqual(
            float(vals[("Three Statements", f"D{f['ebitda_pct']}")]),
            float(vals[("Three Statements", f"D{f['adj_ebitda']}")]) / d_rev,
            places=11,
        )

        # FY1 and 10-Yr DSCR
        fy1_cfads = float(vals[("Debt & Preferred", f"E{d['cfads']}")])
        fy1_ds = float(vals[("Debt & Preferred", f"E{d['tot_debt_svc']}")])
        self.assertAlmostEqual(float(vals[("Debt & Preferred", f"E{d['dscr']}")]), fy1_cfads / fy1_ds, places=11)
        self.assertAlmostEqual(
            float(vals[("Debt & Preferred", f"D{d['dscr']}")]),
            float(vals[("Debt & Preferred", f"D{d['cfads']}")])
            / float(vals[("Debt & Preferred", f"D{d['tot_debt_svc']}")]),
            places=11,
        )

        # FY1 Blended Utilization weighted by active MW (not diluted by Q1..Q2 0 MW quarters)
        fy1_util = float(vals[("Capacity & Power", f"E{c['blended_util']}")])
        q3_util = float(vals[("Capacity & Power", f"{q_col(3)}{c['blended_util']}")])
        self.assertAlmostEqual(fy1_util, q3_util, places=11)

    def test_ec02_ec03_q1_immediate_rfs_and_long_contract_exhaustion(self) -> None:
        a = self.ref["assump"]
        rv = self.ref["rev"]

        # 1. Immediate Q1 RFS (Phase 1 = Q1, Phase 2 = Q2) conserves RPO and Prepayments identically
        mut_q1 = dict(self.literals)
        mut_q1[("Inputs", f"E{a['phase1_rfs_q_row']}")] = 1
        mut_q1[("Inputs", f"E{a['phase2_rfs_q_row']}")] = 2
        vals_q1 = self.compiled.evaluate(mut_q1)
        py_q1 = model_data.run_model({"phase1_rfs_q": 1, "phase2_rfs_q": 2})
        self._assert_full_parity(vals_q1, py_q1, tol=1e-8, ctx="Immediate Q1+Q2 RFS")

        rpo_cons = abs(
            float(vals_q1[("Revenue & RPO", f"D{rv['rpo_book']}")])
            + float(vals_q1[("Revenue & RPO", f"D{rv['rpo_rec']}")])
            - float(vals_q1[("Revenue & RPO", f"{q_col(40)}{rv['rpo_end']}")])
        )
        def_cons = abs(
            float(vals_q1[("Revenue & RPO", f"D{rv['prepay_in']}")])
            - float(vals_q1[("Revenue & RPO", f"D{rv['prepay_amort']}")])
            - float(vals_q1[("Revenue & RPO", f"{q_col(40)}{rv['def_end']}")])
        )
        self.assertLess(rpo_cons, 1e-8)
        self.assertLess(def_cons, 1e-8)

        # 2. 28-quarter (7-yr) contract with refresh=0 expires at Q35 -> Q36..Q40 RPO & DefRev must equal $0.00M
        mut_28 = dict(self.literals)
        mut_28[("Inputs", f"E{a['contract_term_qtrs_row']}")] = 28
        mut_28[("Inputs", f"E{a['enable_yr6_refresh_row']}")] = 0
        vals_28 = self.compiled.evaluate(mut_28)
        py_28 = model_data.run_model({"contract_term_qtrs": 28, "enable_yr6_refresh": 0})
        self._assert_full_parity(vals_28, py_28, tol=1e-8, ctx="28-qtr contract exhaustion")
        for q in range(36, 41):
            self.assertLess(abs(float(vals_28[("Revenue & RPO", f"{q_col(q)}{rv['def_end']}")])), 1e-9)
            self.assertLess(abs(float(vals_28[("Revenue & RPO", f"{q_col(q)}{rv['rpo_end']}")])), 1e-9)

    def test_ec05_propco_4way_debt_sizing_binds_on_debt_yield_and_dscr(self) -> None:
        a = self.ref["assump"]
        s = self.ref["specs"]
        ltc_key = strip_ref_coord(s["eff_propco_ltc"])

        # Base Deal 4 (Mode 4 PropCo) sizes to 65% LTC
        mut_base = dict(self.literals)
        mut_base[("Inputs", "C4")] = 4
        v_base = self.compiled.evaluate(mut_base)
        self.assertAlmostEqual(float(v_base[ltc_key]), 0.65, places=6)

        # Raising propco_min_debt_yield to 24% actively sizes down PropCo LTC below 60%
        mut_dy = dict(mut_base)
        mut_dy[("Inputs", f"H{a['propco_min_debt_yield_row']}")] = 0.24
        v_dy = self.compiled.evaluate(mut_dy)
        py_dy = model_data.run_model({"propco_min_debt_yield": 0.24}, deal_id=4)
        self.assertLess(float(v_dy[ltc_key]), 0.60)
        self._assert_full_parity(v_dy, py_dy, tol=1e-8, ctx="Debt Yield binding")

        # Raising propco_min_dscr_cov to 1.85x actively sizes down PropCo LTC below 65%
        mut_dscr = dict(mut_base)
        mut_dscr[("Inputs", f"H{a['propco_min_dscr_cov_row']}")] = 1.85
        v_dscr = self.compiled.evaluate(mut_dscr)
        py_dscr = model_data.run_model({"propco_min_dscr_cov": 1.85}, deal_id=4)
        self.assertLess(float(v_dscr[ltc_key]), 0.62)
        self._assert_full_parity(v_dscr, py_dscr, tol=1e-8, ctx="DSCR binding")

    def test_integrated_property_debt_charges_powered_idle_load(self) -> None:
        """Size the live campus and its accelerator benchmark with the metered power floor."""
        inputs, specs, unit = (self.ref[key] for key in ("assump", "specs", "unit"))
        cases = (
            (1, {"committed_share": 0, "spot_base_util": 0.08}, 0.2237830211),
            (3, {"inference_fleet_util": 0.05}, 0.2576292942),
        )
        for deal, utilization, expected in cases:
            with self.subTest(deal=deal):
                overrides = utilization | {"ddtl_advance_rate": 0, "propco_min_dscr_cov": 2.50}
                column = get_column_letter(deal + 4)
                edits = {("Inputs", f"{column}{inputs[f'{key}_row']}"): value for key, value in overrides.items()}
                values = self.compiled.evaluate(self.literals | {("Inputs", "C4"): deal} | edits)
                actual = values[strip_ref_coord(specs["eff_propco_ltc"])]
                self.assertAlmostEqual(actual, expected, places=9)
                self.assertAlmostEqual(values[strip_ref_coord(unit["active_propco_ltc"])], actual, places=10)
                self.assertAlmostEqual(
                    model_data.run_model(overrides, deal_id=deal)["eff_propco_ltc"], actual, places=10
                )

    def test_standalone_property_debt_uses_its_own_cash_flows_and_caps(self) -> None:
        """Price standalone property debt without GPU borrowing or operating revenue."""
        inputs, specs = (self.ref[key] for key in ("assump", "specs"))
        result_key = strip_ref_coord(specs["eff_propco_ltc"])
        base = {
            "propco_underwriting_basis": 2,
            "propco_underwriting_rent_kw_mo": 150,
            "propco_underwriting_owner_cost_m_mw_yr": 0.20,
            "propco_underwriting_reserve_m_mw_yr": 0.20,
        }

        def evaluate(overrides: dict[str, Any]) -> dict[tuple[str, str], Any]:
            """Calculate a standalone self-build case from the live Inputs cells."""
            edits = {("Inputs", f"E{inputs[f'{key}_row']}"): value for key, value in (base | overrides).items()}
            return self.compiled.evaluate(self.literals | edits)

        result = evaluate({})
        self.assertAlmostEqual(result[strip_ref_coord(specs["standalone_propco_noi_mw"])], 1.6)
        self.assertAlmostEqual(result[strip_ref_coord(specs["standalone_propco_cfads_mw"])], 1.4)
        self.assertEqual(result[result_key], evaluate({"ddtl_advance_rate": 0})[result_key])
        for cap, overrides in (
            ("propco_ltc_cap", {"propco_max_ltc": 0.50}),
            ("propco_equity_cap", {"propco_max_ltc": 0.90, "pref_share_of_fac": 0.50}),
            ("propco_dy_cap", {"propco_min_debt_yield": 0.30}),
            ("propco_dscr_cap", {"propco_underwriting_reserve_m_mw_yr": 0.80}),
        ):
            with self.subTest(cap=cap):
                result = evaluate(overrides)
                self.assertAlmostEqual(result[result_key], result[strip_ref_coord(specs[cap])])
                self.assertLess(result[result_key], 0.65)
                self._assert_full_parity(result, model_data.run_model(base | overrides), ctx=cap)

    def test_ec07_causal_invariance_and_single_tranche_idc_cutoff(self) -> None:
        a = self.ref["assump"]
        f = self.ref["fin"]
        d = self.ref["debt"]

        # 1. Toggling enable_yr6_refresh (1 <-> 0) has exact 0.0 delta across Q1..Q20 (even when H200 -> Rubin in Tier 1!)
        for chip1_id, cool_id in ((4, 4), (1, 1), (4, 3)):
            mut_on = dict(self.literals)
            mut_on[("Inputs", f"E{a['primary_chip_id_row']}")] = chip1_id
            mut_on[("Inputs", f"E{a['refresh_chip_id_row']}")] = 5
            mut_on[("Inputs", f"E{a['cooling_tier_id_row']}")] = cool_id
            mut_on[("Inputs", f"E{a['enable_yr6_refresh_row']}")] = 1

            mut_off = dict(mut_on)
            mut_off[("Inputs", f"E{a['enable_yr6_refresh_row']}")] = 0

            v_on = self.compiled.evaluate(mut_on)
            v_off = self.compiled.evaluate(mut_off)
            for q in range(1, 21):
                for r_chk in (f["gaap_gp"], f["net_inc"], f["cfo"], f["tot_assets"]):
                    delta = abs(
                        float(v_on[("Three Statements", f"{q_col(q)}{r_chk}")])
                        - float(v_off[("Three Statements", f"{q_col(q)}{r_chk}")])
                    )
                    self.assertLess(
                        delta, 1e-12, f"Causal leak at Q{q} row {r_chk} for chip1={chip1_id}, cool={cool_id}"
                    )

        # 2. Single-tranche campus (phase2_mw = phase3_mw = 0, phase1_rfs_q = 3) stops IDC at Q3
        mut_1p = dict(self.literals)
        mut_1p[("Inputs", f"E{a['phase2_mw_row']}")] = 0.0
        mut_1p[("Inputs", f"E{a['phase3_mw_row']}")] = 0.0
        v_1p = self.compiled.evaluate(mut_1p)
        py_1p = model_data.run_model({"phase2_mw": 0.0, "phase3_mw": 0.0})
        self._assert_full_parity(v_1p, py_1p, tol=1e-8, ctx="Single-phase IDC")
        for q in range(3, 41):
            self.assertEqual(float(v_1p[("Debt & Preferred", f"{q_col(q)}{d['cap_idc']}")]), 0.0)

    def test_inactive_phase_dates_leave_financing_and_coverage_unchanged(self) -> None:
        """Unused dates cannot extend construction, contract coverage, or collateral timing."""
        a = self.ref15["assump"]
        active = {"phase1_mw": 25, "phase1_rfs_q": 2, "phase2_mw": 0, "phase3_mw": 0}

        def evaluate(unused_date: int) -> tuple[dict[tuple[str, str], Any], dict[str, Any]]:
            """Apply the same user input values to the workbook and reference model."""
            overrides = {**active, "phase2_rfs_q": unused_date, "phase3_rfs_q": unused_date}
            literals = self.literals15 | {("Inputs", f"E{a[f'{key}_row']}"): value for key, value in overrides.items()}
            return self.compiled15.evaluate(literals), model_data.run_model(overrides, deal_id=1)

        early, py_early = evaluate(2)
        late, py_late = evaluate(32)
        for namespace, sheet, keys in (
            ("cap", "Capacity & Power", ("active_it_mw",)),
            ("debt", "Debt & Preferred", ("prop_repay", "pref_pik", "pref_cash_div")),
            ("fin", "Three Statements", ("eq_dist",)),
            ("prentp", "Pre-NTP & Queue Security", ("gross_sec", "restr_cash_end")),
            ("rev", "Revenue & RPO", ("rpo_end", "def_end")),
        ):
            for key in keys:
                with self.subTest(series=key):
                    row = self.ref15[namespace][key]
                    np.testing.assert_array_equal(extract_q_vec(early, sheet, row), extract_q_vec(late, sheet, row))
        for key in (
            "propco_debt_repay",
            "pref_pik",
            "pref_cash_div",
            "common_cash_dist",
            "gross_utility_sec_m",
            "rpo_end",
        ):
            with self.subTest(reference=key):
                np.testing.assert_array_equal(py_early[key], py_late[key])
        self.assertEqual(early[("Valuation & Returns", "D22")], late[("Valuation & Returns", "D22")])
        self.assertEqual(py_early["lev_irr"], py_late["lev_irr"])
        self.assertEqual(late[("Checks", "D18")], "PASS")
        self.assertGreater(float(py_late["propco_debt_repay"][2]), 0)
        self.assertGreater(float(py_late["pref_cash_div"][2]), 0)
        self.assertEqual(float(py_late["pref_pik"][2]), 0)

    def test_active_phase_timeline_handles_empty_and_horizon_boundary(self) -> None:
        """An empty campus fails its audit and Q40 remains an active scheduled phase."""
        a = self.ref15["assump"]
        empty = self.literals15 | {("Inputs", f"E{a[f'phase{i}_mw_row']}"): 0 for i in range(1, 4)}
        end = empty | {
            ("Inputs", "C5"): 4,
            ("Inputs", f"E{a['phase2_mw_row']}"): 25,
            ("Inputs", f"E{a['phase2_rfs_q_row']}"): 32,
            ("Inputs", f"H{a['scen_delay_qtrs_row']}"): 8,
        }
        active_date = strip_ref_coord(a["last_active_rfs_q"])
        empty_result = self.compiled15.evaluate(empty)
        self.assertEqual(empty_result[active_date], 0)
        self.assertEqual(empty_result[("Checks", "D18")], "AUDIT FAIL")
        result = self.compiled15.evaluate(end)
        self.assertEqual(result[active_date], 40)
        capacity_row = self.ref15["cap"]["active_it_mw"]
        self.assertEqual(result[("Capacity & Power", f"{q_col(39)}{capacity_row}")], 0)
        self.assertEqual(result[("Capacity & Power", f"{q_col(40)}{capacity_row}")], 25)

    def test_ec08_escalated_asc842_lease_stays_positive_at_q38_and_zeros_at_expiry(self) -> None:
        a = self.ref["assump"]
        o = self.ref["opex"]

        # Deal 2 (40-qtr leases starting Q2, Q4, Q7): Q38 still has active lease liability > $50M
        mut_d2 = dict(self.literals)
        mut_d2[("Inputs", "C4")] = 2
        v_d2 = self.compiled.evaluate(mut_d2)
        self.assertGreater(float(v_d2[("OpEx & Leases", f"{q_col(38)}{o['lease_liab_end']}")]), 50.0)

        # Shortening lease term to 28 qtrs (last tranche starts Q7 -> expires end of Q34): Q34..Q40 liab & ROU == 0.0
        mut_28 = dict(mut_d2)
        mut_28[("Inputs", f"F{a['colo_lease_term_qtrs_row']}")] = 28
        v_28 = self.compiled.evaluate(mut_28)
        py_28 = model_data.run_model({"colo_lease_term_qtrs": 28}, deal_id=2)
        self._assert_full_parity(v_28, py_28, tol=1e-8, ctx="ASC 842 28-qtr expiry")
        self.assertGreater(float(v_28[("OpEx & Leases", f"{q_col(33)}{o['lease_liab_end']}")]), 1.0)
        for q in range(34, 41):
            self.assertLess(abs(float(v_28[("OpEx & Leases", f"{q_col(q)}{o['lease_liab_end']}")])), 1e-9)
            self.assertLess(abs(float(v_28[("OpEx & Leases", f"{q_col(q)}{o['rou_end']}")])), 1e-9)

    def test_ec09_physics_w45_slab_cdus_unit_econ_and_pareto_invariants(self) -> None:
        a = self.ref["assump"]
        s = self.ref["specs"]
        u = self.ref["unit"]
        c = self.ref["cap"]

        # 1. HELIOS_MI455X exact 1.25x ORW width (750 / 600 mm)
        helios = model_data.get_chip(7)
        self.assertAlmostEqual(helios.width_mult, 1.25, places=12)
        self.assertAlmostEqual(PHYSICS.orw_rack_width_mm / PHYSICS.standard_rack_width_mm, 1.25, places=12)

        # 2. ASHRAE W45 43C inlet gate & air-loop PUE guard
        pue_coord = strip_ref_coord(s["eff_pue"])
        w45_coord = strip_ref_coord(s["w45_trim_flag"])

        # GB200 (40C max inlet) on Tier 4 gets +0.06 trim chiller -> PUE 1.20
        mut_gb200 = dict(self.literals)
        mut_gb200[("Inputs", f"E{a['primary_chip_id_row']}")] = 3
        v_gb200 = self.compiled.evaluate(mut_gb200)
        self.assertEqual(int(v_gb200[w45_coord]), 1)
        self.assertAlmostEqual(float(v_gb200[pue_coord]), 1.20, places=9)

        # H200 Air (liquid_heat_share == 0) on Tier 4 gets 1.34 air loop PUE, on Tier 1 gets 1.38
        mut_h200_t4 = dict(self.literals)
        mut_h200_t4[("Inputs", f"E{a['primary_chip_id_row']}")] = 1
        v_h200_t4 = self.compiled.evaluate(mut_h200_t4)
        self.assertAlmostEqual(float(v_h200_t4[pue_coord]), 1.34, places=9)

        mut_h200_t1 = dict(mut_h200_t4)
        mut_h200_t1[("Inputs", f"E{a['cooling_tier_id_row']}")] = 1
        v_h200_t1 = self.compiled.evaluate(mut_h200_t1)
        self.assertAlmostEqual(float(v_h200_t1[pue_coord]), 1.38, places=9)

        # 3. Dual kg & kN/m2 refresh-gated slab check + non-zero CDUs on Tier-1 auto-retrofit
        slab_coord = strip_ref_coord(s["slab_upg_m_mw"])
        # B200_MOD in Tier 1 has 1050 kg <= 1100 kg BUT 13.8 kN/m2 > 12.0 kN/m2 -> triggers $0.18M/MW via kN/m2!
        mut_b200_t1 = dict(self.literals)
        mut_b200_t1[("Inputs", f"E{a['primary_chip_id_row']}")] = 2
        mut_b200_t1[("Inputs", f"E{a['cooling_tier_id_row']}")] = 1
        mut_b200_t1[("Inputs", f"E{a['enable_yr6_refresh_row']}")] = 0
        v_b200_t1 = self.compiled.evaluate(mut_b200_t1)
        self.assertAlmostEqual(float(v_b200_t1[slab_coord]), 0.18, places=9)

        # H200 -> Rubin in Tier 1 with refresh=0 gives 0.0 slab upgrade (invariant to refresh_chip_id)
        mut_h200_no_ref = dict(mut_h200_t1)
        mut_h200_no_ref[("Inputs", f"E{a['enable_yr6_refresh_row']}")] = 0
        mut_h200_no_ref[("Inputs", f"E{a['refresh_chip_id_row']}")] = 5
        v_h200_no_ref = self.compiled.evaluate(mut_h200_no_ref)
        self.assertAlmostEqual(float(v_h200_no_ref[slab_coord]), 0.0, places=9)

        # Deal 5 (GB300 in Tier 1 Air auto-retrofit) deploys non-zero CDUs (80 CDUs at 100 MW)
        mut_d5 = dict(self.literals)
        mut_d5[("Inputs", "C4")] = 5
        v_d5 = self.compiled.evaluate(mut_d5)
        self.assertGreater(float(v_d5[("Capacity & Power", f"{q_col(12)}{c['cdus']}")]), 0.0)

        # 4. Mode 2 has 0 facility debt interest; Joules/Token identity & 4-regime Pareto SLA ordering
        vals_base = self.compiled.evaluate(self.literals)
        j_tok = float(vals_base[strip_ref_coord(u["joules_per_tok"])])
        pwr_mwh = float(vals_base[strip_ref_coord(a["blended_base_mwh"])]) + float(
            vals_base[strip_ref_coord(a["water_chem_mwh"])]
        )
        expected_pwr_mtok = j_tok * 1e6 / 3.6e9 * pwr_mwh
        actual_pwr_mtok = float(vals_base[strip_ref_coord(u["active_pwr_mtok"])])
        self.assertAlmostEqual(actual_pwr_mtok, expected_pwr_mtok, places=10)

        # Mode 2 with ddtl_advance_rate = 0 must have $0.00/hr allocated debt interest on Unit Economics
        mut_m2_zero_ddtl = dict(self.literals)
        mut_m2_zero_ddtl[("Inputs", "C4")] = 2
        mut_m2_zero_ddtl[("Inputs", f"F{a['ddtl_advance_rate_row']}")] = 0.0
        v_m2_z = self.compiled.evaluate(mut_m2_zero_ddtl)
        self.assertLess(abs(float(v_m2_z[strip_ref_coord(u["active_int_hr"])])), 1e-12)

        # Strict Pareto SLA ordering across all 9 SKUs: Batch(4) > Chat(1) > Reason(2) > Agentic(3) TPS & inverse TCO
        p_start = int(u["pareto_start_r"])
        p_end = int(u["pareto_end_r"])
        for pr in range(p_start, p_end + 1):
            tps_chat = float(vals_base[("Unit Economics", f"C{pr}")])
            tps_reason = float(vals_base[("Unit Economics", f"D{pr}")])
            tps_agent = float(vals_base[("Unit Economics", f"E{pr}")])
            tps_batch = float(vals_base[("Unit Economics", f"F{pr}")])
            self.assertTrue(tps_batch > tps_chat > tps_reason > tps_agent > 0.0)

            tco_chat = float(vals_base[("Unit Economics", f"G{pr}")])
            tco_reason = float(vals_base[("Unit Economics", f"H{pr}")])
            tco_agent = float(vals_base[("Unit Economics", f"I{pr}")])
            tco_batch = float(vals_base[("Unit Economics", f"J{pr}")])
            self.assertTrue(0.0 < tco_batch < tco_chat < tco_reason < tco_agent)

    def test_ec10_mode4_nnn_tariff_neutrality_cdus_exit_defrev_and_payback_guard(self) -> None:
        a = self.ref["assump"]
        c = self.ref["cap"]
        f = self.ref["fin"]
        v = self.ref["val"]

        # 1. Mode 4 (Deal 4, 100% NNN pass-through) Site NOI, Adj EBITDA, AFFO & YoC invariant to grid tariff swings
        mut_lo = dict(self.literals)
        mut_hi = dict(self.literals)
        mut_lo[("Inputs", "C4")] = mut_hi[("Inputs", "C4")] = 4
        mut_lo[("Inputs", f"H{a['grid_power_mwh_row']}")] = 35.0
        mut_hi[("Inputs", f"H{a['grid_power_mwh_row']}")] = 145.0
        v_lo = self.compiled.evaluate(mut_lo)
        v_hi = self.compiled.evaluate(mut_hi)

        self.assertGreater(float(v_lo[("Capacity & Power", f"{q_col(12)}{c['cdus']}")]), 0.0)
        for row_k in (f["site_noi"], f["adj_ebitda"], f["affo"]):
            self.assertLess(
                abs(float(v_lo[("Three Statements", f"D{row_k}")]) - float(v_hi[("Three Statements", f"D{row_k}")])),
                1e-9,
            )
        self.assertLess(
            abs(float(v_lo[strip_ref_coord(v["yield_on_cost"])]) - float(v_hi[strip_ref_coord(v["yield_on_cost"])])),
            1e-11,
        )

        # 2. Unearned Q40 Deferred Revenue deducted in net_exit_eq under Terminal Method 1 (e.g. 28-qtr refresh contract)
        mut_def_q40 = dict(self.literals)
        mut_def_q40[("Inputs", f"E{a['contract_term_qtrs_row']}")] = 25  # Refresh at Q28..Q33 -> unearned DefRev at Q40
        v_dq40 = self.compiled.evaluate(mut_def_q40)
        py_dq40 = model_data.run_model({"contract_term_qtrs": 25})
        self.assertGreater(float(py_dq40["def_rev_end"][39]), 10.0)
        self._assert_full_parity(v_dq40, py_dq40, tol=1e-8, ctx="Exit Q40 unearned DefRev deduction")

        # 3. Never-payback deal returns bounded 99.9 sentinel rather than false 10.00 yrs
        mut_npb = dict(self.literals)
        mut_npb[("Inputs", f"E{a['commit_rate_override_hr_row']}")] = 0.25
        mut_npb[("Inputs", f"E{a['exit_ebitda_mult_row']}")] = 0.5
        v_npb = self.compiled.evaluate(mut_npb)
        self.assertEqual(v_npb[strip_ref_coord(v["lev_payback_yrs"])], "N/A")
        # Lower advances make the low-price case financeable without guaranteeing payback.
        mut_npb[("Inputs", f"E{a['customer_prepay_pct_row']}")] = 0
        v_npb = self.compiled.evaluate(mut_npb)
        py_npb = model_data.run_model(
            {"commit_rate_override_hr": 0.25, "exit_ebitda_mult": 0.5, "customer_prepay_pct": 0}
        )
        self.assertAlmostEqual(float(v_npb[strip_ref_coord(v["lev_payback_yrs"])]), 99.9, places=9)
        self._assert_full_parity(v_npb, py_npb, tol=1e-8, ctx="Bounded >10y payback guard")

    def test_domain_p0_01_coterminous_single_phase_rfs_it_depreciation_parity(self) -> None:
        a = self.ref15["assump"]
        for rq in (3, 1):
            for ref_on in (0, 1):
                ov = {
                    "phase1_mw": 100.0,
                    "phase2_mw": 0.0,
                    "phase3_mw": 0.0,
                    "phase1_rfs_q": rq,
                    "phase2_rfs_q": rq,
                    "phase3_rfs_q": rq,
                    "enable_yr6_refresh": ref_on,
                }
                mut = dict(self.literals15)
                for k, val in ov.items():
                    mut[("Inputs", f"E{a[f'{k}_row']}")] = val
                vals = self.compiled15.evaluate(mut)
                py = model_data.run_model(ov, deal_id=1)

                # Verify Gen-1 GPU Book D&A sums to 1.0x (never 3.0x) of initial IT CapEx over 20 quarters
                g1_capex = float(np.sum(py["it_g1_gaap_add"]))
                g1_da_20q = float(np.sum(py["it_book_da"][rq - 1 : rq - 1 + 20]))
                self.assertGreater(g1_capex, 100.0)
                self.assertAlmostEqual(g1_da_20q, g1_capex, places=6)
                self.assertEqual(vals[("Checks", "D18")], "PASS")
                self._assert_full_parity(
                    vals,
                    py,
                    tol=1e-8,
                    ctx=f"Co-terminous single-phase RFS Q{rq} (refresh={ref_on})",
                )

    def test_gpu_loan_matures_inside_contract_and_nets_remaining_debt_at_exit(self) -> None:
        """Reconcile both engines to a cohort-level cash-flow oracle across maturities."""
        a, d = self.ref15["assump"], self.ref15["debt"]
        x, s = self.ref15["capex"], self.ref15["specs"]
        f, v, rv = self.ref15["fin"], self.ref15["val"], self.ref15["rev"]
        single = {"phase1_mw": 25.0, "phase2_mw": 0.0, "phase3_mw": 0.0, "enable_yr6_refresh": 0}
        cases = (
            ("single quarter", 1, {**single, "phase1_rfs_q": 2, "contract_term_qtrs": 1}, (2,), 0),
            ("one quarter in leased mode", 2, {**single, "phase1_rfs_q": 2, "contract_term_qtrs": 1}, (2,), 0),
            ("eight quarters", 1, {"enable_yr6_refresh": 0, "contract_term_qtrs": 8}, (3, 5, 8), 7),
            (
                "overlap",
                2,
                {**single, "phase2_mw": 50.0, "phase1_rfs_q": 2, "phase2_rfs_q": 6, "contract_term_qtrs": 8},
                (2, 6),
                7,
            ),
            ("standard term", 1, {**single, "phase1_rfs_q": 1, "contract_term_qtrs": 20}, (1,), 16),
            (
                "refresh at exit",
                1,
                {**single, "phase1_rfs_q": 32, "contract_term_qtrs": 8, "enable_yr6_refresh": 1},
                (32, 40),
                7,
            ),
            ("token-factory hardware financing", 3, {**single, "phase1_rfs_q": 2, "contract_term_qtrs": 1}, (2,), 1),
        )
        for label, deal_id, overrides, starts, payments in cases:
            with self.subTest(case=label):
                override_inputs = {**overrides, "ddtl_amort_qtrs": 16}
                selected = model_data.resolve_inputs(override_inputs, deal_id)
                deal_col = get_column_letter(4 + deal_id)
                inputs = {("Inputs", f"{deal_col}{a[f'{key}_row']}"): value for key, value in override_inputs.items()}
                vals = self.compiled15.evaluate(self.literals15 | {("Inputs", "C4"): deal_id} | inputs)
                py = model_data.run_model(override_inputs, deal_id)
                self._assert_full_parity(vals, py, tol=1e-8, ctx=label)
                self.assertEqual(vals[strip_ref_coord(s["eff_ddtl_amort_q"])], payments)

                def value(sheet: str, row: int, quarter: int) -> float:
                    """Read a quarterly result from the compiled workbook."""
                    return float(vals[(sheet, f"{q_col(quarter)}{row}")])

                advance = Fraction(str(selected["ddtl_advance_rate"]))
                if deal_id != 3:
                    advance *= 1 - Fraction(str(selected["committed_share"])) * Fraction(
                        str(selected["customer_prepay_pct"])
                    )
                cohort_draws = {
                    start: Fraction(str(value("CapEx & D&A", x["tot_it_add"], start))) * advance for start in starts
                }
                self.assertTrue(all(amount > 0 for amount in cohort_draws.values()))
                prior = Fraction(0)
                for quarter in range(1, 41):
                    draw = cohort_draws.get(quarter, 0) if payments else 0
                    principal = sum(
                        amount / payments for start, amount in cohort_draws.items() if 1 <= quarter - start <= payments
                    )
                    closing = prior + draw - principal
                    interest = float(prior) * (selected["base_sofr"] + selected["ddtl_spread_bps"] / 10000) / 4
                    for key, expected in (
                        ("ddtl_beg", prior),
                        ("ddtl_draw", draw),
                        ("ddtl_repay", principal),
                        ("ddtl_end", closing),
                        ("ddtl_cash_int", interest),
                    ):
                        self.assertAlmostEqual(value("Debt & Preferred", d[key], quarter), float(expected), places=8)
                    total_draw = value("Debt & Preferred", d["prop_draw"], quarter) + float(draw)
                    self.assertAlmostEqual(
                        value("Debt & Preferred", d["fees_paid"], quarter),
                        total_draw * selected["debt_upfront_fee_pct"],
                        places=8,
                    )
                    prior = closing

                if label == "refresh at exit":
                    self.assertGreater(prior, 0)
                    debt = value("Debt & Preferred", d["prop_end"], 40) + float(prior)
                    self.assertAlmostEqual(value("Debt & Preferred", d["tot_debt_end"], 40), debt, places=8)
                    preferred_draws = float(vals[("Debt & Preferred", f"D{d['pref_draw']}")])
                    unpaid = value("Three Statements", f["bs_capex_ap"], 40)
                    self.assertAlmostEqual(
                        unpaid, value("CapEx & D&A", x["tot_it_add"], 40) * selected["unpaid_capex_ap_pct"]
                    )
                    base_exit = (
                        value("Valuation & Returns", v["term_ev_row"], 40)
                        + value("Three Statements", f["bs_cash"], 40)
                        + value("Three Statements", f["bs_restr_cash"], 40)
                        - value("Three Statements", f["bs_aro_liab"], 40)
                        - unpaid
                        - value("Revenue & RPO", rv["def_end"], 40)
                        - max(
                            value("Debt & Preferred", d["pref_end"], 40),
                            preferred_draws * selected["pref_moic_floor"],
                        )
                    )
                    self.assertGreater(base_exit, debt)
                    self.assertAlmostEqual(
                        value("Valuation & Returns", v["lev_exit_eq"], 40), base_exit - debt, places=8
                    )
                if 0 < payments < 16:
                    self.assertTrue(
                        any(
                            f"{payments}Q of 16Q" in str(result)
                            for (sheet, _), result in vals.items()
                            if sheet == "Summary"
                        )
                    )
                if payments == 0:
                    status = "No GPU loan for 1Q term"
                    self.assertEqual(vals[("Debt & Preferred", f"C{d['ddtl_draw']}")], status)
                    self.assertIn(status, [result for (sheet, _), result in vals.items() if sheet == "Summary"])
                    without_gpu_advance = self.compiled15.evaluate(
                        self.literals15
                        | inputs
                        | {("Inputs", "C4"): deal_id, ("Inputs", f"{deal_col}{a['ddtl_advance_rate_row']}"): 0.0}
                    )
                    sizing = strip_ref_coord(s["eff_propco_ltc"])
                    self.assertEqual(vals[sizing], without_gpu_advance[sizing])
                    if deal_id == 2:
                        self.assertEqual(vals[strip_ref_coord(self.ref15["unit"]["active_int_hr"])], 0)

    def test_colocation_lease_limits_service_and_preserves_open_obligations(self) -> None:
        """Apply each hall's explicit term to service while retaining contracted obligations."""
        a, c, d = self.ref15["assump"], self.ref15["cap"], self.ref15["debt"]
        f, o = self.ref15["fin"], self.ref15["opex"]
        p, rv, v = self.ref15["prentp"], self.ref15["rev"], self.ref15["val"]
        windows = ((2, 25), (4, 35), (7, 40))
        term_input = f"F{a['colo_lease_term_qtrs_row']}"
        base = self.compiled15.evaluate(self.literals15 | {("Inputs", "C4"): 2})
        # Annual NOL limits change after-tax equity returns. Lease revenue and gross exit proceeds stay on their own basis.
        self.assertAlmostEqual(base[strip_ref_coord(v["lev_irr"])], 0.6925554450271325, places=10)
        self.assertAlmostEqual(base[("Revenue & RPO", f"{q_col(40)}{rv['tot_rev']}")], 508.6049072091429)
        for term in (12, 20, 35, 40, 48):
            with self.subTest(term=term):
                adjustments = {("Inputs", "C4"): 2, ("Inputs", term_input): term}
                vals = self.compiled15.evaluate(self.literals15 | adjustments)
                py = model_data.run_model({"colo_lease_term_qtrs": term}, deal_id=2)
                self._assert_full_parity(vals, py, tol=1e-8, ctx=f"Leased cohorts with {term} quarters of rent")
                for quarter in range(1, 41):
                    expect = sum(mw for start, mw in windows if start <= quarter < start + term)
                    col = q_col(quarter)
                    self.assertEqual(vals[("Capacity & Power", f"{col}{c['active_it_mw']}")], expect)
                    self.assertEqual(vals[("OpEx & Leases", f"{col}{o['colo_cash_rent']}")] > 0, expect > 0)
                    for gen, offset in ((1, 0), (2, 20)):
                        covered = sum(
                            mw for start, mw in windows if start + offset <= quarter < start + min(term, offset + 20)
                        )
                        self.assertEqual(vals[("Capacity & Power", f"{col}{c[f'g{gen}_in_mw']}")], covered)
                    if not expect:
                        self.assertEqual(vals[("Revenue & RPO", f"{col}{rv['tot_rev']}")], 0)
                        self.assertEqual(vals[("Revenue & RPO", f"{col}{rv['prepay_amort']}")], 0)
                gap = self.reg15.cell("checks", "chk_14_val")
                status = self.reg15.cell("checks", "chk_14_status")
                self.assertEqual(vals[(gap.sheet, gap.coord)], max(0, 40 - term))
                self.assertEqual(vals[(status.sheet, status.coord)], "FAIL" if term < 40 else "PASS")

                exit_q = q_col(40)
                enterprise_value = vals[("Valuation & Returns", f"{exit_q}{v['term_ev_row']}")]
                if term == 12:
                    self.assertGreater(vals[("Revenue & RPO", f"{q_col(21)}{rv['def_end']}")], 0)
                    self.assertEqual(vals[("Revenue & RPO", f"{q_col(21)}{rv['prepay_amort']}")], 0)
                if term == 20:
                    self.assertEqual(enterprise_value, 0)
                    self.assertGreater(vals[("Revenue & RPO", f"{exit_q}{rv['rpo_end']}")], 0)
                    self.assertGreater(vals[("Revenue & RPO", f"{exit_q}{rv['def_end']}")], 0)
                    self.assertGreater(vals[("Debt & Preferred", f"{q_col(27)}{d['ddtl_end']}")], 0)
                    self.assertEqual(vals[("Pre-NTP & Queue Security", f"{exit_q}{p['gross_sec']}")], 0)
                    self.assertIn("Host lease gap", str(vals[("Summary", "B5")]))
                if term == 35:
                    exit_ebitda = vals[("Three Statements", f"{exit_q}{f['adj_ebitda']}")]
                    multiple = vals[strip_ref_coord(a["exit_ebitda_mult"])]
                    self.assertAlmostEqual(enterprise_value, 4 * exit_ebitda * multiple)
                if term >= 40:
                    self.assertEqual(
                        vals[("Revenue & RPO", f"{exit_q}{rv['tot_rev']}")],
                        base[("Revenue & RPO", f"{exit_q}{rv['tot_rev']}")],
                    )
                    self.assertNotIn("Host lease gap", str(vals[("Summary", "B5")]))

        salvage = self.compiled15.evaluate(
            self.literals15
            | {("Inputs", "C4"): 2, ("Inputs", term_input): 35, ("Inputs", f"F{a['terminal_method_row']}"): 2}
        )
        exit_ = q_col(40)
        expected_salvage = (
            salvage[("Valuation & Returns", f"{exit_}{v['term_ev_row']}")]
            + salvage[("Three Statements", f"{exit_}{f['bs_cash']}")]
            + salvage[("Three Statements", f"{exit_}{f['bs_restr_cash']}")]
            + salvage[("Three Statements", f"{exit_}{f['bs_ar']}")]
            - salvage[("Three Statements", f"{exit_}{f['bs_ap']}")]
            - salvage[("Three Statements", f"{exit_}{f['bs_capex_ap']}")]
            - salvage[("Three Statements", f"{exit_}{f['bs_aro_liab']}")]
            - salvage[("Debt & Preferred", f"{exit_}{d['tot_debt_end']}")]
        )
        open_prepay = salvage[("Revenue & RPO", f"{exit_}{rv['def_end']}")]
        self.assertGreater(open_prepay, 0)
        self.assertGreater(expected_salvage, 0)
        self.assertAlmostEqual(
            salvage[("Valuation & Returns", f"{exit_}{v['lev_exit_eq']}")],
            max(0.0, expected_salvage - open_prepay),
            places=8,
        )

        for deal_id in (1, 3, 4):
            with self.subTest(mode=deal_id):
                col = get_column_letter(4 + deal_id)
                vals = self.compiled15.evaluate(self.literals15 | {("Inputs", "C4"): deal_id})
                shortened = self.compiled15.evaluate(
                    self.literals15
                    | {("Inputs", "C4"): deal_id, ("Inputs", f"{col}{a['colo_lease_term_qtrs_row']}"): 20}
                )
                for sheet in ("Capacity & Power", "Revenue & RPO", "Debt & Preferred", "Valuation & Returns"):
                    self.assertEqual(
                        {key: value for key, value in vals.items() if key[0] == sheet},
                        {key: value for key, value in shortened.items() if key[0] == sheet},
                    )

    def test_leased_exit_uses_only_halls_covered_after_q40(self) -> None:
        """Retain the continuing hall's economics and the operating overhead at exit."""
        a, c, f, v = (self.ref15[k] for k in ("assump", "cap", "fin", "val"))
        q40 = q_col(40)
        terminal = ("Valuation & Returns", f"{q40}{v['term_ev_row']}")
        ebitda = ("Three Statements", f"{q40}{f['adj_ebitda']}")
        active_mw = ("Capacity & Power", f"{q40}{c['active_it_mw']}")

        def evaluate(amendments):
            coords = {("Inputs", f"F{a[f'{key}_row']}"): value for key, value in amendments.items()}
            return self.compiled15.evaluate(self.literals15 | {("Inputs", "C4"): 2} | coords)

        base = {
            "colo_lease_term_qtrs": 39,
            "phase1_rfs_q": 2,
            "phase1_mw": 25,
            "phase2_rfs_q": 4,
            "phase2_mw": 0,
            "phase3_mw": 0,
            "contract_term_qtrs": 8,
            "enable_yr6_refresh": 0,
        }
        expires_at_exit = evaluate(base)
        self.assertEqual(expires_at_exit[active_mw], 25)
        self.assertGreater(expires_at_exit[ebitda], 0)
        self.assertEqual(expires_at_exit[terminal], 0)
        self._assert_full_parity(
            expires_at_exit, model_data.run_model(base, deal_id=2), tol=1e-8, ctx="Host lease ends at Q40 exit"
        )

        for start, term, refresh in ((4, 8, 0), (15, 30, 1)):
            with self.subTest(start=start, term=term, refresh=refresh):
                mixed = base | {
                    "phase2_rfs_q": start,
                    "phase2_mw": 35,
                    "contract_term_qtrs": term,
                    "enable_yr6_refresh": refresh,
                }
                survivor = evaluate(mixed | {"phase1_mw": 0})
                result = evaluate(mixed)
                multiple = result[strip_ref_coord(a["exit_ebitda_mult"])]
                self.assertEqual(result[active_mw], 60)
                self.assertAlmostEqual(result[terminal], 4 * survivor[ebitda] * multiple, places=8)
                self._assert_full_parity(
                    result,
                    model_data.run_model(mixed, deal_id=2),
                    tol=1e-8,
                    ctx="Only one hall crosses the exit boundary",
                )

        idle = base | {"phase2_mw": 35, "committed_share": 0, "spot_base_util": 0.1}
        survivor = evaluate(idle | {"phase1_mw": 0})
        covered_earnings = strip_ref_coord(self.reg15.cell("val", "exit_covered_earnings").abs_ref)
        result = evaluate(idle)
        self.assertAlmostEqual(result[covered_earnings], 4 * survivor[ebitda], places=8)
        self._assert_full_parity(
            result, model_data.run_model(idle, deal_id=2), tol=1e-8, ctx="Powered idle hall expires at exit"
        )

    def test_exit_commitments_are_separate_from_terminal_proceeds(self) -> None:
        """Apply an explicit Q40 renewal and reconcile each post-exit cash deduction."""
        inputs = self.ref15["assump"]
        val = self.ref15["val"]
        quarter = q_col(40)
        value = ("Valuation & Returns", f"{quarter}{val['term_ev_row']}")
        cash_flow = ("Valuation & Returns", f"{quarter}{val['unlev_tot_cf']}")
        equity = ("Valuation & Returns", f"{quarter}{val['lev_exit_eq']}")

        def run(overrides: dict[str, Any]) -> dict[tuple[str, str], Any]:
            """Evaluate deal 2 with independently editable source assumptions."""
            edits = {("Inputs", f"F{inputs[f'{key}_row']}"): amount for key, amount in overrides.items()}
            return self.compiled15.evaluate(self.literals15 | {("Inputs", "C4"): 2} | edits)

        expiring = {"colo_lease_term_qtrs": 34}
        self.assertEqual(run(expiring)[value], 0.0)
        renewal = expiring | {"exit_renew_expiring_host_lease": 1}
        renewed = run(renewal)
        self.assertGreater(renewed[value], 0.0)
        costs = {
            "exit_host_renewal_cost_m": 20,
            "exit_gpu_replacement_cost_m": 60,
            "exit_closure_cost_m": 10,
        }
        adjusted = run(renewal | costs)
        self.assertEqual(adjusted[value], renewed[value])
        self.assertAlmostEqual(renewed[cash_flow] - adjusted[cash_flow], 90.0)
        self.assertAlmostEqual(renewed[equity] - adjusted[equity], 90.0)
        self._assert_full_parity(
            adjusted, model_data.run_model(renewal | costs, deal_id=2), tol=1e-8, ctx="Q40 renewal and costs"
        )
        salvage = renewal | {"terminal_method": 2}
        self.assertAlmostEqual(run(salvage)[cash_flow] - run(salvage | costs)[cash_flow], 10.0)

    def test_zero_capacity_keeps_nonnegative_sale_proceeds(self) -> None:
        """A failing zero-capacity case cannot report a negative gross sale price."""
        inputs, val = (self.ref15[key] for key in ("assump", "val"))
        edits = {("Inputs", f"E{inputs[f'phase{i}_mw_row']}"): 0 for i in range(1, 4)}
        evaluated = self.compiled15.evaluate(self.literals15 | edits)
        self.assertEqual(evaluated[("Valuation & Returns", f"{q_col(40)}{val['term_ev_row']}")], 0)
        self.assertEqual(evaluated[("Checks", "D18")], "AUDIT FAIL")

    def test_cash_tax_uses_fiscal_year_nol_and_true_up(self) -> None:
        """True up a loss year and carry unused losses across annual limits."""
        earnings = np.array([100, -200, 20, 30, 50, 0, 0, 0, 100, 0, 0, 0], dtype=float)
        carry, cash = model_data.annual_cash_tax_schedule(earnings, 0.21)
        np.testing.assert_allclose(carry[[3, 7, 11]], [50, 10, 0], atol=1e-8)
        np.testing.assert_allclose(cash[:4], [21, 0, 0, -21], atol=1e-8)
        np.testing.assert_allclose(cash.reshape(-1, 4).sum(axis=1), [0, 2.1, 18.9], atol=1e-8)

        values = self.compiled.evaluate(self.literals)
        fin = self.ref["fin"]
        fy3 = fy_col(3)
        self.assertGreater(values[("Three Statements", f"{fy3}{fin['tax_ebt']}")], 0)
        self.assertAlmostEqual(
            values[("Three Statements", f"{fy3}{fin['cash_tax']}")],
            values[("Three Statements", f"{fy3}{fin['tax_ebt']}")] * 0.20 * model_data.DEFAULT_INPUTS["corp_tax_rate"],
        )
        model = model_data.run_model()
        for key, series in (("cash_tax", "cash_tax_paid"), ("tax_nol_end", "tax_nol_end")):
            np.testing.assert_allclose(extract_q_vec(values, "Three Statements", fin[key]), model[series], atol=1e-8)
        current = extract_q_vec(values, "Three Statements", fin["cash_tax"])
        deferred = extract_q_vec(values, "Three Statements", fin["def_tax"])
        np.testing.assert_allclose(extract_q_vec(values, "Three Statements", fin["book_tax"]), current + deferred)
        np.testing.assert_allclose(
            extract_q_vec(values, "Three Statements", fin["dtl_end"]), deferred.cumsum(), atol=1e-8
        )

    def test_original_and_refresh_tax_basis_follow_separate_eligibility(self) -> None:
        """Reconcile gross basis, bonus, scheduled depreciation and closing basis by fleet."""
        assumptions, capex = (self.ref[key] for key in ("assump", "capex"))
        options = {
            "original_gpu_bonus_eligible_share": 0.5,
            "refresh_bonus_depr_pct": 1,
            "refresh_gpu_bonus_eligible_share": 0,
        }
        edits = {("Inputs", f"E{assumptions[f'{key}_row']}"): value for key, value in options.items()}
        evaluated = self.compiled.evaluate(self.literals | edits)
        model = model_data.run_model(options)

        def series(name: str) -> np.ndarray:
            """Read a quarterly CapEx row as numbers."""
            return extract_q_vec(evaluated, "CapEx & D&A", capex[name])

        for gen, effective_rate, service_quarters in (("g1", 0.30, [3, 5, 8]), ("g2", 0.0, [23, 25, 28])):
            adds = series(f"it_{gen}_add")
            bonus = series(f"tax_{gen}_bonus")
            residual = series(f"tax_{gen}_residual_da")
            closing = series(f"tax_{gen}_basis_end")
            self.assertEqual((np.flatnonzero(adds) + 1).tolist(), service_quarters)
            np.testing.assert_allclose(bonus, adds * effective_rate, atol=1e-8)
            np.testing.assert_allclose(closing, np.cumsum(adds - bonus - residual), atol=1e-8)
        self._assert_full_parity(evaluated, model, ctx="Dated IT cohorts with separate bonus eligibility")

    def test_domain_p2_01_unordered_rfs_and_annual_bs_check(self) -> None:
        a = self.ref15["assump"]
        d = self.ref15["debt"]
        f = self.ref15["fin"]

        ov_unord = {"phase1_rfs_q": 8, "phase2_rfs_q": 5, "phase3_rfs_q": 3}
        mut_unord = dict(self.literals15)
        for k, val in ov_unord.items():
            mut_unord[("Inputs", f"E{a[f'{k}_row']}")] = val
        vals_unord = self.compiled15.evaluate(mut_unord)
        py_unord = model_data.run_model(ov_unord, deal_id=1)
        self._assert_full_parity(vals_unord, py_unord, tol=1e-8, ctx="Unordered phase RFS Q8/Q5/Q3")
        # PropCo amortization waits until after MAX(8, 5, 3) = Q8 (first repayment in Q9)
        for q in range(1, 9):
            self.assertEqual(float(vals_unord[("Debt & Preferred", f"{q_col(q)}{d['prop_repay']}")]), 0.0)
        self.assertGreater(float(vals_unord[("Debt & Preferred", f"{q_col(9)}{d['prop_repay']}")]), 0.0)
        for chk_r in (6, 7, 8, 9, 10, 11, 12):
            self.assertEqual(vals_unord[("Checks", f"D{chk_r}")], "PASS")

        # 3. Three Statements annual bs_check columns (D:N) use agg="end" (not MAX)
        ws_ts = self.wb15["Three Statements"]
        bs_chk_r = f["bs_check"]
        for col_idx in range(4, 15):
            col_l = get_column_letter(col_idx)
            f_str = str(ws_ts[f"{col_l}{bs_chk_r}"].value)
            self.assertNotIn("MAX(", f_str.upper())

    def test_air_planning_screen_stays_separate_from_prentp_reconciliation(self) -> None:
        """Use a site-review advisory and retain accounting checks above the comparison."""
        a, p = self.ref15["assump"], self.ref15["prentp"]
        sheet = "Pre-NTP & Queue Security"
        equipment_range = f"E{p['air_pathway_row']}:I{p['air_pathway_row']}"
        equipment_rule = next(
            rule for tab, coords, rule in self.reg15.editable_ranges if tab == sheet and coords == equipment_range
        )
        self.assertIsNotNone(equipment_rule)
        assert equipment_rule is not None
        self.assertIn("generator case", equipment_rule.error_msg)
        self.assertNotRegex(equipment_rule.error_msg, r"(?i)Title V|PSD|Exempt")
        cases = (
            (1, 100, 50.0, 1, 0.67, 100, "Below screen"),
            (1, 100, 0.0, 1, 0.0, 100, "Below screen"),
            (1, 100, 50.0, 2, 6.4, 250, "Below screen"),
            (1, 200, 300.0, 1, 0.67, 100, "At or over"),
            (2, 100, 50.0, 1, 0.0, 100, "Host review"),
        )
        for deal, phase_mw, runtime, equipment, factor, screen, comparison in cases:
            with self.subTest(deal=deal, phase=phase_mw, hours=runtime, equipment=equipment):
                col = get_column_letter(4 + deal)
                inputs = {
                    ("Inputs", "C4"): deal,
                    (sheet, f"{col}{p['air_pathway_row']}"): equipment,
                    (sheet, f"{col}{p['gen_hrs_row']}"): runtime,
                    (sheet, f"{col}{p['gen_share_row']}"): 1.0,
                }
                for phase in range(1, 4):
                    inputs[("Inputs", f"{col}{a[f'phase{phase}_mw_row']}")] = phase_mw
                vals = self.compiled15.evaluate(self.literals15 | inputs)
                expected_tpy = phase_mw * 3 * 1000 * runtime * factor / 907184.74
                self.assertAlmostEqual(vals[strip_ref_coord(p["nox_tpy"])], expected_tpy)
                self.assertEqual(vals[strip_ref_coord(p["nox_screen"])], screen)
                self.assertEqual(vals[(sheet, "D19")], comparison)
                accounting = self.reg15.cell("checks", "chk_12_status")
                self.assertEqual(vals[(accounting.sheet, accounting.coord)], "PASS")
                advisory = self.reg15.cell("checks", "air_site_review_status")
                self.assertEqual(vals[(advisory.sheet, advisory.coord)], "SITE REVIEW REQUIRED")
                display = "Pending host data" if deal == 2 else expected_tpy
                self.assertEqual(vals[(sheet, "D15")], display)
                self.assertEqual(vals[(sheet, "D16")], "N/A" if deal == 2 else screen)
                self.assertEqual(vals[(sheet, "F15")], "Pending host data")
                self.assertEqual(vals[(sheet, "F16")], "N/A")
                if deal == 2:
                    self.assertEqual(vals[("Checks", f"C{advisory.row}")], display)
                else:
                    self.assertAlmostEqual(vals[("Checks", f"C{advisory.row}")], display)
                self.assertIn("Site air review required", vals[("Summary", "B111")])
                if deal == 1:
                    self.assertIn(f"{expected_tpy:.2f} tpy", vals[("Summary", "B111")])
                    self.assertIn(comparison, vals[("Summary", "B111")])
        self.assertEqual(self.wb15[sheet]["A16"].value, "Synthetic NOx Comparison")
        host = self.compiled15.evaluate(self.literals15 | {("Inputs", f"E{a['operating_mode_row']}"): 2})
        self.assertEqual(host[(sheet, "D15")], "Pending host data")
        self.assertEqual(host[(sheet, "D16")], "N/A")
        self.assertEqual(host[(sheet, "D19")], "Host review")

        # A corrupted escrow close must still fail the independent accounting control.
        escrow_q40 = (sheet, f"{q_col(40)}{p['restr_cash_end']}")
        broken = compile_workbook(self.formulas15 | {escrow_q40: "=99"}, set(self.wb15.sheetnames))
        vals = broken.evaluate(self.literals15)
        accounting = self.reg15.cell("checks", "chk_12_status")
        self.assertEqual(vals[(accounting.sheet, accounting.coord)], "FAIL")

    def test_unknown_air_retrofit_spacing_respects_unit_thermal_capacity(self) -> None:
        """Reconcile exact and near-midpoint rack layouts to whole thermal units."""
        a, s, c, u = (self.ref15[key] for key in ("assump", "specs", "cap", "unit"))
        catalog_cell = ("Chip & Cooling Specs", f"F{s['chip_start_r']}")
        cap_sheet, unit_sheet = "Capacity & Power", "Unit Economics"
        q12 = q_col(12)
        capacity = (cap_sheet, f"{q12}{c['cdus']}")
        racks_cell = (cap_sheet, f"{q12}{c['compute_racks']}")
        unit_row = int(u["tbl_start_r"])
        settings = {
            ("Inputs", f"E{a['primary_chip_id_row']}"): 1,
            ("Inputs", f"E{a['cooling_tier_id_row']}"): 1,
            ("Inputs", f"E{a['enable_yr6_refresh_row']}"): 0,
        }
        for rack_kw, max_racks, expected_units in (
            (143.99, 12, 51),
            (144.0, 12, 51),
            (150.0, 12, 49),
            (150.01, 11, 54),
        ):
            with self.subTest(rack_kw=rack_kw):
                vals = self.compiled15.evaluate(self.literals15 | settings | {catalog_cell: rack_kw})
                self.assertLessEqual(rack_kw * max_racks, 1800)
                self.assertGreater(rack_kw * (max_racks + 1), 1800)
                self.assertEqual(vals[capacity], expected_units)
                rack_equivalents = vals[racks_cell]
                self.assertLessEqual(rack_equivalents, expected_units * max_racks)
                self.assertGreater(rack_equivalents, (expected_units - 1) * max_racks)
                design_kw = replace(model_data.get_chip(1), rack_it_kw=rack_kw)
                units = model_data.cdu_count_for_racks(rack_equivalents, design_kw, model_data.get_cooling(1))
                self.assertEqual(units, expected_units)
                unit_racks = vals[(unit_sheet, f"F{unit_row}")]
                unit_cdus = math.ceil(unit_racks / max_racks)
                whitespace = (unit_racks * 1.14 + unit_cdus) * model_data.get_cooling(1).whitespace_sqft_rack
                self.assertAlmostEqual(vals[(unit_sheet, f"G{unit_row}")], whitespace, places=7)

        at_limit = self.compiled15.evaluate(self.literals15 | settings | {catalog_cell: 1800.0})
        self.assertEqual(at_limit[capacity], math.ceil(at_limit[racks_cell]))
        self.assertEqual(at_limit[("Checks", "D13")], "AUTO-RETROFIT")
        beyond_limit = self.compiled15.evaluate(self.literals15 | settings | {catalog_cell: 1800.01})
        self.assertEqual(beyond_limit[capacity], 0)
        self.assertEqual(beyond_limit[("Checks", "D13")], "FAIL")
        self.assertIn("Rack exceeds modeled CDU rating", beyond_limit[("Checks", "E13")])
        self.assertIn("Cooling sizing failure", beyond_limit[("Summary", "B5")])
        self.assertIn("Cooling sizing failure", beyond_limit[("Summary", "B148")])
        design_over_limit = replace(model_data.get_chip(1), rack_it_kw=1800.01)
        self.assertEqual(model_data.cdu_count_for_racks(49, design_over_limit, model_data.get_cooling(1)), 0)

        tenant = self.compiled15.evaluate(
            self.literals15
            | {
                ("Inputs", "C4"): 4,
                ("Inputs", f"H{a['primary_chip_id_row']}"): 1,
                ("Inputs", f"H{a['cooling_tier_id_row']}"): 1,
                catalog_cell: 1800.01,
            }
        )
        self.assertEqual(tenant[("Checks", "D13")], "FAIL")
        self.assertIn("Rack exceeds modeled CDU rating. Tenant design", tenant[("Summary", "F111")])
        self.assertIn("Cooling sizing failure", tenant[("Summary", "B148")])
        self.assertNotIn("Tenant cooling review", tenant[("Summary", "B148")])

        # After every hall refreshes, the same bounds apply to its Gen-2 layout.
        refresh_settings = {
            ("Inputs", f"E{a['primary_chip_id_row']}"): 4,
            ("Inputs", f"E{a['refresh_chip_id_row']}"): 1,
            ("Inputs", f"E{a['enable_yr6_refresh_row']}"): 1,
        }
        refreshed = self.compiled15.evaluate(self.literals15 | settings | refresh_settings | {catalog_cell: 143.99})
        self.assertEqual(refreshed[(cap_sheet, f"{q_col(40)}{c['cdus']}")], 51)
        both = self.compiled15.evaluate(
            self.literals15
            | settings
            | {
                ("Inputs", f"E{a['refresh_chip_id_row']}"): 1,
                ("Inputs", f"E{a['enable_yr6_refresh_row']}"): 1,
                catalog_cell: 1800.01,
            }
        )
        self.assertEqual(both[("Checks", "D13")], "FAIL")
        self.assertIn("Gen-1 from Q3 / Gen-2 from Q23", both[("Checks", "E13")])

    def test_engineering_checks_use_deployed_generation_and_show_first_affected_quarter(self) -> None:
        """Warn for a selected heavy refresh only when the model actually deploys it."""
        a = self.ref15["assump"]
        s, x, c = self.ref15["specs"], self.ref15["capex"], self.ref15["cap"]
        spec = {"primary_chip_id": 1, "refresh_chip_id": 5, "cooling_tier_id": 1, "enable_yr6_refresh": 1}
        cases = (
            ("refresh", 1, spec, "Gen-2 from Q23", True, True),
            ("refresh off", 1, {**spec, "enable_yr6_refresh": 0}, "", False, False),
            ("past horizon", 1, {**spec, "contract_term_qtrs": 40}, "", False, False),
            (
                "refresh in last quarter",
                1,
                {**spec, "phase1_rfs_q": 32, "phase2_mw": 0, "phase3_mw": 0, "contract_term_qtrs": 8},
                "Gen-2 from Q40",
                True,
                True,
            ),
            ("host lease already expired", 2, {**spec, "colo_lease_term_qtrs": 20}, "", False, False),
            (
                "both generations",
                1,
                {**spec, "primary_chip_id": 5},
                "Gen-1 from Q3 / Gen-2 from Q23",
                True,
                True,
            ),
            (
                "landlord design",
                4,
                {**spec, "primary_chip_id": 5, "phase1_rfs_q": 2},
                "Tenant design from Q2",
                True,
                True,
            ),
            ("landlord design within limit", 4, spec, "", False, False),
            (
                "landlord design with no active phase",
                4,
                {**spec, "primary_chip_id": 5, "phase1_mw": 0, "phase2_mw": 0, "phase3_mw": 0},
                "",
                False,
                False,
            ),
        )
        for name, deal_id, overrides, reason, cooling, slab in cases:
            with self.subTest(case=name):
                col = get_column_letter(4 + deal_id)
                changes = {("Inputs", f"{col}{a[f'{key}_row']}"): val for key, val in overrides.items()}
                vals = self.compiled15.evaluate(self.literals15 | changes | {("Inputs", "C4"): deal_id})
                if cooling and deal_id == 4:
                    self.assertEqual(vals[("Checks", "D13")], "REVIEW TENANT COOLING")
                else:
                    self.assertEqual(vals[("Checks", "D13")], "AUTO-RETROFIT" if cooling else "PASS")
                self.assertEqual(vals[("Checks", "D14")], "SLAB-UPGRADED" if slab else "PASS")
                for cell, affected in (("E13", cooling), ("E14", slab)):
                    if affected:
                        self.assertEqual(vals[("Checks", cell)], reason)
                    else:
                        self.assertNotIn("Gen-2 from", str(vals[("Checks", cell)]))
                for cell in ("B5", "B75", "B148"):
                    self.assertEqual("AUTO-RETROFIT" in vals[("Summary", cell)], cooling and deal_id != 4)
                    self.assertEqual("Tenant cooling review" in vals[("Summary", cell)], cooling and deal_id == 4)
                    self.assertEqual("SLAB-UPGRADED" in vals[("Summary", cell)], slab)
                note = vals[("Summary", "F111")]
                if cooling:
                    self.assertIn(f"Cooling: {reason}", note)
                if slab:
                    self.assertIn(f"Slab: {reason}", note)
                if name == "landlord design with no active phase":
                    self.assertEqual(vals[("Checks", "D16")], "FAIL")
                    self.assertNotIn("Cooling:", note)
                    with self.assertRaisesRegex(ContractValidationError, "positive capacity"):
                        model_data.run_model(overrides, deal_id)
                else:
                    self._assert_full_parity(vals, model_data.run_model(overrides, deal_id), ctx=name)
                if name == "refresh":
                    self.assertEqual(vals[strip_ref_coord(s["rack_it_kw"])], 32)
                    self.assertEqual(vals[strip_ref_coord(s["rack_it_kw_g2"])], 210)
                    self.assertAlmostEqual(vals[strip_ref_coord(s["repower_m_mw"])], 1.7383125)
                if name in ("refresh off", "past horizon"):
                    self.assertEqual(vals[("CapEx & D&A", f"D{x['it_g2_add']}")], 0)
                    self.assertEqual(max(extract_q_vec(vals, "Capacity & Power", c["g2_tot_mw"])), 0)
                if name == "landlord design":
                    self.assertEqual(vals[strip_ref_coord(s["retrofit_m_mw"])], 0.75)
                    self.assertAlmostEqual(vals[strip_ref_coord(s["eff_pue"])], 1.30)
                    self.assertEqual(vals[("CapEx & D&A", f"D{x['it_g1_add']}")], 0)
                    self.assertEqual(vals[("CapEx & D&A", f"D{x['it_g2_add']}")], 0)

    def test_lease_refresh_requires_host_slab_review_without_sponsor_capex(self) -> None:
        """A real leased-fleet rating breach stays visible without assuming sponsor work."""
        a, c, s = self.ref15["assump"], self.ref15["cap"], self.ref15["specs"]
        overrides = {
            "primary_chip_id": 1,
            "refresh_chip_id": 5,
            "cooling_tier_id": 1,
            "enable_yr6_refresh": 1,
            "colo_lease_term_qtrs": 40,
        }
        inputs = {("Inputs", f"F{a[f'{key}_row']}"): value for key, value in overrides.items()}
        vals = self.compiled15.evaluate(self.literals15 | inputs | {("Inputs", "C4"): 2})
        self.assertEqual(vals[strip_ref_coord(s["floor_load_knm2_g2"])], 25)
        self.assertEqual(vals[strip_ref_coord(s["slab_rating_knm2"])], 12)
        self.assertGreater(vals[("Capacity & Power", f"{q_col(22)}{c['g2_tot_mw']}")], 0)
        self.assertEqual(vals[("Checks", "C14")], 0)
        self.assertEqual(vals[("Checks", "D14")], "REVIEW HOST SLAB")
        self.assertEqual(vals[("Checks", "E14")], "Gen-2 from Q22")
        for cell in ("B5", "B75", "B148"):
            self.assertIn("Slab: REVIEW HOST", vals[("Summary", cell)])
            self.assertNotIn("SLAB-UPGRADED", vals[("Summary", cell)])
        self.assertIn("Slab: Gen-2 from Q22", vals[("Summary", "F111")])
        self._assert_full_parity(vals, model_data.run_model(overrides, 2), ctx="host slab review")

    def test_domain_p2_02_cross_architecture_yr6_refresh_pue_and_sidecar_parity(self) -> None:
        a = self.ref15["assump"]
        s = self.ref15["specs"]
        c = self.ref15["cap"]

        cross_cases = [
            (1, 5, 1, 1.38, 1.30, 0.00, 0.00),  # H200 Air -> Rubin DLC in Tier 1 (auto-retrofit PUE 1.38 -> 1.30)
            (1, 5, 2, 1.38, 1.33, 0.00, 0.35),  # H200 Air -> Rubin DLC in Tier 2 (sidecar 0% -> 35%, PUE 1.38 -> 1.33)
            (3, 4, 4, 1.20, 1.14, 0.00, 0.00),  # GB200 (40C trim) -> GB300 (45C W45) in Tier 4 (PUE 1.20 -> 1.14)
        ]
        for g1_id, g2_id, ct_id, exp_pue1, exp_pue2, exp_sc1, exp_sc2 in cross_cases:
            ov = {
                "primary_chip_id": g1_id,
                "refresh_chip_id": g2_id,
                "cooling_tier_id": ct_id,
                "enable_yr6_refresh": 1,
            }
            mut = dict(self.literals15)
            for k, val in ov.items():
                mut[("Inputs", f"E{a[f'{k}_row']}")] = val
            vals = self.compiled15.evaluate(mut)
            py = model_data.run_model(ov, deal_id=1)

            self.assertAlmostEqual(float(vals[strip_ref_coord(s["eff_pue"])]), exp_pue1, places=9)
            self.assertAlmostEqual(float(vals[strip_ref_coord(s["eff_pue_g2"])]), exp_pue2, places=9)
            self.assertAlmostEqual(float(vals[strip_ref_coord(s["sidecar_pen"])]), exp_sc1, places=9)
            self.assertAlmostEqual(float(vals[strip_ref_coord(s["sidecar_pen_g2"])]), exp_sc2, places=9)

            # Pre-refresh Q12 uses Gen-1 PUE; post-refresh Q32 uses Gen-2 PUE; transition Q24 is strictly between!
            pue_q12 = float(vals[("Capacity & Power", f"{q_col(12)}{c['eff_pue']}")])
            pue_q24 = float(vals[("Capacity & Power", f"{q_col(24)}{c['eff_pue']}")])
            pue_q32 = float(vals[("Capacity & Power", f"{q_col(32)}{c['eff_pue']}")])
            self.assertAlmostEqual(pue_q12, exp_pue1, places=9)
            self.assertAlmostEqual(pue_q32, exp_pue2, places=9)
            self.assertTrue(min(exp_pue1, exp_pue2) < pue_q24 < max(exp_pue1, exp_pue2))

            self.assertEqual(vals[("Checks", "D12")], "PASS")
            self.assertEqual(vals[("Checks", "D18")], "PASS")
            self._assert_full_parity(
                vals,
                py,
                tol=1e-8,
                ctx=f"Cross-refresh SKU {g1_id} -> SKU {g2_id} on Cooling Tier {ct_id}",
            )

    def test_core_p1_02_full_registry_paste_guard_and_zero_error_tokens(self) -> None:
        a = self.ref15["assump"]
        reg = self.reg15

        # 1. Every formula-bearing tab has registered cells or rows in WorkbookRegistry
        for sname in TAB_ORDER:
            has_f = any(sh == sname for (sh, _) in self.formulas15)
            if has_f:
                reg_cnt = sum(1 for c_ref in reg.cells.values() if c_ref.sheet == sname) + sum(
                    1 for (sh, _) in reg.rows.values() if sh == sname
                )
                self.assertGreater(
                    reg_cnt, 0, f"Formula sheet {sname!r} has 0 registered cells/rows in WorkbookRegistry"
                )

        # 2. Inputs!D{r} comparison spans all 5 deals E{r}:I{r}
        ws_inp = self.wb15["Inputs"]
        g1_r = int(a["primary_chip_id_row"])
        self.assertIn(f"E{g1_r}:I{g1_r}", str(ws_inp[f"D{g1_r}"].value))

        # 3. Every formula in the full 15-tab workbook obeys the 2048-char limit
        for (sh_n, coord_n), f_val in self.formulas15.items():
            self.assertLessEqual(len(f_val), 2048, f"Formula >2048 chars at {sh_n}!{coord_n}")

        # 4. Adversarial out-of-range pastes trigger CHK-11 > 0, D16="FAIL", D18="AUDIT FAIL" with 0 error tokens
        err_tokens = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!")
        bad_pastes = [
            ("C4=99", {("Inputs", "C4"): 99}),
            ("C5=99", {("Inputs", "C5"): 99}),
            ("grid_power_mwh=-200", {("Inputs", f"E{a['grid_power_mwh_row']}"): -200.0}),
            ("propco_max_ltc=1.80", {("Inputs", f"E{a['propco_max_ltc_row']}"): 1.80}),
            ("corp_tax_rate=-0.50", {("Inputs", f"E{a['corp_tax_rate_row']}"): -0.50}),
            ("shell_life_yrs=0", {("Inputs", f"E{a['shell_life_yrs_row']}"): 0}),
            ("scen_delay_qtrs=50", {("Inputs", "C5"): 4, ("Inputs", f"H{a['scen_delay_qtrs_row']}"): 50}),
            ("Specs E6=0", {("Chip & Cooling Specs", "E6"): 0}),
            ("Specs L6=2", {("Chip & Cooling Specs", "L6"): 2}),
            ("Specs M6=9", {("Chip & Cooling Specs", "M6"): 9}),
            ("Specs N6=1.5", {("Chip & Cooling Specs", "N6"): 1.5}),
            ("Sens C17=1.5", {("Sensitivities", "C17"): 1.5}),
            ("PreNTP E8=99", {("Pre-NTP & Queue Security", "E8"): 99}),
            ("CorpRollup B6=5", {("Corporate Roll-Up", "B6"): 5}),
        ]
        for label, overrides in bad_pastes:
            mut = dict(self.literals15)
            mut.update(overrides)
            ev = self.compiled15.evaluate(mut)
            errs = [
                (cell_k, cell_v)
                for cell_k, cell_v in ev.items()
                if isinstance(cell_v, str) and any(tok in cell_v for tok in err_tokens)
            ]
            self.assertEqual(errs, [], f"{label} emitted Excel error tokens: {errs[:5]}")
            self.assertGreater(float(ev[("Checks", "C16")]), 0.0, f"{label} failed to increment CHK-11")
            self.assertEqual(ev[("Checks", "D16")], "FAIL", f"{label} failed to trip D16=FAIL")
            self.assertEqual(ev[("Checks", "D18")], "AUDIT FAIL", f"{label} failed to trip MASTER=AUDIT FAIL")

    def test_gen2_only_cooling_retrofit_capex_parity(self) -> None:
        """Gen-1 native cooling + Gen-2 over-native cooling charges retrofit CapEx at Year-6 refresh."""
        a = self.ref15["assump"]
        overrides = {
            "operating_mode": 1,
            "primary_chip_id": 2,  # B200_MOD 44 kW <= Tier-2 native (no Gen-1 retrofit)
            "refresh_chip_id": 5,  # RUBIN_NVL72 210 kW > Tier-2 native (Gen-2 retrofit)
            "cooling_tier_id": 2,
            "enable_yr6_refresh": 1,
        }
        py_inp = dict(model_data.DEFAULT_INPUTS)
        py_inp.update(overrides)
        py_out = model_data.run_model(py_inp)
        eff_st = 1.0 + py_inp["sales_tax_rate"] * (1.0 - py_inp["dc_tax_exemption_pct"])
        expected_repower = ((210.0 - 44.0) / 100.0) * 0.45 + 0.18 + 0.35 * eff_st
        self.assertAlmostEqual(float(py_out["repower_mep_mw"]), expected_repower, places=9)

        mut = dict(self.literals15)
        for key, val in overrides.items():
            mut[("Inputs", f"E{a[f'{key}_row']}")] = val
        mut[("Inputs", "C4")] = 1
        mut[("Inputs", "C5")] = 1
        ev = self.compiled15.evaluate(mut)
        s_map = self.ref15["specs"]
        xl_repower = float(ev[("Chip & Cooling Specs", f"C{s_map['repower_m_mw_r']}")])
        self.assertAlmostEqual(xl_repower, expected_repower, places=9)
        self._assert_full_parity(ev, py_out, tol=1e-8, ctx="Gen-2-only cooling retrofit refresh")


if __name__ == "__main__":
    unittest.main()
