# Calculation rules and accounting methods

This reference specifies the equations, timing conventions, and accounting identities shared by the 17-tab Excel workbook (`tools/sheets_*.py`), the single-campus Python verification engine (`tools/model_data.py`), and the multi-campus corporate portfolio engine (`tools/corporate_engine.py`) under `ModelContracts/v2`.

[Workbook guide](model-guide.md) · [Inputs reference](input-reference.md) · [Calculation schedules](workbook-schedules.md) · [Market benchmark survey](requirements-and-benchmarks.md)

## Directed acyclic calculation order and zero circularity

Every modeled quarter `q` (`Q1'27` to `Q4'36`, `40` quarters) evaluates in strict topological order with zero iterative circular references:

1. **Inputs and catalogs:** **Inputs** resolves the active reference deal (`C4`) and global stress overlay (`C5`) into Column `C`; **Chip & Cooling Specs** resolves Gen-1 and Gen-2 rack densities, thermodynamic `Effective PUE`, and structural upgrade flags.
2. **Physical ramp and raw CapEx:** **Capacity & Power** computes energized Critical IT MW, Utility MW, racks, CDUs, floor area, billable chips, metered MWh, and token output. **CapEx & D&A** schedules raw construction S-curves, OEM hardware deposits, and quarter-end CapEx AP.
3. **Beginning-of-quarter IDC and debt draws:** **Debt & Preferred** computes construction Interest During Construction (`IDC`) and cash interest strictly on **beginning-of-quarter** debt balances (`Beginning_Debt * Quarterly_Rate`), sizing PropCo, GPU DDTL, and Perpetual Preferred draws without self-referential debt-on-interest loops.
4. **Placed-in-service D&A, revenue and OpEx:** **CapEx & D&A** links capitalized IDC into placed-in-service facility basis and computes GAAP book cohorts alongside IRS MACRS tax depreciation. **OpEx & Leases** and **Revenue & RPO** evaluate metered electricity, ASC 842 lease balances, RPO waterfalls, and Deferred Revenue amortization.
5. **Non-circular cash floor and sweep:** **Three Statements** computes `Pre_Common_Equity_Cash = Beginning_Cash + CFO + CFI + Debt_and_Preferred_CFF`. If `Pre_Common_Equity_Cash` falls below `Min_Cash_Buffer`, sponsor common equity issues `Min_Cash_Buffer - Pre_Common_Equity_Cash`; after stabilization (`q > Phase3_RFS + 2`), excess cash above `Cash_Sweep_Threshold` sweeps to common distributions. Because equity issuance and sweeps never execute in the same quarter, cash reconciles to the Balance Sheet (`|Assets - (Liabilities + Equity)| < $0.01M`) in one pass.
6. **Valuation and audit:** **Valuation & Returns**, **Checks**, and **Summary** aggregate project and sponsor IRRs, NPVs, MOICs, covenant ratios, and `CHK-01..CHK-11` (plus `ADV-01`) status flags.

<a id="thermodynamic-pue-ashrae-w45-inlet-gate-and-structural-checks"></a>
<a id="physical-power-cooling-compatibility-and-structural-coupling"></a>

## Thermodynamic PUE, ASHRAE W45 inlet gate and structural checks

Facility power, white-space area, and civil/MEP CapEx couple directly to the selected accelerator SKU and cooling tier:

- **Provisioned utility power:** `Utility_MW[q] = Active_Critical_IT_MW[q] * Effective_PUE[q]` (weighting Gen-1 and Gen-2 resolved PUEs by active IT MW share `(Gen1_Active_MW[q] * Eff_PUE_G1 + Gen2_Active_MW[q] * Eff_PUE_G2) / Active_IT_MW[q]` when a Year-6 fleet refresh is active).
- **ASHRAE W45 coolant inlet gate and air-loop guard:** Tier 4 (`TIER_D_W45`) delivers `1.14` PUE when the active liquid-cooled SKU supports warm coolant inlet temperatures `max_inlet_c >= 43.0 C` and `liquid_heat_share > 0`. Deploying a `<43.0 C` liquid SKU (such as `40 C` `GB200_NVL72` or `38 C` `TPU_V7_POD`) in Tier 4 applies a `+0.06` trim-chiller penalty (`1.20` PUE), while `0%`-liquid air-cooled SKUs apply the air-loop PUE guard (`1.34` in Tiers 3-4, or `1.38` in Tiers 1-2 less the `-0.08` Tier-1 retrofit credit when `needs_retrofit = 1`).
- **Cooling compatibility (`CHK-08`):** When `has_opco = 1` and `Rack_IT_kW > Cooling_Tier_Max_Native_kW`, the resolver sets `needs_retrofit = 1` (`AUTO-RETROFIT`), adding `+$0.75M / IT MW` in Tier 1 Air (with a `-0.08` liquid-retrofit PUE credit) or `+$0.35M / IT MW` in higher tiers, plus non-zero liquid CDU capacity.
- **Rack count, ORW pitch and floor area:**
  - `Compute_Racks_per_MW = (1,000 * Compute_IT_Share) / Rack_IT_kW`.
  - Standard EIA cabinets occupy a `600 mm` pitch (`1.00x`) and OCP Open Rack Wide (`ORW`) frames occupy `750 mm / 600 mm = 1.25x` pitch (the maximum `width_mult` in the 9-SKU catalog, used on `HELIOS_MI455X`), spine/storage racks add `14%` of compute rack count, and Tier B Liquid-to-Air (`L2A`) sidecars add `35%` adjacent slot overhead plus `0.50` sidecar CDUs per compute rack. In Tiers 3 and 4, `1.80 MW` in-row CDUs scale as `CEILING(Compute_Racks / Racks_per_CDU)`.
- **Dual structural slab check (`CHK-09`):** Evaluates active Gen-1 (and Gen-2 when Year-6 refresh is enabled) wet rack weight (`kg/rack`) and distributed floor load (`kN/m2`) against the hall rating. Exceeding the rating sets `SLAB-UPGRADED` and adds `+$0.18M / IT MW` to core-and-shell CapEx.
- **Metered MWh vs. provisioned kW:** Switchgear, NNN rent, and CapEx scale with `100%` of nameplate Critical IT MW, whereas metered utility energy reflects workload draw: `Metered_MWh[q] = Active_IT_MW[q] * Blended_Utilization[q] * Thermal_Load_Factor * Effective_PUE * 2,190`. Bare-metal fleets weight `65%` training and `35%` inference load factors (updating from Gen-1 to Gen-2 load factors upon Year-6 refresh); Mode 3 Token Factories use the inference load factor (`~71%-76%` TDP).

<a id="po-to-cash-to-rfs-timing-and-depreciation-cohorts"></a>

## PO-to-cash-to-RFS timing and MACRS versus book depreciation

Capital outflows lead GAAP depreciation across construction and procurement milestones:

- **Facility construction S-curves:** For each campus phase (`p = 1..3`) with effective energization quarter `RFS[p] = Base_RFS[p] + Delay_Quarters`, land, core/shell, and MEP spend accrue ratably across `Build_Quarters` ending at `RFS[p]`, scaled by `(1 + Sales_Tax_Rate * (1 - DC_Tax_Exemption_%))` on qualified MEP and IT equipment.
- **OEM hardware deposits and CapEx AP:** In Operating Modes `1-3`, `20%` (default) OEM deposits are paid in cash two quarters before tranche RFS (`MAX(1, RFS - 2)`), recorded in `Hardware Vendor Deposits` on the Balance Sheet, and applied against GAAP IT additions at `RFS`. Quarter-end unpaid CapEx AP (`20%` default) settles in cash one quarter after `RFS`:
  `Cash_IT_CapEx[q] = Deposit_Paid[q] + (GAAP_IT_Additions[q] - Deposit_Applied[q]) - (CapEx_AP_End[q] - CapEx_AP_Beg[q])`.
- **Year-6 repowering delta:** When `Enable_Yr6_Refresh = 1` and Gen-2 `Rack_IT_kW` exceeds Gen-1 `Rack_IT_kW`, PropCo adds `$0.45M / MW` per `100 kW` of rack density increase at `Refresh_RFS = RFS + Contract_Quarters` to upgrade busways and CDUs.
- **GAAP book depreciation (strictly post-RFS):** Powered land is non-depreciable. Placed-in-service core/shell (including causal initial-build `IDC` markup, with zero Year-6 lookahead leakage into Year-1 D&A) depreciates straight-line over `Shell_Life_Years * 4` (`120` quarters default); MEP and repowering upgrades depreciate over `MEP_Life_Years * 4` (`60` quarters); recurring maintenance CapEx depreciates over `20` quarters; and Gen-1/Gen-2 GPU cohorts depreciate over `GPU_Useful_Life_Years * 4` (`16`, `20`, or `24` quarters).
- **IRS MACRS tax depreciation and NOL/DTL shield:** Tax schedules apply `156`-quarter (`39-year`) nonresidential real-property depreciation to shell, `60`-quarter (`15-year`) land/MEP improvement depreciation to MEP and repowering, `20`-quarter (`5-year`) depreciation to maintenance CapEx, and `Year1_Bonus_%` (`60%` default) at RFS plus `20`-quarter MACRS straight-line remainder on IT hardware. Separate Book and Cash-Tax Net Operating Loss (`NOL`) carryforwards shield taxable income; timing differences accrue to `Deferred Tax Liability (DTL)` floored at `$0.0M` so unreserved net deferred tax assets are never booked during early loss quarters.

## GAAP versus burdened compute gross margin

Public GPU cloud filings frequently place server, GPU, switch, and storage depreciation inside *Technology & Infrastructure* operating expense rather than *Cost of Revenue*. **Three Statements** and **Summary** report both conventions side by side:

- `Direct_Cash_COGS = Metered_Power + Water_Treatment + Third_Party_Colo_Rent + Site_Ops_Staff + Hardware_RMA_Maint + Property_Tax_and_Insurance`
- `GAAP_Gross_Profit = Total_Revenue - Direct_Cash_COGS - Facility_Book_D&A`
- `True_Burdened_Compute_Gross_Profit = GAAP_Gross_Profit - Server_GPU_Switch_Storage_Book_D&A`
- `Site_NOI = Total_Revenue - Direct_Cash_COGS`
- `Adjusted_EBITDA = Site_NOI - Platform_SRE - R&D - SG&A`
- `GAAP_EBIT = True_Burdened_Compute_Gross_Profit - Platform_SRE - R&D - SG&A` (`== Adjusted_EBITDA - Facility_Book_D&A - IT_Book_D&A`)
- **REIT / PropCo cash flow (`Mode 4`):** `FFO = GAAP_Net_Income + Facility_Book_D&A` and `AFFO = FFO - Recurring_Maintenance_CapEx`. Variable maintenance CapEx and SG&A percentages in Mode 4 reference base lease and cross-connect revenue excluding pass-through utility electricity so `Site_NOI`, `Adjusted_EBITDA`, and `Yield_on_Cost` remain invariant to grid power tariff spikes under `100%` NNN pass-through.
- **Ratio-of-sums roll-ups:** Every annual (`FY2027E..FY2036E`) and `10-Yr` margin percentage and `DSCR` cell divides the period numerator sum by the period denominator sum rather than averaging quarterly percentages across pre-energization quarters.

<a id="rpo-backlog-and-customer-prepayments"></a>

## RPO backlog and customer prepayments

In Operating Modes `1` and `2`, multi-year committed compute contracts drive both backlog visibility and upfront CapEx financing:

- **Total Contract Value (`TCV`) bookings:** Signed one quarter ahead of tranche RFS (`MAX(1, RFS - 1)`, preserving full conservation when `RFS = Q1`):
  `TCV_Booking = Billable_Tranche_Chips * Committed_Share * 2,190_hrs * Effective_Committed_Rate * Contract_Quarters`.
- **RPO roll-forward (`CHK-04`):** `Ending_RPO[q] = Beginning_RPO[q] + New_Bookings[q] - Recognized_Committed_Revenue[q]`, split into **Current RPO (Next 24 Months / 8 Quarters)** and long-term backlog.
- **Customer prepayments and Deferred Revenue (`CHK-05`):** Upfront cash prepayments equal `GAAP_IT_Additions * Committed_Share * Customer_Prepay_%` collected at contract signing and amortize ratably over `Contract_Quarters` starting at tranche `RFS` across full `40`-quarter cohort lookbacks (`Ending_Def_Rev = 0` upon contract completion). Any unearned `Ending_Def_Rev[Q40]` remaining at horizon exit is deducted in the terminal equity bridge.
- **Working capital (`DSO`):** Accounts Receivable scales strictly off `Net_Cash_Billed_Revenue = MAX(0, Total_Revenue - Prepay_Revenue_Amortization)` (`AR_End = Net_Cash_Billed_Revenue * AR_Days / 91.25`), preventing double-counting receivables on revenue already collected upfront.

<a id="asc-842-colocation-lease-accounting"></a>

## Escalated ASC 842 colocation lease accounting

In Operating Mode `2` (`Leased-Colo Neocloud`), **OpEx & Leases** models third-party turnkey data center leases from signing through expiration:

- **Off-balance-sheet uncommenced leases:** Prior to each hall's effective `RFS` quarter, signed colocation commitments appear as undiscounted *leases not yet commenced* (matching ASC 842 footnote disclosures).
- **ROU Asset and Lease Liability recognition at RFS:** At `q = RFS[p]`, the present value of escalated quarterly colocation rent across `Colo_Lease_Term_Quarters` is discounted at `q_disc = ASC842_Discount_Rate / 4` and booked simultaneously to `Operating Lease Right-of-Use (ROU) Asset` and `Operating Lease Liability`.
- **Amortization and cash bridge:** Each active quarter accrues imputed lease interest `(Beg_Lease_Liab + New_ROU_Add) * q_disc`, reduces `Lease Liability` by `Cash_Rent - Imputed_Interest`, and reconciles non-cash straight-line vs. escalated cash rent on the Cash Flow Statement via `CFO_Lease_Adjustment = ROU_Amortization - Lease_Liability_Principal_Repayment`.

<a id="propco-facility-debt-and-four-constraint-underwriting"></a>
<a id="gpu-ddtl-and-preferred-moic-floor"></a>

## PropCo facility debt, RPO-gated GPU DDTL and preferred MOIC floor

**Debt & Preferred** separates long-lived real-estate credit from short-lived silicon credit:

- **PropCo senior construction-to-permanent loan (`Modes 1, 3, 4`):** Facility draws fund `(Raw_Facility_Spend + Capitalized_IDC) * Effective_LTC`, where `Effective_LTC` respects `PropCo_Max_LTC`, the `5%` minimum common equity cushion (`1 - Preferred_Share - 0.05`), and lender `Minimum Debt Yield` (`>= 9.50%`) and `Sculpted Minimum DSCR` (`>= 1.25x`) sizing caps. Pre-stabilization interest capitalizes on the exact un-energized campus megawatt fraction `In_Build_Share[q] = MAX(0, 1 - Active_IT_MW[q] / Total_Campus_MW)` (`Cap_IDC[q] = Beg_PropCo_Debt[q] * Quarterly_Rate * In_Build_Share[q]`, while `1 - In_Build_Share[q]` is expensed in cash interest, reaching `0%` capitalized IDC once all campus MW are energized at Phase 3 RFS), followed by straight-line principal amortization over `PropCo_Amort_Quarters` (`80` quarters default).
- **RPO-gated GPU DDTL SPV facility (`Modes 1-3`):** Advances `DDTL_Advance_Rate` (`65%` default) strictly against **net unprepaid IT hardware additions**:
  `DDTL_Draw = GAAP_IT_Additions * (1 - Committed_Share * Customer_Prepay_%) * DDTL_Advance_Rate` (with `Prepay = 0` in uncontracted Mode 3). Each draw cohort amortizes straight-line over `MIN(DDTL_Amort_Quarters, Contract_Term_Quarters)` (`16` quarters / `4` years default inside the `20`-quarter / `5`-year customer contract) so GPU SPV debt always retires at or before RPO contract roll-off.
- **Covenant surveillance (`CHK-10` and `ADV-01`):** Tracks quarterly `CFADS = Adjusted_EBITDA - Cash_Taxes - Maintenance_CapEx`, `Consolidated DSCR = CFADS / Total_Debt_Service` (`CHK-10`), `Annualized Debt Yield = (4 * Quarterly_EBITDA) / Ending_Total_Debt` (`ADV-01`), `Total Debt / Net PP&E`, and `Unsatisfied RPO / Ending DDTL Debt`.
- **Perpetual preferred equity (`Modes 1, 3, 4`):** Funds `Pref_Share_of_Facility` (`10%` default), accretes non-cash `PIK` dividends (`12.75% / 4`) through Phase 3 RFS, pays cash dividends post-stabilization, and enforces a liquidation floor at Q40 exit ahead of common equity:
  `Preferred_Exit_Payoff = MAX(Ending_Accreted_Preferred[Q40], Cumulative_Preferred_Draws * Pref_MOIC_Floor)`.

<a id="token-throughput-and-interactivity-pareto-math"></a>

## Four-regime token Pareto and Joules-per-token math

**Chip & Cooling Specs** and **Unit Economics** translate raw PFLOPS and HBM bandwidth into realized token volume and unit energy cost:

- **Effective throughput per chip (`Tok/s/Chip`):** Selects the base throughput curve for the active interactivity regime (`1: Chat 60 tok/s/user`, `2: Reasoning 75 tok/s/user`, `3: Low-Latency Agentic 100 tok/s/user`, `4: Batch / Pre-Training 20 tok/s/user`) and applies precision, serving-stack, and memory-domain multipliers:
  `Eff_TPS = Base_TPS[Workload] * (FP4_Mult if Use_FP4=1 and Native_FP4=1 else 1.0) * PD_Disagg_Mult * Domain_Factor`.
- **Scale-up MoE memory domain factor:** Frontier `1T+` Mixture-of-Experts models exceed the `~2.3 TB` HBM capacity of an 8-GPU server node (`MoE_Domain_Factor = 0.62..0.76` on Reasoning and Agentic workloads due to scale-out all-to-all communication latency), whereas 72-GPU rack-scale NVLink and UALink domains (`13.4-31.0 TB` HBM/rack) retain `0.96..1.00` domain efficiency.
- **Prefix-cached blended API pricing (`$/1M Tokens`):**
  `Effective_Input_Price = Uncached_Input_Price * ((1 - Cache_Hit_Rate) + Cache_Hit_Rate * Cached_Input_Ratio)`
  `Blended_Token_Price = ((1 - Output_Share) * Effective_Input_Price + Output_Share * Output_Decode_Price) * Scenario_Price_Mult`.
- **Campus-burdened active energy (`Joules / Token`) and serving TCO (`$/1M Tokens`):**
  - `Joules_per_Token = (100 * 10^6 * Infer_Load_Factor) / (Billable_Chips * Eff_TPS) = ((Rack_IT_kW * 1,000 / Chips_per_Rack) * Infer_Load_Factor * Effective_PUE) / (Compute_IT_Share * (1 - RMA_Spare_Buffer) * Eff_TPS)` (`Unit Economics!C28`), preserving `Power_Cost_per_1M_Tokens = Joules_per_Token * (10^6 / 3.6e9) * (Blended_Power_MWh + Water_MWh)` (`Unit Economics!C29`).
  - Fixed capital and site costs (`Hardware D&A + Facility/Colo + Site Ops + Debt Interest`) divide by billable serving token output (`Eff_TPS * Serving_Utilization * 3,600 / 10^6`) to yield **All-In Serving Cost per 1M Blended Tokens**.

<a id="pre-ntp-permitting-epa-nox-physics-and-queue-collateral"></a>

## Pre-NTP permitting, EPA NOx physics and queue collateral

**Pre-NTP & Queue Security** (`Tab 9`) models physical entitlement gates and pre-construction balance-sheet collateral without circularity:

- **EPA standby engine `NOx` emissions (`42 U.S.C. 7602(j)` / `40 CFR Part 60 Subpart IIII`):**
  `NOx_Tons_per_Yr = Total_Campus_IT_MW * 1,000 * Backup_Gen_Share * Annual_Test_Hours * Emission_Factor_g_kWh / 907,184.74`, where `Emission_Factor_g_kWh` equals `0.67` (`Tier-4 Final + Urea SCR`), `6.40` (`Tier-2 Uncontrolled Diesel`), or `0.05` (`5-Line Redundant HV Grid / Fuel-Cell`). Pathway `1` enforces the `< 100 tpy` Title V Synthetic Minor ceiling (`~2Q` Permit-by-Rule lead time), whereas Pathway `2` invokes `< 250 tpy` Title V / PSD dispersion review (`~6Q` lead time), feeding `Critical_Path_PreNTP_Quarters = MAX(Zoning_Lead + Queue_Study_Lead, Air_Lead, MPT_Lead)` and `CHK-12`.
- **Interconnection queue readiness & retail large-load ESA security (`FERC Order 2023` / `PJM M14H` / `ERCOT PGRR115` / `AEP DCT` / `Dominion GS-5`):**
  - While campus MW sit in pre-energization construction (`Unenergized_MW[q] = MAX(0, Planned_IT_MW - Active_IT_MW[q])`), gross security equals `Unenergized_MW[q] * (CRD_per_MW + Substation_Upgrade_Sec_per_MW + Retail_ESA_Sec_per_MW)`. Once energized, `Active_IT_MW[q]` carries `Retail_ESA_Sec_per_MW` until `Final_Phase_RFS + Collateral_Release_Quarters`.
  - `LC_Posted[q] = Gross_Security[q] * LC_Substitution_Share` (incurring quarterly `LC_Posted[q] * LC_Fee_bps / 40,000` in cash OpEx), while `Restricted_Cash_End[q] = Gross_Security[q] * (1 - LC_Substitution_Share)` sits in `Restricted Cash` on the Balance Sheet with `CFI_Restricted_Cash[q] = -(Restricted_Cash_End[q] - Restricted_Cash_Beg[q])`.
- **HV transformer slot deposits, `ASC 970-360` DevEx, `ASC 805-50` ESA rights & `ASC 410-20` brownfield AROs:**
  - `MPT_Slot_Deposit_Paid` is paid one quarter prior to each phase's S-curve start (`MAX(1, Build_Start - 1)`), held in `MPT Slot Deposits` on the Balance Sheet, and applied ratably across the phase's `Build_Quarters` so `Cash_Facility_CapEx = GAAP_Facility_CapEx + MPT_Paid - MPT_Applied`.
  - Early speculative pursuit share (`Pursuit_Exp_Share * PreNTP_DevEx`) expenses in `Q1` OpEx (`ASC 970-360-25-3`); probable capitalized DevEx plus `Acquired_ESA_Rights` (`ASC 805-50`) capitalizes at `Q1` into `Net ESA Connection Rights Intangible` and amortizes straight-line over `ESA_Amort_Years * 4` quarters from phase `RFS`.
  - Brownfield environmental remediation `ARO` (`ASC 410-20`) recognizes a non-cash `Q1` asset addition to `Facility PP&E` (depreciated over `Shell_Life_Years * 4` from `RFS`) and an equal `ARO Liability` that accretes quarterly at `Prior_ARO_Liability * (ARO_Discount_Rate / 4)` through `EBIT` and non-cash `CFO` add-back.

<a id="multi-campus-corporate-consolidation-and-federal-nol-shield"></a>

## Multi-campus corporate consolidation and Federal NOL shield

**Corporate Roll-Up** (`Tab 7`) and `tools/corporate_engine.py` aggregate `1..N` heterogeneous regional campuses into a parent corporate platform:

- **Time-shifted campus scaling & three GAAP consolidation regimes:** Each enabled campus slot `i` scales its selected reference archetype (`0` = active single-campus exact link; `1..5` = Deal `1..5` reference profiles) by `Target_IT_MW_i / 100` shifted to `NTP_Start_Year_i`:
  - `Mode 1 (100% Wholly-Owned)`: consolidates `100%` of revenue, EBITDA, D&A, SPV debt/interest, CapEx, and utility escrows.
  - `Mode 2 (Consolidated VIE w/ NCI)`: consolidates `100%` of revenue, EBITDA, debt, and assets under `ASC 810`, deducting `(1 - Sponsor_Stake_i)` of positive after-tax VIE operating earnings as Noncontrolling Interest (`NCI`) to arrive at **Net Income Attributable to Parent**.
  - `Mode 3 (Unconsolidated Equity-Method JV)`: deconsolidates campus revenue, CapEx, and non-recourse SPV debt (`ASC 323`), recognizing recurring HoldCo `JV_Mgmt_Fee_% * Gross_JV_Revenue` in Consolidated Revenue/EBITDA plus `Sponsor_Stake_i * JV_Operating_Profit` in **Equity in Earnings of Unconsolidated JVs**.
- **HoldCo Revolving L/C escrow release & `IRC Sec. 172` NOL carryforward (`CHK-13`):**
  - Parent HoldCo substitutes up to `MIN(LC_Facility_Limit, Gross_Consolidated_Cash_Escrows * Target_Sub_%)` of Standby L/Cs for campus utility `Restricted Cash`, unlocking trapped cash into Consolidated Corporate `FCFE` while charging issued and undrawn L/C revolver fees alongside HoldCo Convertible Note coupons.
  - Consolidated Federal `NOL` carryforwards absorb `100%` of corporate pre-tax losses (`EBT < 0`) and offset up to `MIN(Available_NOL, 0.80 * EBT)` when `EBT > 0` and `Valuation_Allowance_Flag = 0` (`IRC Sec. 172` post-TCJA `80%` cap).
