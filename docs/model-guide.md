# Workbook guide

Follow the 17 tabs from left to right. Enter deal assumptions on **Inputs** and read [Investment Committee](glossary.md#ic) outputs on **Summary**. Working tabs between **Summary** and **Appendix** compare chip unit economics, cooling limits, two-way sensitivities, and multi-campus **Corporate Roll-Up** portfolios. **Appendix** links to **Pre-NTP & Queue Security** plus the eight 40-quarter financial schedules and **Checks**.

- **Blue font on light blue fill:** editable inputs and catalog values.
- **Black font:** same-sheet formulas.
- **Dark green font:** cross-sheet formula links pulling from upstream tabs.

[Try the synthetic 100 MW example](getting-started.md) · [Input reference](input-reference.md) · [Glossary](glossary.md) · [Calculation rules](model-methods.md) · [All documentation](README.md)

## Start Here

**Start Here** opens first when you launch the workbook. It summarizes model scope, notes that preloaded figures are synthetic 100 MW benchmarks, and provides jump links to **Inputs**, **Summary**, and **Appendix**.

All 17 worksheets use passwordless sheet protection so formula cells cannot be overwritten by accident while blue input cells stay editable. Every formula remains visible in the formula bar, and you can choose **Review -> Unprotect Sheet** with no password in a private copy.

## Inputs

**Inputs** holds single-campus commercial, physical, operating, tax, and financing assumptions across 40 quarters (`Q1'27` to `Q4'36`, `FY2027E` to `FY2036E`).

- **Deal selector (`C4`):** picks `1` through `5` across five reference deal columns (`Cols E:I`): `1: GB300 Self-Build`, `2: GB300 Leased-Colo`, `3: Rubin Token Factory`, `4: Turnkey PropCo`, and `5: Air Retrofit / Custom`.
- **Global stress overlay (`C5`):** applies `1: Base Case`, `2: Upside Case`, `3: Downside Case`, or `4: 6-Mo Energization Delay` to whichever deal is active.
- **Active Value (`Col C`) and Comparison (`Col D`):** Column `C` copies the selected deal column and feeds all downstream tabs. Column `D` shows whether each assumption is `SHARED` or `VARIES` across the five deals.
- **Input guardrails:** Every blue cell has plain-English Excel Data Validation rules mirrored on **Checks**. See the row-by-row [Inputs reference](input-reference.md).

## Summary

**Summary** formats the active deal into a four-page portrait report (`Cols B:I`, with non-printing jump links in `Col K`):

| Page | What to review |
| --- | --- |
| 1. Executive verdict and returns | Active deal banner, check status (`Summary!B5`), Unlevered and Levered [IRR](glossary.md#irr), [NPV](glossary.md#npv), [MOIC](glossary.md#moic), payback, unit [TCO](glossary.md#tco) or [NNN](glossary.md#nnn) rent, and 10-year cash-flow chart. |
| 2. Unit economics and margins | All-in `$/Chip-hr` TCO breakdown, `$/1M` token cost vs. API price, Year-3 GAAP vs. [Burdened Compute Gross Margin](glossary.md#burdened-gm), breakeven utilization, and the 9-chip 100 MW table. |
| 3. Capital stack and covenants | Balanced 10-year Sources and Uses (`$M`), senior [PropCo](glossary.md#propco) and GPU [DDTL](glossary.md#ddtl) debt, prepayments, preferred and common equity, [DSCR](glossary.md#dscr), [Debt Yield](glossary.md#debt-yield), and [RPO](glossary.md#rpo) coverage. |
| 4. Input decisions record | Two-column ledger of active capacity, [RFS](glossary.md#rfs) dates, chip/cooling choices, pricing, power rates, debt terms, tax settings, and the `Summary!B148` audit sign-off (`ALL CHECKS PASS`). |

### Print the four-page report

Check the active deal (`Inputs!C4`), stress case (`Inputs!C5`), and Page 1 status banner first. Select **Summary** alone, then choose **File -> Print -> Active Sheets**. Fixed page breaks keep all four portrait `Letter` (`A4`-compatible) pages aligned while excluding the navigation rail in `Col K`. Save a PDF copy before changing inputs to compare deals side by side.

## Unit Economics

**Unit Economics** supports pricing, hardware selection, and capacity planning across three sections:

- **100 MW chip comparison (`Section 1`):** compares all 9 accelerator [SKUs](glossary.md#sku) on a common **100 MW provisioned utility power** basis. It converts [PUE](glossary.md#pue), rack `kW`, [OCP ORW](glossary.md#ocp-orw) rack width, [CDU](glossary.md#cdu) slots, and hardware [BOM](glossary.md#bom) into billable chips, total CapEx, `$/Chip-hr` TCO, `M Tok/s`, and `$/1M` token cost.
- **Active deal-desk bridge (`Section 2`):** breaks down the active chip's hourly cost (`C18:C23`), net margin against contracted rates (`C24:C26`), campus energy per token in **[Joules / Token](glossary.md#joules-per-token)** (`C28`), power cost per 1M tokens (`C29`), and spot breakeven utilization (`C33`).
- **Workload speed matrix (`Section 3`):** shows throughput and `$/1M` token serving cost across all `9 SKUs x 4 SLAs`, followed by two native charts below the table.

<a id="chip-and-cooling-specs"></a>

## Chip & Cooling Specs

**Chip & Cooling Specs** stores the hardware and facility engineering catalog plus the active compatibility checks:

- **Accelerator catalog (`Section 1`, SKUs `1-9`):** chips per rack, rack `kW`, [HBM](glossary.md#hbm) memory and bandwidth, [FP8](glossary.md#bf16-fp8) and [FP4](glossary.md#fp4) compute, liquid heat share, max coolant inlet temperature, wet rack weight, hardware cost, rental rates, and four [SLA](glossary.md#sla) speed curves.
- **Cooling tiers (`Section 2`, Tiers `1-4`):** Tier A Standard Air (`<=50 kW`), Tier B Air + [L2A Sidecar](glossary.md#l2a) (`<=145 kW`, `+35%` rack slots), Tier C Chiller [DLC](glossary.md#dlc) (`<=260 kW`), and Tier D Warm-Water Chillerless DLC ([ASHRAE W45](glossary.md#ashrae-w45), `<=300 kW`).
- **Active resolver (`Section 3`):** checks Gen-1 and Gen-2 racks against hall cooling and floor ratings. It applies the `43 C` warm-water gate, triggers `AUTO-RETROFIT` (`CHK-08`) or `SLAB-UPGRADED` (`CHK-09`) CapEx when needed, and sizes Year-6 repowering upgrades. Edit any blue catalog cell to test vendor quotes.

## Sensitivities

**Sensitivities** provides five live formula-driven 2D matrices (plus a margin curve chart below) with editable blue row and column headers:

1. **Chip Architecture (`9 SKUs`) x Workload SLA (`4 Profiles`)** -> All-In Serving Cost (`$/1M Blended Tokens`).
2. **Committed Rental Rate (`$/Chip-hr`) x Fleet Utilization (`%`)** -> Burdened Unit Operating Margin (`%`).
3. **GPU GAAP Useful Life (`4 / 5 / 6 yrs`) x Debt Credit Spread (`bps`)** -> Burdened Pre-Tax Margin (`%`).
4. **Turnkey Build Cost (`$M/MW`) x Base NNN Lease Rate (`$/kW-mo`)** -> Stabilized [Site NOI](glossary.md#site-noi) [Yield on Cost](glossary.md#yoc) (`%`).
5. **Facility Cooling Tier (`1-4`) x Blended Power Price (`$/MWh`)** -> Active Chip All-In `$/Chip-hr` TCO.

<a id="corporate-roll-up"></a>

## Corporate Roll-Up

**Corporate Roll-Up** combines multiple regional campuses into one parent [HoldCo](glossary.md#holdco) platform from `FY2027E` to `FY2036E`:

- **5-campus portfolio builder (`Section 1`):** configures up to five regional clusters by reference deal (`0` = live single-campus link; `1..5` = Deals `1..5`), Critical IT MW, [NTP](glossary.md#ntp) start year (`FY27-FY34`), and sponsor stake. Each slot chooses a consolidation mode: `1` = Wholly-Owned, `2` = Consolidated [VIE](glossary.md#asc-810-vie) with [NCI](glossary.md#nci), or `3` = Unconsolidated [Equity-Method JV](glossary.md#asc-323) plus HoldCo fees. Setting Slots `2-5` MW to `0` and HoldCo overhead to `$0` matches the single-campus model.
- **HoldCo overhead, L/C line, converts and NOLs (`Section 2`):** models corporate G&A, shared orchestration R&D, [SBC](glossary.md#sbc), a Revolving [Standby L/C](glossary.md#standby-lc) line that replaces trapped campus cash escrows, [Convertible Notes](glossary.md#convertible-notes), and the [IRC Sec. 172](glossary.md#irc-172) `80%`-capped Federal [NOL](glossary.md#nol) tax shield.
- **Megawatt funnel and corporate returns (`Sections 3-5`):** tracks the 5-stage power runway from early pipeline to active megawatts above Consolidated Revenue, Adjusted EBITDA, Net Income to Parent, Corporate [FCFE](glossary.md#fcfe), Equity NPV (`@ Ke`), and a summary chart.

## Appendix

**Appendix** shows the live `Appendix!B5` audit status (`ALL CHECKS PASS`) and links to **Pre-NTP & Queue Security** plus the eight quarterly financial schedules (`Tabs 9-17`). Use its question links or open the [calculation schedules guide](workbook-schedules.md) to trace pre-construction collateral, capacity ramps, CapEx, [RPO](glossary.md#rpo) backlog, [ASC 842](glossary.md#asc-842) leases, debt service, financial statements, returns, and **Checks**.

## Items to estimate separately

Estimate these deal-specific legal, tax, and treasury items outside the workbook when applicable:

- **Cross-border FX and indirect taxes:** non-U.S. `VAT`/`GST`, server import tariffs, withholding taxes, and currency hedges.
- **Tenant credit default and remarketing:** mid-contract customer insolvency, parent-guarantee caps, and distressed GPU re-leasing haircuts.
- **Derivative mark-to-market (`ASC 815`):** fair-value accounting for interest-rate swaps, caps, collars, and virtual power hedges.
- **Multi-tier GP/LP promote waterfalls:** tiered IRR catch-ups above the modeled preferred `1.80x` MOIC floor, VIE minority shares, and JV management fees.
- **End-of-lease hall restoration:** white-space strip-out and coolant disposal beyond initial brownfield environmental [AROs](glossary.md#aro).
