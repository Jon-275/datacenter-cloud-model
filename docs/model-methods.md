# Calculation methods

See how the model calculates power, costs, cash flow, debt, and returns. The forecast runs by quarter from 2027 through 2036. The 100 MW GB300 self-build examples show how to check the calculations.

[Workbook guide](model-guide.md) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation schedules](workbook-schedules.md) · [Market benchmark survey](requirements-and-benchmarks.md)

## Facts and assumptions to test

Separate physical relationships, model conventions, and site-specific rules from the assumptions you plan to vary.

| Physical relationships and model context | Forecast assumptions to stress-test |
| --- | --- |
| `1 MW = 1,000 kW`; `2,190 hrs/quarter`; `1 MWh = 3.6 x 10^9 Joules`. | **Energization schedule (`Inputs!E23:I28`, `C5 = 4`):** grid and transformer delays push revenue out while `IDC` accrues. |
| `Utility MW = Critical IT MW x Effective PUE`; coolant `< 43 C` cannot run chiller-free at `ASHRAE W45`. | **Contracted rate & prepayment (`Inputs!E51`, `E56`):** set `RPO` coverage, `DDTL` loan size, and upfront common cash. |
| Air permit thresholds vary by site and pollutant. The workbook estimates emissions for planning. | **Post-contract GPU value (`Inputs!E15`, `E58`):** Year-6 refresh CapEx vs. secondary rental rate retention (`50%` default). |
| The planning tax schedule uses straight-line lives for residual basis. The original and replacement IT cohorts have separate bonus eligibility and rate assumptions. | **GAAP GPU useful life (`Inputs!E12`):** changes book depreciation and burdened gross margin. Cash tax uses a separate schedule. |
| The single-site cash tax schedule applies the general post-2017 federal `NOL` limit to positive annual taxable income. [Federal NOL rules](https://uscode.house.gov/us/usc/119-120/t26/s172/) | **Token mix & SLA speed (`Inputs!E13`, `E66:I71`):** decode share, cache hit rate, and latency targets drive `$/1M` API margins. |

## Calculation order

Spreadsheet models become circular when loan interest depends on ending debt that simultaneously borrows to pay that quarter's interest. Charging interest on **beginning-of-quarter** debt balances and sizing cash equity cures before distributions keeps every formula one-way:

1. **Inputs and catalogs:** **Inputs** copies the active case (`C4`) and stress (`C5`) into Column `C`; **Chip & Cooling Specs** resolves rack `kW`, `Effective PUE`, and physical upgrade flags.
2. **Pre-NTP gates, physical ramp and S-curves:** **Pre-NTP & Queue Security** schedules utility escrows and transformer deposits; **Capacity & Power** and **CapEx & D&A** compute energized megawatts, billable chips, construction [S-curves](glossary.md#s-curve), and [OEM](glossary.md#oem) deposits.
3. **Beginning-of-quarter loan interest and draws:** **Debt & Preferred** computes construction [IDC](glossary.md#idc) and cash interest on **beginning-of-quarter** balances (`Beginning_Debt * Quarterly_Rate`), sizing [PropCo](glossary.md#propco), GPU [DDTL](glossary.md#ddtl), and [Perpetual Preferred](glossary.md#perpetual-preferred) draws directly.
4. **Depreciation, revenue and operating costs:** **CapEx & D&A** allocates total construction interest across phases in proportion to construction cost. Each phase starts depreciation when it enters service. **Revenue & RPO** and **OpEx & Leases** calculate revenue, [RPO](glossary.md#rpo) backlog, metered power, and [ASC 842](glossary.md#asc-842) leases.
5. **Minimum cash cure and excess cash sweep:** **Three Statements** checks pre-equity cash (`Beginning_Cash + CFO + CFI + Debt_Preferred_CFF`). Shortfalls below `Min_Cash_Buffer` trigger common equity cures, while post-stabilization surpluses above `Cash_Sweep_Threshold` sweep to distributions (`Assets = Liabilities + Equity`).
6. **Valuation, corporate roll-up and checks:** **Valuation & Returns**, **Corporate Roll-Up**, **Summary**, and **Checks** compute [IRRs](glossary.md#irr), [NPVs](glossary.md#npv), [MOICs](glossary.md#moic), multi-site consolidation, and `CHK-01..CHK-14` (plus `ADV-01`, `ADV-02` and `CTX-SIG`).

<a id="thermodynamic-pue-ashrae-w45-inlet-gate-and-structural-checks"></a>
<a id="physical-power-cooling-compatibility-and-structural-coupling"></a>

## Cooling PUE, ASHRAE W45 inlet gate and structural checks

Every watt spent on chillers or fans reduces the utility power left for revenue-generating racks. Higher rack density fits more accelerators into fewer halls, but triggers cooling or slab upgrades if the building was built for lighter air-cooled servers.

- **Provisioned utility power:**
  `Utility_MW[q] = Active_Critical_IT_MW[q] * Effective_PUE[q]`
  During a Year-6 refresh, `Effective_PUE[q]` weights Gen-1 and Gen-2 [PUE](glossary.md#pue) by active IT megawatt share.
- **ASHRAE W45 warm-water gate and air-loop guard:** Tier 4 (`ASHRAE W45`) achieves `1.14` PUE when liquid-cooled chips accept `>= 43.0 C` water. Liquid chips rated below `43.0 C` (`40 C` `GB200 NVL72`, `38 C` `TPU v7`) add a `+0.06` [trim-chiller](glossary.md#trim-chiller) adjustment (`1.20` PUE). Air-cooled (`0%` liquid) chips use the air-loop guard (`1.34` PUE in Tiers 3-4; `1.38` in Tiers 1-2 before retrofit credits).
- **Cooling fit (`CHK-08`).** An active rack above the hall's native limit triggers `AUTO-RETROFIT` for an operator fleet. The same breach in a landlord design calls for a tenant cooling review. Confirm the required cooling and the division of work with the tenant. The modeled facility allowance is `$0.75M/MW` for Tier 1 Air and `$0.35M/MW` for Tiers 2–4. The Tier 1 retrofit reduces PUE by 0.08. The tenant owns its hardware.
- **Structural fit (`CHK-09`).** A modeled facility slab upgrade adds `$0.18M/MW` when rack weight or floor pressure exceeds the hall rating. A host slab review asks the lease provider to confirm the rating when no sponsor reinforcement is modeled. Checks and the printed assumptions page identify each affected generation and its first service quarter. The workbook reports refresh equipment deployed within the forecast and labels landlord equipment as tenant design.
- **Rack pitch, CDUs and metered energy:**
  `Compute_Racks_per_MW = (1,000 * Compute_IT_Share) / Rack_IT_kW`
  Energy at workload uses each generation's active IT capacity, utilization, thermal load factor, and PUE. An operator fleet that stays powered draws at least 25% of nameplate IT power plus facility overhead. An explicit zero spot or inference utilization means no demand for that stream, even under a positive stress adjustment.
  Standard `600 mm` [EIA racks](glossary.md#eia-rack) use `1.00x` width vs. `1.25x` on `750 mm` [OCP ORW](glossary.md#ocp-orw) racks (`AMD Helios`). Networking adds `14%` racks; Tier B [L2A sidecars](glossary.md#l2a) add `35%` rack slots. Tiers 3-4 use the catalog in-row [CDU](glossary.md#cdu) count.
- **Tier 1 retrofit sizing.** When the catalog has no rack count per cooling unit, the model uses a 1,800 kW fallback unit. Divide that rating by the rack's kW and round down to whole racks per unit. Divide the rack-equivalent count by that allowance and round up to units. At 144 kW, a unit serves at most 12 racks. A single rack above the rating produces a cooling sizing failure in Checks. Capacity & Power and Unit Economics use the same physical count. Retrofit costs still use the per-MW allowances.
- **Deal 1 example (`Unit Economics` Row 9):** At `114.0 MW` facility utility power and `1.14` PUE (`GB300 NVL72`), `100.00 MW` reaches IT racks (`638` racks and 44,536 billable GPUs after `3%` [RMA](glossary.md#rma) spares).

<a id="po-to-cash-to-rfs-timing-and-depreciation-cohorts"></a>

## Construction cash timing and book versus planning tax depreciation

Cash leaves the bank quarters before GAAP depreciation begins because land, shell S-curves, and hardware deposits are paid during construction, while final equipment invoices (`CapEx AP`) settle after energization. Bonus depreciation on eligible placed-in-service equipment can reduce taxable income without lowering GAAP operating income.

- **Facility S-curves & Year-6 repowering:** Land, shell, and [MEP](glossary.md#mep) spend accrue evenly across `Build_Quarters` ending at `RFS[p] = Base_RFS[p] + Delay_Quarters`, including net sales tax `Sales_Tax_Rate * (1 - DC_Tax_Exemption_%)`. If Year-6 Gen-2 rack `kW` exceeds Gen-1 `kW`, PropCo adds `$0.45M / MW` per `100 kW` increase to upgrade busways and `CDUs`.
- **OEM hardware deposits and CapEx payables:** Modes `1-3` pay `20%` `OEM` deposits at `MAX(1, RFS - 2)` and settle `20%` unpaid CapEx payables one quarter after `RFS`:
  `Cash_IT_CapEx[q] = Deposit_Paid[q] + (GAAP_IT_Additions[q] - Deposit_Applied[q]) - (CapEx_AP_End[q] - CapEx_AP_Beg[q])`
- **Book and planning tax depreciation.** Land does not depreciate. The book schedule uses straight-line lives from `RFS`. The planning tax schedule uses straight-line recovery of `156Q` for shell, `60Q` for MEP, and `20Q` for remaining IT and maintenance basis. It approximates tax recovery without the statutory MACRS declining-balance tables or placement conventions. For original and replacement IT, enter the eligible share and bonus rate separately. The quarterly schedule shows bonus, remaining-basis depreciation, and ending IT tax basis by cohort. The `60%` defaults are planning assumptions. Law basis reviewed December 4, 2026. Qualified property generally has a `100%` federal allowance if acquired and placed in service after January 19, 2025, subject to eligibility and elections. [IRS bonus guidance](https://www.irs.gov/irb/2026-06_IRB)
- **Cash taxes and loss carryforwards.** A fiscal year starts with the prior year's remaining NOL. At year-end, a loss adds to the carryforward, or positive income uses up to `80%` of that income, limited by the opening NOL. Q1–Q3 installments use positive year-to-date taxable income. Q4 settles the difference, including modeled refunds of overpayments. This calendar-year screen models a single post-2017 NOL pool. It excludes separate state rules, carrybacks and ownership-change restrictions. The book provision still uses a separate simplified book-income and deferred-tax bridge. [Federal NOL rules](https://uscode.house.gov/us/usc/119-120/t26/s172/)
- **Unlevered project tax.** Project IRR retains its normalized tax charge on positive book EBIT, before direct interest and financing fees. Book depreciation can still include capitalized construction interest. Sponsor cash flow uses the modeled cash payments and annual true-up.

## GAAP versus burdened compute gross margin

Several public GPU cloud operators classify GPU and server depreciation inside operating expenses rather than Cost of Revenue, producing `70%-89%` GAAP gross margins even though accelerators depreciate over 4 to 6 years. The model reports **Burdened Compute Gross Margin** right beside GAAP Gross Margin so hardware wear is always accounted for in unit margins:

```text
Direct_Cash_COGS              = Metered_Power + Water + Colo_Rent + Site_Staff + RMA_Maint + Prop_Tax_Ins
GAAP_Gross_Profit             = Total_Revenue - Direct_Cash_COGS - Facility_Book_D&A
Burdened_Compute_Gross_Profit = GAAP_Gross_Profit - Server_GPU_Switch_Storage_Book_D&A
Site_NOI                      = Total_Revenue - Direct_Cash_COGS
Adjusted_EBITDA               = Site_NOI - Platform_SRE - R&D - SG&A - Pursuit_DevEx - Standby_LC_Fees
GAAP_EBIT                     = Burdened_Compute_Gross_Profit - OpEx - ESA_Intang_Amort - ARO_Accretion
```

- **REIT cash flow (`Mode 4`) & ratio roll-ups:** `FFO = GAAP_Net_Income + Facility_Book_D&A + ARO_Accretion` and `AFFO = FFO - Recurring_Maintenance_CapEx` (with Mode 4 variable OpEx scaled off ex-power rent so `100%` utility pass-through stays tariff-neutral). Every annual and `10-Yr` percentage or [DSCR](glossary.md#dscr) divides full-period sums (`Sum_Numerator / Sum_Denominator`).
- **Deal 1 example (`Summary` Page 2):** In Year 3, Deal 1 reports `89.2%` unburdened GAAP Gross Margin, while subtracting `$1.94/chip-hr` of 5-year GPU depreciation brings **Burdened Compute Gross Margin** to `55.8%`.

<a id="rpo-backlog-and-customer-prepayments"></a>

## RPO backlog and customer prepayments

Upfront customer prepayments work like interest-free construction funding: cash arrives before `RFS`, sits in `Deferred Revenue` on the Balance Sheet, and amortizes into revenue as contracted GPU hours are delivered.

- **Bookings and RPO (`CHK-04`):** Signed at `MAX(1, RFS - 1)`:
  `TCV_Booking = Billable_Tranche_Chips * Committed_Share * 2,190 * Effective_Committed_Rate * Contract_Quarters`
  `Ending_RPO[q] = Beginning_RPO[q] + New_Bookings[q] - Recognized_Committed_Revenue[q]` (split into **Current RPO `24m`** and long-term).
- **Prepayments (`CHK-05`) and receivables (`DSO`):** Upfront cash equals `GAAP_IT_Additions * Committed_Share * Customer_Prepay_%` and amortizes evenly across `Contract_Quarters` from `RFS` (deducting any unamortized `Q40` balance at exit). In leased halls, prepayments are recognized only in covered service quarters. Accounts Receivable scales strictly off unpaid cash-billed revenue (`MAX(0, Total_Revenue - Prepay_Amortization) * AR_Days / 91.25`).

<a id="asc-842-colocation-lease-accounting"></a>

## Escalated ASC 842 colocation lease accounting

A multi-year data-hall lease commits the operator to fixed cash payments even when no building loan is drawn. Before hall handover (`RFS`), signed leases appear in off-balance-sheet disclosures; at `RFS`, their discounted present value moves onto the Balance Sheet.

- **Pre-RFS to active amortization (`Mode 2`):** Signed pre-RFS halls disclose undiscounted [uncommenced leases](glossary.md#uncommenced-lease). At `RFS`, escalated rent discounted at `q_disc = ASC842_Discount_Rate / 4` books equally to `Operating Lease ROU Asset` and `Operating Lease Liability`. Active quarters accrue `(Beg_Lease_Liab + New_ROU_Add) * q_disc` interest and reconcile cash rent in `CFO` via `ROU_Amortization - Lease_Principal_Repayment`.
- **Lease coverage and extension.** Each leased hall operates from its RFS quarter through the last quarter covered by its configured term. Enter a longer term to model an agreed continuous extension at the configured rent and escalation. Once coverage ends, earned compute revenue and prepayment recognition stop for that hall. The workbook retains booked obligations, cash receipts, scheduled hardware purchases, and debt. Check `CHK-14` flags compute commitments beyond the host lease. Evaluate a replacement hall or customer settlement separately.
- **Exit.** If a hall expires during the final forecast year or at the Q40 exit, the multiple uses annualized Q40 EBITDA from halls covered entering Q41. Exit earnings retain fixed overhead and the power cost of the remaining fleet, including idle draw. With no halls covered entering Q41, continuing enterprise value is zero. Open customer prepayments in a lease-gap case remain a deduction in the equity exit waterfall.

<a id="gpu-ddtl-and-preferred-moic-floor"></a>

## PropCo facility debt, GPU DDTL and preferred MOIC floor

Data halls last 30 years while GPUs turn over every 4 to 6 years. Project lenders therefore separate 20-year property loans from short-term GPU facilities that amortize inside the customer's take-or-pay contract window.

- **PropCo senior loan (Modes 1, 3, 4).** Four limits set the maximum loan size. They are the loan-to-cost cap, a `5%` common equity cushion, the debt yield sizing target (`9.50%` by default), and the DSCR sizing target (`1.25x` by default). Interest capitalizes on the un-energized MW share `MAX(0, 1 - Active_IT_MW[q] / Total_Campus_MW)`. Capitalized interest falls to zero once all halls reach `RFS`. The loan then amortizes over `80` quarters by default.
- **Integrated property loan sizing.** The estimate includes electricity and water at a minimum of 25% of powered IT capacity, adjusted for PUE. The accelerator benchmark applies the same floor using each chip's load and PUE. Standalone sizing uses the entered property costs and reserves.
- **Contract-backed GPU debt (Modes 1 and 2).** Draw the delayed draw term loan (DDTL) when the hardware enters service. The advance applies to hardware additions after customer prepayments. Interest and equal principal payments start in the next quarter. The number of installments is the smaller of the requested tenor and the contract length minus the draw quarter. A one-quarter contract has no GPU term loan. Summary shows the effective repayment term. PropCo sizing and Unit Economics use the same eligibility.
- **Token-factory hardware financing (Mode 3).** The model advances against hardware additions under a separate financing assumption. The modeled tenure remains the smaller of the requested tenor and the term input. It does not rely on take-or-pay revenue. A loan balance remaining at Q40 reduces common equity exit proceeds in each applicable mode.
- **Required DSCR and debt yield advisory.** The required Years 3–6 DSCR test (`CHK-10`) compares `CFADS / Total_Debt_Service` with its active floor. Cash flow available for debt service (`CFADS`) is adjusted EBITDA less cash taxes and maintenance CapEx. The separate Year 3 Q4 debt yield advisory (`ADV-01`) compares `(4 * Quarterly_EBITDA) / Ending_Debt` with the debt yield sizing target. The master result reflects model integrity and required DSCR.
- **Preferred floor.** Perpetual preferred compounds `PIK` during build, pays cash post-RFS, and claims `MAX(Accreted_Balance[Q40], Draws * Pref_MOIC_Floor)` ahead of common equity at `Q40`.

<a id="token-throughput-and-interactivity-pareto-math"></a>


## Project and sponsor IRR verification

Both return calculations use their own 40 quarterly cash flows. The model checks a proposed quarterly IRR by comparing its absolute discounted cash flow residual with the sum of the discounted absolute cash flows. The residual must be at most one part in 100 million. The model annualizes a verified rate as `(1 + quarterly rate)^4 - 1`.

Sustained sponsor equity payback is the quarter after the last cumulative cash deficit. It includes modeled exit proceeds and is unavailable when cumulative cash flow is still negative at the end of the forecast.

The model certifies one root using cash flow sign changes. When there is more than one sign change, it tests the discount polynomial separately on both sides of a zero return. If a calculation engine reports an inaccurate rate for a certified root, a bounded 44-step search retries from the cash flows. The numerical search accepts quarterly compounding factors from 0.01 to 100. A zero return can be valid. If the model finds multiple roots or cannot certify or resolve a single root, the report shows `N/A`. See **Return Solver Status** in **Valuation & Returns** for the reason. NPV and MOIC remain available.

## Token throughput, Pareto speed curves and Joules per token

Streaming tokens faster to each user (`tok/s/user`) forces smaller batch sizes on the GPU, which lowers total chip throughput (`tok/s/chip`) and raises `$/1M` token cost. Rack-scale shared memory (`NVL72` and `UALink`) reduces that penalty on `1T+` Mixture-of-Experts models by keeping active weights inside one high-bandwidth domain.

- **Throughput, blended API price and energy per token:**
  `Eff_TPS = Base_TPS[Workload] * FP4_Mult * PD_Disagg_Mult * Domain_Factor`
  `Blended_Token_Price = ((1 - Output_Share) * Uncached_Input * ((1 - Cache_Hit) + Cache_Hit * Cache_Ratio) + Output_Share * Output_Price) * Stress_Mult`
  `Joules_per_Token = ((Rack_IT_kW * 1,000 / Chips_per_Rack) * Infer_Load_Factor * Effective_PUE) / (Compute_IT_Share * (1 - RMA_Spare_Buffer) * Eff_TPS)`
- **Deal 1 example (`Unit Economics!C28:C30`):** On `GB300 NVL72` (`Reasoning` SLA), campus-burdened energy equals `0.269 Joules / Token` (`$0.005 / 1M tokens` of electricity and water). Adding hardware D&A, facility, staff, and interest brings all-in serving TCO to `$0.21 / 1M blended tokens` against `$0.49 / 1M` realized API revenue.

<a id="pre-ntp-permitting-epa-nox-physics-and-queue-collateral"></a>

## Pre-NTP air planning and queue collateral

This schedule estimates generator emissions, tests the assumed schedule, and reconciles utility collateral. Site air review is required for every generator case.

- **Air planning screen (`ADV-02`).** Estimate annual NOx in short tons from modeled generator power, annual runtime and the selected emissions factor.
  `Estimated_NOx_Short_Tons_per_Year = Total_Campus_IT_MW * 1,000 * Backup_Gen_Share * Estimated_Annual_Runtime_Hours * Emission_Factor_g_kWh / 907,184.74`.
  Case 1 uses Tier 4 SCR at `0.67 g/kWh`, case 2 uses Tier 2 diesel at `6.40 g/kWh`, and case 3 uses a grid and fuel-cell scenario at `0.05 g/kWh`. The 100 and 250 short tons per year comparisons and the 2, 6 and 1 quarter review durations are synthetic planning assumptions. Verify site sources, thresholds and scheduling with the permitting authority. Record the source, date and basis for any site threshold used in that review. EPA explains that Title V requirements may depend on actual or potential emissions. It identifies lower thresholds in some nonattainment areas. [EPA Title V applicability](https://www.epa.gov/title-v-operating-permits/who-has-obtain-title-v-permit)
- **300 MW example.** At 100% generator sizing and 50 estimated hours per year, case 1 estimates 11.08 short tons per year against the synthetic 100 comparison. Case 2 estimates 105.82 against the synthetic 250 comparison. Site air review is required in both cases.
- **Queue and ESA collateral.** Un-energized capacity carries study, substation and retail ESA security. Energized capacity carries retail ESA security until the release tenor has elapsed after the last active phase is ready for service. Security is split between off-balance-sheet [Standby L/Cs](glossary.md#standby-lc) with operating fees and balance-sheet [Restricted Cash](glossary.md#restricted-cash) treated as investing cash flow.
- **Transformer deposits and accounting.** Pay transformer slot deposits in the quarter before construction begins, with Q1 as the earliest payment. Credit the deposits against MEP capital cost. Expense pursuit costs in Q1 under `ASC 970-360`, amortize connection rights from ready-for-service under `ASC 805-50`, and accrete brownfield [AROs](glossary.md#aro) quarterly under `ASC 410-20`.
- **Deal 1 example (Tab 9, rows 15 and 36–38).** At 100 MW and 50 estimated hours per year, case 1 estimates 3.69 short tons per year. The air advisory calls for site review. The separate `CHK-12` reconciles utility escrow, transformer deposits and connection rights. Q1 utility security of `$48.0M` splits into `$31.2M` Standby L/Cs and `$16.8M` restricted cash.

<a id="multi-campus-corporate-consolidation-and-federal-nol-shield"></a>

## Multi-campus corporate consolidation and Federal NOL shield

Scaling from one campus to a multi-site portfolio adds parent overhead, HoldCo L/C facilities that replace site cash escrows, and joint ventures whose accounting depends on governance control.

- **Campus profiles and ownership.** The active deal and the five numbered profiles use the same quarterly campus formulas. Each numbered profile uses its own deal inputs and the active stress. The portfolio scales quarterly results to each slot's capacity and shifts them to its modeled start year. Annual rows sum quarterly flows and show year-end balances.
  - `Mode 1 (Wholly-Owned)`: consolidates `100%` of revenue, EBITDA, SPV debt, CapEx, and escrows.
  - `Mode 2 (Consolidated VIE w/ NCI, ASC 810)` consolidates all VIE revenue and debt. It allocates the partner's share of profits and losses, signed equity cash flows, and exit proceeds away from the parent.
  - `Mode 3 (Unconsolidated Equity-Method JV, ASC 323)` keeps JV revenue, CapEx, and debt outside consolidated balances. HoldCo recognizes management fees and its after-tax share of JV earnings. JV contributions, distributions, and exits flow into equity cash flow and stay out of unlevered operating cash flow.
- **Equity NPV.** The model discounts corporate equity cash flows at quarter-end. Annual columns show the cash flows by year.
- **HoldCo L/C release and `IRC Sec. 172` NOL cap (`CHK-13`):** Parent Standby L/Cs replace up to `MIN(LC_Limit, Gross_Cash_Escrows * Target_Sub_%)` of campus `Restricted Cash`, releasing cash into Corporate `FCFE`. Consolidated Federal [NOLs](glossary.md#nol) absorb `100%` of pre-tax losses (`EBT < 0`) and shelter up to `MIN(Available_NOL, 0.80 * EBT)` when `EBT > 0` and `Valuation_Allowance = 0`.
