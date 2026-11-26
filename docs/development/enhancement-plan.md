# Historical Wave-2 architecture record (`ModelContracts/v1` -> `v2`)

> **Historical note:** Sections 1 and 2 below archive the **Wave-2 (`ModelContracts/v1`, 15-tab)** delivery stack merged on November 25, 2026. Wave-3 (`PR #13` and `PR #14`, November 26, 2026) upgraded the platform to **`ModelContracts/v2` (17 tabs)** by adding **Corporate Roll-Up** (`Tab 7`, `tools/corporate_engine.py`) and **Pre-NTP & Queue Security** (`Tab 9`, `tools/sheets_prentp.py`) alongside `CHK-12` and `CHK-13`. For current specs, see [Model contracts (`ModelContracts/v2`)](model-contracts.md), [ADR 0005](../decisions/0005-prentp-prerequisites-and-corporate-rollup.md), and the [Workbook guide](../model-guide.md).

## 1. Wave-2 root-cause engineering scope

The 5-reviewer project Council delivered six structural upgrades in Wave-2 before the Wave-3 multi-campus expansion:

1. **Versioned contract and symbolic registry (`tools/contracts.py`):** Introduced `WorkbookRegistry` (`x_map`) to remove hardcoded row coordinates across Python, Excel, PDF, and Web builders, paired with a pre-compiled AST evaluator in `tools/excel_eval.py`.
2. **Orthogonal 5-Deal x 4-Stress `Inputs` layout:** Separated `Active Reference Deal (1..5)` (`GB300 Self-Build`, `GB300 Leased-Colo`, `Rubin Token Factory`, `Turnkey PropCo`, `Air Retrofit`) from `Global Stress Overlay (1..4)` (`Base`, `Upside`, `Downside`, `6-Mo Delay`).
3. **Accounting and formula hardening:**
   - Ratio-of-sums annual (`FY1..FY10`) and `10-Yr` roll-ups for margins, `DSCR`, and MWh-weighted utilization.
   - `Q1` RFS booking conservation and full 40-quarter prepayment cohort amortization.
   - 4-constraint non-circular PropCo debt sizing (`Max LTC`, `5%` equity cushion, `Debt Yield`, `Sculpted DSCR`).
   - 1:1 IRS MACRS tax depreciation parity (`39-yr` shell, `15-yr` MEP, `5-yr` IT/maintenance) between Python and Excel.
   - Escalated `ASC 842` lease accounting, Mode 4 NNN pass-through neutrality, and `Q40` unearned `Deferred Revenue` exit settlement.
4. **Cooling, space and Pareto SLA coupling:** Added the `43 C` `ASHRAE W45` coolant gate, `1.25x` OCP ORW rack pitch, dual `kg` and `kN/m2` slab checks, Tier-A auto-retrofit CDUs, `Joules / Token` energy separation, and 4-regime Pareto SLA curves.
5. **Printable 4-page `Summary`, charts and guardrails:** Formatted `Summary` across four portrait `Letter`/`A4` pages ending with the Page-4 assumption record, stacked native charts below tables, and added passwordless sheet protection and Data Validation.
6. **Tagged PDF, privacy gate and zero-JS Explorer:** Added `tools/render_ic_report.py`, `tools/check_workbook_privacy.py`, and the dependency-free `site/index.html` and `site/explorer.html` showcase.

---

## 2. Delivered pull-request history (Waves 2 and 3)

| Wave / PR | Branch | Scope | Key verification gates |
| --- | --- | --- | --- |
| **W2-1** | `chore/council-and-enterprise-blueprint` | 9 council cards, ADRs `0001..0004`, CI workflows, governance runbooks | `devloop doctor --check`, `test_council_health.py` |
| **W2-2** | `feat/contracts-ast-and-engine-hardening` | `contracts.py`, `excel_eval.py` AST compiler, `model_data.py` accounting/physics fixes | `test_excel_eval.py`, 576-state conservation sweep |
| **W2-3** | `feat/decision-first-workbook-and-inputs` | Decision-first tab layout, 5-Deal x 4-Stress `Inputs`, 1:1 Python/Excel parity | `verify_workbook.py`, `test_contracts_and_invariants.py` |
| **W2-4** | `feat/printable-ic-summary-charts-and-guardrails` | 4-page `Summary`, native charts, layout/protection/validation guardrails | `test_workbook_layout.py`, `test_workbook_protection.py` |
| **W2-5** | `feat/pdf-previews-privacy-and-docs` | Privacy gate, 4-page Tagged PDF + PNGs, tab-ordered docs, claim checks | `test_workbook_privacy.py`, `test_example_pdf.py`, `test_docs_and_claims.py` |
| **W2-6** | `feat/static-showcase-and-w1-explorer` | Zero-JS WCAG 2.2 AA `site/index.html` + `site/explorer.html`, Pages workflow | `test_site_and_explorer.py`, Council `SAFE` |
| **W3-#13** | `feat/corporate-portfolio-engine-and-ast` | `corporate_engine.py` (`1..N` Owned/VIE/JV + HoldCo L/Cs/NOLs), ADR `0005`, `O(1)` lazy AST `INDEX`/`CHOOSE` | `test_corporate_engine.py`, `test_excel_eval.py`, Council `SAFE` |
| **W3-#14** | `feat/workbook-17tab-prentp-and-corporate-rollup` | `ModelContracts/v2` (17 tabs), `Pre-NTP & Queue Security` (`Tab 9`), `Corporate Roll-Up` (`Tab 7`), `[1]..[37]` SEC/ISO citations | `test_prentp_and_corporate_rollup.py`, `82/82` tests, Council `SAFE` |
