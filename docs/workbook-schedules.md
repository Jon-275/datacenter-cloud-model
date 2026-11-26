# Calculation schedules

Tabs `9` through `16` appear after **Appendix** and share one uniform 54-column layout (`Col A` Line Item, `Col B` Units, `Col C` Driver / Basis, `Col D` 10-Year Total or Ending Balance, `Cols E:N` `FY2027E-FY2036E` annual roll-ups, and `Cols O:BB` `Q1'27` to `Q4'36` (`40 quarters`) quarterly engine). Collapse Column Group `[1]` above `Cols O:BB` in Excel to view any schedule as a clean 10-year annual table. Tab `17` (**Checks**) reconciles all schedules in one audit table.

[Workbook guide](model-guide.md) · [Calculation rules](model-methods.md) · [Inputs reference](input-reference.md)

## Find the right schedule by question

| Underwriting question | Schedule tab | Key rows and outputs |
| --- | --- | --- |
| Are air permits, ISO/RTO queue deposits, and HV transformer slots cleared ahead of NTP? | [Pre-NTP & Queue Security](#pre-ntp-and-queue-security) | Critical-path pre-NTP lead time, EPA Title V / Tier-4 SCR `NOx` (`tpy`), queue/ESA Restricted Cash vs. Standby L/Cs, MPT slot deposits, `ASC 805-50` ESA rights & `ASC 410` AROs |
| Where do utility megawatts, racks, CDUs, or white-space square feet bottleneck? | [Capacity & Power](#capacity-and-power) | Active IT vs. Utility MW, Gen-1/Gen-2 MW cohorts, racks, CDUs, SqFt, billable chips, metered MWh, quarterly billion tokens |
| Why does cash CapEx lead GAAP depreciation, and how does MACRS shield taxes? | [CapEx & D&A](#capex-and-da) | Construction S-curves, `2`-qtr OEM & `1`-qtr MPT deposits, CapEx AP, `4/5/6-yr` GPU book D&A, Year-1 bonus + MACRS tax D&A, Net PP&E |
| How do take-or-pay RPO bookings and upfront customer prepayments amortize? | [Revenue & RPO](#revenue-and-rpo) | PropCo NNN rent, committed/spot GPU-hr revenue, token API revenue, Current (`24m`) vs. total RPO, Deferred Revenue waterfall |
| What drives Site NOI, below-line OpEx, and ASC 842 colocation lease balances? | [OpEx & Leases](#opex-and-leases) | Metered electricity, water, colo rent, RMA/ops, SRE/R&D/SG&A, Standby L/C fees, uncommenced leases, ROU Asset & Lease Liability |
| How are PropCo senior debt, GPU DDTL cohorts, and Perpetual Preferred covenanted? | [Debt & Preferred](#debt-and-preferred) | Beginning-balance IDC, PropCo loan, net-unprepaid GPU DDTL, Preferred PIK/cash, `CFADS`, `DSCR`, `Debt Yield`, `RPO / DDTL` |
| How do GAAP vs. burdened margins, NOL/DTL taxes, cash cures, and AFFO reconcile? | [Three Statements](#three-statements) | Dual-margin P&L, ESA amort & ARO accretion, Book/Cash-Tax NOL & DTL, Restricted Cash & MPT assets, Balance Sheet (`A - L&E = 0`), AFFO |
| How are Unlevered Project and Levered Sponsor IRR, NPV, MOIC, and YoC calculated? | [Valuation & Returns](#valuation-and-returns) | Unlevered FCF + Terminal EV (`Cap Rate`, `EV/EBITDA`, or `Salvage`) + Escrow/ARO settlement, Levered CF net of Preferred `1.80x` MOIC floor |
| Why did a physical guardrail or lender covenant banner change status? | [Checks](#checks) | `CHK-01` through `CHK-13` gates, `ADV-01` Debt Yield headroom, and the `MASTER` (`Checks!D18`) integrity verdict |

<a id="pre-ntp-and-queue-security"></a>

## Pre-NTP & Queue Security: how do permitting, NOx and queue collateral gate construction?

Models the physical entitlements and balance-sheet collateral prerequisites required ahead of construction Notice to Proceed (`NTP`):

- **Section 1 (5-Deal Pre-NTP Assumptions & Air Quality Physics, `Cols E:I -> Active Col D`):** configures interconnection regime (`FERC 2023`, `PJM M14H / GS-5`, `ERCOT Batch Zero / SB 6`, `Industrial Brownfield`, or `Hydro Basin`), zoning/water, queue study, and `80-210` week `HV Main Power Transformer (MPT)` lead times, calculates annual standby engine `NOx` emissions (`0.67 g/kWh` `Tier-4 SCR` vs. `6.40 g/kWh` `Tier-2` against `100 tpy` Title V Minor and `250 tpy` PSD ceilings), and outputs critical-path pre-NTP quarters (`3Q` brownfield vs. `8Q` greenfield).
- **Section 2 (40-Quarter Collateral, Slot Deposit, ESA Intangible & ARO Schedule):** rolls forward pre-energization `CRD + Substation Upgrade Security` and post-RFS retail `ESA / Colocation Lease Security` split between off-balance-sheet **Standby L/Cs** (charging commitment fees to OpEx) and on-balance-sheet **Restricted Cash** (`CFI` posting/release), `1`-quarter pre-S-curve **HV Transformer Slot Deposits**, `ASC 970-360` expensed early pursuit vs. `ASC 805-50` **Acquired ESA Connection Rights Intangible** amortization, and `ASC 410-20` **Brownfield Environmental ARO** asset depreciation and liability accretion.

<a id="capacity-and-power"></a>

## Capacity & Power: where do megawatts, racks and floor space bottleneck?

Tracks the physical campus ramp across Phases 1-3 (`25 MW`, `35 MW`, `40 MW` default) from effective `RFS` quarters (`Base_RFS + Scenario_Delay`). Separates active Gen-1 vs. Gen-2 IT megawatts (and in-contract vs. post-contract cohorts), converts Critical IT MW into **Provisioned Utility MW** via `Effective PUE`, sizes compute racks, `1.80 MW` in-row CDUs (or Tier B `L2A` sidecars), spine/storage racks, white-space SqFt, and gross building SqFt, deducts the non-billable RMA spare buffer to output **Billable Accelerators**, and computes **Metered Utility MWh** and **Quarterly Billions of Tokens**.

<a id="capex-and-da"></a>

## CapEx & D&A: why does cash CapEx lead GAAP depreciation?

Separates accrual additions, cash outflows, and placed-in-service depreciation across facility and IT cohorts:

- **Section 1 (Facility CapEx):** schedules `Build_Quarters` S-curve outlays for land/core-shell and electrical/liquid MEP, adds Year-6 repowering busway/CDU upgrades and recurring maintenance CapEx, and links **Capitalized Construction IDC** from **Debt & Preferred**.
- **Section 2 (IT Hardware Procurement):** tracks OEM vendor deposits (`2` quarters pre-RFS), GAAP placed-in-service Gen-1 and Gen-2 additions at `RFS`, and `1`-quarter unpaid CapEx AP settlement to reconcile **Cash IT CapEx**.
- **Section 3 (Book vs. Tax D&A):** computes straight-line GAAP book D&A (`30-yr` shell excluding land, `15-yr` MEP, `5-yr` maintenance, and dynamic `4/5/6-yr` GPU cohorts) alongside accelerated tax depreciation (`60%` Year-1 bonus + IRS MACRS).
- **Section 4 (Net PP&E Roll-Forwards):** reconciles beginning balances, placed-in-service additions, book D&A, and ending Net Facility and IT PP&E for the Balance Sheet (`CHK-06`).

<a id="revenue-and-rpo"></a>

## Revenue & RPO: how do take-or-pay backlog and prepayments amortize?

Models all three commercial monetization layers plus balance-sheet backlog roll-forwards across three sections:

- **Section 1 (Layer 1 — PropCo Landlord, Mode 4):** escalated base NNN `$/kW-mo` rent, metered electricity/water pass-through recovery, and recurring `$/rack-mo` fiber cross-connect fees.
- **Section 2 (Layers 2 & 3 — Neocloud Compute & Token API, Modes 1-3):** committed take-or-pay `$/Chip-hr` revenue on in-contract cohorts, spot/on-demand and secondary post-contract run-off revenue, and Mode 3 quarterly token output multiplied by the prefix-cached blended `$/1M` API token price.
- **Section 3 (RPO & Prepayments):** rolls forward `Beginning RPO + TCV Bookings - Recognized Committed Revenue = Ending Unsatisfied RPO` (highlighting **Current RPO - Next 24 Months**) and `Deferred Revenue` cash inflows vs. ratable amortization to isolate **Net Cash-Billed Revenue** for working-capital `DSO`.

<a id="opex-and-leases"></a>

## OpEx & Leases: what drives site NOI and ASC 842 lease balances?

Splits **Direct Data Center Cash COGS** (escalated blended grid/BTM electricity, cooling water/glycol treatment, Mode 2 colocation rent, `24x7` site engineers, hardware RMA maintenance, and property tax/insurance) from below-gross-profit cash OpEx (**Platform SRE**, **R&D**, and **SG&A**). Section 3 tracks Mode 2 **Off-Balance-Sheet Undiscounted Leases Not Yet Commenced** prior to hall RFS and amortizes active **ASC 842 Operating Lease Liabilities** and **Right-of-Use (ROU) Assets** post-RFS.

<a id="debt-and-preferred"></a>

## Debt & Preferred: how are facilities sized, amortized and covenanted?

Models **PropCo Construction-to-Permanent Senior Debt** (with pre-stabilization IDC capitalized on the un-energized MW fraction `MAX(0, 1 - Active_IT_MW / Total_Campus_MW)` and `80`-quarter post-stabilization amortization), **RPO-Backed GPU DDTL SPV Debt** (drawn against net unprepaid IT additions and repaid over `MIN(ddtl_amort_qtrs, contract_term_qtrs)` — `16` quarters default inside the `20`-quarter contract), **Perpetual Preferred Equity** (`12.75%` PIK during build, cash dividend post-Phase 3 RFS), and capitalized debt arrangement fees. Section 4 computes `CFADS`, `Consolidated DSCR`, `Annualized Debt Yield`, `Total Debt / Net PP&E`, and `Unsatisfied RPO / DDTL Debt`.

<a id="three-statements"></a>

## Three Statements: how do margins, taxes and cash reconcile?

Integrates the **Consolidated Income Statement** (reporting both unburdened **GAAP Gross Margin** and **True Burdened Compute Gross Margin**, **Site NOI**, **Adjusted EBITDA**, **EBIT**, Book/Cash-Tax **NOL & DTL** tax provisions, and **Net Income to Common**), the **Cash Flow Statement** (`CFO`, `CFI`, non-circular equity cures and surplus cash sweeps in `CFF`), the **Balance Sheet** (`Total Assets - Total Liabilities & Equity = $0.00M` in all `40` quarters), and **REIT FFO / AFFO**.

<a id="valuation-and-returns"></a>

## Valuation & Returns: how are project and sponsor returns calculated?

Builds the 40-quarter **Unlevered Project Cash Flow** waterfall (`NOPAT + Book D&A + Working Capital / Prepay Delta - Cash CapEx + Q40 Terminal Enterprise Value`) and **Levered Sponsor Common Cash Flow** waterfall (`-Equity Contributions + Interim Cash Sweeps + Net Exit Equity Proceeds` after retiring ending debt, unearned Deferred Revenue, and `MAX(Accreted Preferred, 1.80x MOIC Floor)`). Section 2 outputs annualized Unlevered and Levered `IRR`, `NPV` (`@ WACC` and `@ Ke`), `MOIC`, **Stabilized Year-3 Site NOI Yield on Cost**, **Development Spread**, and **Equity Payback Period**.

<a id="checks"></a>

## Checks: how to audit a status flag

**Checks** (`Tab 17`) evaluates **11 core automated gates** (`CHK-01` Balance Sheet identity, `CHK-02` CFS-to-BS cash tie, `CHK-03` minimum cash floor, `CHK-04` RPO conservation, `CHK-05` Deferred Revenue conservation, `CHK-06` Net PP&E + ARO roll-forward, `CHK-07` Utility-to-IT PUE identity, `CHK-08` cooling compatibility `PASS` / `AUTO-RETROFIT`, `CHK-09` structural slab `PASS` / `SLAB-UPGRADED`, `CHK-10` stabilized DSCR `PASS` / `REVIEW`, and `CHK-11` full-registry input validation & domain paste guard `PASS` / `FAIL` across **Inputs**, **Pre-NTP & Queue Security**, **Corporate Roll-Up**, **Chip & Cooling Specs**, and **Sensitivities**), plus `CHK-12` (Pre-NTP statutory `NOx` cap & MPT/ESA conservation), `CHK-13` (Corporate 5-stage MW funnel, HoldCo L/C cap & Federal NOL conservation), `ADV-01` (stabilized Year-3 Debt Yield headroom `PASS` / `REVIEW`), and the `CTX-SIG` active `ModelContracts/v2` signature. Any accounting, Pre-NTP, Corporate, or paste-guard breach (`CHK-01..CHK-07` or `CHK-11..CHK-13`) flips `MASTER` (`Checks!D18`) to `AUDIT FAIL`; a DSCR covenant breach (`CHK-10 = REVIEW`) sets `Checks!D18` to `REVIEW — COVENANT WARNING` (and surfaces `LENDER COVENANT WARNING` on `Summary!B5`); when all hard gates and DSCR pass, `Checks!D18`, `Appendix!B5`, and `Summary!B148` display `ALL CHECKS PASS`.
