# Model contracts, physics coupling and calculation invariants (`ModelContracts/v2`)

Shared schema and invariant rules connecting the 17-tab Excel workbook (`tools/sheets_*.py`), single-campus Python engine (`tools/model_data.py`), multi-campus corporate engine (`tools/corporate_engine.py`), 4-page summary PDF (`tools/render_ic_report.py`), and static Explorer (`site/explorer.html`). Both the Excel formulas and Python engines implement one versioned parameter registry (`tools/contracts.py`).

[Documentation](../README.md) · [Glossary](../glossary.md) · [Build and test guide](../../tests/README.md)

## 1. Schemas and active input digest

- **Version identifiers:** `CONTRACT_SCHEMA = "ModelContracts/v2"` tracks formula and accounting schema versions; `CATALOG_VERSION = "2026.11.v2"` tracks hardware and cooling catalog values.
- **`PhysicsConstants` and `AccountingConstants`:** Frozen dataclasses storing time constants (`40` quarters, `10` years, `2,190` hrs/qtr), rack geometry (`600 mm` EIA vs. `750 mm` ORW = `1.25x` pitch, `14%` network rack share, `1.80 MW` CDU size), retrofit costs, and IRS MACRS schedules (`156Q` shell, `60Q` MEP, `20Q` IT/maintenance).
- **Validated catalogs:** `ChipSpec`, `CoolingTierSpec`, `WorkloadProfileSpec`, and `DealPreset` validate all `9` chip SKUs, `4` cooling tiers, `4` SLA profiles, `5` reference deals, and `4` stress overlays at import time.
- **Shared campus input rules.** The workbook's Inputs and Pre-NTP editable defaults and Python use the same [numeric rules](../../tools/model_input_rules.py). Python raises `ContractValidationError` for unknown fields, nonfinite numbers, out-of-range values, fractional selectors, or a campus with no positive-capacity phase. Supply numbers for selectors. An explicit `deal_id` selects the preset when both selector forms are supplied.
- **Scenario identity.** `ScenarioSnapshot` computes a `SHA-256` digest from active inputs for the Python contract. The worksheet's `CTX-SIG` in `Checks!C19` is a readable context string with selected case and model identifiers. `Summary!B147` prints that context beside the live assumption record. Publication checksums identify the exact released files.

## 2. One-way calculation graph

Every quarter `q` (`1..40`) and annual roll-up (`y = 1..10`) evaluates in strict forward order with zero circular loops:

```text
Active Deal (1..5) + Stress Overlay (1..4) + Chip & Cooling Catalogs
  -> Pre-NTP & Queue Security (EPA NOx cap, CRD/ESA Restricted Cash vs. L/Cs, T-1Q MPT slots, ESA rights, AROs)
  -> Cooling PUE (ASHRAE W45 >=43C gate, Gen-1/Gen-2 refresh PUE) & Auto-Retrofit / Slab Flags
  -> Phased Critical IT MW, Utility MW, Racks (ORW 1.25x pitch & L2A sidecars), CDUs & SqFt
  -> Billable Chips, Thermal Load Factor, Metered MWh & Token Output
  -> Facility S-Curves, OEM/MPT Deposits, CapEx AP & Beginning-Balance PropCo IDC
  -> Placed-in-Service GAAP Book Cohorts vs. Bonus/MACRS Tax D&A
  -> Revenue (PropCo NNN + GPU-hr RPO/Spot + Token API) & Prepayment Waterfalls
  -> Site Cash COGS, ASC 842 ROU/Lease Amortization, Pursuit DevEx & Standby L/C Fees
  -> 4-Constraint PropCo Debt, Mode-Specific GPU Financing, Perpetual Preferred & Covenants
  -> Three Statements (GAAP vs. Burdened GM, NOL/DTL, Cash Cure/Sweep, Balanced BS, FFO/AFFO)
  -> Valuation & Returns + Corporate Roll-Up (100 MW Normalized Modes 1-3, HoldCo L/C & IRC Sec. 172 NOLs)
```

## 3. Binding engineering and accounting invariants

1. **Balance Sheet and cash floor (`INV-BS`):** In every quarter `q` and year `y`, `|Assets - (Liabilities + Equity)| < 1e-9 $M`, ending cash stays `>= Min_Cash_Buffer`, and equity cures and cash sweeps never fire in the same quarter.
2. **Ratio-of-sums roll-ups (`INV-RATIO`):** Annual (`FY1..FY10`) and `10-Yr` margin percentages and `DSCR` cells divide period numerator sums by period denominator sums rather than averaging quarterly ratios.
3. **Cross-engine parity (`INV-PARITY`):** Tested across all `9 x 4 x 4 = 144` `(chip, cooling, mode)` states and all `5 x 4 = 20` `(deal, stress)` presets. Excel formulas and `model_data.run_model()` match within `<= 1e-6 $M` on financial statements and `<= 1e-9` on `IRR`, `MOIC`, and `Yield_on_Cost`.
4. **Thermodynamic and structural coupling (`INV-PHYS`):**
   - `Utility_MW[q] == Active_IT_MW[q] * Eff_PUE[q]`, enforcing the `43 C` `ASHRAE W45` gate (`1.14` PUE vs. `1.20` trim-chiller penalty on `<43 C` liquid chips and `1.34`/`1.38` air-loop guard on air chips).
   - Fixed slot costs (`$/Billable-Chip-hr / util`) stay separate from metered power (`$/Active-Chip-hr` at thermal load factor), preserving `Joules / Token` (`Unit Economics!C28`) and energy cost per 1M tokens (`C29`).
   - PropCo `IDC` capitalizes on the un-energized MW fraction `MAX(0, 1 - Active_IT_MW / Total_Campus_MW)`.
   - Contract-backed GPU debt cohorts in Modes 1 and 2 draw in the first contract quarter. They repay over `MIN(ddtl_amort_qtrs, contract_term_qtrs - 1)` quarters, starting the next quarter. A one-quarter contract has no draw. Mode 3 retains its separate hardware-financing convention.
5. **Causality and contract exhaustion (`INV-CAUSAL`):** Toggling `enable_yr6_refresh` causes `0.0` change before Year-6 deposit quarters, and both `RPO` and `Deferred Revenue` reach `0.0` after contract completion across all tenors (`1..40` quarters).
6. **NNN pass-through neutrality (`INV-NNN`):** In Mode 4 with `100%` power pass-through, `Site_NOI`, `Adj_EBITDA`, and `Yield_on_Cost` do not change when electricity tariffs move.
7. **Pre-NTP planning and collateral reconciliation (`INV-PRENTP`).** `ADV-02` shows estimated standby-generator emissions and calls for site air review. `CHK-12` reconciles utility escrow, transformer deposits and connection rights. Transformer slot deposits net to zero after all modeled RFS dates. Restricted cash ties across Pre-NTP, Three Statements and Q40 exit. Connection rights and asset retirement obligations preserve Balance Sheet equality.
8. **Corporate collapse and portfolio conservation (`INV-CORP`):** `Corporate Roll-Up` (`Tab 7`) and `corporate_engine.py` match single-campus `Three Statements` (`< 1e-9`) when Slot 1 (`Archetype 0`) runs alone with zero HoldCo overhead. Multi-campus portfolios conserve the 5-stage MW funnel, `100 MW` archetype normalization, `ASC 810` VIE `NCI` deductions, after-tax `ASC 323` JV income, HoldCo L/C caps, and the `80%` `IRC Sec. 172` Federal `NOL` shield (`CHK-13`).
