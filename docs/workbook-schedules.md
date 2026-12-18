# Calculation schedules

Open **Appendix** and choose the question you want to answer. Column D summarizes the ten-year period. Check the row label for a total, balance, average or ratio. Columns E through N show years and O through BB show quarters. The **Annual** and **Quarterly** links jump to those columns.

**Capacity & Power** opens with annual columns visible. Choose outline level `2` to show quarters, or level `1` to return to annual results.

[Workbook guide](model-guide.md) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation methods](model-methods.md)

## Find the right schedule by question

| What do you need to check? | Open this tab |
| --- | --- |
| Site review, collateral, and deposits | [Pre-NTP & Queue Security](#pre-ntp-and-queue-security) |
| Service dates, power, and rack capacity | [Capacity & Power](#capacity-and-power) |
| Build spending, depreciation, and asset balances | [CapEx & D&A](#capex-and-da) |
| Sales, backlog, and customer prepayments | [Revenue & RPO](#revenue-and-rpo) |
| Power costs, overhead, and lease balances | [OpEx & Leases](#opex-and-leases) |
| Loan balances, repayment, and lender tests | [Debt & Preferred](#debt-and-preferred) |
| Profit, cash, taxes, and the balance sheet | [Three Statements](#three-statements) |
| Project and sponsor returns | [Valuation & Returns](#valuation-and-returns) |
| Open actions and audit results | [Checks](#checks) |

<a id="pre-ntp-and-queue-security"></a>

<a id="pre-ntp-queue-security-what-site-inputs-affect-the-planning-schedule"></a>
<a id="pre-ntp--queue-security-what-site-inputs-affect-the-planning-schedule"></a>

## Pre-NTP & Queue Security: what must happen before construction?

This schedule tracks air review assumptions, generator emissions estimates and transformer deposits before [Notice to Proceed](glossary.md#ntp). It also splits utility queue collateral between Standby L/Cs and cash.

- **Air screen and schedule (Section 1).** Edit the case columns E:I and read the active values in column D. The air screen shows estimated emissions and a synthetic comparison for modeled generators. For leased sites, the estimate shows **Pending host data** and the comparison threshold shows **N/A**. Confirm site emissions, applicable permitting and review timing separately. `ADV-02` calls for site air review. `CHK-12` reconciles utility escrow, transformer deposits and connection rights.
- **Collateral exposure (rows 53–56).** Use **Exposure** to compare gross security, restricted cash, and standby letters of credit or surety at two dates. The rows show the quarter of peak gross security and the FY2027 year-end balance. **Edit L/C substitution share** returns to the input in row 23.
- **Collateral schedule (rows 36–40).** Trace queue, substation, and retail deposits by quarter. Letters of credit incur an operating fee. Cash deposits appear as restricted cash.
- **Transformers and site costs (rows 41–51).** Check the [transformer](glossary.md#mpt) deposit one quarter before construction, or in Q1 if earlier. These rows also show development expenses, the cost of connection rights and changes in the site retirement obligation.

<a id="capacity-and-power"></a>

## Capacity & Power: where do megawatts, racks and floor space bottleneck?

Start with the planned IT load. Check the service date, utility requirement and rack count for each phase.

- **Phase handoff (rows 43–49).** Compare the original and revised [ready-for-service dates](glossary.md#rfs). Check how much capacity comes online and what site work remains. If construction starts before the forecast, confirm which costs the sponsor has already committed.
- **Utility connection.** Multiply active [IT megawatts](glossary.md#critical-it-mw) by effective PUE to get [utility megawatts](glossary.md#provisioned-utility-mw). In the accelerator comparison on Unit Economics, utility capacity stays fixed.
- **Racks and floor area.** Check the cooling units, network racks, [IT floor space](glossary.md#white-space) and building area. The Tier 1 fallback fits whole racks in a 1,800 kW unit. Review `CHK-08` if a rack exceeds that limit.
- **Billable output.** The model reserves [spare chips](glossary.md#rma) before counting billable units. Compare [energy use](glossary.md#metered-mwh) with chip-hours or tokens sold.

<a id="capex-and-da"></a>

## CapEx & D&A: why does cash CapEx lead GAAP depreciation?

Compare when the project pays for each asset with when it enters service. Depreciation starts at service.

- **Facility (section 1).** Land, shell and [building systems](glossary.md#mep) costs spread across construction quarters. Check the credit for transformer deposits, interest during construction, maintenance and any upgrades for replacement equipment.
- **Equipment (section 2).** The default [supplier](glossary.md#oem) deposit is 20% two quarters before service, with Q1 the earliest payment. The remaining 80% splits between delivery (60%) and the following quarter (20%). Inputs rows 59 and 60 control the split. Sale settles any balance still due.
- **Depreciation (sections 3 and 5).** The default book lives are 30 years for the shell, 15 for building systems, five for maintenance and four to six for GPUs. Check [tax eligibility](input-reference.md#it-tax-depreciation-eligibility) for both original and replacement equipment. The model depreciates the remaining IT tax basis over 20 quarters.
- **Closing balances (section 4).** Add purchases to opening property and equipment and subtract depreciation. Use `CHK-06` to check the reconciliation.

<a id="revenue-and-rpo"></a>

<a id="revenue-rpo-how-do-take-or-pay-backlog-and-prepayments-amortize"></a>
<a id="revenue--rpo-how-do-take-or-pay-backlog-and-prepayments-amortize"></a>

## Revenue & RPO: when does a booking become revenue?

- **Rent (section 1).** For a landlord, check monthly rent per kW, rent increases, power reimbursements and [connection fees](glossary.md#cross-connect).
- **Compute (section 2).** For a GPU cloud, separate [contracted hours](glossary.md#take-or-pay) from spot sales and rentals after the contract ends. For a token service, check the blended price per million tokens.
- **Backlog (section 3).** Add signed [contract value](glossary.md#tcv) and deduct revenue earned to reconcile remaining performance obligations (`CHK-04`). Current RPO covers the next eight quarters, ending no later than Q40. Total RPO can extend beyond the forecast.
- **Advances.** Track the release of deferred revenue (`CHK-05`) before checking [receivables](glossary.md#ar-dso). If `CHK-15` fails, compare each [advance with its contract](model-methods.md#rpo-backlog-and-customer-prepayments).

<a id="opex-and-leases"></a>

## OpEx & Leases: what drives site NOI and ASC 842 lease balances?

- **Site costs (section 1).** Check power and water against usage. Add colocation rent, staffing, equipment maintenance, property tax and insurance.
- **Overhead (section 2).** Review platform support, research, administration, early development expenses and standby letter of credit fees.
- **Leased halls (section 3).** Before handover, check [future lease payments](glossary.md#uncommenced-lease). After handover, trace the [right-of-use asset and lease liability](glossary.md#asc-842). Compare the last covered quarter with the customer commitment.

<a id="debt-and-preferred"></a>

<a id="debt-preferred-how-are-facilities-sized-amortized-and-covenanted"></a>
<a id="debt--preferred-how-are-facilities-sized-amortized-and-covenanted"></a>

## Debt & Preferred: how much can the project borrow and repay?

Start with the question on Summary. To explain peak debt, select the quarter in `Summary!B14`. To check the lender's coverage test, select the required DSCR line in `Summary!B85`.

### How the project borrows

- **PropCo senior loan (Section 1, Modes 1, 3, 4).** The maximum loan size reflects the loan-to-cost cap, a `5%` common equity cushion, and the debt yield and DSCR sizing targets. The model adds interest on the opening loan balance to project cost in proportion to the share of planned capacity that has yet to come online. The default amortization term is `80` quarters.
- **Property loan basis (`Inputs`, section 11).** The default integrated basis uses operating EBITDA and a maintenance reserve in the sizing screen. Where the lender relies on the property alone, enter its supported base rent, unreimbursed owner operating costs, and annual cash tax and capital reserve. The standalone option uses property NOI and the resulting cash flow to size senior debt and excludes GPU debt claims. **Chip & Cooling Specs** shows both bases and each cap. The consolidated debt coverage check still uses actual modeled cash flows and debt service.
- **GPU delayed-draw loan (`Section 2`).** In Modes 1 and 2, advances cover a share of net unprepaid IT hardware cost and each draw repays inside its customer contract. The default is `16` repayment quarters within a `20`-quarter contract. Mode 3 uses the modeled hardware financing term.
- **Preferred equity and fees (section 3).** [Preferred dividends](glossary.md#perpetual-preferred) accrue during construction and switch to cash after the final phase opens. At sale, compare the accrued claim with the contractual floor, initially 1.80 times the investment.
### How to check the result

- **Peak debt (rows 41–45).** Add the senior and GPU loan balances at each quarter end. The largest combined balance is [peak debt](glossary.md#peak-debt). If several quarters tie, the first appears on Summary. The two loans can peak at different times.
- **Required coverage (rows 47–54).** Set the [first and last covenant years](input-reference.md#covenant-years) in `B51:B52`. Divide total cash available by total cash debt service for those years. Compare that ratio with the floor in `Inputs!C96`. This is the test in `CHK-10`. [Check the Deal 1 calculation](model-methods.md#gpu-ddtl-and-preferred-moic-floor).
- **Weakest quarter (row 54).** Check the lowest ratio, the first quarter it occurred and the number of quarters excluded. Only quarters with payments above $0.05M qualify for this minimum.
- **Debt yield.** Compare annualized earnings in the fourth quarter of Year 3 with the debt outstanding then. The advisory in `ADV-01` uses the target in `Inputs!C97`. Review it separately from coverage.

The last ready-for-service quarter includes only phases with positive capacity. It governs the start of facility debt repayment and preferred cash dividends, as well as the timing of common distributions and utility collateral release.

<a id="three-statements"></a>

## Three Statements: how do margins, taxes and cash reconcile?

- **Income statement (section 1).** Compare gross profit before and after equipment depreciation. Follow the [margin calculation](model-methods.md#gaap-versus-burdened-compute-gross-margin) through site operating income, overhead, financing and tax.
- **Cash flow (section 2).** Follow collections and payments by invoice date. Check capital spending, restricted cash and borrowing. When cash falls below the minimum, [common equity](glossary.md#equity-cure) covers the shortfall. Review the [distribution rule](glossary.md#cash-sweep) before using sponsor proceeds.
- **Balance sheet and landlord cash flow (sections 3 and 4).** Use `CHK-01` to confirm that assets equal liabilities plus equity in every quarter. For a landlord, compare funds from operations with cash flow after recurring maintenance.

<a id="valuation-and-returns"></a>

## Valuation & Returns: how are project and sponsor returns calculated?

Compare the project cash flows in row 10 with the sponsor's cash flows in row 15. The difference reflects borrowing, tax and the order in which investors are paid.

- **Cash flows (Section 1).** Project cash flow excludes construction interest from investment, depreciation and salvage value. Sponsor cash flow includes funding, distributions and sale proceeds after debt and preferred claims. Both sale methods deduct unearned advances.
- **Exit assumptions (`Inputs`, section 10).** The four controls default to no host renewal and no additional costs. A going-concern sale can include halls that operate in Q40 if their expiring leases are explicitly assumed renewed. It cannot restore halls that stopped operating before Q40. Enter the cash equivalent at exit for that renewal or for unmodeled GPU replacements. Gross sale proceeds have a zero floor. The waterfall deducts other closure costs in either valuation method and keeps those costs separate from environmental liabilities, debt and preferred claims. Enter each obligation once.
- **Return metrics (section 2).** Compare IRR and net present value for each cash flow. Check the sponsor multiple, [yield on cost](glossary.md#yoc) and payback alongside the rates. [Recalculate the sponsor multiple](model-methods.md#project-and-sponsor-irr-verification).
- **Sponsor cash-flow bridge.** See how much the sponsor contributes, receives before exit, and takes home at exit. Each row links to its quarterly cash flow.
- **Return Solver Status (Section 4).** An IRR can be unavailable if cash flows have one sign or the model cannot verify exactly one solution. Check NPV and MOIC where available. Sustained payback requires cumulative sponsor cash flow to recover and stay nonnegative.

<a id="checks"></a>

## Checks: how to audit a status flag

Select **Open reviews** on Summary or **Check results** on Inputs. Start with the verdict in `Checks!D18`. It covers model integrity and required debt coverage. Read the debt yield, site and engineering findings separately.

Select **Due diligence**. Column C names the owner, D shows the result and E lists the evidence or next step. Select the review in column B to trace a finding. **Key terms** links to [Deal Setup](model-guide.md#check-the-evidence). Check the count for the active deal and scenario even when coverage passes.

| Priority | What to do |
| --- | --- |
| Stop | Resolve the failed check before using the result. |
| Review | Ask the owner to confirm the assumption or provide the missing evidence. |
| Costed | Check the allowance for cooling or floor reinforcement with engineering. |
| Clear | The stated test passed. Other reviews may still be open. |

Checks use the full precision of each ratio and threshold. Summary marks values as rounded when a ratio below its threshold displays as equal.

| Check code | What it verifies | Action if flagged (`REVIEW`, `AUTO-*`, or `FAIL`) |
| --- | --- | --- |
| `CHK-01` .. `CHK-03` | Balance Sheet equality (`A = L + E`), cash-flow tie, and minimum cash floor | Trace a failed result to its row on `Three Statements` and review the active inputs. |
| `CHK-04` .. `CHK-07` | `RPO`, `Deferred Revenue`, Net `PP&E` + `ARO` roll-forwards, and `Utility MW = IT MW x PUE` | Verify contract term (`1..120` qtrs) and RFS quarter (`1..32`) bounds on `Inputs`. |
| `CHK-08` | Rack power versus the hall's native limit. Supported operator retrofits show `AUTO-RETROFIT`. A landlord design calls for a tenant cooling review. `FAIL` flags a rack above the 1,800 kW Tier 1 fallback rating if the catalog supplies no count. | Review the affected design and first service quarter in Checks. Confirm responsibilities with the tenant. A sizing failure requires a different design. |
| `CHK-09` | Rack weight and floor loading versus the slab rating. Sponsor upgrades show `SLAB-UPGRADED`. A breach at a leased facility calls for a host slab review. | Confirm the slab rating and any reinforcement needed. For a leased facility, ask the host. |
| `CHK-10` | Required DSCR combines all quarters in the selected years, initially Years 3–6. | Open the required DSCR bridge and compare coverage with the floor in `Inputs!C96`. |
| `ADV-01` | Separate debt-yield advisory compares annualized Year 3 Q4 EBITDA divided by ending debt with its target. | Review the achieved yield against the active target in `Inputs!C97`. An advisory review leaves the master verdict intact. |
| `CHK-11` | Pasted input values and covenant year order | Follow the detailed input checks. Correct out-of-range values and confirm the first year precedes or equals the last. |
| `CHK-12` | Utility escrow, transformer deposits, and connection rights reconcile to the quarter-40 balances. | Trace the collateral and accounting roll-forwards on `Pre-NTP & Queue Security`. |
| `ADV-02` | The synthetic NOx comparison supports planning. Every generator case requires site air review. | Review the estimate and inputs on `Pre-NTP & Queue Security`. Confirm site sources, requirements and timing with the permitting authority. Request emissions data from the host for leased facilities. |
| `CHK-13` | Enabled campuses, capacity, parent cash reconciliation, credit limits and remaining tax losses | Read column C in Corporate Roll-Up. Check the selected deal, phase MW and commercial terms for each flagged slot. |
| `CHK-14` | Host lease coverage for committed compute service. | Compare the compute contract and colocation lease terms on Inputs. |
| `CHK-15` | Each customer advance fits the signed commitment for its phase and hardware generation. | Check price, term and prepayment together. Excess cash stays in deferred revenue and blocks returns. |
| `CTX-SIG` | Scenario context in `Checks!C19` and Summary page 4. It lists the schema, deal, mode, stress, hardware, cooling, useful life and capacity. | Use the page-four assumptions to check the values used in the report. Check covenant years separately. |
