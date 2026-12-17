# Calculation schedules

Open **Appendix** to find a schedule by question. Each schedule shows a 10-year total or ending balance in column D, annual results in E:N, and quarterly results in O:BB. Use the **Annual** and **Quarterly** links to switch views.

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

## Pre-NTP & Queue Security: what site inputs affect the planning schedule?

This schedule tracks air review assumptions, generator emissions estimates and transformer deposits before [Notice to Proceed](glossary.md#ntp). It also splits utility queue collateral between Standby L/Cs and cash.

- **Air screen and schedule (Section 1).** Edit the case columns E:I and read the active values in column D. The air screen shows estimated emissions and a synthetic comparison for modeled generators. For leased sites, the estimate shows **Pending host data** and the comparison threshold shows **N/A**. Confirm site emissions, applicable permitting and review timing separately. `ADV-02` calls for site air review. `CHK-12` reconciles utility escrow, transformer deposits and connection rights.
- **Collateral exposure (rows 53–56).** Use **Exposure** to compare gross security, restricted cash, and standby letters of credit or surety at two dates. The rows show the quarter of peak gross security and the FY2027 year-end balance. **Edit L/C substitution share** returns to the input in row 23.
- **Collateral schedule (rows 36–40).** Trace queue, substation, and retail deposits by quarter. Letters of credit incur an operating fee. Cash deposits appear as restricted cash.
- **MPT slots, connection rights and AROs (`Rows 41-51`):** schedules `1`-quarter pre-build `MPT` deposits, `ASC 970-360` pursuit OpEx, `ASC 805-50` connection-rights amortization, and `ASC 410-20` brownfield `ARO` accretion.

<a id="capacity-and-power"></a>

## Capacity & Power: where do megawatts, racks and floor space bottleneck?

This schedule steps each campus phase online from its effective [RFS](glossary.md#rfs) quarter. It converts utility power into IT megawatts, racks, cooling units, floor space, billable chips, and tokens.

- **Phase handoff (rows 43–49).** Compare the original and stressed ready-for-service dates, capacity added by phase, total utility power, and the open site action. Prerequisite lead time comes before notice to proceed. Confirm its start date and any work committed before the forecast. The table flags an owned construction phase when its planned duration extends before the forecast.
- **Power and cooling load:** tracks Gen-1 and Gen-2 [Critical IT MW](glossary.md#critical-it-mw) by phase and multiplies by `Effective PUE` to size [Provisioned Utility MW](glossary.md#provisioned-utility-mw).
- **Racks, cooling units and floor area.** Converts IT megawatts to compute racks and sizes cooling, network frames, IT [white space](glossary.md#white-space), and gross building area. The Tier 1 fallback uses whole racks within each 1,800 kW unit. Checks flags unsupported rack power.
- **Billable chips, energy and tokens:** subtracts the hot-spare [RMA](glossary.md#rma) buffer to count billable chips, then computes [Metered MWh](glossary.md#metered-mwh) and quarterly token output.

<a id="capex-and-da"></a>

## CapEx & D&A: why does cash CapEx lead GAAP depreciation?

Construction spend and hardware deposits leave the bank quarters before energization. This schedule separates those early cash outflows from placed-in-service GAAP book depreciation and tax write-offs.

- **Facility build (`Section 1`):** spreads land, shell and [MEP](glossary.md#mep) spending evenly across the modeled build quarters, credits `MPT` slot deposits, adds repowering at each phase refresh and maintenance CapEx, and links capitalized construction `IDC`.
- **IT hardware cash timing (`Section 2`):** pays `20%` [OEM](glossary.md#oem) deposits `2` quarters before `RFS`, places hardware in service at `RFS`, and settles `20%` quarter-end CapEx payables `1` quarter after `RFS`.
- **Book and planning tax depreciation (Sections 3 and 5).** Book D&A uses straight-line lives of 30 years for shell, 15 for MEP, five for maintenance, and four to six for GPUs. The planning tax schedule applies separate bonus rate and eligibility assumptions to original and replacement additions at service, depreciates the residual over 20 quarters, and tracks closing IT tax basis by cohort.
- **Net PP&E roll-forwards (`Section 4`):** reconciles opening balances, additions, book D&A, and ending Facility and IT `PP&E` (`CHK-06`).

<a id="revenue-and-rpo"></a>

## Revenue & RPO: how do take-or-pay backlog and prepayments amortize?

This schedule builds quarterly revenue across all four operating modes and rolls forward contracted backlog and customer prepayments.

- **PropCo landlord (`Section 1`, Mode 4):** escalated `NNN` base rent (`$/kW-mo`), pass-through power recovery, and monthly fiber [cross-connect](glossary.md#cross-connect) fees.
- **Neocloud and Token API (`Section 2`, Modes 1-3):** contracted [take-or-pay](glossary.md#take-or-pay) `$/Chip-hr` revenue, spot and post-contract run-off revenue, and Mode 3 blended `$/1M` API token sales.
- **Backlog and prepayments (`Section 3`):** rolls signed [TCV](glossary.md#tcv) bookings into **Current RPO (`24m`)** and total `RPO` (`CHK-04`), amortizes prepayments out of `Deferred Revenue` (`CHK-05`), and isolates cash-billed revenue for [AR / DSO](glossary.md#ar-dso). Review [advance limits](model-methods.md#rpo-backlog-and-customer-prepayments) if `CHK-15` fails.

<a id="opex-and-leases"></a>

## OpEx & Leases: what drives site NOI and ASC 842 lease balances?

This schedule separates hall-level cash operating expenses from corporate engineering overhead and third-party colocation lease accounting.

- **Direct site cash COGS (`Section 1`):** metered electricity, cooling water treatment, Mode 2 colocation rent, `24x7` hall staff, hardware `RMA` maintenance, and property tax and insurance.
- **Operating overhead (`Section 2`):** platform [SRE](glossary.md#sre), R&D, [SG&A](glossary.md#sga), `Q1` pursuit DevEx, and annual `Standby L/C` fees.
- **Colocation lease accounting (`Section 3`, Mode 2):** tracks undiscounted [uncommenced leases](glossary.md#uncommenced-lease) before `RFS` and amortizes [ASC 842](glossary.md#asc-842) `ROU Assets` and `Operating Lease Liabilities` after `RFS`.

<a id="debt-and-preferred"></a>

## Debt & Preferred: how are facilities sized, amortized and covenanted?

This schedule sizes senior property loans, short-term GPU debt tranches, and preferred equity while tracking quarterly debt service coverage and debt yield.

- **PropCo senior loan (Section 1, Modes 1, 3, 4).** The maximum loan size reflects the loan-to-cost cap, a `5%` common equity cushion, and the debt yield and DSCR sizing targets. The model adds interest on the opening loan balance to project cost in proportion to the share of planned capacity that has yet to come online. The default amortization term is `80` quarters.
- **Property loan basis (`Inputs`, section 11).** The default integrated basis uses operating EBITDA and a maintenance reserve in the sizing screen. Where the lender relies on the property alone, enter its supported base rent, unreimbursed owner operating costs, and annual cash tax and capital reserve. The standalone option uses property NOI and the resulting cash flow to size senior debt and excludes GPU debt claims. **Chip & Cooling Specs** shows both bases and each cap. The consolidated debt coverage check still uses actual modeled cash flows and debt service.
- **GPU delayed-draw loan (`Section 2`).** In Modes 1 and 2, advances cover a share of net unprepaid IT hardware cost and each draw repays inside its customer contract. The default is `16` repayment quarters within a `20`-quarter contract. Mode 3 uses the modeled hardware financing term.
- **Preferred equity and fees (`Section 3`):** tracks [Perpetual Preferred](glossary.md#perpetual-preferred) draws (`PIK` during build, cash after RFS, `1.80x` exit floor) and arrangement-fee amortization.
- **Debt service and lender checks (Section 4).** Compare the combined DSCR (`CHK-10`) with the required floor. Review the Year 3 Q4 debt yield advisory (`ADV-01`) separately.
- **Quarter-end debt (rows 41–45).** Peak debt combines quarter-end senior and GPU debt. A tie uses the earliest quarter. Compare each ratio at peak debt with its maximum during the forecast.
- **Required DSCR bridge (rows 47–54).** Set the [first and last years](input-reference.md#covenant-years) in `B51:B52`. Divide total cash available by total cash debt service in those years. Row 54 shows the lowest quarterly ratio, its first occurrence and the count of quarters excluded from the minimum. Only quarters with payments above $0.05M qualify for the minimum.

The last ready-for-service quarter includes only phases with positive capacity. It governs the start of facility debt repayment and preferred cash dividends, as well as the timing of common distributions and utility collateral release.

<a id="three-statements"></a>

## Three Statements: how do margins, taxes and cash reconcile?

This schedule connects the Income Statement, Cash Flow Statement, Balance Sheet, and REIT `FFO`/`AFFO` metrics across all 40 quarters.

- **Income Statement (`Section 1`):** reports both unburdened **GAAP Gross Margin** and **[Burdened Compute Gross Margin](glossary.md#burdened-gm)**, `Site NOI`, `Adjusted EBITDA`, `EBIT`, `NOL`/`DTL` taxes, and Net Income.
- **Cash Flow Statement (`Section 2`):** links operating cash flow (`CFO`), CapEx and `Restricted Cash` escrows (`CFI`), and debt, preferred, [equity cures](glossary.md#equity-cure), and excess [cash sweeps](glossary.md#cash-sweep) (`CFF`).
- **Balance Sheet & REIT cash flow (`Sections 3-4`):** verifies `Total Assets = Total Liabilities + Equity` in all `40` quarters (`CHK-01`) and computes REIT `FFO` and `AFFO`.

<a id="valuation-and-returns"></a>

## Valuation & Returns: how are project and sponsor returns calculated?

This schedule builds the unlevered project and levered common equity cash-flow waterfalls and computes `IRR`, `NPV`, `MOIC`, Yield on Cost, and payback.

- **Cash flows (Section 1).** Project cash flow excludes construction interest from investment, depreciation and salvage value. Sponsor cash flow includes funding, distributions and sale proceeds after debt and preferred claims. Both sale methods deduct unearned advances.
- **Exit assumptions (`Inputs`, section 10).** The four controls default to no host renewal and no additional costs. A going-concern sale can include halls that operate in Q40 if their expiring leases are explicitly assumed renewed. It cannot restore halls that stopped operating before Q40. Enter the cash equivalent at exit for that renewal or for unmodeled GPU replacements. Gross sale proceeds have a zero floor. The waterfall deducts other closure costs in either valuation method and keeps those costs separate from environmental liabilities, debt and preferred claims. Enter each obligation once.
- **Return metrics (`Section 2`):** reports annualized Unlevered and Levered `IRR`, `NPV` (`@ WACC` and `@ Ke`), `MOIC`, Year-3 `Site NOI` [Yield on Cost](glossary.md#yoc), [Development Spread](glossary.md#development-spread), and cash payback years.
- **Sponsor cash-flow bridge.** See how much the sponsor contributes, receives before exit, and takes home at exit. Each row links to its quarterly cash flow.
- **Return Solver Status (Section 4).** An IRR can be unavailable if cash flows have one sign or the model cannot verify exactly one solution. Check NPV and MOIC where available. Sustained payback requires cumulative sponsor cash flow to recover and stay nonnegative.

<a id="checks"></a>

## Checks: how to audit a status flag

Select **Open reviews** on Summary or **Check results** on Inputs to open **Open reviews and modeled adjustments**. Each row gives a next action and links to its evidence. The air review link on Summary opens the emissions check. Select **Air planning screen** to see the evidence. The **Model integrity and required debt coverage** verdict is in the master row (`D18`) above this section. Review debt yield and site, host, and engineering findings on their own rows.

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
| `CTX-SIG` | Scenario context in `Checks!C19` and Summary page 4. It lists the schema, deal, mode, stress, hardware, cooling, useful life and capacity. | Use the page-four assumptions to check the values used in the report. Release checksums identify the published files. |
