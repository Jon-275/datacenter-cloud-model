# Data Center & Neocloud Model — Enterprise Master Architecture & Delivery Plan

Status on November 25, 2026. This plan synthesizes the 5-reviewer project Council design (`council-build` across Financial Engineering, Data Center & ML Systems Physics, Workbook/Web UX, Principal Architecture/Test/Security/SRE, and Editorial/Claims) to deliver every finding from the `Jon-275/financial-model` (`PR #1`–`#35`) assessment at Fortune-100 production standards.

## 1. Council Synthesis & Root-Cause Engineering Scope

Rather than applying surface formatting over V1 schedules, the Council identified **18 root-cause accounting, thermodynamic, and structural improvements** alongside the full UX, documentation, PDF, privacy, and static-explorer productization suite:

1. **Unified Versioned Contract & Symbolic Registry (`tools/contracts.py`):** Single frozen `ModelContracts/v1` + `WorkbookRegistry` (`x_map`) eliminating magic constants and hardcoded sheet/row coordinates across Python, Excel, PDF, and Web outputs, paired with a pre-compiled tuple-AST evaluator in `tools/excel_eval.py` (`< 2.5s` full build + multi-scenario verification).
2. **Orthogonal 5-Deal × 4-Stress `Inputs` Architecture:** Separates `Active Reference Deal (1..5)` (`1: 100 MW GB300 Self-Build`, `2: 100 MW GB300 Leased-Colo`, `3: 100 MW Vera Rubin Token Factory`, `4: 100 MW Turnkey PropCo Landlord`, `5: 100 MW Air Retrofit / Custom`) from `Global Stress Overlay (1..4)` (`Base`, `Upside`, `Downside`, `6-Mo Delay`), plus optional Deal-Desk committed rate override (`0 = SKU Catalog`).
3. **Institutional Accounting & Formula Hardening (`EC-01`..`EC-10`):**
   - Ratio-of-sums annual (`FY1..FY10`) and `10-Yr` roll-ups (`agg="ratio"`) for `GAAP GM%`, `Burdened GM%`, `EBITDA%`, `DSCR`, and MWh-weighted utilization.
   - Immediate `Q1` RFS booking conservation (`phase1_rfs_q = 1`) and full 40-quarter cohort lookbacks (`range(1, q1 + 1)`) eliminating post-contract Deferred Revenue residuals.
   - 4-constraint non-circular PropCo debt sizing (`MIN(LTC, Debt Yield Cap, Sculpted DSCR Cap)`) wiring `propco_min_debt_yield` and `propco_min_dscr_cov`.
   - Exact 1:1 IRS MACRS tax depreciation parity (`39-yr` shell, `15-yr` MEP/repowering, `5-yr` maintenance & bonus/MACRS IT) between `model_data.py` and Excel.
   - Causal initial-build `idc_mult` (zero Year-6 lookahead leakage into Year-1 D&A), escalated ASC 842 PV & straight-line lease accounting, Mode-4 NNN pass-through tariff neutrality (`ex_pwr_rev`), exit unearned `def_end[Q40]` deduction, and bounded payback (`>10.0 yrs` guard).
4. **Thermodynamic Cooling, Space & Pareto SLA Coupling:**
   - Heat-split + `ASHRAE W45` (`max_inlet_c >= 43°C`) `Eff_PUE` (applying trim-chiller penalty to `40°C`-capped SKUs in Tier 4 and air loop PUE to `0%`-liquid SKUs), exact `750 mm / 600 mm = 1.25x` OCP ORW rack pitch, refresh-gated dual `kg` & `kN/m²` slab checks, non-zero Tier-A auto-retrofit CDU sizing, Gen-2 thermal load factors in Years 6–10, `Joules/Token` active-power separation in `Unit Economics`, and 4-regime Pareto SLA curves (`Pre-Training`, `Frontier Decode`, `Low-Latency Agentic`, `Batch Reasoning` + SLA ceiling guard).
5. **15-Tab Decision-First UX, 4-Page Printable `Summary`, Native Charts & Guardrails:**
   - `1. Start Here` → `2. Inputs` → `3. Summary` → `4. Unit Economics` → `5. Chip & Cooling Specs` → `6. Sensitivities` → `7. Appendix` → `8. Capacity & Power` → `9. CapEx & D&A` → `10. Revenue & RPO` → `11. OpEx & Leases` → `12. Debt & Preferred` → `13. Three Statements` → `14. Valuation & Returns` → `15. Checks`.
   - 4-page `Letter`/`A4` portrait `Summary` (`Cols B:I`, non-printing rail `Col K`) ending with Page 4 (**Input & Financing Decisions Record**), native stacked-below `openpyxl` charts, plain-English `<dataValidations>`, passwordless `<sheetProtection>`, and bit-for-bit deterministic `.xlsx` packaging.
6. **Complete User/Enterprise Docs, Tagged 4-Page PDF/PNGs, Privacy Gate & Zero-JS Showcase + Explorer:**
   - 10-file tab-ordered user & maintainer documentation suite audited by `tests/test_docs_and_claims.py` (100% link/anchor, tab-order, `Inputs` row-bijection, attribution-hygiene, and cell-reconciled numerical claim checks).
   - Deterministic 4-page tagged PDF (`docs/examples/datacenter-ic-example.pdf`) + 5 preview PNGs (`docs/images/*.png`) reconciled cell-for-cell against `Summary` (`tests/test_example_pdf.py`), `tools/check_workbook_privacy.py`, Apache-2.0 `LICENSE`, `.github/ISSUE_TEMPLATE/`, and dependency-free WCAG 2.2 AA `site/index.html` + `site/explorer.html` (`5` Deals × `9` Chips × `4` Cooling Tiers).

---

## 2. Six-PR Modular Stack (`split-stack`)

Each pull request builds cleanly, ships with dedicated invariant/regression tests and changelog fragments, and passes CI, `Gemini review`, `Reflection review`, `Review labels`, and `Council review`:

| Stack # | Branch | Base | Scope & Key Deliverables | Verification Gates |
| ---: | --- | --- | --- | --- |
| **1** | `chore/council-and-enterprise-blueprint` | `main` | 9 council cards (`devloop/council/*.md`), 4 ADRs (`docs/decisions/0001..0004-*.md`), `council.yml`, stacked-PR `ci.yml`, `model-contracts.md`, `enterprise-operations.md`, `test_council_health.py` | `devloop doctor --check`, `test_council_health.py` (`0` errors, `0` warnings) |
| **2** | `feat/contracts-ast-and-engine-hardening` | Stack #1 | `tools/contracts.py` (`ModelContracts/v1` + `WorkbookRegistry`), `excel_eval.py` `&`/`TEXT`/`compile_workbook()` AST (`<0.5s` multi-scenario eval), `model_data.py` 18 accounting & physics fixes, `test_excel_eval.py` | `test_excel_eval.py`, 576-state Python BS & conservation sweep (`< 1e-9`) |
| **3** | `feat/decision-first-workbook-and-inputs` | Stack #2 | 15-tab rename (`Start Here`..`Checks`), 5-Deal × 4-Stress `Inputs`, `Appendix` divider, symbolic `WorkbookRegistry` migration across `sheets_*.py`, 1:1 Excel/Python formula parity, `test_contracts_and_invariants.py` | `verify_workbook.py`, `test_contracts_and_invariants.py` (`144` chip×cooling×mode + `20` deal×stress states `< 1e-9`) |
| **4** | `feat/printable-ic-summary-charts-and-guardrails` | Stack #3 | 4-page portrait `Summary` + Page-4 *Input & Financing Decisions Record*, native stacked-below charts (`workbook_charts.py`), ECMA-376 layout/outlines/deterministic zip (`workbook_layout.py`), `input_validation.py`, passwordless `workbook_protection.py` | `test_workbook_layout.py`, `test_report_structure.py`, `test_workbook_protection.py`, deterministic SHA-256 check |
| **5** | `feat/pdf-previews-privacy-and-docs` | Stack #4 | `check_workbook_privacy.py`, deterministic 4-page tagged PDF + 5 PNG previews (`render_ic_report.py`), `LICENSE`, `.github/ISSUE_TEMPLATE/`, 10-file tab-ordered user/maintainer docs, `test_docs_and_claims.py` | `test_workbook_privacy.py`, `test_example_pdf.py`, `test_docs_and_claims.py` (100% links, rows & numerical claims) |
| **6** | `feat/static-showcase-and-w1-explorer` | Stack #5 | Zero-JS WCAG 2.2 AA `site/index.html` + `site/explorer.html` (reconciled 5-Deal & 9-Chip Explorer), `export_web_fixtures.py`, `build_site.py`, `pages.yml`, `test_site_and_explorer.py` + full 5-reviewer `council-review` audit | `test_site_and_explorer.py`, SHA-256 download parity, 5-reviewer `Council review` = `SAFE` (`0` P0/P1) |
