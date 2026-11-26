# Model Contracts, Physics Coupling, and Calculation Invariants (`ModelContracts/v2`)

These contracts govern the shared behavior across the 17-tab Excel workbook compiler (`tools/sheets_*.py`), the independent single-campus Python engine (`tools/model_data.py`), the multi-campus corporate portfolio engine (`tools/corporate_engine.py`), the 4-page IC PDF renderer (`tools/render_ic_report.py`), and the static Deal & Chip Explorer (`site/explorer.html`). Both the Excel formula graph and the Python engines remain separately testable implementations bound to one versioned parameter and unit registry (`tools/contracts.py`).

## 1. Boundary Schemas and Active Input Identity

- **`CONTRACT_SCHEMA = "ModelContracts/v2"`** and **`CATALOG_VERSION = "2026.11.v2"`** identify methodology and hardware-benchmark catalog revisions separately.
- **`PhysicsConstants` and `AccountingConstants`:** Immutable frozen dataclasses holding time-grid constants (`40` quarters, `10` fiscal years, `8,760` hrs/yr, `2,190` hrs/qtr), physical geometry (`600 mm` EIA rack vs `750 mm` OCP Open Rack Wide = `1.25x` pitch, `14%` spine/storage rack overhead, `1.80 MW` in-row CDU rating), thermal retrofit deltas, and IRS MACRS depreciation horizons (`156`-quarter 39-yr shell, `60`-quarter 15-yr MEP/repowering, `20`-quarter 5-yr maintenance and IT hardware).
- **`ChipSpec`, `CoolingTierSpec`, `WorkloadProfileSpec`, and `DealPreset`:** Typed, `__post_init__`-validated catalogs for all 9 accelerator SKUs, 4 cooling tiers, 4 workload SLA regimes, 5 side-by-side Reference Deals, and 4 orthogonal Global Stress Overlays.
- **`ScenarioSnapshot` & Active Digest:** Computes a canonical SHA-256 signature over active inputs only (filtering out inactive operating-mode parameters and `refresh_chip_id` when `enable_yr6_refresh == 0`), mirrored on `Checks` so report and web exports verify exact assumption provenance.

## 2. Quarterly Directed Acyclic Calculation Order

Every modeled quarter $q \in \{1..40\}$ evaluates in strict topological order with zero iterative loops:

```text
Active Deal (1..5) + Global Stress Overlay (1..4) + Chip & Cooling Catalogs
  -> Thermodynamic PUE (ASHRAE W45 >=43C inlet gate, Gen-1/Gen-2 MW-weighted refresh PUE) & Auto-Retrofit/Slab Flags
  -> Phased Critical IT MW, Utility MW, Racks (w/ ORW 750mm/600mm = 1.25x max pitch & L2A sidecars), CDUs & SqFt
  -> Billable Chips, Workload Thermal Load Factor (Gen-1 vs Gen-2), Metered MWh & Token Output
  -> Construction S-Curves, OEM Deposits, CapEx AP & Beginning-of-Quarter PropCo IDC (MAX(0, 1 - Active_IT_MW / Total_Campus_MW))
  -> Placed-in-Service GAAP Book Cohorts vs. Bonus/MACRS Tax D&A
  -> Multi-Layer Revenue (PropCo NNN + GPU-hr RPO/Spot + Token API) & Prepayment Roll-Forwards
  -> Direct Site COGS, Escalated ASC 842 ROU/Lease Amortization & Ex-Pass-Through OpEx
  -> 4-Constraint PropCo Senior Debt, RPO-Gated GPU DDTL (MIN(ddtl_amort_qtrs, contract_term_qtrs)), Perpetual Preferred & Covenants
  -> Income Statement (GAAP vs. Burdened Compute GM), NOL/DTL Tax Shield, Non-Circular Cash Sweep/Cure & Balance Sheet
  -> Unlevered & Levered Cash Flows, Exit Waterfall (net of Unearned DefRev & Pref MOIC Floor), IRR/NPV/MOIC/AFFO
```

## 3. Binding Engineering and Accounting Invariants

1. **Balance Sheet & Cash Conservation (`INV-BS`):** $\forall q \in \{1..40\}, \forall y \in \{1..10\}: |\text{Assets} - (\text{Liabilities} + \text{Equity})| < 10^{-9}\text{ \$M}$, with ending cash $\ge \text{Min\_Cash\_Buffer}$ and $\text{Equity\_Issued}_q \cdot \text{Common\_Dist}_q = 0$.
2. **Ratio-of-Sums Period Roll-Ups (`INV-RATIO`):** Every annual (`FY1..FY10`) and `10-Yr` margin percentage and `DSCR` cell equals `Period_Numerator_Sum / Period_Denominator_Sum` (never an unweighted average of quarterly ratios across pre-RFS zero quarters).
3. **1:1 Cross-Engine Parity (`INV-PARITY`):** Across all `9 × 4 × 4 = 144` `(chip, cooling, mode)` combinations and all `5 × 4 = 20` `(deal, stress)` states, Excel formulas and `model_data.run_model()` reconcile within $\le 10^{-6}\text{ \$M}$ on every 3-statement vector and $\le 10^{-9}$ on `IRR`, `MOIC`, and `Yield_on_Cost`.
4. **Thermodynamic & Structural Integrity (`INV-PHYS`):**
   - $\text{Utility\_MW}_q \equiv \text{Active\_IT\_MW}_q \cdot \text{Eff\_PUE}_q$; Tier 4 (`ASHRAE W45`) delivers `1.14` PUE when `max_inlet_c >= 43°C` and `liquid_heat_share > 0`, applies a `+0.06` trim-chiller penalty (`1.20` PUE) on `<43°C` liquid SKUs, and applies the `1.34` / `1.38` air-loop PUE guard on `0%`-liquid SKUs (with MW-weighted Gen-1/Gen-2 PUE across fleet refresh).
   - Separate fixed slot cost (`$/Billable-Chip-Slot-hr / util`) from active metered electricity (`$/Active-Chip-hr` at workload thermal load factor), preserving campus-burdened $\text{Joules\_per\_Token} = \frac{100 \times 10^6 \times \text{Infer\_LF}}{\text{Billable\_Chips} \times \text{Eff\_TPS}}$ and $\text{Power\_USD\_per\_1M\_Tok} \equiv \text{Joules\_per\_Token} \times \frac{10^6}{3.6 \times 10^9} \times (\text{Power} + \text{Water})\text{\$/MWh}$.
   - PropCo construction IDC capitalizes strictly on the un-energized MW fraction $\max(0, 1 - \text{Active\_IT\_MW}_q / \text{Total\_Campus\_MW})$, and GPU DDTL cohorts amortize over $\min(\text{ddtl\_amort\_qtrs}, \text{contract\_term\_qtrs})$ inside contract life.
5. **Causal Time-Invariance & Contract Exhaustion (`INV-CAUSAL`):** Toggling `enable_yr6_refresh` produces exact `0.0` delta prior to Year-6 deposit quarters, and both `RPO` and `Deferred Revenue` reach exact `0.0` after contract expiry across all contract tenors (`1..40` quarters) including immediate `Q1` RFS.
6. **NNN Pass-Through Neutrality (`INV-NNN`):** In Mode 4 (`Pure PropCo Landlord`) with `100%` utility pass-through, `Site_NOI`, `Adj_EBITDA`, and `Yield_on_Cost` are invariant to grid electricity tariff changes.
7. **Pre-NTP Air Quality & Collateral Conservation (`INV-PRENTP`):** Standby engine `NOx` (`tpy`) obeys EPA NSPS Subpart IIII / Title V statutory caps (`< 100 tpy` Minor SCR vs `< 250 tpy` PSD), `MPT` slot deposits conserve to `$0.00` post-RFS, `Restricted Cash` utility escrows reconcile identically between `Pre-NTP & Queue Security`, `Three Statements` (`CFI` & Balance Sheet), and terminal exit, and `ASC 805-50` ESA intangibles + `ASC 410-20` ARO accretion preserve exact Balance Sheet identity.
8. **Corporate Single-Campus Collapse & Multi-Campus Scaling (`INV-CORP`):** `Corporate Roll-Up` (`Tab 7`) and `corporate_engine.run_corporate_portfolio` collapse identically (`< 10^{-9}`) to single-campus `run_model` when Slot 1 (`Archetype 0`) runs alone with zero HoldCo overhead, while conserving the 5-stage MW funnel, HoldCo L/C commitment ceiling, VIE NCI / Equity-Method JV accounting, and `IRC Sec. 172` `80%` Federal NOL shield across arbitrary `1..N` regional portfolios.
