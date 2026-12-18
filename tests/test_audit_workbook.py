"""Independent workbook probes for the v0.4.0 audit cases."""

from contextlib import closing
from pathlib import Path
import unittest
import sys

from openpyxl import load_workbook
from openpyxl.utils.cell import coordinate_from_string

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from corporate_engine import DEFAULT_CORPORATE_SLOTS  # noqa: E402
from excel_eval import compile_workbook, load_workbook_cells  # noqa: E402
from export_metrics import load_metrics  # noqa: E402
from xl_styles import q_col, fy_col  # noqa: E402

CORP = "Corporate Roll-Up"
DEBT = "Debt & Preferred"
VAL = "Valuation & Returns"
Cell = tuple[str, str]


class AuditWorkbookTests(unittest.TestCase):
    """Exercise the saved workbook so an obsolete generated file also fails."""

    @classmethod
    def setUpClass(cls) -> None:
        """Bind the saved candidate's metrics and visible captions before any scenario edits."""
        path = Path(__file__).resolve().parents[1] / "workbook/datacenter-neocloud-model.xlsx"
        with closing(load_workbook(path, read_only=True)) as wb:
            cls.refs = {key: metric.ref for key, metric in load_metrics(wb).items()}
        cls.cells, formulas, sheets = load_workbook_cells(path)
        cls.calc = compile_workbook(formulas, sheets)
        cls.labels = {}
        for (sheet, addr), value in cls.calc.evaluate(cls.cells).items():
            if isinstance(value, str):
                col, row = coordinate_from_string(addr)
                cls.labels.setdefault((sheet, col), {})[row] = value

        cls.slots = [cls.row(CORP, f"Cluster {i} —") for i in range(1, len(DEFAULT_CORPORATE_SLOTS) + 1)]
        cls.disabled = {(CORP, f"B{row}"): 0 for row in cls.slots[1:]}
        cls.slot_check = ("Checks", f"D{cls.row('Checks', 'CHK-13')}")
        cls.status = (CORP, f"E{cls.row(CORP, ' managed IT: ')}")
        # The top verdict banner is repeated in the sign-off section.
        banner = min(r for r, text in cls.labels["Summary", "B"].items() if text.startswith("Model integrity:"))
        cls.integrity = ("Summary", f"B{banner}")
        cls.equity = cls.row(CORP, "Total Corporate Equity Cash Flow")
        cls.npv = (CORP, f"D{cls.equity}")

    @classmethod
    def row(cls, sheet: str, label: str, column: str = "A") -> int:
        """Require exactly one row matching the business caption in the given column."""
        (row,) = [r for r, text in cls.labels[sheet, column].items() if label in text and not text.startswith("Row ")]
        return row

    def metric(self, name: str) -> Cell:
        """Use the workbook's own named metric address."""
        ref = self.refs[name]
        return ref.sheet, ref.coord

    def inputs(self, column: str, **values: float) -> dict[Cell, float]:
        """Edit a preset column on registered input rows."""
        return {("Inputs", f"{column}{self.refs[f'inputs.{key}'].row}"): value for key, value in values.items()}

    def slot(self, column: str) -> Cell:
        """Select a field in the first cluster."""
        return CORP, f"{column}{self.slots[0]}"

    def test_window(self) -> None:
        """Rebuild a one-year lender test independently from individual quarters."""
        first = self.metric("debt.dscr_start_year")
        low = self.metric("debt.dscr_low")
        excluded = self.metric("debt.dscr_excluded")
        required = self.metric("summary.required_dscr")
        cf = self.row(DEBT, "Cash Flow Available for Debt Service")
        service = self.row(DEBT, "Total Cash Debt Service")
        edits = {first: 2, self.metric("debt.dscr_end_year"): 2}
        result = self.calc.evaluate(self.cells | edits)
        numer = [result[DEBT, f"{q_col(q)}{cf}"] for q in range(5, 9)]
        denom = [result[DEBT, f"{q_col(q)}{service}"] for q in range(5, 9)]
        self.assertAlmostEqual(result[required], sum(numer) / sum(denom))
        observed = [(n / d, i) for i, (n, d) in enumerate(zip(numer, denom), 5) if d > 0.05]
        self.assertAlmostEqual(result[low], min(observed)[0])
        self.assertEqual(result[self.metric("debt.dscr_low_q")], min(observed)[1])
        self.assertEqual(result[excluded], 4 - len(observed))
        note = self.row("Summary", "Lowest quarterly DSCR", "B")
        self.assertIn("Lowest", result["Summary", f"B{note}"])
        for invalid in (3, 1.5, 0, 11, "oops"):
            bad = self.calc.evaluate(self.cells | edits | {first: invalid})
            self.assertEqual(bad[self.metric("checks.master_status")], "AUDIT FAIL")
            self.assertEqual(bad[required], "N/A")
            self.assertIn("check years", bad[self.integrity].lower())
            self.assertEqual(bad["Checks", f"D{self.row('Checks', 'CHK-10')}"], "N/A")
        none = self.calc.evaluate(self.cells | self.inputs("E", propco_max_ltc=0, ddtl_advance_rate=0))
        self.assertEqual(none[low], "N/A")
        self.assertEqual(none[excluded], 16)

    def test_slot_blockers_and_exit(self) -> None:
        """A green active deal cannot excuse an unresolved or overfunded campus."""
        one = self.disabled | {self.slot("E"): 1, self.slot("F"): 100}
        active = self.metric("inputs.active_deal_id")
        zero = one | {active: 2} | self.inputs("E", phase1_mw=0, phase2_mw=0, phase3_mw=0)
        bad = self.calc.evaluate(self.cells | zero)
        self.assertEqual(bad[self.slot_check], "FAIL")
        self.assertIn("AUDIT FAIL", bad[self.integrity])
        self.assertFalse(isinstance(bad[self.npv], (float, int)))
        self.assertIn("MW", bad[self.slot("C")])
        off = self.calc.evaluate(self.cells | zero | {self.slot("B"): 0})
        self.assertIn("No campuses", off[self.status])
        self.assertEqual(off[self.slot_check], "PASS")
        hall = dict(enable_yr6_refresh=0, phase1_mw=100, phase1_rfs_q=3, phase2_mw=0, phase3_mw=0)
        advance = self.inputs(
            "E", **hall, commit_rate_override_hr=2, committed_share=1, contract_term_qtrs=1, customer_prepay_pct=0.30
        )
        bad = self.calc.evaluate(self.cells | one | advance)
        self.assertIn("AUDIT FAIL", bad[self.integrity])
        self.assertIn("advance", bad[self.slot("C")].lower())
        self.assertEqual(bad[self.slot_check], "FAIL")
        self.assertFalse(isinstance(bad[self.npv], (float, int)))
        leased = one | {self.slot("D"): 2, active: 2} | self.inputs("F", **hall, exit_renew_expiring_host_lease=0)
        enterprise = self.row(VAL, "Enterprise value")
        cash = self.row(CORP, "Parent cash before sale")
        claims = self.row(CORP, "Parent claims")
        bank = self.row(CORP, "Campus unrestricted cash")
        multiple = self.row(CORP, "Corporate Platform Terminal EV", "E")
        end = q_col(40)
        total = (CORP, f"{end}{self.equity}")
        flow = (CORP, f"{end}{self.row(CORP, 'Annual Levered Free Cash Flow to Corporate Equity')}")
        for year in (1, 2, 3):
            term = 38 - (year - 1) * 4
            case = (
                leased | {self.slot("H"): year} | self.inputs("F", contract_term_qtrs=term, colo_lease_term_qtrs=term)
            )
            for mode, stake in ((1, 1), (2, 0.6), (3, 0.25)):
                ownership = {self.slot("I"): mode, self.slot("J"): stake}
                result = self.calc.evaluate(self.cells | case | ownership)
                self.assertEqual(result[self.slot_check], "PASS")
                # A hall with no continuing rights still owns its unspent cash.
                self.assertAlmostEqual(result[VAL, f"{fy_col(11 - year)}{enterprise}"], 0, places=7)
                if mode != 3:
                    residual = max(
                        0,
                        stake * result[CORP, f"{end}{bank}"]
                        + result[CORP, f"{end}{cash}"]
                        - result[CORP, f"{end}{claims}"],
                    )
                    self.assertAlmostEqual(result[total] - result[flow], residual, places=6)
                else:
                    no_multiple = self.calc.evaluate(self.cells | case | ownership | {(CORP, f"J{multiple}"): 1})
                    self.assertAlmostEqual(result[self.npv], no_multiple[self.npv], places=6)
            renewed = self.calc.evaluate(self.cells | case | self.inputs("F", exit_renew_expiring_host_lease=1))
            self.assertGreater(renewed[total] - renewed[flow], 100)

    def test_invalid_slot_pastes(self) -> None:
        """Keep malformed pasted inputs out of parent NPV."""
        for column, value in (("K", -1), ("B", 2), ("H", 1.5), ("F", "bad"), ("E", 201), ("J", "bad")):
            with self.subTest(cell=self.slot(column)):
                result = self.calc.evaluate(self.cells | {self.slot(column): value})
                self.assertEqual(result[self.slot_check], "FAIL")
                self.assertEqual(result[self.npv], "Check slots")

    def test_preoperating(self) -> None:
        """An unresolved claim needs its own visible warning even if the math balances."""
        edits = self.disabled | {self.slot("H"): 10} | self.inputs("E", phase1_rfs_q=5)
        v = self.calc.evaluate(self.cells | edits)
        self.assertIn("Before operations", v[self.status])
        self.assertIn("unpaid", v[self.status].lower())

    def test_local_lease_period_and_runoff(self) -> None:
        """Do not count a refresh after sale or overlook service between fiscal closes."""
        slot = self.disabled | {self.slot("E"): 1, self.slot("F"): 100, self.slot("D"): 2}
        slot |= self.inputs("F", colo_lease_term_qtrs=20)
        for year, expected in [(7, "PASS"), (6, "PASS"), (5, "FAIL")]:
            result = self.calc.evaluate(self.cells | slot | {self.slot("H"): year})
            self.assertEqual(result[self.slot_check], expected)
        short = self.inputs(
            "F",
            enable_yr6_refresh=0,
            phase1_mw=100,
            phase1_rfs_q=2,
            phase2_mw=0,
            phase3_mw=0,
            contract_term_qtrs=2,
            colo_lease_term_qtrs=2,
            customer_prepay_pct=0,
        )
        self.assertIn("Run-off", self.calc.evaluate(self.cells | slot | short)[self.status])

    def test_deferred_payment_at_sale(self) -> None:
        """Changing the unpaid percentage must not create cash on delivery at closing."""
        edits = self.inputs("E", phase1_rfs_q=20, phase2_rfs_q=20, phase3_rfs_q=20)
        for method in (1, 2):
            terms = self.inputs("E", terminal_method=method)
            paid, credit = [
                self.calc.evaluate(self.cells | edits | terms | self.inputs("E", unpaid_capex_ap_pct=frac))
                for frac in (0, 0.2)
            ]
            for label in ("Total Unlevered Project Cash Flow", "Total Levered Sponsor Common Cash Flow"):
                addr = f"{q_col(40)}{self.row(VAL, label)}"
                self.assertAlmostEqual(paid[VAL, addr], credit[VAL, addr])
            # Earlier payments can change NPV. The last distribution must go through the waterfall.
            sweep = self.row("Three Statements", "Less: Excess Cash Distributions to Common Equity")
            self.assertEqual(credit["Three Statements", f"{q_col(40)}{sweep}"], 0)

    def test_reference_window_mismatch(self) -> None:
        """A preset reference is meaningful only for its own loan window."""
        edits = {self.metric("debt.dscr_start_year"): 1, self.metric("debt.dscr_end_year"): 1}
        case = self.calc.evaluate(self.cells | edits)
        row = self.row("Sensitivities", "DSCR Y")
        self.assertEqual(case["Sensitivities", f"E{row}"], "N/A")
        self.assertIn("Y1", case["Sensitivities", f"A{row}"])

    def test_annual_waterfalls_include_closing_cash_before_sweeps(self) -> None:
        """Every illustrative sale date must give the same residual as a sale on that date."""
        from model_data import run_model

        row = self.row(VAL, "Residual common proceeds")
        for deal in range(1, 6):
            result = self.calc.evaluate(self.cells | {self.metric("inputs.active_deal_id"): deal})
            for year in range(1, 11):
                with self.subTest(deal=deal, year=year):
                    expected = run_model({}, deal, exit_quarter=4 * year)["net_exit_eq"]
                    self.assertAlmostEqual(result[VAL, f"{fy_col(year)}{row}"], expected, places=6)
