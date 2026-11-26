# Calculation schedules

Tabs `9` through `16` sit to the right of **Appendix** and share one 54-column layout: Line Item, Unit, and Driver (`Cols A:C`), 10-Year Total or Ending Balance (`Col D`), annual `FY2027E-FY2036E` roll-ups (`Cols E:N`), and `40` quarterly columns (`Cols O:BB`, `Q1'27` to `Q4'36`). Collapse Column Group `[1]` above `Cols O:BB` in Excel to read any schedule as a compact 10-year annual table. Tab `17` (**Checks**) audits all schedules in one view.

[Workbook guide](model-guide.md) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation rules](model-methods.md)

## Find the right schedule by question

| Underwriting question | Schedule tab | Key rows and outputs |
| --- | --- | --- |
| Are air permits, grid queue deposits, and transformer slots cleared before build start? | [Pre-NTP & Queue Security](#pre-ntp-and-queue-security) | Pre-NTP lead time, [NOx](glossary.md#nox) (`tpy`), queue/[ESA](glossary.md#esa) [Restricted Cash](glossary.md#restricted-cash) vs. [Standby L/Cs](glossary.md#standby-lc), [MPT](glossary.md#mpt) deposits, `ASC 805-50` rights, `ASC 410` [AROs](glossary.md#aro) |
| Where do utility megawatts, racks, CDUs, or hall square feet bottleneck? | [Capacity & Power](#capacity-and-power) | Critical IT vs. Utility MW, Gen-1/Gen-2 MW, racks, [CDUs](glossary.md#cdu), SqFt, billable chips, metered MWh, quarterly tokens |
| Why does cash CapEx lead book depreciation, and how does MACRS reduce cash taxes? | [CapEx & D&A](#capex-and-da) | Construction [S-curves](glossary.md#s-curve), OEM and MPT deposits, CapEx AP, `4/5/6-yr` GPU D&A, bonus/[MACRS](glossary.md#macrs) tax D&A, Net [PP&E](glossary.md#ppe) |
| How do take-or-pay RPO contracts and customer prepayments roll into revenue? | [Revenue & RPO](#revenue-and-rpo) | [NNN](glossary.md#nnn) rent, committed/spot GPU-hr revenue, token API revenue, Current (`24m`) vs. total [RPO](glossary.md#rpo), [Deferred Revenue](glossary.md#deferred-revenue) |
| What drives Site NOI, operating overhead, and ASC 842 colocation lease balances? | [OpEx & Leases](#opex-and-leases) | Metered power, water, colo rent, RMA/staff, SRE/R&D/SG&A, L/C fees, uncommenced leases, [ROU Asset](glossary.md#rou-asset) & Lease Liability |
| How are PropCo loans, GPU DDTL draws, and Preferred Equity sized and covenanted? | [Debt & Preferred](#debt-and-preferred) | Construction [IDC](glossary.md#idc), PropCo loan, GPU [DDTL](glossary.md#ddtl), Preferred [PIK](glossary.md#pik)/cash, [CFADS](glossary.md#cfads), [DSCR](glossary.md#dscr), [Debt Yield](glossary.md#debt-yield) |
| How do GAAP vs. burdened margins, tax shields, cash cures, and AFFO tie together? | [Three Statements](#three-statements) | Dual-margin P&L, [NOL](glossary.md#nol)/[DTL](glossary.md#dtl) taxes, Restricted Cash & MPT assets, balanced Balance Sheet, [FFO](glossary.md#ffo)/[AFFO](glossary.md#affo) |
| How are Unlevered Project and Levered Sponsor IRR, NPV, MOIC, and YoC computed? | [Valuation & Returns](#valuation-and-returns) | Unlevered [FCFF](glossary.md#fcff), Terminal Value, escrow/ARO settlement, Levered [FCFE](glossary.md#fcfe) net of Preferred `1.80x` floor |
| Why did an engineering guardrail or lender covenant banner change status? | [Checks](#checks) | `CHK-01` to `CHK-13` pass/fail gates, `ADV-01` Debt Yield check, `MASTER` verdict, and `CTX-SIG` input fingerprint |

<a id="pre-ntp-and-queue-security"></a>

## Pre-NTP & Queue Security: how do permitting, NOx and queue collateral gate construction?

**Decision supported:** Confirm pre-construction timelines clear before [Notice to Proceed](glossary.md#ntp) and decide how much utility collateral to back with Standby L/Cs versus cash.

- **Pre-NTP lead times and air limits (`Section 1`, `Cols E:I -> Col D`):** sets grid regime (`FERC 2023`, `PJM`, `ERCOT`, brownfield, or hydro) and transformer (`MPT`) lead times (`3Q` brownfield vs. `8Q` greenfield), while testing generator `NOx` against `100 tpy` [Title V](glossary.md#title-v) Minor (`Tier-4 SCR`) and `250 tpy` [PSD](glossary.md#psd) caps.
- **Utility collateral split (`Section 2`, `Rows 36-40`):** splits queue [CRD](glossary.md#crd), substation security, and retail `ESA` deposits between off-balance-sheet **Standby L/Cs** (OpEx fee) and Balance Sheet **Restricted Cash** (`CFI` outflow and release).
- **MPT slots, connection rights and AROs (`Rows 41-51`):** schedules `1`-quarter pre-build `MPT` deposits, `ASC 970-360` pursuit OpEx, `ASC 805-50` connection-rights amortization, and `ASC 410-20` brownfield `ARO` accretion.

<a id="capacity-and-power"></a>

## Capacity & Power: where do megawatts, racks and floor space bottleneck?

**Decision supported:** Check when each hall energizes and verify how utility megawatts convert into billable chips, floor space, and tokens.

- **Power and cooling load:** tracks Gen-1 and Gen-2 [Critical IT MW](glossary.md#critical-it-mw) from each phase's effective [RFS](glossary.md#rfs) quarter and multiplies by `Effective PUE` to size [Provisioned Utility MW](glossary.md#provisioned-utility-mw).
- **Racks, CDUs and floor area:** converts IT megawatts into compute racks, `1.80 MW` in-row `CDUs` (or Tier B `L2A` sidecars), network frames, IT [white space](glossary.md#white-space), and gross building area.
- **Billable chips, energy and tokens:** deducts the hot-spare [RMA](glossary.md#rma) buffer to count billable chips, then calculates [Metered MWh](glossary.md#metered-mwh) and quarterly token output.

<a id="capex-and-da"></a>

## CapEx & D&A: why does cash CapEx lead GAAP depreciation?

**Decision supported:** Reconcile upfront vendor deposits and construction cash outflows against post-RFS book and tax depreciation.

- **Facility build (`Section 1`):** spreads land, shell, and [MEP](glossary.md#mep) spend across `Build_Quarters`, credits `MPT` slot deposits, adds Year-6 repowering and maintenance CapEx, and links capitalized construction `IDC`.
- **IT hardware cash timing (`Section 2`):** pays `20%` [OEM](glossary.md#oem) deposits `2` quarters before `RFS`, books placed-in-service gear at `RFS`, and settles `20%` quarter-end CapEx payables `1` quarter after `RFS`.
- **Book vs. tax depreciation (`Section 3`):** runs straight-line GAAP book D&A (`30-yr` shell, `15-yr` MEP, `5-yr` maintenance, `4/5/6-yr` GPUs) alongside `60%` Year-1 bonus plus [IRS MACRS](glossary.md#macrs) tax depreciation.
- **Net PP&E roll-forwards (`Section 4`):** reconciles opening balances, additions, book D&A, and ending Facility and IT `PP&E` (`CHK-06`).

<a id="revenue-and-rpo"></a>

## Revenue & RPO: how do take-or-pay backlog and prepayments amortize?

**Decision supported:** Verify revenue ramp timing, contracted backlog visibility, and upfront customer prepayment funding.

- **PropCo landlord (`Section 1`, Mode 4):** escalated `NNN` base rent (`$/kW-mo`), pass-through power recovery, and monthly fiber [cross-connect](glossary.md#cross-connect) fees.
- **Neocloud and Token API (`Section 2`, Modes 1-3):** contracted [take-or-pay](glossary.md#take-or-pay) `$/Chip-hr` revenue, spot and post-contract run-off revenue, and Mode 3 blended `$/1M` API token sales.
- **Backlog and prepayments (`Section 3`):** rolls forward signed [TCV](glossary.md#tcv) bookings into **Current RPO (`24m`)** and total `RPO` (`CHK-04`), amortizes prepayments out of `Deferred Revenue` (`CHK-05`), and isolates cash-billed revenue for [AR / DSO](glossary.md#ar-dso).

<a id="opex-and-leases"></a>

## OpEx & Leases: what drives site NOI and ASC 842 lease balances?

**Decision supported:** Separate direct hall operating costs from corporate engineering overhead and third-party colocation lease liabilities.

- **Direct site cash COGS (`Section 1`):** metered electricity, cooling water treatment, Mode 2 colocation rent, `24x7` hall staff, hardware `RMA` maintenance, and property tax and insurance.
- **Operating overhead (`Section 2`):** platform [SRE](glossary.md#sre), R&D, [SG&A](glossary.md#sga), `Q1` speculative pursuit DevEx, and annual `Standby L/C` fees.
- **Colocation lease accounting (`Section 3`, Mode 2):** discloses undiscounted [uncommenced leases](glossary.md#uncommenced-lease) before `RFS` and amortizes [ASC 842](glossary.md#asc-842) `ROU Assets` and `Operating Lease Liabilities` post-RFS.

<a id="debt-and-preferred"></a>

## Debt & Preferred: how are facilities sized, amortized and covenanted?

**Decision supported:** Size non-circular property and GPU debt tranches and monitor quarterly lender covenant cushions.

- **PropCo senior loan (`Section 1`, Modes 1, 3, 4):** sizes construction-to-term debt inside four caps (`Max LTC`, `5%` common cushion, `Min Debt Yield`, and `Min DSCR`), capitalizing `IDC` only on un-energized megawatts before `80`-quarter amortization.
- **GPU DDTL SPV loan (`Section 2`, Modes 1-3):** advances debt strictly against net unprepaid IT hardware cost and repays each cohort inside customer contract life (`16` quarters default inside a `20`-quarter contract).
- **Preferred equity and fees (`Section 3`):** tracks [Perpetual Preferred](glossary.md#perpetual-preferred) draws (`PIK` in build, cash post-RFS, `1.80x` exit floor) and arrangement-fee amortization.
- **Lender covenants (`Section 4`):** computes quarterly `CFADS`, `Consolidated DSCR` (`CHK-10`), `Annualized Debt Yield` (`ADV-01`), `Debt / Net PP&E`, and `Unsatisfied RPO / DDTL`.

<a id="three-statements"></a>

## Three Statements: how do margins, taxes and cash reconcile?

**Decision supported:** Audit integrated Income Statement margins, cash equity cures and sweeps, Balance Sheet equality, and REIT `AFFO`.

- **Income Statement (`Section 1`):** reports both unburdened **GAAP Gross Margin** and **[Burdened Compute Gross Margin](glossary.md#burdened-gm)**, `Site NOI`, `Adjusted EBITDA`, `EBIT`, `NOL`/`DTL` taxes, and Net Income.
- **Cash Flow Statement (`Section 2`):** links operating cash flow (`CFO`), CapEx and `Restricted Cash` escrows (`CFI`), and debt, preferred, non-circular [equity cures](glossary.md#equity-cure), and excess [cash sweeps](glossary.md#cash-sweep) (`CFF`).
- **Balance Sheet & REIT cash flow (`Sections 3-4`):** verifies `Total Assets = Total Liabilities + Equity` in all `40` quarters (`CHK-01`) and computes REIT `FFO` and `AFFO`.

<a id="valuation-and-returns"></a>

## Valuation & Returns: how are project and sponsor returns calculated?

**Decision supported:** Compare unlevered asset returns against levered equity returns across exit cap rates, EBITDA multiples, or hardware salvage.

- **Cash-flow waterfalls (`Section 1`):** builds 40-quarter Unlevered Project `FCFF` and Levered Sponsor Common `FCFE`, settling `Q40` Terminal Value, `Restricted Cash` release, `ARO` liabilities, debt payoff, unearned `Deferred Revenue`, and the Preferred `1.80x` floor.
- **Return metrics (`Section 2`):** reports annualized Unlevered and Levered `IRR`, `NPV` (`@ WACC` and `@ Ke`), `MOIC`, Year-3 `Site NOI` [Yield on Cost](glossary.md#yoc), [Development Spread](glossary.md#development-spread), and cash payback years.

<a id="checks"></a>

## Checks: how to audit a status flag

**Decision supported:** Diagnose any physical, covenant, accounting, or input-range flag before sharing numbers.

**Checks** (`Tab 17`) rolls all automated gates into `MASTER` (`Checks!D18`, echoed on `Appendix!B5` and `Summary!B148`):

| Check code | What it verifies | Action if flagged (`REVIEW`, `AUTO-*`, or `FAIL`) |
| --- | --- | --- |
| `CHK-01` .. `CHK-03` | Balance Sheet equality (`A = L + E`), cash-flow tie, and minimum cash floor | Check custom formula edits on `Three Statements` (always `PASS` on protected sheets). |
| `CHK-04` .. `CHK-07` | `RPO`, `Deferred Revenue`, Net `PP&E` + `ARO` roll-forwards, and `Utility MW = IT MW x PUE` | Verify contract term (`1..40` qtrs) and RFS quarter (`1..32`) bounds on `Inputs`. |
| `CHK-08` & `CHK-09` | Rack `kW` vs. cooling limit (`AUTO-RETROFIT`) and rack weight vs. slab rating (`SLAB-UPGRADED`) | Informational flags: upgrade Cooling Tier on `Inputs!C11` or keep the automatic retrofit CapEx. |
| `CHK-10` & `ADV-01` | Stabilized `DSCR` (`CHK-10`) and Year-3 `Debt Yield` (`ADV-01`) vs. lender minimums | Lower `Max LTC` / `DDTL` advance rate, tighten spreads, or raise lease/GPU rates on `Inputs`. |
| `CHK-11` | Paste guard checking all editable blue cells against valid domain bounds across input tabs | Fix any pasted out-of-range value on `Inputs`, `Tab 9`, `Tab 7`, `Chip & Cooling Specs`, or `Sensitivities`. |
| `CHK-12` | Backup generator `NOx` emissions vs. statutory cap (`100` or `250 tpy`) and `MPT`/`ESA` roll-forward | On `Pre-NTP & Queue Security`, set `D12 = 1` (`Tier-4 SCR`) or `3` (`HV Grid`), or cut test hours (`E14:I14`). |
| `CHK-13` | Corporate 5-stage MW funnel conservation, HoldCo L/C limit, and `80%` Federal `NOL` cap | Check enabled cluster MW, stake percentages (`0%-100%`), and HoldCo L/C / `NOL` inputs on `Corporate Roll-Up`. |
| `CTX-SIG` | Short `SHA-256` fingerprint of active assumptions (`Checks!D21`) | Confirms that a printed IC report or web export came from the exact same input snapshot. |
