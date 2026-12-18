# Calculation methods

Start with a figure on **Summary**. Match the deal, scenario and quarter in the [calculation schedules](workbook-schedules.md). The examples use Deal 1 in Base, a 100 MW self-build. See [worked examples](#worked-examples) to compare all five deals.

## Calculation order

The workbook covers 40 quarters from 2027 through 2036. Each quarter has 2,190 hours. Select the deal in `Inputs!C4` and the scenario in `C5`.

| To check | Start here |
| --- | --- |
| When the site can open | [Air review and utility deposits](#air-review-and-utility-deposits), then [power, cooling and floor loads](#power-cooling-and-floor-loads) |
| When you need cash | [Construction and equipment payments](#construction-and-equipment-payments) and [loan draws](#borrowing-and-debt-coverage) |
| How much you can bill | [Chip contracts and prepayments](#rpo-backlog-and-customer-prepayments), [token sales](#token-sales) and [lease dates](#leased-halls) |
| What the site earns | [Gross margins](#gaap-versus-burdened-compute-gross-margin) and [taxes](#depreciation-and-taxes) |
| What the sponsor earns | [Equity contributions and returns](#project-and-sponsor-irr-verification) and [break-even trials](#break-even-trials) |
| How much cash reaches the parent | [Portfolio ownership and cash flow](#portfolio-ownership-and-cash-flow) |

## Facts and assumptions to test

Use [Inputs](input-reference.md) to change the assumptions. Column E applies to Deal 1. Check the [benchmarks](requirements-and-benchmarks.md) against your own terms.

| Change | Watch for |
| --- | --- |
| Service dates (`Inputs!E23:I28`) or Delay (`C5 = 4`) | Revenue starts later. Interest may keep accruing during construction. |
| Price and customer advance (`Inputs!E51`, `E56`) | The contract must support the advance. Only the remaining hardware cost can support a loan. |
| End of contract (`Inputs!E15`, `E58`) | Compare replacement cost with renting the existing fleet at the default 50% of the committed price. |
| GPU life (`Inputs!E12`) | A longer life reduces annual book depreciation and raises burdened margin. Tax lives are separate. |
| Token sales (`Inputs!E13`, `E66:I71`) | Response speed, output share and cache hits affect margin per million tokens. |

<a id="pre-ntp-permitting-epa-nox-physics-and-queue-collateral"></a>
<a id="pre-ntp-air-planning-and-queue-collateral"></a>

## Air review and utility deposits

**Pre-NTP & Queue Security** uses the longest of three lead times before construction can start. Compare zoning plus the queue study, air review and transformer delivery.

### Air review

Every generator case needs a site review (`ADV-02`). For a leased site, ask the host for emissions data.

1. Multiply campus IT MW by 1,000 and the share covered by generators to get generator kW.
2. Multiply by annual runtime and the emissions factor below to get grams of NOx.
3. Divide by 907,184.74 for short tons per year.

| Planning case | Grams per kWh | Comparison in short tons per year | Review time |
| --- | ---: | ---: | ---: |
| 1. Tier 4 SCR | 0.67 | 100 | 2 quarters |
| 2. Tier 2 diesel | 6.40 | 250 | 6 quarters |
| 3. Grid and fuel cell | 0.05 | 100 | 1 quarter |

At 300 MW with full backup and 50 hours of runtime, case 1 produces 11.08 short tons a year. Case 2 produces 105.82. Both fall below the example thresholds.

Confirm the source inventory, applicable limit and timing with the permitting authority. Record the source, date and basis for the limit. [EPA guidance on Title V](https://www.epa.gov/title-v-operating-permits/who-has-obtain-title-v-permit) covers actual and potential emissions and lower thresholds in some nonattainment areas.

### Utility security

Before power arrives, the utility may require security for studies, the substation and the retail electricity agreement. Only the retail security continues after energization. Its release period starts when the last active phase opens.

[Standby letters of credit](glossary.md#standby-lc) stay off the balance sheet and carry an operating fee. [Restricted cash](glossary.md#restricted-cash) ties up funds and appears in investing cash flow. `CHK-12` reconciles escrow, transformer deposits and connection rights.

See [how letters of credit affect sponsor equity](#review-air-and-collateral) in Deal 1.

<a id="thermodynamic-pue-ashrae-w45-inlet-gate-and-structural-checks"></a>
<a id="physical-power-cooling-compatibility-and-structural-coupling"></a>
<a id="cooling-pue-ashrae-w45-inlet-gate-and-structural-checks"></a>

## Power, cooling and floor loads

**Capacity & Power** starts with the IT load. Multiply active IT MW by [power usage effectiveness](glossary.md#pue) (PUE) to size the utility connection. During a refresh, weight each generation's PUE by its share of active IT MW.

**Unit Economics** starts with a fixed utility connection. Divide utility MW by PUE to find the power available to the racks.

**Deal 1 example (Unit Economics, row 9).** A 114.0 MW connection at 1.14 PUE supplies 100.00 MW to the GB300 NVL72 fleet. The site has 638 racks and 44,536 billable GPUs after setting aside 3% as [spares](glossary.md#rma).

### Power use

One MW equals 1,000 kW. One MWh equals 3.6 billion joules. Energy use depends on active capacity, utilization, heat load and PUE for each generation.

A powered operator fleet draws at least 25% of rated IT power plus facility overhead. Setting spot or inference utilization to zero stops sales from that stream, even if a scenario raises demand.

### Cooling and floor limits

| Check | How the workbook handles it |
| --- | --- |
| Tier 4 liquid cooling | PUE starts at 1.14. An inlet rating below 43°C adds 0.06 for a [trim chiller](glossary.md#trim-chiller). |
| Air cooling | Before upgrades, PUE is 1.34 in Tiers 3–4 and 1.38 in Tiers 1–2. |
| Rack power (`CHK-08`) | An operator rack over the hall limit triggers `AUTO-RETROFIT`. The allowance is $0.75M/MW in Tier 1 and $0.35M/MW in Tiers 2–4. Tier 1 PUE falls by 0.08. |
| Rack weight or floor pressure (`CHK-09`) | Reinforcement adds $0.18M/MW where the sponsor pays. For a leased hall, ask the host to confirm the floor rating. |

[ASHRAE W45](glossary.md#ashrae-w45) describes supply-water temperature. Check weather, heat exchanger temperature differences, redundancy and equipment limits before assuming the site can run without chillers.

On **Checks** and page 4 of **Summary**, look for the affected generation and its first quarter in service. Only replacements deployed during the forecast count. For a landlord, the tenant owns the equipment. Confirm who pays for cooling work if the tenant's design exceeds the hall limit.

### Rack count and space

Divide 1,000 times the compute share of IT power by kW per rack to get compute racks per MW. Allow 14% more racks for networking. A 750 mm [OCP ORW](glossary.md#ocp-orw) rack such as AMD Helios takes 1.25 times the width of a 600 mm [EIA rack](glossary.md#eia-rack).

Tier B [sidecars](glossary.md#l2a) need 35% more rack slots. Tiers 3–4 use the catalog count of in-row [cooling units](glossary.md#cdu).

For a Tier 1 retrofit without a catalog count, allow 1,800 kW per unit. At 144 kW per rack, only 12 whole racks fit. Divide the rack equivalents by 12 and round up to whole units. A rack above 1,800 kW fails sizing. Both sheets use the same count. Retrofit costs still depend on MW.

<a id="po-to-cash-to-rfs-timing-and-depreciation-cohorts"></a>
<a id="construction-cash-timing-and-book-versus-planning-tax-depreciation"></a>

## Construction and equipment payments

**CapEx & D&A** spreads land, shell and [building systems](glossary.md#mep) costs evenly through the service quarter. The forecast starts in Q1. A four-quarter build ending in Q3 has three equal payments.

At a self-build or token site, replacing the fleet adds $0.45M per MW for each 100 kW increase in rack power before the scenario adjustment. The model excludes this upgrade cost for leased space and landlords.

| Payment | Default timing |
| --- | --- |
| Transformer deposit | One quarter before construction, no earlier than Q1. Credit the deposit against building systems. |
| Hardware deposit | 20% two quarters before service, no earlier than Q1. |
| Delivery | Pay 60% at delivery and 20% the next quarter. Set the split in **Inputs**, rows 59–60. |
| Sale | Settle unpaid invoices. |

For equipment in Modes 1–3, add deposits paid to equipment additions. Subtract deposits applied and the increase in unpaid equipment invoices to get cash spending.

## Depreciation and taxes

Book depreciation starts at [ready for service](glossary.md#rfs) and follows the straight-line method. Land does not depreciate.

The workbook expenses pursuit costs in Q1 (`ASC 970-360`). It amortizes connection rights from service (`ASC 805-50`) and increases brownfield [retirement obligations](glossary.md#aro) quarterly for accretion (`ASC 410-20`).

### Tax depreciation

Set the eligible share and bonus rate separately for original and replacement equipment. The default 60% bonus rate is a planning assumption. Check each group's bonus, remaining depreciation and closing tax basis by quarter.

The workbook writes off the remaining basis evenly over 156 quarters for the shell, 60 for building systems and 20 for IT and maintenance. It omits statutory MACRS declining-balance tables and placement conventions.

[IRS bonus guidance](https://www.irs.gov/irb/2026-06_IRB), reviewed December 4, 2026, describes a general 100% federal allowance for qualifying property acquired and placed in service after January 19, 2025. Confirm eligibility and elections before changing the assumption.

### Cash taxes

**Three Statements** estimates payments in Q1–Q3 using positive taxable income to date. Q4 settles the annual liability, including any refund of overpayments. Book tax uses a separate estimate of book income and deferred tax.

An annual loss increases the site's loss carryforward. In a profitable year, the deduction is the smaller of the opening loss balance and 80% of taxable income. This follows a single post-2017 pool under the [federal loss rules](https://www.law.cornell.edu/uscode/text/26/172#a_2_B_ii). State rules, carrybacks and ownership changes fall outside the estimate.

Sponsor returns include installments and settlement. Project returns exclude borrowing. They remove capitalized interest from investment and facility salvage value, reverse its depreciation and tax only positive adjusted operating income.

<a id="token-throughput-and-interactivity-pareto-math"></a>
<a id="token-throughput-pareto-speed-curves-and-joules-per-token"></a>

## Token sales

Faster responses can mean smaller batches and a higher cost per million tokens. Compare hardware using the same workload and response time.

- **Throughput.** Multiply the workload's tokens per second by the FP4, [prefill and decode](glossary.md#pd-disagg) and domain factors.
- **Price.** Weight cached and uncached input prices by the cache hit rate. Blend this input price with the output price using the output share. Apply the scenario multiplier.
- **Energy.** Divide rack watts by chips per rack. Multiply by the inference load factor and PUE. Divide by the compute share, the fraction of chips available after spares and effective tokens per second.

**Deal 1 example (Unit Economics, C28–C31).** For the Reasoning workload, the GB300 uses `0.269 Joules / Token`. Power and water cost $0.005 per million tokens. Equipment depreciation, facility costs, staffing and interest bring the total to `$0.21 / 1M blended tokens`. Deal 1 sells chip-hours, so the $0.49 per million tokens in `C31` is for comparison only.

<a id="rpo-backlog-and-customer-prepayments"></a>

## Chip contracts and customer advances

**Revenue & RPO** tracks three dates. Signing adds to backlog. An advance brings in cash. Service earns revenue.

### Backlog (`CHK-04`)

Book the contract one quarter before service, no earlier than Q1. For each phase, multiply billable chips by the committed share, 2,190 hours per quarter, the effective hourly rate and contract quarters.

Add bookings to opening backlog and subtract committed revenue earned. Current backlog covers the next eight quarters up to the forecast end. In Q40 it is zero, even if the contract continues.

### Customer advances (`CHK-05` and `CHK-15`)

For each phase and generation, multiply hardware cost by the committed share and the prepayment rate. Add the advance to deferred revenue.

During service, apply the smaller of the scheduled amount and that quarter's committed revenue. Reduce deferred revenue by that amount. Only the unpaid part of earned revenue goes into receivables.

An advance above the signed commitment leaves a liability and blocks returns. Check the price, term and prepayment. Treat loans and refundable deposits separately.

<a id="asc-842-colocation-lease-accounting"></a>
<a id="escalated-asc-842-colocation-lease-accounting"></a>

## Leased halls

In Mode 2, compare the last quarter of each customer commitment with the lease end date on **OpEx & Leases**. Use a longer term for an agreed continuous extension at the same rent and escalation.

| When | How the workbook treats the lease |
| --- | --- |
| Before handover | Disclose undiscounted rent under [uncommenced leases](glossary.md#uncommenced-lease), off the balance sheet. |
| At handover | Discount rent, including increases, using the annual discount rate divided by four. The right-of-use asset and lease liability both start at that present value. |
| During the lease | Interest accrues on opening liabilities plus new leases. Cash flow adjusts for asset amortization and principal payments. |
| After expiry | Stop compute revenue and the release of advances for that hall. Keep booked commitments, cash receipts, scheduled purchases and debt. `CHK-14` flags customer commitments beyond the lease. |

Price a replacement hall or customer settlement separately.

**At sale**, a hall needs coverage beyond closing to support continuing value. A lease ending at sale needs explicit renewal. If any hall expires in the final year, annualize the last quarter's earnings from continuing halls. Keep fixed overhead and the remaining fleet's power costs.

With no continuing halls, going-concern enterprise value is zero. Both sale methods deduct unearned advances.

<a id="gpu-ddtl-and-preferred-moic-floor"></a>
<a id="propco-facility-debt-gpu-ddtl-and-preferred-moic-floor"></a>

## Borrowing and debt coverage

**Debt & Preferred** calculates interest on opening loan balances. Any equipment debt left in Q40 reduces common equity proceeds.

### Property loan

For Modes 1, 3 and 4, the lowest of four limits sets borrowing. Compare the loan-to-cost cap, a 5% common equity cushion, the debt yield target (9.50% by default) and the coverage target (1.25x by default).

For an integrated site, power and water costs assume at least 25% of powered IT capacity, adjusted for PUE. The chip comparison uses each design's load and PUE. Standalone property sizing uses the entered costs and reserves.

Multiply interest on the opening balance by the share of campus MW still awaiting power. Add that amount to project cost. Once all halls open, capitalization ends and repayment runs for 80 quarters by default.

### Equipment loans and preferred equity

| Funding | Draw and repayment |
| --- | --- |
| Chip rentals, Modes 1 and 2 | When equipment enters service, apply the delayed draw term loan advance rate to hardware additions net of customer prepayments. Interest and equal principal payments start next quarter. |
| Token sales, Mode 3 | Apply the advance rate in row 102 of Inputs to the full equipment cost. There is no customer advance to deduct. The loan runs for the shorter of the requested term and the contract term, without relying on take-or-pay revenue. |
| Preferred equity | Dividends accrue during construction and switch to cash after the last phase opens. At sale the higher of the accrued balance and contractual minimum ranks ahead of common equity. |

For chip rentals, the draw quarter leaves one fewer quarter for repayment. Use the shorter of that period and the requested term. A one-quarter contract supports no equipment loan. **Summary** shows the effective term. Property sizing and **Unit Economics** use the same rule.

### Lender tests

Set the [covenant years](input-reference.md#covenant-years) to match the loan. The default is Years 3–6. Cash available for debt service equals adjusted EBITDA less cash taxes and maintenance spending.

| Measure | Calculation |
| --- | --- |
| Combined DSCR (`CHK-10`) | Divide total available cash by total cash interest and principal for all quarters in the period. This decides whether coverage passes. Debt service of $0.05M or less gives `N/A`. |
| Weakest quarter | Find the lowest quarterly ratio in the same period. Exclude quarters with debt service of $0.05M or less. |
| Debt yield (`ADV-01`) | Divide four times Year 3 Q4 EBITDA by ending debt. Compare with the sizing target separately. |

**Deal 1 example (Debt & Preferred).** In Years 3–6, $5,796.1M of cash (`C49`) divided by $2,274.2M of debt service (`D49`) gives 2.55x coverage. The low is 2.12x in Q3 2030 (row 54). The lender test uses 2.55x.

## GAAP versus burdened compute gross margin

**Three Statements** includes facility depreciation in gross profit. The workbook treats equipment depreciation as an operating expense. Burdened margin includes that equipment cost in the cost of serving customers.

**Deal 1 example (Summary page 2).** Year 3 gross profit of $1,928.3M divided by $2,161.5M of revenue gives 89.2%. Deduct $721.2M of equipment depreciation first and the margin falls to 55.8%.

Check `(G10 - G12) / G7` on **Three Statements**. The $1.94/chip-hr in `Unit Economics!J9` measures depreciation per chip-hour.

| Measure | Start with | Subtract |
| --- | --- | --- |
| Site operating income | Revenue | Power, water, rent, site staff, equipment maintenance, property tax and insurance |
| GAAP gross profit | Site operating income | Facility depreciation |
| Burdened gross profit | GAAP gross profit | Server, GPU, switch and storage depreciation |
| Adjusted EBITDA | Site operating income | Platform support, research, administration, pursuit costs and standby letter of credit fees |
| Operating profit | Burdened gross profit | Operating overhead, connection rights amortization and retirement obligation accretion |

For a landlord, add facility depreciation, connection rights amortization and retirement obligation accretion to net income for funds from operations. Subtract recurring maintenance investment for adjusted funds from operations. Exclude power reimbursements when calculating variable overhead.

Use period totals for margins and coverage. Use closing balances for debt yield and debt as a share of net property and equipment.

## Project and sponsor IRR verification

On **Valuation & Returns**, compare the project's cash flows before financing (row 10) with the sponsor's share after financing (row 15).

**Three Statements** adds operating, investing and financing cash flows before common equity to opening cash. The sponsor funds any gap below the minimum balance. From the third quarter after the final active phase opens, the sponsor receives the selected share of cash above the sweep threshold.

**Deal 1 example.** The sponsor contributes $1,040.4M (`D12`), receives $4,956.6M in distributions (`D13`) and gets $6,131.9M at sale (`D14`). That's 10.66 times the investment.

The multiple measures how much the sponsor receives. IRR also reflects when the cash arrives. Payback starts the quarter after the last cumulative deficit, including sale proceeds. If the deficit remains at sale, there is no payback.

### When IRR is unavailable

Check **Return Solver Status**. Multiple possible rates or an unresolved rate produce `N/A`. Zero can be a valid return. For a valid contract, compare net present value and the cash multiple. An unsupported advance blocks all three measures.

The workbook checks each 40-quarter cash flow separately.

1. Count sign changes. If there is more than one, test the discount polynomial on both sides of zero for a unique rate.
2. Check that the absolute net present value is at most one part in 100 million of the sum of absolute discounted cash flows.
3. If the rate fails that check but the solution is unique, retry with a 44-step search. Quarterly compounding factors range from 0.01 to 100.
4. Annualize a verified rate as `(1 + quarterly rate)^4 − 1`.

## Break-even trials

[Sensitivities](model-guide.md#test-a-break-even-limit) runs nine trials per driver. Each changes one assumption from Base and recalculates borrowing.

| Driver | Range |
| --- | --- |
| Price | 40% to 150% of Base. Chip rentals show the opening committed rate, but spot prices move too. Inference uses the blended token price. Property rent excludes fees. |
| Power | Zero to three times the Base tariff per MWh. The supply mix stays fixed. |
| Delay | Zero to eight quarters from the original service dates. Subtract any delay already in Base to find the additional delay. |
| Utilization | Zero to 98% of uncommitted capacity for spot use, or zero to 90% for inference. |

Returns and combined coverage must reach their targets. Common equity must stay within budget. **Minimum** and **Maximum** show the lowest and highest passing trials. The next failed trial bounds the estimate.

The limits can differ. Returns include the sale. Coverage depends on cash during the lender's test period.

<a id="multi-campus-corporate-consolidation-and-federal-nol-shield"></a>

## Portfolio ownership and cash flow

On **Corporate Roll-Up**, each slot uses its selected deal, phase mix and scenario. Scale each phase to MW per site, then apply the site count before calculating costs, borrowing and cash. Fixed campus costs and minimum cash apply once per slot. The 100 MW profiles are for comparison.

### Ownership and fees

| Structure | What the parent records |
| --- | --- |
| Wholly owned | All campus results and common cash flows. |
| Consolidated VIE | Full campus results, less the minority share of earnings, net distributions and sale proceeds. Partners fund their share of capital calls. |
| Equity-method JV | The parent's share of earnings after the venture pays the management fee and taxes. The venture's revenue, spending and loans stay outside consolidated balances. |

The joint venture pays the parent a quarterly fee on gross revenue. Track contributions, distributions and sale proceeds separately from earnings.

### Parent tax and cash flow

The parent uses annual book income before tax to estimate taxable income. Losses increase the carryforward. Deductions cannot exceed the opening balance or the selected share of positive earnings. The default is 80%. Set it to zero for no deduction.

The valuation allowance reduces the deferred tax asset and changes book tax expense. Cash tax stays the same.

To reconcile parent cash, use the **quarterly** columns. The annual line shows only the last quarter before equity calls and payouts.

1. Add the parent's share of distributions and management fees. Subtract funding contributions, overhead, coupons and letter of credit fees.
2. Replace consolidated campus taxes with the group estimate. Include changes in cash escrow covered by letters of credit.
3. If a campus is active, include the convertible note proceeds in Q1. The parent calls equity for any remaining shortfalls. An unused credit line can incur a fee even with no active campuses.
4. Retain cash up to outstanding note principal and escrow substitutions. Distribute the excess.

### Sale and parent equity value

All campuses sell at the end of Year 10. A Year 2 start leaves nine years of construction and operations at sale. Apply the parent's compute multiple, the property cap rate or the selected salvage method to each campus at its age and condition at closing.

**At the campus**, suspend regular distributions. Reserve cash for unpaid equipment invoices before sizing the final equity call. A buyer takes normal operating receivables and payables. In liquidation, collect receivables and pay invoices at face value.

Add cash and releasable escrow to sale value. Pay equipment vendors, retirement obligations, exit costs, unearned advances and debt. Deduct the higher of accrued preferred equity and its contractual minimum. Allocate the remaining proceeds by ownership, with a floor of zero at each campus.

**At the parent**, add remaining cash and settle notes and escrow substitutions. Show unpaid claims separately. The workbook assumes limited liability. Fees and overhead end at sale.

Section 6 reconciles parent cash. Add final common proceeds to distributions, subtract contributions and discount the quarterly amounts at the parent's cost of equity.

## Worked examples

Use **Base** and the original inputs for each deal. For Deal 2, set `Inputs!F51` to zero to use the catalog price. The [walkthrough](getting-started.md) uses a $6.10 quote instead.

<!-- BEGIN SYNC:DEAL_ANSWER_KEY -->
### Returns and borrowing

| Deal | Project IRR / sponsor IRR (equity multiple) | Peak debt / combined coverage |
| --- | --- | --- |
| **1: GB300 Self-Build** | 29.8% / 53.9% (10.66x MOIC) | $2,488.7M / 2.55x |
| **2: GB300 Leased-Colo** | 39.2% / 69.3% (12.18x MOIC) | $1,645.6M / 2.86x |
| **3: Rubin Token Factory** | 50.0% / 70.5% (22.20x MOIC) | $1,814.9M / 5.00x |
| **4: Turnkey PropCo** | 20.2% / 32.7% (10.82x MOIC) | $812.2M / 1.85x |
| **5: Air Retrofit / Custom** | 30.6% / 54.5% (10.76x MOIC) | $2,452.2M / 2.55x |

### Pricing and Year 3 margins

| Deal | Unit cost / selling price | Gross margin |
| --- | --- | --- |
| **1: GB300 Self-Build** | $2.80/chip-hr TCO / $5.450/hr rate | 89.2% GAAP / 55.8% burdened compute |
| **2: GB300 Leased-Colo** | $2.73/chip-hr TCO / $5.450/hr rate | 82.5% GAAP / 54.5% burdened compute |
| **3: Rubin Token Factory** | $0.14/1M tok TCO / $0.49/1M tok API | 93.8% GAAP / 74.1% burdened compute |
| **4: Turnkey PropCo** | N/A (tenant fleet) / $152/kW-mo NNN | 42.1% property GAAP |
| **5: Air Retrofit / Custom** | $3.29/chip-hr TCO / $5.450/hr rate | 89.0% GAAP / 47.3% burdened compute |

### Site checks

| Deal | Business model | Cooling | Follow-up |
| --- | --- | --- | --- |
| **1: GB300 Self-Build** | 1: Self-Build Neocloud | Tier 4: ASHRAE W45 DLC | Model integrity and required debt coverage pass · Site air review required |
| **2: GB300 Leased-Colo** | 2: Leased-Colo Neocloud | Tier 3: Chiller DLC | Host slab review · Host review required |
| **3: Rubin Token Factory** | 3: Full-Stack Token Factory | Tier 4: ASHRAE W45 DLC | Model integrity and required debt coverage pass · Site air review required |
| **4: Turnkey PropCo** | 4: Turnkey PropCo Landlord | Tier 3: Chiller DLC | Model integrity and required debt coverage pass · Site air review required |
| **5: Air Retrofit / Custom** | 1: Self-Build Neocloud | Tier 1: Air Hall | `AUTO-RETROFIT`, `SLAB-UPGRADED` · Site air review required |

### Delay the opening

Choose Deal 1 and set `Inputs!C5` to 4 for a six-month delay. This scenario also changes costs, borrowing rates and utilization. Set `C5` back to 1 when you finish.

| Project IRR | Sponsor IRR | Sponsor equity | Combined DSCR, Years 3–6 |
| ---: | ---: | ---: | ---: |
| 26.0% | 44.5% | $1,244.1M | 2.24x |

### Change equipment life

In Deal 1 Base, choose **Select All** in the **Show** filter at `Inputs!D6`. Change the book life in `E12`. Restore it to 5 years after the test.

| Book life | All-in cost | Year 3 margin after depreciation |
| --- | ---: | ---: |
| 4 years | $3.28/chip-hr | 47.5% |
| 6 years | $2.47/chip-hr | 61.4% |

Year 3 GAAP gross margin stays at 89.2% in both cases.
<!-- END SYNC:DEAL_ANSWER_KEY -->

### What these comparisons reveal

- **Lease or build.** Leasing avoids the initial construction cost. Rent reduces gross margin.
- **Equipment life.** A longer book life lowers annual depreciation. Cash taxes follow a separate schedule.
- **Delay.** A later start pushes back revenue and increases the sponsor's funding requirement.

### Review air and collateral

Start with Deal 1 in Base. On **Pre-NTP & Queue Security**, estimated annual emissions of 3.69 short tons fall below the sample limit of 100.00. The site still needs an air review.

Select **Exposure**. In Q1 2027, security peaks at $48.0M. Letters of credit cover $31.2M. That leaves $16.8M in restricted cash.

Select **Edit L/C substitution share**. Change `E23` to see how much equity each option requires.

| Letters of credit | Sponsor equity | Sponsor IRR |
| ---: | ---: | ---: |
| 0% | $1,058.3M | 53.0% |
| 65% | $1,040.4M | 53.9% |
| 100% | $1,030.7M | 54.4% |

Restore `E23` to 65% before continuing.

### Review a portfolio

On **Corporate Roll-Up**, the parent manages 1,200 MW and consolidates 800 MW. The difference is a 400 MW joint venture in row 9. Its pipeline multiple of 1.5 adds 600 MW of planned capacity.

The portfolio has `2,975 MW` of total capacity, including `1,775 MW` of planned capacity. Select **Parent cash** to trace the shortfall of -$498M in `H2` before capital calls and payouts.

To test a buyout, change `I9` and `J9`. Select **Results** and check ten-year consolidated revenue in `D38`.

| Ownership | Stake | Consolidated capacity | Revenue |
| --- | ---: | ---: | ---: |
| Equity-method JV | 25% | 800 MW | $153,529.8M |
| Wholly owned | 100% | 1,200 MW | $162,861.0M |

Restore **Equity-method JV** and **25%**. Managed capacity stays at 1,200 MW throughout.
