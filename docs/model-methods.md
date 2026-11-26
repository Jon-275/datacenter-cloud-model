# Calculation rules and accounting methods

Equations, timing rules, and accounting conventions used across the 17-tab workbook. Every tab calculates in one forward pass from `Q1'27` to `Q4'36` (`40` quarters) without circular references or iterative macros.

[Workbook guide](model-guide.md) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation schedules](workbook-schedules.md) · [Market benchmark survey](requirements-and-benchmarks.md)

## One-way calculation order (no circular references)

Each quarter `q` (`1..40`) calculates in six ordered steps so debt interest, taxes, and cash never loop back onto themselves:

1. **Inputs and hardware catalogs:** **Inputs** copies the selected reference deal (`C4`) and stress overlay (`C5`) into Column `C`. **Chip & Cooling Specs** resolves Gen-1 and Gen-2 rack power, `Effective PUE`, and cooling or floor upgrade flags.
2. **Pre-NTP gates, physical ramp and construction spend:** **Pre-NTP & Queue Security** schedules utility escrows, [Standby L/Cs](glossary.md#standby-lc), and transformer slot deposits. **Capacity & Power** computes energized megawatts, racks, [CDUs](glossary.md#cdu), billable chips, metered MWh, and tokens, while **CapEx & D&A** schedules construction [S-curves](glossary.md#s-curve) and [OEM](glossary.md#oem) hardware deposits.
3. **Beginning-of-quarter loan interest and draws:** **Debt & Preferred** computes construction [IDC](glossary.md#idc) and cash interest strictly on **beginning-of-quarter** loan balances (`Beginning_Debt * Quarterly_Rate`). That rule sizes [PropCo](glossary.md#propco), GPU [DDTL](glossary.md#ddtl), and [Perpetual Preferred](glossary.md#perpetual-preferred) draws without interest-on-interest loops.
4. **Depreciation, revenue and operating costs:** **CapEx & D&A** adds capitalized `IDC` into placed-in-service building cost and runs book and [IRS MACRS](glossary.md#macrs) tax depreciation. **Revenue & RPO** and **OpEx & Leases** compute revenue, [RPO](glossary.md#rpo) backlog, prepayments, metered power, and [ASC 842](glossary.md#asc-842) lease balances.
5. **Minimum cash cure and excess cash sweep:** **Three Statements** calculates cash before common equity (`Beginning_Cash + CFO + CFI + Debt_and_Preferred_CFF`). When cash dips below `Min_Cash_Buffer`, sponsor equity contributes the shortfall; after stabilization (`q > Phase3_RFS + 2`), cash above `Cash_Sweep_Threshold` sweeps to distributions. Because cures and sweeps never occur in the same quarter, the Balance Sheet balances (`Assets = Liabilities + Equity`) in one pass.
6. **Valuation, corporate roll-up and audit gates:** **Valuation & Returns**, **Corporate Roll-Up**, **Summary**, and **Checks** compute project and equity [IRRs](glossary.md#irr), [NPVs](glossary.md#npv), [MOICs](glossary.md#moic), corporate consolidation, and `CHK-01..CHK-13` (plus `ADV-01` and `CTX-SIG`).

<a id="thermodynamic-pue-ashrae-w45-inlet-gate-and-structural-checks"></a>
<a id="physical-power-cooling-compatibility-and-structural-coupling"></a>

## Cooling PUE, ASHRAE W45 inlet gate and structural checks

Facility power, hall square footage, and electrical/cooling CapEx depend directly on the chosen chip [SKU](glossary.md#sku) and cooling tier:

- **Provisioned utility power:**
  `Utility_MW[q] = Active_Critical_IT_MW[q] * Effective_PUE[q]`
  During a Year-6 fleet refresh, `Effective_PUE[q]` weights Gen-1 and Gen-2 [PUE](glossary.md#pue) by each cohort's share of active IT megawatts.
- **ASHRAE W45 warm-water gate and air-loop guard:** Tier 4 (`ASHRAE W45`) achieves `1.14` PUE when the liquid-cooled chip accepts coolant at `>= 43.0 C`. Liquid chips capped below `43.0 C` (such as `40 C` `GB200 NVL72` or `38 C` `TPU v7`) add a `+0.06` [trim-chiller](glossary.md#trim-chiller) penalty (`1.20` PUE). Air-cooled (`0%` liquid) chips use the air-loop guard (`1.34` PUE in Tiers 3-4, or `1.38` in Tiers 1-2 before retrofit credits).
- **Cooling auto-retrofit (`CHK-08`):** Placing high-density racks above a hall's native `kW` limit in Modes `1-3` sets `AUTO-RETROFIT`. That adds `+$0.75M / IT MW` in Tier 1 Air (with a `-0.08` liquid-retrofit PUE credit) or `+$0.35M / IT MW` in higher tiers, plus liquid `CDU` capacity.
- **Rack pitch, CDUs and floor space:**
  `Compute_Racks_per_MW = (1,000 * Compute_IT_Share) / Rack_IT_kW`
  Standard `600 mm` [EIA racks](glossary.md#eia-rack) use a `1.00x` width pitch, while `750 mm` [OCP ORW](glossary.md#ocp-orw) racks (`AMD Helios`) use `1.25x`. Networking and storage add `14%` to rack count. Tier B [L2A sidecars](glossary.md#l2a) add `35%` rack-slot overhead and `0.50` sidecars per compute rack; Tiers 3-4 size `1.80 MW` in-row `CDUs` as `CEILING(Compute_Racks / Racks_per_CDU)`.
- **Floor load check (`CHK-09`):** Compares wet rack mass (`kg`) and floor pressure (`kN/m2`) against the hall rating. Exceeding either limit sets `SLAB-UPGRADED` and adds `+$0.18M / IT MW` to core-and-shell CapEx.
- **Metered energy vs. nameplate power:** Switchgear, [NNN](glossary.md#nnn) rent, and CapEx scale with `100%` of nameplate `Critical IT MW`. Metered electricity scales with actual workload draw:
  `Metered_MWh[q] = Active_IT_MW[q] * Blended_Utilization[q] * Thermal_Load_Factor * Effective_PUE * 2,190`
  Bare-metal clusters weight `65%` training and `35%` inference load factors, while Mode 3 Token Factories use the inference load factor (`~71%-76%` of nameplate TDP).

<a id="po-to-cash-to-rfs-timing-and-depreciation-cohorts"></a>

## Construction cash timing and book versus MACRS depreciation

Cash CapEx leads accounting depreciation across construction and hardware delivery milestones:

- **Facility S-curves:** For each phase (`p = 1..3`) with `RFS[p] = Base_RFS[p] + Delay_Quarters`, land, shell, and [MEP](glossary.md#mep) spend accrue evenly across `Build_Quarters` ending at `RFS[p]`. Qualified MEP and IT spend includes `Sales_Tax_Rate * (1 - DC_Tax_Exemption_%)`.
- **OEM hardware deposits and CapEx payables:** Modes `1-3` pay `20%` (default) `OEM` deposits two quarters before `RFS` (`MAX(1, RFS - 2)`), hold them in `Hardware Vendor Deposits`, and apply them at `RFS`. Quarter-end unpaid CapEx payables (`20%` default) settle one quarter after `RFS`:
  `Cash_IT_CapEx[q] = Deposit_Paid[q] + (GAAP_IT_Additions[q] - Deposit_Applied[q]) - (CapEx_AP_End[q] - CapEx_AP_Beg[q])`
- **Year-6 busway repowering:** When Year-6 refresh is enabled and Gen-2 rack `kW` exceeds Gen-1 rack `kW`, PropCo adds `$0.45M / MW` per `100 kW` of density increase at `Refresh_RFS` to upgrade busways and `CDUs`.
- **GAAP book depreciation (post-RFS only):** Powered land does not depreciate. Placed-in-service shell (including initial-build `IDC`) depreciates straight-line over `Shell_Life_Years * 4` (`120` quarters default). MEP and repowering upgrades depreciate over `MEP_Life_Years * 4` (`60` quarters), maintenance CapEx over `20` quarters, and Gen-1/Gen-2 GPUs over `GPU_Useful_Life_Years * 4` (`16`, `20`, or `24` quarters).
- **IRS MACRS tax depreciation and DTL:** Tax schedules use `156` quarters (`39` years) for shell, `60` quarters (`15` years) for MEP, `20` quarters (`5` years) for maintenance CapEx, and `60%` Year-1 [bonus depreciation](glossary.md#bonus-depreciation) plus `20`-quarter straight-line remainder for IT hardware. Timing differences build a [Deferred Tax Liability (`DTL`)](glossary.md#dtl) floored at `$0.0M` so unreserved net deferred tax assets are never booked during early loss quarters.

## GAAP versus burdened compute gross margin

Public GPU cloud filings often report server and GPU depreciation inside operating expenses rather than Cost of Revenue. **Three Statements** and **Summary** show both margin definitions side by side:

```text
Direct_Cash_COGS              = Metered_Power + Water + Colo_Rent + Site_Staff + RMA_Maint + Prop_Tax_Ins
GAAP_Gross_Profit             = Total_Revenue - Direct_Cash_COGS - Facility_Book_D&A
Burdened_Compute_Gross_Profit = GAAP_Gross_Profit - Server_GPU_Switch_Storage_Book_D&A
Site_NOI                      = Total_Revenue - Direct_Cash_COGS
Adjusted_EBITDA               = Site_NOI - Platform_SRE - R&D - SG&A - Pursuit_DevEx - Standby_LC_Fees
GAAP_EBIT                     = Burdened_Compute_Gross_Profit - OpEx - ESA_Intang_Amort - ARO_Accretion
```

- **REIT / PropCo cash flow (`Mode 4`):**
  `FFO = GAAP_Net_Income + Facility_Book_D&A + ARO_Accretion`
  `AFFO = FFO - Recurring_Maintenance_CapEx`
  In Mode 4, percentage-of-revenue SG&A and maintenance CapEx scale off base lease and cross-connect revenue excluding pass-through electricity, keeping `Site_NOI` and `Yield_on_Cost` unaffected by utility rate swings under `100%` pass-through.
- **Ratio-of-sums annual roll-ups:** Every annual (`FY2027E..FY2036E`) and `10-Yr` margin percentage and [DSCR](glossary.md#dscr) divides the full-period numerator sum by the full-period denominator sum rather than averaging quarterly percentages.

<a id="rpo-backlog-and-customer-prepayments"></a>

## RPO backlog and customer prepayments

In Modes `1` and `2`, multi-year [take-or-pay](glossary.md#take-or-pay) contracts drive both revenue backlog and upfront CapEx funding:

- **Contract bookings (`TCV`):** Booked one quarter ahead of hall energization (`MAX(1, RFS - 1)`):
  `TCV_Booking = Billable_Tranche_Chips * Committed_Share * 2,190 * Effective_Committed_Rate * Contract_Quarters`
- **RPO roll-forward (`CHK-04`):**
  `Ending_RPO[q] = Beginning_RPO[q] + New_Bookings[q] - Recognized_Committed_Revenue[q]`
  Split into **Current RPO (`Next 24 Months / 8 Quarters`)** and long-term backlog.
- **Customer prepayments (`CHK-05`):** Upfront cash equals `GAAP_IT_Additions * Committed_Share * Customer_Prepay_%` at signing and amortizes evenly out of [Deferred Revenue](glossary.md#deferred-revenue) across `Contract_Quarters` from `RFS`. Any unearned `Deferred Revenue` remaining at `Q40` is deducted from terminal equity value.
- **Accounts receivable (`DSO`):** Scales strictly off non-prepaid revenue (`MAX(0, Total_Revenue - Prepay_Amortization) * AR_Days / 91.25`) so prepaid revenue is never billed twice.

<a id="asc-842-colocation-lease-accounting"></a>

## Escalated ASC 842 colocation lease accounting

In Mode `2` (`Leased-Colo Neocloud`), **OpEx & Leases** tracks third-party data-hall leases from signing through expiry:

- **Before RFS:** Signed halls appear off-balance-sheet as undiscounted [uncommenced leases](glossary.md#uncommenced-lease).
- **At RFS:** Present value of escalated quarterly rent across `Colo_Lease_Term_Quarters` (discounted at `ASC842_Discount_Rate / 4`) books simultaneously to `Operating Lease ROU Asset` and `Operating Lease Liability`.
- **Active quarters:** Lease interest accrues at `(Beg_Lease_Liab + New_ROU_Add) * q_disc`, principal falls by `Cash_Rent - Imputed_Interest`, and the Cash Flow Statement bridges straight-line lease expense to cash rent via `ROU_Amortization - Lease_Principal_Repayment`.

<a id="propco-facility-debt-and-four-constraint-underwriting"></a>
<a id="gpu-ddtl-and-preferred-moic-floor"></a>

## PropCo facility debt, GPU DDTL and preferred MOIC floor

**Debt & Preferred** separates long-term property loans from shorter-term GPU cluster loans:

- **PropCo senior loan (`Modes 1, 3, 4`):** Draws `(Raw_Facility_Spend + Capitalized_IDC) * Effective_LTC`, capped simultaneously by `Max LTC`, a `5%` minimum common equity cushion, `Minimum Debt Yield` (`>= 9.50%`), and `Sculpted Minimum DSCR` (`>= 1.25x`). Pre-stabilization interest capitalizes only on the un-energized campus share (`In_Build_Share[q] = MAX(0, 1 - Active_IT_MW[q] / Total_Campus_MW)`), reaching `0%` capitalized `IDC` once all halls reach `RFS`. Principal then amortizes straight-line over `PropCo_Amort_Quarters` (`80` quarters default).
- **RPO-gated GPU DDTL (`Modes 1-3`):** Advances against **net unprepaid hardware cost**:
  `DDTL_Draw = GAAP_IT_Additions * (1 - Committed_Share * Customer_Prepay_%) * DDTL_Advance_Rate`
  Each draw cohort amortizes straight-line over `MIN(DDTL_Amort_Quarters, Contract_Term_Quarters)` (`16` quarters default inside a `20`-quarter contract) so GPU debt pays off before customer contracts expire.
- **Lender covenants (`CHK-10` and `ADV-01`):**
  `CFADS = Adjusted_EBITDA - Cash_Taxes - Maintenance_CapEx`
  `Consolidated_DSCR = CFADS / Total_Debt_Service`
  `Annualized_Debt_Yield = (4 * Quarterly_Adjusted_EBITDA) / Ending_Total_Debt`
- **Perpetual preferred equity (`Modes 1, 3, 4`):** Funds `Pref_Share_of_Facility` (`10%` default), compounds [PIK](glossary.md#pik) dividends (`12.75% / 4`) through Phase 3 `RFS`, pays cash dividends afterward, and claims `MAX(Ending_Accreted_Preferred[Q40], Cumulative_Draws * Pref_MOIC_Floor)` ahead of common equity at `Q40`.

<a id="token-throughput-and-interactivity-pareto-math"></a>

## Token throughput, Pareto speed curves and Joules per token

**Chip & Cooling Specs** and **Unit Economics** convert chip specs into token volume and serving cost:

- **Effective chip throughput (`Tok/s/Chip`):** Takes base speed for the selected [SLA](glossary.md#sla) (`1: Chat 60`, `2: Reasoning 75`, `3: Agentic 100`, `4: Batch 20 tok/s/user`) and applies precision, [PD disaggregation](glossary.md#pd-disagg), and memory-domain factors:
  `Eff_TPS = Base_TPS[Workload] * FP4_Mult * PD_Disagg_Mult * Domain_Factor`
- **Rack memory domain factor:** Frontier `1T+` [MoE](glossary.md#moe) models exceed the `~2.3 TB` [HBM](glossary.md#hbm) of an 8-GPU server (`Domain_Factor = 0.62..0.76` on Reasoning and Agentic SLAs), whereas 72-GPU shared-memory racks (`13.4-31.0 TB` HBM) retain `0.96..1.00` efficiency.
- **Blended API token price (`$/1M Tokens`):**
  `Effective_Input_Price = Uncached_Input_Price * ((1 - Cache_Hit_Rate) + Cache_Hit_Rate * Cached_Input_Ratio)`
  `Blended_Token_Price = ((1 - Output_Share) * Effective_Input_Price + Output_Share * Output_Decode_Price) * Scenario_Price_Mult`
- **Campus energy per token (`Joules / Token`) and serving TCO:**
  `Joules_per_Token = ((Rack_IT_kW * 1,000 / Chips_per_Rack) * Infer_Load_Factor * Effective_PUE) / (Compute_IT_Share * (1 - RMA_Spare_Buffer) * Eff_TPS)`
  `Power_Cost_per_1M_Tokens = Joules_per_Token * (10^6 / 3.6e9) * (Blended_Power_MWh + Water_MWh)`
  Fixed hourly hardware D&A, facility/colo, site staff, and loan interest divide by hourly billable tokens (`Eff_TPS * Serving_Utilization * 3,600 / 10^6`) to yield **All-In Serving Cost per 1M Blended Tokens**.

<a id="pre-ntp-permitting-epa-nox-physics-and-queue-collateral"></a>

## Pre-NTP permitting, EPA NOx physics and queue collateral

**Pre-NTP & Queue Security** (`Tab 9`) models pre-construction permits, equipment slot deposits, and utility collateral:

- **Standby generator `NOx` emissions (`40 CFR Part 60 Subpart IIII`):**
  `NOx_Tons_per_Yr = Total_Campus_IT_MW * 1,000 * Backup_Gen_Share * Annual_Test_Hours * Emission_Factor_g_kWh / 907,184.74`
  `Emission_Factor_g_kWh` equals `0.67` (`Tier-4 Final + SCR`), `6.40` (`Tier-2 Diesel`), or `0.05` (`HV Grid / Fuel-Cell`). Pathway `1` enforces the `< 100 tpy` [Title V](glossary.md#title-v) Synthetic Minor cap (`~2Q` review), Pathway `2` uses the `< 250 tpy` [PSD](glossary.md#psd) cap (`~6Q` review), and `Critical_Path_PreNTP_Quarters = MAX(Zoning + Queue, Air, MPT)` (`CHK-12`).
- **Queue readiness and retail ESA collateral:** Un-energized megawatts (`Planned_IT_MW - Active_IT_MW[q]`) carry `CRD + Substation_Security + Retail_ESA_Security`; energized megawatts carry `Retail_ESA_Security` until `Phase3_RFS + Release_Quarters`. `Standby_LC_Share` posts off-balance-sheet (charging `LC_Posted * LC_Fee_bps / 40,000` to OpEx), while `1 - Standby_LC_Share` sits in Balance Sheet [Restricted Cash](glossary.md#restricted-cash) (`CFI` outflow and release).
- **MPT deposits, `ASC 970-360` DevEx, `ASC 805-50` rights and `ASC 410-20` AROs:**
  - `MPT` slot deposits are paid one quarter before each phase's build start (`MAX(1, Build_Start - 1)`) and credited evenly across `Build_Quarters`.
  - Speculative pursuit costs (`Pursuit_Share * PreNTP_DevEx`) expense in `Q1` OpEx (`ASC 970-360`); remaining DevEx plus purchased `ESA` connection rights (`ASC 805-50`) capitalize at `Q1` and amortize straight-line over `ESA_Amort_Years * 4` quarters from `RFS`.
  - Brownfield cleanup [AROs](glossary.md#aro) (`ASC 410-20`) add a day-one asset to Facility `PP&E` (depreciated over shell life from `RFS`) and an equal liability accreting at `Prior_ARO * (ARO_Rate / 4)` through `EBIT` and non-cash `CFO` add-back.

<a id="multi-campus-corporate-consolidation-and-federal-nol-shield"></a>

## Multi-campus corporate consolidation and Federal NOL shield

**Corporate Roll-Up** (`Tab 7`) aggregates `1..5` regional clusters into a parent [HoldCo](glossary.md#holdco) platform:

- **100 MW normalization and three GAAP consolidation modes:** Reference Archetypes `0..5` normalize to a `100 MW` base (`100 / MAX(1, Configured_Deal_MW)`) so each enabled cluster `i` scales cleanly by `Target_IT_MW_i / 100` shifted to `NTP_Start_Year_i`:
  - `Mode 1 (Wholly-Owned)`: consolidates `100%` of revenue, EBITDA, D&A, SPV debt, CapEx, and cash escrows.
  - `Mode 2 (Consolidated VIE w/ NCI, ASC 810)`: consolidates `100%` of revenue, EBITDA, and SPV debt on top-line lines, then deducts the minority partner's `(1 - Sponsor_Stake_i)` share from Net Income to Parent, annual Parent `FCFE`, and net terminal exit equity (`MAX(0, Exit_EV - Y10_SPV_Debt)`).
  - `Mode 3 (Unconsolidated Equity-Method JV, ASC 323)`: keeps JV revenue, CapEx, and SPV debt off-balance-sheet, books `JV_Mgmt_Fee_% * Gross_JV_Revenue` in Consolidated Revenue/EBITDA, and adds `Sponsor_Stake_i * JV_After_Tax_Net_Earnings` below `Income Tax Provision` so JV profit is never double-taxed at HoldCo.
- **HoldCo L/C escrow release and `IRC Sec. 172` NOL cap (`CHK-13`):**
  - Parent HoldCo replaces up to `MIN(LC_Facility_Limit, Gross_Cash_Escrows * Target_Sub_%)` of campus `Restricted Cash` with Standby L/Cs, releasing trapped cash into Corporate `FCFE` while charging issued and undrawn revolver fees plus HoldCo [Convertible Note](glossary.md#convertible-notes) coupons.
  - Corporate Federal [NOLs](glossary.md#nol) absorb `100%` of pre-tax losses (`EBT < 0`) and shelter up to `MIN(Available_NOL, 0.80 * EBT)` when `EBT > 0` and `Valuation_Allowance = 0` (`IRC Sec. 172` `80%` cap).
