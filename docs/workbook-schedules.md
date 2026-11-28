# Calculation schedules

Tabs `9` through `16` sit to the right of **Appendix** and use the same 54-column layout: Line Item, Unit, and Driver (`Cols A:C`), 10-Year Total or Ending Balance (`Col D`), annual `FY2027E-FY2036E` totals (`Cols E:N`), and `40` quarterly columns (`Cols O:BB`, `Q1'27` to `Q4'36`). In the rebuilt workbook, use **Annual** and **Quarterly** at the top of each schedule. **Capacity & Power** opens with annual columns visible. Choose outline level `2` in Excel or Calc to show the quarters, then select **Quarterly**. Choose level `1` to return to the annual view. The other schedules open with quarters visible. Tab `17` (**Checks**) verifies all schedules in one place.

[Workbook guide](model-guide.md) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation methods](model-methods.md)

## Find the right schedule by question

| Question | Schedule tab | Key rows and outputs |
| --- | --- | --- |
| What should I check for site air review and pre-construction planning? | [Pre-NTP & Queue Security](#pre-ntp-and-queue-security) | Pre-NTP lead time, [NOx](glossary.md#nox) (`tpy`), queue/[ESA](glossary.md#esa) [Restricted Cash](glossary.md#restricted-cash) vs. [Standby L/Cs](glossary.md#standby-lc), [MPT](glossary.md#mpt) deposits, `ASC 805-50` rights, `ASC 410` [AROs](glossary.md#aro) |
| Where do utility megawatts, racks, CDUs, or hall square feet become the bottleneck? | [Capacity & Power](#capacity-and-power) | Critical IT vs. Utility MW, Gen-1/Gen-2 MW, racks, [CDUs](glossary.md#cdu), SqFt, billable chips, metered MWh, quarterly tokens |
| Why does cash CapEx lead book depreciation, and how does MACRS lower cash taxes? | [CapEx & D&A](#capex-and-da) | Construction [S-curves](glossary.md#s-curve), OEM and MPT deposits, CapEx AP, `4/5/6-yr` GPU D&A, bonus/[MACRS](glossary.md#macrs) tax D&A, Net [PP&E](glossary.md#ppe) |
| How do take-or-pay RPO contracts and customer prepayments flow into revenue? | [Revenue & RPO](#revenue-and-rpo) | [NNN](glossary.md#nnn) rent, committed/spot GPU-hr revenue, token API revenue, Current (`24m`) vs. total [RPO](glossary.md#rpo), [Deferred Revenue](glossary.md#deferred-revenue) |
| What drives Site NOI, operating overhead, and ASC 842 colocation lease balances? | [OpEx & Leases](#opex-and-leases) | Metered power, water, colo rent, RMA/staff, SRE/R&D/SG&A, L/C fees, uncommenced leases, [ROU Asset](glossary.md#rou-asset) & Lease Liability |
| How are PropCo loans, GPU DDTL draws, and Preferred Equity sized and tested? | [Debt & Preferred](#debt-and-preferred) | Construction [IDC](glossary.md#idc), PropCo loan, GPU [DDTL](glossary.md#ddtl), Preferred [PIK](glossary.md#pik)/cash, [CFADS](glossary.md#cfads), [DSCR](glossary.md#dscr), [Debt Yield](glossary.md#debt-yield) |
| How do GAAP vs. burdened margins, taxes, equity cures, and AFFO tie together? | [Three Statements](#three-statements) | Dual-margin P&L, [NOL](glossary.md#nol)/[DTL](glossary.md#dtl) taxes, Restricted Cash & MPT assets, balanced Balance Sheet, [FFO](glossary.md#ffo)/[AFFO](glossary.md#affo) |
| How are Unlevered Project and Levered Sponsor IRR, NPV, MOIC, and YoC calculated? | [Valuation & Returns](#valuation-and-returns) | Unlevered [FCFF](glossary.md#fcff), Terminal Value, escrow/ARO settlement, Levered [FCFE](glossary.md#fcfe) net of Preferred `1.80x` floor |
| Why did an engineering limit or lender check change status? | [Checks](#checks) | Model integrity, engineering adjustments, required DSCR, the debt-yield advisory and scenario context |

<a id="pre-ntp-and-queue-security"></a>

## Pre-NTP & Queue Security: what site inputs affect the planning schedule?

This schedule tracks air review assumptions, generator emissions estimates and transformer deposits before [Notice to Proceed](glossary.md#ntp). It also splits utility queue collateral between Standby L/Cs and cash.

- **Air screen and schedule (Section 1).** Edit the case columns E:I and read the active values in column D. The air screen shows estimated emissions and a synthetic comparison. Confirm site emissions, applicable permitting and review timing separately. `ADV-02` calls for site air review. `CHK-12` reconciles utility escrow, transformer deposits and connection rights.
- **Utility collateral split (`Section 2`, `Rows 36-40`):** divides queue [CRD](glossary.md#crd), substation security, and retail `ESA` deposits between off-balance-sheet **Standby L/Cs** (OpEx fee) and Balance Sheet **Restricted Cash** (`CFI` outflow and release).
- **MPT slots, connection rights and AROs (`Rows 41-51`):** schedules `1`-quarter pre-build `MPT` deposits, `ASC 970-360` pursuit OpEx, `ASC 805-50` connection-rights amortization, and `ASC 410-20` brownfield `ARO` accretion.

<a id="capacity-and-power"></a>

## Capacity & Power: where do megawatts, racks and floor space bottleneck?

This schedule steps each campus phase online from its effective [RFS](glossary.md#rfs) quarter. It converts utility power into IT megawatts, racks, cooling units, floor space, billable chips, and tokens.

- **Power and cooling load:** tracks Gen-1 and Gen-2 [Critical IT MW](glossary.md#critical-it-mw) by phase and multiplies by `Effective PUE` to size [Provisioned Utility MW](glossary.md#provisioned-utility-mw).
- **Racks, cooling units and floor area.** Converts IT megawatts to compute racks and sizes cooling, network frames, IT [white space](glossary.md#white-space), and gross building area. The Tier 1 fallback uses whole racks within each 1,800 kW unit. Checks flags unsupported rack power.
- **Billable chips, energy and tokens:** subtracts the hot-spare [RMA](glossary.md#rma) buffer to count billable chips, then computes [Metered MWh](glossary.md#metered-mwh) and quarterly token output.

<a id="capex-and-da"></a>

## CapEx & D&A: why does cash CapEx lead GAAP depreciation?

Construction spend and hardware deposits leave the bank quarters before energization. This schedule separates those early cash outflows from placed-in-service GAAP book depreciation and tax write-offs.

- **Facility build (`Section 1`):** spreads land, shell, and [MEP](glossary.md#mep) spend across `Build_Quarters`, credits `MPT` slot deposits, adds Year-6 repowering and maintenance CapEx, and links capitalized construction `IDC`.
- **IT hardware cash timing (`Section 2`):** pays `20%` [OEM](glossary.md#oem) deposits `2` quarters before `RFS`, places hardware in service at `RFS`, and settles `20%` quarter-end CapEx payables `1` quarter after `RFS`.
- **Book vs. tax depreciation (`Section 3`):** runs straight-line GAAP book D&A (`30-yr` shell, `15-yr` MEP, `5-yr` maintenance, `4/5/6-yr` GPUs) alongside `60%` Year-1 bonus plus [IRS MACRS](glossary.md#macrs) tax depreciation.
- **Net PP&E roll-forwards (`Section 4`):** reconciles opening balances, additions, book D&A, and ending Facility and IT `PP&E` (`CHK-06`).

<a id="revenue-and-rpo"></a>

## Revenue & RPO: how do take-or-pay backlog and prepayments amortize?

This schedule builds quarterly revenue across all four operating modes and rolls forward contracted backlog and customer prepayments.

- **PropCo landlord (`Section 1`, Mode 4):** escalated `NNN` base rent (`$/kW-mo`), pass-through power recovery, and monthly fiber [cross-connect](glossary.md#cross-connect) fees.
- **Neocloud and Token API (`Section 2`, Modes 1-3):** contracted [take-or-pay](glossary.md#take-or-pay) `$/Chip-hr` revenue, spot and post-contract run-off revenue, and Mode 3 blended `$/1M` API token sales.
- **Backlog and prepayments (`Section 3`):** rolls signed [TCV](glossary.md#tcv) bookings into **Current RPO (`24m`)** and total `RPO` (`CHK-04`), amortizes prepayments out of `Deferred Revenue` (`CHK-05`), and isolates cash-billed revenue for [AR / DSO](glossary.md#ar-dso).

<a id="opex-and-leases"></a>

## OpEx & Leases: what drives site NOI and ASC 842 lease balances?

This schedule separates hall-level cash operating expenses from corporate engineering overhead and third-party colocation lease accounting.

- **Direct site cash COGS (`Section 1`):** metered electricity, cooling water treatment, Mode 2 colocation rent, `24x7` hall staff, hardware `RMA` maintenance, and property tax and insurance.
- **Operating overhead (`Section 2`):** platform [SRE](glossary.md#sre), R&D, [SG&A](glossary.md#sga), `Q1` pursuit DevEx, and annual `Standby L/C` fees.
- **Colocation lease accounting (`Section 3`, Mode 2):** tracks undiscounted [uncommenced leases](glossary.md#uncommenced-lease) before `RFS` and amortizes [ASC 842](glossary.md#asc-842) `ROU Assets` and `Operating Lease Liabilities` after `RFS`.

<a id="debt-and-preferred"></a>

## Debt & Preferred: how are facilities sized, amortized and covenanted?

This schedule sizes senior property loans, short-term GPU debt tranches, and preferred equity while tracking quarterly debt service coverage and debt yield.

- **PropCo senior loan (Section 1, Modes 1, 3, 4).** The maximum loan size reflects the loan-to-cost cap, a `5%` common equity cushion, and the debt yield and DSCR sizing targets. Interest capitalizes on un-energized megawatts. The default amortization term is `80` quarters.
- **GPU delayed-draw loan (`Section 2`).** In Modes 1 and 2, advances cover a share of net unprepaid IT hardware cost and each draw repays inside its customer contract. The default is `16` repayment quarters within a `20`-quarter contract. Mode 3 uses the modeled hardware financing term.
- **Preferred equity and fees (`Section 3`):** tracks [Perpetual Preferred](glossary.md#perpetual-preferred) draws (`PIK` during build, cash after RFS, `1.80x` exit floor) and arrangement-fee amortization.
- **Debt service and lender checks (Section 4).** The schedule computes quarterly cash available for debt service, consolidated DSCR, annualized debt yield, debt to net PP&E and unsatisfied RPO to DDTL. The workbook reports the required Years 3–6 DSCR test (`CHK-10`) and the Year 3 Q4 debt yield advisory (`ADV-01`) separately.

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

- **Cash-flow waterfalls (`Section 1`):** builds 40-quarter Unlevered Project `FCFF` and Levered Sponsor Common `FCFE`, settling `Q40` Terminal Value, `Restricted Cash` release, `ARO` liabilities, debt payoff, unearned `Deferred Revenue`, and the Preferred `1.80x` floor.
- **Return metrics (`Section 2`):** reports annualized Unlevered and Levered `IRR`, `NPV` (`@ WACC` and `@ Ke`), `MOIC`, Year-3 `Site NOI` [Yield on Cost](glossary.md#yoc), [Development Spread](glossary.md#development-spread), and cash payback years.

- **Return Solver Status (Section 4).** Check this section for a project or sponsor IRR shown as `N/A`. It reports whether the cash flows have no root, more than one root, or no verified solution. Use NPV and MOIC alongside the status.

<a id="checks"></a>

## Checks: how to audit a status flag

**Checks** (`Tab 17`) records model integrity and the required DSCR result in `MASTER` (`Checks!D18`). Review `ADV-01` separately. **Summary** and **Appendix** display both lender results and any engineering adjustments.

Checks use the full precision of each ratio and threshold. Summary marks values as rounded when a ratio below its threshold displays as equal.

| Check code | What it verifies | Action if flagged (`REVIEW`, `AUTO-*`, or `FAIL`) |
| --- | --- | --- |
| `CHK-01` .. `CHK-03` | Balance Sheet equality (`A = L + E`), cash-flow tie, and minimum cash floor | Trace a failed result to its row on `Three Statements` and review the active inputs. |
| `CHK-04` .. `CHK-07` | `RPO`, `Deferred Revenue`, Net `PP&E` + `ARO` roll-forwards, and `Utility MW = IT MW x PUE` | Verify contract term (`1..40` qtrs) and RFS quarter (`1..32`) bounds on `Inputs`. |
| `CHK-08` | Rack power versus the hall's native limit. Supported operator retrofits show `AUTO-RETROFIT`. A landlord design calls for a tenant cooling review. `FAIL` flags a rack above the 1,800 kW Tier 1 fallback rating if the catalog supplies no count. | Review the affected design and first service quarter in Checks. Confirm responsibilities with the tenant. A sizing failure requires a different design. |
| `CHK-09` | Rack weight and floor loading versus the slab rating. Sponsor upgrades show `SLAB-UPGRADED`. A breach at a leased facility calls for a host slab review. | Confirm the slab rating and any reinforcement needed. For a leased facility, ask the host. |
| `CHK-10` | Required DSCR compares total Years 3–6 cash available for debt service with total debt service for those years. | Check the actual ratio against the active floor in `Inputs!C96`. |
| `ADV-01` | Separate debt-yield advisory compares annualized Year 3 Q4 EBITDA divided by ending debt with its target. | Review the achieved yield against the active target in `Inputs!C97`. An advisory review leaves the master verdict intact. |
| `CHK-11` | Paste guard checking all editable blue cells against valid domain bounds across input tabs | Fix any pasted out-of-range value on `Inputs`, `Tab 9`, `Tab 7`, `Chip & Cooling Specs`, or `Sensitivities`. |
| `CHK-12` | Utility escrow, transformer deposits, and connection rights reconcile to the quarter-40 balances. | Trace the collateral and accounting roll-forwards on `Pre-NTP & Queue Security`. |
| `ADV-02` | The synthetic NOx comparison supports planning. Every generator case requires site air review. | Review the estimate and inputs on `Pre-NTP & Queue Security`. Confirm site sources, requirements and timing with the permitting authority. Request emissions data from the host for leased facilities. |
| `CHK-13` | Corporate 5-stage MW funnel conservation, HoldCo L/C limit, and a nonnegative Federal `NOL` balance | Check enabled cluster MW, stake percentages (`0%-100%`), and HoldCo L/C / `NOL` inputs on `Corporate Roll-Up`. |
| `CTX-SIG` | Scenario context in `Checks!C19` and Summary page 4. It lists the schema, deal, mode, stress, hardware, cooling, useful life and capacity. | Use the page-four assumptions to check the values used in the report. Release checksums identify the published files. |
