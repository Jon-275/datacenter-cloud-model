# Calculation methods

See how the model calculates power, costs, cash flow, debt, and returns. The forecast runs by quarter from 2027 through 2036. The 100 MW GB300 self-build examples show how to check the calculations.

[Workbook guide](model-guide.md) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation schedules](workbook-schedules.md) · [Market benchmark survey](requirements-and-benchmarks.md)

## Facts and assumptions to test

Separate physical relationships, model conventions, and site-specific rules from the assumptions you plan to vary.

| Physical relationships and model context | Forecast assumptions to stress-test |
| --- | --- |
| `1 MW = 1,000 kW` and `1 MWh = 3.6 x 10^9 Joules`. Each model quarter has 2,190 hours. | **Energization schedule (`Inputs!E23:I28`, `C5 = 4`).** Delays can defer revenue while construction interest accrues. |
| `Utility MW = Critical IT MW x Effective PUE`. Check cooling performance against site conditions. | **Rate and prepayment (`Inputs!E51`, `E56`).** Test the advance against signed revenue and the hardware loan against remaining cost. |
| Air permit thresholds vary by site and pollutant. The workbook estimates emissions for planning. | **Post-contract GPU value (`Inputs!E15`, `E58`):** fleet refresh CapEx vs. secondary rental rate retention (`50%` default). |
| The planning tax schedule uses straight-line lives for residual basis. The original and replacement IT cohorts have separate bonus eligibility and rate assumptions. | **GAAP GPU useful life (`Inputs!E12`):** changes book depreciation and burdened gross margin. Cash tax uses a separate schedule. |
| The single-site cash tax schedule applies the general post-2017 federal `NOL` limit to positive annual taxable income. [Federal NOL rules](https://uscode.house.gov/us/usc/119-120/t26/s172/) | **Token mix & SLA speed (`Inputs!E13`, `E66:I71`):** decode share, cache hit rate, and latency targets drive `$/1M` API margins. |

## Calculation order

Interest on property and equipment loans uses opening balances. The workbook calculates funding needs before distributing cash.

1. **Select a case.** Inputs combines the deal (`C4`) and stress (`C5`). Chip & Cooling Specs supplies rack power, cooling and structural limits.
2. **Schedule construction.** Pre-NTP & Queue Security sets utility deposits and escrow. Capacity & Power tracks service dates. CapEx & D&A spreads facility spending by phase and schedules [equipment deposits](glossary.md#oem).
3. **Size borrowing.** Debt & Preferred calculates [construction interest](glossary.md#idc), property loans, GPU loans and preferred funding.
4. **Forecast operations.** Depreciation starts when each phase enters service. Revenue & RPO and OpEx & Leases record customer commitments, power costs and lease expenses.
5. **Fund the campus.** Three Statements adds operating, investing and financing cash flows before common equity to opening cash. New equity covers a shortfall below the minimum balance. Starting in the third quarter after the last active phase enters service, the sponsor receives the configured share of cash above the sweep threshold.
6. **Check the result.** Review project and sponsor returns, reconcile parent cash in Corporate Roll-Up, then inspect [Checks](workbook-schedules.md#checks) for failures and open items.

<a id="thermodynamic-pue-ashrae-w45-inlet-gate-and-structural-checks"></a>
<a id="physical-power-cooling-compatibility-and-structural-coupling"></a>

## Cooling PUE, ASHRAE W45 inlet gate and structural checks

Every watt spent on chillers or fans reduces the utility power left for revenue-generating racks. Higher rack density fits more accelerators into fewer halls, but triggers cooling or slab upgrades if the building was built for lighter air-cooled servers.

- **Provisioned utility power:**
  `Utility_MW[q] = Active_Critical_IT_MW[q] * Effective_PUE[q]`
  During a fleet refresh, `Effective_PUE[q]` weights Gen-1 and Gen-2 [PUE](glossary.md#pue) by active IT megawatt share.
- **Tier 4 cooling assumptions.** [ASHRAE W45](glossary.md#ashrae-w45) describes supply-water temperature. The model assumes 1.14 PUE for liquid-cooled equipment rated for at least 43 C. Below 43 C it adds 0.06 for a [trim chiller](glossary.md#trim-chiller). Air-cooled equipment uses 1.34 in Tiers 3–4 and 1.38 in Tiers 1–2 before retrofit credits. Treat these as screening assumptions. Confirm local weather, heat exchanger temperature differences, redundancy and equipment limits before relying on chiller-free operation.
- **Cooling fit (`CHK-08`).** An active rack above the hall's native limit triggers `AUTO-RETROFIT` for an operator fleet. The same breach in a landlord design calls for a tenant cooling review. Confirm the required cooling and the division of work with the tenant. The modeled facility allowance is `$0.75M/MW` for Tier 1 Air and `$0.35M/MW` for Tiers 2–4. The Tier 1 retrofit reduces PUE by 0.08. The tenant owns its hardware.
- **Structural fit (`CHK-09`).** A modeled facility slab upgrade adds `$0.18M/MW` when rack weight or floor pressure exceeds the hall rating. A host slab review asks the lease provider to confirm the rating when no sponsor reinforcement is modeled. Checks and the printed assumptions page identify each affected generation and its first service quarter. The workbook reports refresh equipment deployed within the forecast and labels landlord equipment as tenant design.
- **Rack pitch, CDUs and metered energy:**
  `Compute_Racks_per_MW = (1,000 * Compute_IT_Share) / Rack_IT_kW`
  Energy at workload uses each generation's active IT capacity, utilization, thermal load factor, and PUE. An operator fleet that stays powered draws at least 25% of nameplate IT power plus facility overhead. An explicit zero spot or inference utilization means no demand for that stream, even under a positive stress adjustment.
  Standard `600 mm` [EIA racks](glossary.md#eia-rack) use `1.00x` width vs. `1.25x` on `750 mm` [OCP ORW](glossary.md#ocp-orw) racks (`AMD Helios`). Networking adds `14%` racks. Tier B [L2A sidecars](glossary.md#l2a) add `35%` rack slots. Tiers 3-4 use the catalog in-row [CDU](glossary.md#cdu) count.
- **Tier 1 retrofit sizing.** When the catalog has no rack count per cooling unit, the model uses a 1,800 kW fallback unit. Divide that rating by the rack's kW and round down to whole racks per unit. Divide the rack-equivalent count by that allowance and round up to units. At 144 kW, a unit serves at most 12 racks. A single rack above the rating produces a cooling sizing failure in Checks. Capacity & Power and Unit Economics use the same physical count. Retrofit costs still use the per-MW allowances.
- **Deal 1 example (`Unit Economics` Row 9):** At `114.0 MW` facility utility power and `1.14` PUE (`GB300 NVL72`), `100.00 MW` reaches IT racks (`638` racks and 44,536 billable GPUs after `3%` [RMA](glossary.md#rma) spares).

<a id="po-to-cash-to-rfs-timing-and-depreciation-cohorts"></a>

## Construction cash timing and book versus planning tax depreciation

Facility spending and equipment deposits can precede depreciation. Final equipment invoices may settle after energization. Bonus depreciation on eligible equipment can reduce taxable income without changing book operating income.

- **Straight-line spending by phase.** Spread land, shell and [MEP](glossary.md#mep) costs evenly over the build quarters through the service date. If construction starts before Q1, spread the full cost across the remaining quarters beginning in Q1. For example, four planned quarters ending in Q3 produce three equal installments. When replacement rack power rises, PropCo adds $0.45M per MW for each 100 kW increase.
- **OEM hardware deposits and CapEx payables:** Modes `1-3` pay `20%` `OEM` deposits at `MAX(1, RFS - 2)` and settle `20%` unpaid CapEx payables one quarter after `RFS`:
  `Cash_IT_CapEx[q] = Deposit_Paid[q] + (GAAP_IT_Additions[q] - Deposit_Applied[q]) - (CapEx_AP_End[q] - CapEx_AP_Beg[q])`
- **Book and planning tax depreciation.** Land does not depreciate. The book schedule uses straight-line lives from `RFS`. The planning tax schedule uses straight-line recovery of `156Q` for shell, `60Q` for MEP, and `20Q` for remaining IT and maintenance basis. It approximates tax recovery without the statutory MACRS declining-balance tables or placement conventions. For original and replacement IT, enter the eligible share and bonus rate separately. The quarterly schedule shows bonus, remaining-basis depreciation, and ending IT tax basis by cohort. The `60%` defaults are planning assumptions. Law basis reviewed December 4, 2026. Qualified property generally has a `100%` federal allowance if acquired and placed in service after January 19, 2025, subject to eligibility and elections. [IRS bonus guidance](https://www.irs.gov/irb/2026-06_IRB)
- **Cash taxes and loss carryforwards.** A fiscal year starts with the prior year's remaining NOL. At year-end, a loss adds to the carryforward, or positive income uses up to `80%` of that income, limited by the opening NOL. Q1–Q3 installments use positive year-to-date taxable income. Q4 settles the difference, including modeled refunds of overpayments. This calendar-year screen models a single post-2017 NOL pool. It excludes separate state rules, carrybacks and ownership-change restrictions. The book provision still uses a separate simplified book-income and deferred-tax bridge. [Federal NOL rules](https://uscode.house.gov/us/usc/119-120/t26/s172/)
- **Project and sponsor tax.** Project returns assume no borrowing. Exclude capitalized interest from investment and the facility salvage basis, and remove its depreciation from operating expense. Apply the tax rate to positive adjusted operating income. Sponsor returns reflect the financed campus, including cash tax installments and the annual settlement.

## GAAP versus burdened compute gross margin

The model classifies accelerator depreciation as an operating expense. Burdened compute gross margin includes it in the cost of serving customers. Compare both measures when evaluating hardware life and pricing.

```text
Direct_Cash_COGS              = Metered_Power + Water + Colo_Rent + Site_Staff + RMA_Maint + Prop_Tax_Ins
GAAP_Gross_Profit             = Total_Revenue - Direct_Cash_COGS - Facility_Book_D&A
Burdened_Compute_Gross_Profit = GAAP_Gross_Profit - Server_GPU_Switch_Storage_Book_D&A
Site_NOI                      = Total_Revenue - Direct_Cash_COGS
Adjusted_EBITDA               = Site_NOI - Platform_SRE - R&D - SG&A - Pursuit_DevEx - Standby_LC_Fees
GAAP_EBIT                     = Burdened_Compute_Gross_Profit - OpEx - ESA_Intang_Amort - ARO_Accretion
```

- **REIT cash flow (`Mode 4`) & ratio roll-ups:** `FFO = GAAP_Net_Income + Facility_Book_D&A + ESA_Amortization + ARO_Accretion` and `AFFO = FFO - Recurring_Maintenance_CapEx` (with Mode 4 variable OpEx scaled off ex-power rent so `100%` utility pass-through stays tariff-neutral). Every annual and `10-Yr` percentage or [DSCR](glossary.md#dscr) divides full-period sums (`Sum_Numerator / Sum_Denominator`).
- **Deal 1 example (`Summary` Page 2):** In Year 3, Deal 1 reports `89.2%` unburdened GAAP Gross Margin, while subtracting `$1.94/chip-hr` of 5-year GPU depreciation brings **Burdened Compute Gross Margin** to `55.8%`.

<a id="rpo-backlog-and-customer-prepayments"></a>

## RPO backlog and customer prepayments

A customer advance brings in cash before service starts. The campus records a liability until it provides the contracted service.

- **Bookings and RPO (`CHK-04`):** Signed at `MAX(1, RFS - 1)`:
  `TCV_Booking = Billable_Tranche_Chips * Committed_Share * 2,190 * Effective_Committed_Rate * Contract_Quarters`
  `Ending_RPO[q] = Beginning_RPO[q] + New_Bookings[q] - Recognized_Committed_Revenue[q]` (split into **Current RPO `24m`** and long-term).
- **Customer advances (`CHK-05` and `CHK-15`).** Calculate the advance for each phase and equipment generation as hardware cost times committed share times prepayment rate. Apply the smaller of the scheduled quarterly amount and committed revenue during covered service. Subtract the applied amount from revenue before calculating receivables. Ending deferred revenue equals opening deferred revenue plus advances received less amounts applied.
- **Excess advance.** If the advance exceeds the signed commitment, the excess stays in deferred revenue. The workbook flags the contract and withholds returns. Correct the rate, term or prepayment before relying on the case. Model separate loans and refundable deposits outside this schedule.

<a id="asc-842-colocation-lease-accounting"></a>

## Escalated ASC 842 colocation lease accounting

A multi-year data-hall lease commits the operator to fixed cash payments even when no building loan is drawn. Before hall handover (`RFS`), signed leases appear in off-balance-sheet disclosures. At `RFS`, their discounted present value moves onto the Balance Sheet.

- **Pre-RFS to active amortization (`Mode 2`):** Signed pre-RFS halls disclose undiscounted [uncommenced leases](glossary.md#uncommenced-lease). At `RFS`, escalated rent discounted at `q_disc = ASC842_Discount_Rate / 4` books equally to `Operating Lease ROU Asset` and `Operating Lease Liability`. Active quarters accrue `(Beg_Lease_Liab + New_ROU_Add) * q_disc` interest and reconcile cash rent in `CFO` via `ROU_Amortization - Lease_Principal_Repayment`.
- **Lease coverage and extension.** Each leased hall operates from its RFS quarter through the last quarter covered by its configured term. Enter a longer term to model an agreed continuous extension at the configured rent and escalation. Once coverage ends, earned compute revenue and prepayment recognition stop for that hall. The workbook retains booked obligations, cash receipts, scheduled hardware purchases, and debt. Check `CHK-14` flags compute commitments beyond the host lease. Evaluate a replacement hall or customer settlement separately.
- **Exit.** A leased hall must remain available after sale to support continuing value. If a hall expires in the final year, annualize the last quarter's earnings from continuing halls. Keep fixed overhead and the power cost of the remaining fleet. A lease ending at sale counts only with explicit renewal. With no continuing halls, going-concern enterprise value is zero. Both sale methods deduct unearned advances.

<a id="gpu-ddtl-and-preferred-moic-floor"></a>

## PropCo facility debt, GPU DDTL and preferred MOIC floor

The property loan and the equipment loan have different repayment schedules. Check each facility against the terms offered by the lender.

- **PropCo senior loan (Modes 1, 3, 4).** Four limits set the maximum loan size. They are the loan-to-cost cap, a `5%` common equity cushion, the debt yield sizing target (`9.50%` by default), and the DSCR sizing target (`1.25x` by default). Interest capitalizes on the un-energized MW share `MAX(0, 1 - Active_IT_MW[q] / Total_Campus_MW)`. Capitalized interest falls to zero once all halls reach `RFS`. The loan then amortizes over `80` quarters by default.
- **Integrated property loan sizing.** The estimate includes electricity and water at a minimum of 25% of powered IT capacity, adjusted for PUE. The accelerator benchmark applies the same floor using each chip's load and PUE. Standalone sizing uses the entered property costs and reserves.
- **Contract-backed GPU debt (Modes 1 and 2).** Draw the delayed draw term loan (DDTL) when the hardware enters service. The advance applies to hardware additions after customer prepayments. Interest and equal principal payments start in the next quarter. The number of installments is the smaller of the requested tenor and the contract length minus the draw quarter. A one-quarter contract has no GPU term loan. Summary shows the effective repayment term. PropCo sizing and Unit Economics use the same eligibility.
- **Token-factory hardware financing (Mode 3).** The model advances against hardware additions under a separate financing assumption. The modeled tenure remains the smaller of the requested tenor and the term input. It does not rely on take-or-pay revenue. A loan balance remaining at Q40 reduces common equity exit proceeds in each applicable mode.
- **Required coverage (`CHK-10`).** Set the [first and last covenant years](input-reference.md#covenant-years) to match the loan. The default is Years 3–6. Cash available for debt service equals adjusted EBITDA less cash taxes and maintenance CapEx. Divide the period total by total cash interest and principal payments. The combined ratio determines the required result. Summary shows N/A if total payments are $0.05M or less.
- **Lowest quarter.** Compare the combined ratio with the lowest quarterly DSCR in the same period. The minimum excludes quarters with payments of $0.05M or less. The combined calculation includes all quarters. A weak quarter can coexist with a passing combined ratio.
- **Debt yield (`ADV-01`).** Divide four times Year 3 Q4 EBITDA by ending debt. Compare the result with the sizing target separately from the required coverage test.
- **Preferred floor.** Perpetual preferred compounds `PIK` during build, pays cash post-RFS, and claims `MAX(Accreted_Balance[Q40], Draws * Pref_MOIC_Floor)` ahead of common equity at `Q40`.

<a id="token-throughput-and-interactivity-pareto-math"></a>


## Project and sponsor IRR verification

Both return calculations use their own 40 quarterly cash flows. The model checks a proposed quarterly IRR by comparing its absolute discounted cash flow residual with the sum of the discounted absolute cash flows. The residual must be at most one part in 100 million. The model annualizes a verified rate as `(1 + quarterly rate)^4 - 1`.

Sustained sponsor equity payback is the quarter after the last cumulative cash deficit. It includes modeled exit proceeds and is unavailable when cumulative cash flow is still negative at the end of the forecast.

The model certifies one root using cash flow sign changes. When there is more than one sign change, it tests the discount polynomial separately on both sides of a zero return. If a calculation engine reports an inaccurate rate for a certified root, a bounded 44-step search retries from the cash flows. The numerical search accepts quarterly compounding factors from 0.01 to 100. A zero return can be valid. If the model finds multiple roots or cannot certify or resolve a single root, the report shows `N/A`. See **Return Solver Status** in **Valuation & Returns** for the reason. For a valid contract, check NPV and MOIC alongside the IRR status. An unsupported advance blocks these returns too.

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

Each slot uses its selected deal, phase mix and stress. The model resizes each phase to the slot's megawatts per site and applies the site count before calculating costs, debt and cash. The 100 MW profiles are for comparison. Fixed campus costs and minimum cash apply once per slot.

### Ownership and fees

- **Wholly owned.** Consolidate the full campus and retain all its common cash flows.
- **Consolidated VIE.** Include the full campus in the statements. Deduct the minority share of earnings, net distributions and sale proceeds. Partners also fund their share of capital calls.
- **Equity-method JV.** Exclude the venture's revenue, spending and borrowing from consolidated balances. The venture pays HoldCo a quarterly fee on gross revenue. Calculate its earnings, taxes and distributions after that expense. Recognize the parent's share of earnings and separately track its contributions, distributions and sale proceeds.

### Parent tax and cash flow

HoldCo estimates taxable income from annual book earnings before tax. It adds losses to the carryforward and limits deductions to the smaller of the opening pool or the selected share of positive earnings. The default cap is 80%. Set it to zero to model no deduction. The valuation allowance reduces the recorded deferred tax asset and affects book tax expense. It leaves cash tax unchanged.

The parent receives its share of campus cash distributions and contributes its share of funding. Add management fees, subtract overhead, coupons and letter-of-credit fees, and replace consolidated campus tax payments with the group estimate. Changes in cash escrow replaced by letters of credit also affect parent cash.

Borrowing funds shortfalls. The parent calls equity for the remaining deficit and retains surplus cash up to outstanding note principal and letter-of-credit substitutions. Distributions come from cash above those claims. With no enabled campuses, an unused credit facility can still incur a commitment fee.

### Sale and parent equity value

All campuses sell at the end of Year 10. A campus starting in Year 2 has nine years of construction and operating history at sale. Value each campus using its own then-current rights, assets and obligations. Use the parent multiple for compute operations, the property cap rate for landlords, or the selected salvage method.

At closing, reserve cash for unpaid equipment invoices before calculating any equity contribution. Suspend the regular cash sweep. Pay equipment vendors and other claims before distributing the remaining sale proceeds to common equity. A buyer takes normal operating receivables and payables with the business. On liquidation, collect receivables and pay operating invoices at face value.

Add campus cash and releasable escrow. Deduct retirement obligations, exit costs, deferred revenue, debt and the greater of accrued preferred equity or its contractual minimum. Common proceeds cannot fall below zero at each campus. Allocate these proceeds by ownership.

At HoldCo, add remaining parent cash and settle note principal and outstanding escrow substitutions. Show any unpaid claims separately. The model assumes limited liability and no continuing parent fee income or overhead after sale. Add final common proceeds to distributions, subtract contributions and discount the quarterly cash flows at the parent's cost of equity. Section 6 of **Corporate Roll-Up** reconciles the cash movements.
