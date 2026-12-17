# Model contracts, physics coupling and calculation invariants (`ModelContracts/v2`)

The workbook and the Python engines share the parameter definitions in `tools/contracts.py`. The report and Explorer use calculated workbook figures.

[Documentation](../README.md) · [Glossary](../glossary.md) · [Build and test guide](../../tests/README.md)

## 1. Schemas and active input digest

- **Version identifiers.** `CONTRACT_SCHEMA` tracks the model schema. `CATALOG_VERSION` identifies the hardware and cooling assumptions.
- **Constants.** `PhysicsConstants` and `AccountingConstants` define 40 quarters, 2,190 hours per quarter, rack geometry, retrofit costs and planning tax lives. Straight-line tax recovery uses 156 quarters for shell, 60 for MEP and 20 for IT and maintenance.
- **Validated catalogs:** `ChipSpec`, `CoolingTierSpec`, `WorkloadProfileSpec`, and `DealPreset` validate all `9` chip SKUs, `4` cooling tiers, `4` SLA profiles, `5` reference deals, and `4` stress overlays at import time.
- **Shared campus input rules.** The workbook's Inputs and Pre-NTP editable defaults and Python use the same [numeric rules](../../tools/model_input_rules.py). Python raises `ContractValidationError` for unknown fields, nonfinite numbers, out-of-range values, fractional selectors, or a campus with no positive-capacity phase. Supply numbers for selectors. An explicit `deal_id` selects the preset when both selector forms are supplied.
- **Scenario identity.** `ScenarioSnapshot` computes a `SHA-256` digest from active inputs for the Python contract. The worksheet's `CTX-SIG` in `Checks!C19` is a readable context string with selected case and model identifiers. `Summary!B147` prints that context beside the live assumption record. Publication checksums identify the exact released files.

## 2. One-way calculation graph

Every quarter `q` (`1..40`) and annual roll-up (`y = 1..10`) evaluates in strict forward order with zero circular loops:

```text
Active Deal (1..5) + Stress Overlay (1..4) + Chip & Cooling Catalogs
  -> Pre-NTP planning (synthetic emissions screen, restricted cash, letters of credit, deposits, rights and retirement obligations)
  -> Cooling PUE assumptions by equipment generation, retrofit and slab checks
  -> Phased Critical IT MW, Utility MW, Racks (ORW 1.25x pitch & L2A sidecars), CDUs & SqFt
  -> Billable Chips, Thermal Load Factor, Metered MWh & Token Output
  -> Straight-line facility spend, deposits, invoices payable and interest on opening balances
  -> Book depreciation at service and planning tax recovery by cohort
  -> Revenue (PropCo NNN + GPU-hr RPO/Spot + Token API) & Prepayment Waterfalls
  -> Site Cash COGS, ASC 842 ROU/Lease Amortization, Pursuit DevEx & Standby L/C Fees
  -> 4-Constraint PropCo Debt, Mode-Specific GPU Financing, Perpetual Preferred & Covenants
  -> Three Statements (GAAP vs. Burdened GM, NOL/DTL, Cash Cure/Sweep, Balanced BS, FFO/AFFO)
  -> Project and sponsor cash flows, campus exit, portfolio attribution, parent funding and sale
```

## 3. Binding engineering and accounting invariants

1. **Balance Sheet and cash floor (`INV-BS`):** In every quarter `q` and year `y`, `|Assets - (Liabilities + Equity)| < 1e-9 $M`, ending cash stays `>= Min_Cash_Buffer`, and equity cures and cash sweeps never fire in the same quarter.
2. **Ratio-of-sums roll-ups (`INV-RATIO`):** Annual (`FY1..FY10`) and `10-Yr` margin percentages and `DSCR` cells divide period numerator sums by period denominator sums rather than averaging quarterly ratios.
3. **Cross-engine parity (`INV-PARITY`):** Tested across all `9 x 4 x 4 = 144` `(chip, cooling, mode)` states and all `5 x 4 = 20` `(deal, stress)` presets. Excel formulas and `model_data.run_model()` match within `<= 1e-6 $M` on financial statements and `<= 1e-9` on `IRR`, `MOIC`, and `Yield_on_Cost`.
4. **Thermodynamic and structural coupling (`INV-PHYS`):**
   - `Utility_MW[q] == Active_IT_MW[q] * Eff_PUE[q]`. The Tier 4 liquid cooling screen assumes 1.14 PUE and adds 0.06 below 43 C. Verify chiller requirements separately.
   - Fixed slot costs (`$/Billable-Chip-hr / util`) stay separate from metered power (`$/Active-Chip-hr` at thermal load factor), preserving `Joules / Token` (`Unit Economics!C28`) and energy cost per 1M tokens (`C29`).
   - PropCo `IDC` capitalizes on the un-energized MW fraction `MAX(0, 1 - Active_IT_MW / Total_Campus_MW)`.
   - Contract-backed GPU debt cohorts in Modes 1 and 2 draw in the first contract quarter. They repay over `MIN(ddtl_amort_qtrs, contract_term_qtrs - 1)` quarters, starting the next quarter. A one-quarter contract has no draw. Mode 3 retains its separate hardware-financing convention.
5. **Contract coverage (`INV-CAUSAL`).** Apply each advance only during covered service and up to committed revenue. Keep outstanding balances on the books. `CHK-14` tests host coverage and `CHK-15` flags advances above signed value. Do not combine phases or hardware generations before testing.
6. **NNN pass-through neutrality (`INV-NNN`):** In Mode 4 with `100%` power pass-through, `Site_NOI`, `Adj_EBITDA`, and `Yield_on_Cost` do not change when electricity tariffs move.
7. **Pre-NTP planning and collateral reconciliation (`INV-PRENTP`).** `ADV-02` shows estimated standby-generator emissions and calls for site air review. `CHK-12` reconciles utility escrow, transformer deposits and connection rights. Transformer slot deposits net to zero after all modeled RFS dates. Restricted cash ties across Pre-NTP, Three Statements and Q40 exit. Connection rights and asset retirement obligations preserve Balance Sheet equality.
8. **Campus sizing and ownership (`INV-CORP`).** Validate every enabled deal. Allocate MW per site using its phase shares, then apply the site count and recompute the schedules. Never scale the final cash flows. A one-site case with the same assumptions and no parent charges matches campus operations. VIE partners share funding and proceeds. Each equity-method JV pays the fee received by the parent before taxes and distributions.
9. **Parent cash.** In each quarter, opening cash plus operating and funding flows plus owner calls less distributions equals closing cash. Reconcile against the consolidated statements and the change in cash held by subsidiaries. `CHK-13` includes this difference. The annual cash-tax estimate uses book earnings and the NOL cap. The allowance affects the deferred asset and book expense only.
10. **Exit.** Determine operating rights and senior claims at the local exit quarter, `41 - start_quarter`. Settle each campus once before ownership attribution. Add parent cash and deduct the convertible note and outstanding escrow substitutions. Report unpaid claims separately.
11. **Return basis.** Exclude construction interest and its depreciation from project cash, tax and salvage calculations. The Python portfolio sums consolidated debt-free project flows and adds the parent's operating contribution after estimated tax. Equity-method investments enter parent equity cash flow separately. Verify a unique annualized IRR or report its absence. Invalid advances block returns even if a root exists.
12. **Lender periods.** Sum cash available and debt service over the selected years, initially 3 through 6. For the quarterly minimum only, omit quarters with at most $0.05M of service. Show the earliest minimum and the omitted count.
