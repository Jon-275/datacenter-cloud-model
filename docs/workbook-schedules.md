# Calculation schedules

Open **Appendix** and choose the question you want to answer. Use **Annual** or **Quarterly** to jump to the period you need.

| Columns | Period |
| --- | --- |
| D | Ten years. Read the row label for a total, closing balance, average or ratio. |
| E through N | Years 1–10 |
| O through BB | Quarters 1–40 |

On **Capacity & Power**, choose outline level `2` to see quarters and `1` to return to years.

[Workbook guide](model-guide.md) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation methods](model-methods.md)

## Find the right schedule by question

| What do you need to know? | Open this sheet |
| --- | --- |
| How much cash is tied up before construction? | [Pre-NTP & Queue Security](#pre-ntp-and-queue-security) |
| When can the site start serving customers? | [Capacity & Power](#capacity-and-power) |
| When do we pay for assets and start depreciation? | [CapEx & D&A](#capex-and-da) |
| How much contracted revenue is left? | [Revenue & RPO](#revenue-and-rpo) |
| What does it cost to operate the site? | [OpEx & Leases](#opex-and-leases) |
| When does debt peak? Can we cover the payments? | [Debt & Preferred](#debt-and-preferred) |
| How much profit turns into cash? | [Three Statements](#three-statements) |
| What does the sponsor earn? | [Valuation & Returns](#valuation-and-returns) |
| What still needs attention? | [Checks](#checks) |

<a id="pre-ntp-and-queue-security"></a>

<a id="pre-ntp-queue-security-what-site-inputs-affect-the-planning-schedule"></a>
<a id="pre-ntp--queue-security-what-site-inputs-affect-the-planning-schedule"></a>

## Pre-NTP & Queue Security: what must happen before construction?

Before [Notice to Proceed](glossary.md#ntp), confirm the air review timeline, utility collateral and equipment deposits. Enter assumptions in E through I. Column D shows the active deal.

**Air review.** Section 1 estimates generator emissions for planning. For leased sites, **Pending host data** means you need emissions details from the host. Confirm the applicable permits and timing for each site.

**Collateral.** Select **Exposure** to compare the peak quarter with year-end 2027. Rows 53–56 split the total between cash, letters of credit and surety bonds. Change the mix in row 23. Follow the cash restrictions and fees by quarter in rows 36–40.

**Site costs.** Rows 41–51 show development costs, connection rights and retirement obligations. The [transformer](glossary.md#mpt) deposit falls one quarter before construction, or in Q1 if earlier.

<a id="capacity-and-power"></a>

## Capacity & Power: where do megawatts, racks and floor space bottleneck?

1. Compare planned and revised [service dates](glossary.md#rfs) in rows 43–49. Check MW by phase. For work that began before the forecast, confirm costs already committed.
2. Multiply active [IT megawatts](glossary.md#critical-it-mw) by effective PUE to get [utility megawatts](glossary.md#provisioned-utility-mw). The accelerator comparison on **Unit Economics** holds utility power fixed.
3. Check how many computing and network racks fit within the cooling and [floor space](glossary.md#white-space) limits. See [CHK-08](#checks) if a rack exceeds the cooling limit.
4. Deduct [spare chips](glossary.md#rma) before counting billable units. Compare [energy use](glossary.md#metered-mwh) with chip-hours or tokens sold.

<a id="capex-and-da"></a>

## CapEx & D&A: why does cash CapEx lead GAAP depreciation?

The project starts paying during construction. Depreciation starts when the asset enters service.

| Section | What to check |
| --- | --- |
| 1. Facility | Land, shell and [building systems](glossary.md#mep) spending by quarter. Include the transformer deposit credit, construction interest, maintenance and upgrades. |
| 2. Equipment | Compare [deposit, delivery and final payments](model-methods.md#construction-and-equipment-payments) with the split in **Inputs** rows 59–60. |
| 3 and 5. Depreciation | Default book lives are 30 years for the shell, 15 for building systems, five for maintenance and four to six for GPUs. Check [tax eligibility](input-reference.md#it-tax-depreciation-eligibility) for each generation. |
| 4. Closing balances | Add purchases to opening net assets and deduct depreciation. See `CHK-06`. |

<a id="revenue-and-rpo"></a>

<a id="revenue-rpo-how-do-take-or-pay-backlog-and-prepayments-amortize"></a>
<a id="revenue--rpo-how-do-take-or-pay-backlog-and-prepayments-amortize"></a>

## Revenue & RPO: when does a booking become revenue?

A signed contract adds to backlog. As the project earns revenue, backlog falls. A customer advance stays in deferred revenue until earned.

- **Rent.** Section 1 covers monthly rent per kW, increases, power reimbursements and [connection fees](glossary.md#cross-connect).
- **Compute.** Section 2 separates [committed hours](glossary.md#take-or-pay), spot sales and rentals after expiry. For tokens, check the blended price per million.
- **Backlog.** In section 3, add new [contract value](glossary.md#tcv) to opening backlog and subtract earned revenue. Current RPO covers the next eight quarters or the time left through Q40, whichever is shorter. Total RPO may extend beyond Q40.
- **Advances.** Check deferred revenue before [receivables](glossary.md#ar-dso). If `CHK-15` fails, compare each [advance with its contract](model-methods.md#chip-contracts-and-customer-advances).

<a id="opex-and-leases"></a>

## OpEx & Leases: what drives site NOI and ASC 842 lease balances?

1. **Site costs.** Compare power and water charges with usage. Add rent, staffing, equipment maintenance, property tax and insurance.
2. **Overhead.** Check platform support, research, administration, development costs and letter of credit fees.
3. **Leased halls.** Before handover, check [future payments](glossary.md#uncommenced-lease). After handover, trace the [lease asset and liability](glossary.md#asc-842). Check that the lease covers the full customer commitment.

<a id="debt-and-preferred"></a>

<a id="debt-preferred-how-are-facilities-sized-amortized-and-covenanted"></a>
<a id="debt--preferred-how-are-facilities-sized-amortized-and-covenanted"></a>

## Debt & Preferred: how much can the project borrow and repay?

On **Summary**, select `B14` for peak borrowing or `B85` for the lender's coverage test.

### How the project borrows

- **PropCo senior loan.** Modes 1, 3 and 4 use the lowest of four limits based on loan-to-cost, a 5% common equity cushion, debt yield and coverage. The model adds interest on the opening loan balance to project cost in proportion to the share of planned capacity that has yet to come online.
- **GPU loan.** In Modes 1 and 2, the lender advances a share of hardware costs after customer prepayments. The default is 16 repayment quarters within a 20-quarter contract. For Mode 3, check the [hardware financing term](model-methods.md#equipment-loans-and-preferred-equity).
- **Preferred equity.** [Dividends](glossary.md#perpetual-preferred) accrue through construction. At sale, compare the accrued claim with the contractual minimum, initially 1.80 times the investment.

After the last active phase opens, property loan repayment begins and preferred dividends switch to cash. The property loan amortizes over 80 quarters by default. Phases with zero MW do not delay repayment, common distributions or collateral release.

**Which cash flows support the property loan?** Choose the [loan basis](input-reference.md#property-loan-sizing) in **Inputs**, section 11.

| Basis | What the lender counts |
| --- | --- |
| Integrated | Operating EBITDA less a maintenance reserve for the cash flow test |
| Standalone | Property rent less owner costs, cash taxes and reserves. GPU debt claims stay outside this calculation. |

**Chip & Cooling Specs** shows both estimates and each limit. The combined coverage test uses actual forecast cash flows and payments on either basis.

### How to check the result

**Peak debt, rows 41–45.** Add the property and GPU balances at each quarter end. The highest sum is [peak debt](glossary.md#peak-debt). Summary shows the first quarter at that level. Adding the two individual peaks can overstate borrowing.

**Coverage, rows 47–54.** Set the [covenant years](input-reference.md#covenant-years) in `B51:B52`. Divide total cash available over those years by total cash debt service. Compare the [result](model-methods.md#lender-tests) with `Inputs!C96`.

**Weakest quarter, row 54.** Only quarters with more than $50,000 of debt service qualify. Check the lowest ratio, when it first occurred and how many quarters were excluded.

**Debt yield.** Divide four times Year 3 Q4 EBITDA by quarter-end debt. Compare with `Inputs!C97` separately from coverage.

<a id="three-statements"></a>

## Three Statements: how do margins, taxes and cash reconcile?

1. **Income statement.** Compare [gross margins](model-methods.md#gaap-versus-burdened-compute-gross-margin) before and after equipment depreciation. Trace site income through overhead, financing and taxes.
2. **Cash flow.** Check collection dates, payments, capital spending, restricted cash and borrowing. [Common equity](glossary.md#equity-cure) covers shortfalls below minimum cash. Review the [distribution rule](glossary.md#cash-sweep).
3. **Balance sheet.** Confirm that assets equal liabilities plus equity each quarter. For a landlord, use section 4 to compare funds from operations with cash after recurring maintenance.

<a id="valuation-and-returns"></a>

## Valuation & Returns: how are project and sponsor returns calculated?

| Cash flow | What it includes |
| --- | --- |
| Project, row 10 | Cash before financing. Project investment, depreciation and salvage exclude construction interest. |
| Sponsor, row 15 | Equity contributions, distributions and net sale proceeds after debt and preferred claims. |

**At sale.** Both sale methods deduct unearned advances and closure costs. Gross proceeds cannot fall below zero. Keep environmental obligations, debt and preferred claims separate. Count each cost once.

Section 10 of **Inputs** assumes no host renewal or extra costs. If a lease expires at sale, select renewal to include the hall in [continuing value](model-methods.md#leased-halls). Only halls operating in Q40 qualify. Enter any renewal or replacement GPU costs omitted from the forecast.

**Returns.** Compare IRR, net present value, [sponsor multiple](model-methods.md#project-and-sponsor-irr-verification) and [yield on cost](glossary.md#yoc). The **Sponsor cash-flow bridge** separates payouts before and at sale. Payback begins when cumulative sponsor cash flow turns nonnegative and stays there.

**Missing IRR.** Read **Return Solver Status** in section 4. Cash flows may all have the same sign or there may be no single verifiable return. Use net present value and the investment multiple where available.

<a id="checks"></a>

## Checks: how to audit a status flag

Select **Open reviews** on Summary or **Check results** on Inputs. `Checks!D18` covers model integrity and required debt coverage. Review debt yield, site conditions and engineering issues separately.

Select **Due diligence**. Column B links to each finding. Columns C through E give the owner, result and next step. **Key terms** opens [Deal Setup](model-guide.md#check-the-evidence) for the active deal and scenario.

| Priority | What to do |
| --- | --- |
| Stop | Fix the failed check before using the result. |
| Review | Ask the owner to confirm the assumption or supply the evidence. |
| Costed | Verify the upgrade allowance with engineering. |
| Clear | This test passed. Other reviews may remain open. |

Checks use unrounded figures. A ratio can look equal to the minimum on Summary and still fall short.

| Code | Test | Where to look |
| --- | --- | --- |
| `CHK-01` to `CHK-03` | Balance sheet, cash reconciliation and minimum cash | Trace the failed row on **Three Statements**. |
| `CHK-04` and `CHK-05` | Backlog and deferred revenue | Verify bookings, advances and contract dates on **Revenue & RPO**. |
| `CHK-06` | Net property and equipment | Reconcile additions, retirement obligations and depreciation on **CapEx & D&A**. |
| `CHK-07` | Utility MW equals IT MW times PUE | Check the active phases on **Capacity & Power**. |
| `CHK-08` | Rack cooling | `AUTO-RETROFIT` includes an upgrade. Landlords need a tenant cooling review. Without a catalog rack count, `FAIL` means a rack exceeds the 1,800 kW Tier 1 fallback. Revise the design. |
| `CHK-09` | Rack weight and floor load | Verify reinforcement costs for `SLAB-UPGRADED`. For leased space, request a host slab review. |
| `CHK-10` | Combined coverage | Compare the ratio for the selected years, initially 3–6, with `Inputs!C96`. |
| `CHK-11` | Pasted values and covenant years | Check the input errors below row 32. The first year cannot exceed the last. |
| `CHK-12` | Utility escrow, transformer deposits and connection rights | Reconcile Q40 balances on **Pre-NTP & Queue Security**. |
| `CHK-13` | Campus inputs, capacity, parent cash, credit limits and tax losses | Start with flagged sites in **Corporate Roll-Up** column C. |
| `CHK-14` | Host lease | Compare the last lease quarter with the end of committed service. |
| `CHK-15` | Advances by phase and hardware generation | Verify price, term and prepayment. Excess advances stay deferred and block returns. |
| `ADV-01` | Debt yield | Compare the Year 3 result with `Inputs!C97`. This advisory leaves the overall verdict unchanged. |
| `ADV-02` | Generator emissions | The comparison uses a synthetic threshold. Every generator case needs site air review. Confirm sources, timing and limits with the permitting authority. Ask the host for leased site data. |
| `CTX-SIG` | Scenario details | Compare `Checks!C19` with the deal, scenario, equipment, cooling, life and capacity on page 4. Verify covenant years separately. |
