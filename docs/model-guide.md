# Workbook guide

Follow the 17 tabs from left to right. Enter deal assumptions on **Inputs** and read Investment Committee outputs on **Summary**. Working decision tabs between **Summary** and **Appendix** compare silicon unit economics, cooling physics, two-way sensitivities, and multi-campus **Corporate Roll-Up** consolidation, while **Appendix** routes to **Pre-NTP & Queue Security** plus the eight 40-quarter financial schedules and audit checks.

- **Blue font (`#0000FF` on light blue fill):** editable user inputs and catalog parameters.
- **Black font (`#000000`):** same-sheet formulas.
- **Dark green font (`#006B3C` / `#008000`):** cross-sheet formula links pulling from upstream tabs.

[Try the synthetic 100 MW example](getting-started.md) · [Input reference in row order](input-reference.md) · [Calculation rules](model-methods.md) · [All documentation](README.md)

## Start Here

**Start Here** is selected when the workbook opens (`tabSelected="1"`). It states model scope, reminds evaluators that preloaded numbers represent synthetic 100 MW benchmarks, and provides one-click navigation links to **Inputs**, **Summary**, and **Appendix**.

All 17 worksheets use passwordless sheet protection (`locked="1" hidden="0"` on formula cells; `locked="0"` on blue entry cells). Every formula remains visible in the Excel formula bar, keyboard and screen-reader navigation stay unrestricted, and auditors can select **Review -> Unprotect Sheet** without a password in private copies.

## Inputs

**Inputs** centralizes commercial, physical, operating, tax, and financing assumptions across 40 quarters (`Q1'27` to `Q4'36`, `FY2027E` to `FY2036E`).

- **Deal selector (`C4`):** chooses `1` through `5` across side-by-side reference deal columns (`Cols E:I`): `1: GB300 Self-Build`, `2: GB300 Leased-Colo`, `3: Rubin Token Factory`, `4: Turnkey PropCo`, and `5: Air Retrofit / Custom`.
- **Global stress overlay (`C5`):** layers `1: Base Case`, `2: Upside Case`, `3: Downside Case`, or `4: 6-Mo Energization Delay` onto whichever deal is active.
- **Active Value (`Col C`) and Comparison (`Col D`):** Column `C` resolves the active deal via `INDEX(E:I, 1, $C$4)` and feeds every downstream sheet; Column `D` marks whether each row is `SHARED` or `VARIES` across reference deals.
- **Validation and navigation:** Every unlocked blue cell carries plain-English Excel Data Validation bounds mirrored on **Checks**, and the **On this sheet** rail jumps directly to each parameter group. See the row-by-row [Inputs reference](input-reference.md).

## Summary

**Summary** formats the active deal as a self-contained four-page portrait Investment Committee report (`Cols B:I`, with non-printing navigation links in `Col K`). Read it in page order:

| Page | What to review |
| --- | --- |
| 1. Executive verdict, returns and trajectory | Active deal configuration, Page-1 gate banner on `Summary!B5` (`ALL 11 ACCOUNTING, PHYSICAL & COVENANT GATES PASS ...`, or active retrofit / covenant warning readout), Unlevered vs. Levered IRR, NPV, MOIC, and payback, mode-aware unit TCO or NNN rent KPIs, and the 10-year Revenue, Adjusted EBITDA, and Cumulative Sponsor Cash Flow chart. |
| 2. Unit economics and margin bridge | All-in `$/Chip-hr` TCO stack (hardware D&A, facility/power/ops, allocated interest), `$/1M` token cost vs. API price, Year-3 unburdened GAAP Gross Margin vs. True Burdened Compute Gross Margin, spot breakeven utilization, and the 9-SKU 100 MW benchmark summary. |
| 3. Capital stack, sources and uses, and covenants | Balanced 10-year cumulative Sources and Uses (`$M`, including senior PropCo debt, GPU DDTL draws, customer prepayments, perpetual preferred equity, sponsor common equity, and reinvested OCF), milestone annual financials, `DSCR`, `Debt Yield`, and `RPO / DDTL` coverage. |
| 4. Input and financing decisions record | Live two-column ledger echoing active capacity, phased RFS quarters, chip and cooling selections, lease/API pricing, power tariffs, debt sizing terms, tax settings, and the `Summary!B148` audit sign-off (`ALL CHECKS PASS` mirroring `Checks!D18` across `CHK-01..CHK-11` and `ADV-01`) so exported PDFs never circulate without their underlying assumptions. |

### Print the four-page report

Confirm the active deal (`Inputs!C4`), stress overlay (`Inputs!C5`), and check banner on Page 1. Select **Summary** only, then choose **File -> Print -> Active Sheets**. Page breaks are fixed across four portrait `Letter` (`A4`-compatible) pages; non-printing navigation controls in `Col K` are excluded automatically by the print area. Save a separate PDF before changing inputs to compare deals side by side.

## Unit Economics

**Unit Economics** serves internal Strategic Finance, Capacity Planning, and Deal-Desk pricing workflows:

1. **Cross-architecture 100 MW matrix (`Section 1`):** normalizes all 9 accelerator SKUs to **100 MW provisioned utility power**, translating cooling PUE, rack kW, OCP Open Rack Wide (`ORW`) floor width, CDU overhead, and hardware BOM into **Billable Chips**, **IT + Facility CapEx**, **All-In `$/Chip-hr` TCO**, **Committed Rate (`$/hr`)**, **Millions of Tokens/sec per 100 MW**, and **Serving Cost per 1M Blended Tokens**.
2. **Active deal-desk and thermodynamic bridge (`Section 2`) & Pareto SLA matrix (`Section 3`):** Section 2 decomposes the selected Gen-1 chip's unit cost (`C18:C23`), unit net margin against committed contract rates (`C24:C26`), campus-burdened inference energy intensity **`Joules / Token`** (`Unit Economics!C28`) and metered energy cost per 1M tokens (`C29`), `$/1M` token gross margin (`C30:C32`), and own-vs-spot breakeven utilization (`C33`). Section 3 tabulates throughput and `$/1M` token serving cost across all `9 SKUs x 4 SLAs`, above two stacked-below native charts.

<a id="chip-and-cooling-specs"></a>

## Chip & Cooling Specs

**Chip & Cooling Specs** houses the engineering-to-finance reference library and active physics resolver:

- **Section 1 (SKUs `1-9`):** chips per rack, nameplate and peak busway kW, HBM capacity and bandwidth, dense FP8/FP4 PFLOPS, liquid heat share, maximum coolant inlet temperature (`C`), flow (`L/min`), wet rack mass (`kg` and `kN/m2`), enclosure width multiplier, hardware/fabric BOM (`$M/rack`), base rental rates, thermal load factors, and four workload SLA throughput baselines.
- **Section 2 (Cooling Tiers `1-4`):** Tier A Standard Air (`<=50 kW`), Tier B Air + L2A Sidecar (`<=145 kW`, `+35%` slot overhead), Tier C Chiller DLC (`<=260 kW`), and Tier D Warm-Water Chillerless DLC (`ASHRAE W45`, `<=300 kW`).
- **Section 3 (Active Resolver):** resolves Gen-1 and Gen-2 physical densities, applies the `ASHRAE W45` `43C` coolant inlet gate, triggers `AUTO-RETROFIT` (`CHK-08`) or `SLAB-UPGRADED` (`CHK-09`) CapEx when rack specs exceed hall ratings, and calculates Year-6 busway/CDU repowering deltas. Override blue catalog cells when benchmarking vendor quotes.

## Sensitivities

**Sensitivities** builds five live formula-driven 2D matrices (plus a stacked-below margin curve chart) with editable blue axis headers:

1. **Chip Architecture (`9 SKUs`) x Workload Interactivity SLA (`4 Profiles`)** -> All-In Serving Cost (`$/1M Blended Tokens`).
2. **Committed Rental Rate (`$/Chip-hr`) x Fleet Utilization (`%`)** -> Burdened Unit Operating Margin (`%`).
3. **GPU GAAP Useful Life (`4 / 5 / 6 yrs`) x Debt Credit Spread (`bps`)** -> Burdened Pre-Tax Margin (`%`).
4. **Turnkey Build Cost (`$M/MW`) x Base NNN Lease Rate (`$/kW-mo`)** -> PropCo Stabilized Site NOI Yield on Cost (`%`).
5. **Facility Cooling Tier (`1-4`) x Blended Power Price (`$/MWh`)** -> Active Chip All-In `$/Chip-hr` TCO.

<a id="corporate-roll-up"></a>

## Corporate Roll-Up

**Corporate Roll-Up** scales the single-campus underwriting engine into a consolidated multi-campus operating company and HoldCo platform across `FY2027E` to `FY2036E`:

1. **Modular 5-cluster portfolio builder (`Section 1`):** configures up to five regional clusters in Excel (or arbitrary `1..N` campuses in `tools/corporate_engine.py`), selecting Archetype `0` (exact 1:1 link to the active single-campus schedules) or Reference Archetypes `1..5`, Critical IT MW, staggered NTP start year (`FY27-FY34`), sponsor ownership percentage, Pre-NTP pipeline multiplier, and consolidation mode (`1` = `100%` Wholly-Owned, `2` = Consolidated VIE with Noncontrolling Interest, `3` = Unconsolidated Equity-Method JV + HoldCo management fees). Setting Slots `2-5` MW to `0` and HoldCo overhead to `$0` collapses identically to the single-campus model.
2. **HoldCo overhead, L/C treasury, convertible notes and NOLs (`Section 2`):** layers unallocated corporate executive G&A, multi-cluster orchestration R&D, stock-based compensation (`SBC`), a **HoldCo Revolving L/C Facility** substituting Standby L/Cs for trapped campus utility cash escrows, low-coupon HoldCo Convertible Senior Notes, and an **IRC Sec. 172 Federal NOL** pool (`80%` taxable-income offset cap + `ASC 740` Valuation Allowance toggle).
3. **5-stage megawatt funnel & consolidated financials (`Sections 3-5`):** tracks `Prospective -> Pre-NTP Queue -> Contracted Pre-Build -> Post-NTP Under Construction -> Active Managed / Consolidated IT MW` above Consolidated Corporate Revenue, Corporate Adjusted EBITDA, JV Equity Income, Net Income to Parent, Corporate FCFE, Platform Equity NPV (`@ Ke`), and a stacked-below combo chart.

## Appendix

**Appendix** displays the live `Appendix!B5` audit readout (`ALL CHECKS PASS`) and separates executive, deal-desk, and corporate views from **Pre-NTP & Queue Security** and the eight 40-quarter (`Q1'27` to `Q4'36`) and 10-year (`FY2027E` to `FY2036E`) schedules in `Tabs 9-17`. Use its question-indexed links or consult the [calculation schedules guide](workbook-schedules.md) and [calculation rules](model-methods.md) to trace pre-NTP entitlements, physical bottlenecks, S-curve CapEx, RPO/prepayment roll-forwards, ASC 842 leases, debt sculpting, three-statement cash flows, IRR waterfalls, and `Checks`.

## Items to estimate separately

The workbook leaves the following deal-specific items for separate legal, tax, or engineering schedules:

- **Multi-currency FX and cross-border taxes:** non-US value-added taxes (`VAT`/`GST`), import customs duties on server racks, cross-border withholding taxes, and currency hedging costs.
- **Counterparty credit loss and termination:** customer default probabilities, parent-guarantee caps, and distressed GPU remarketing haircuts inside committed RPO tenors.
- **Derivative accounting (`ASC 815`):** interest-rate swap, cap, or collar mark-to-market fair-value adjustments and power virtual PPA hedge accounting.
- **Multi-tier JV promote cascades:** multi-hurdle GP/LP catch-up and crystallization waterfalls beyond the modeled PropCo perpetual preferred tranche (`1.80x` MOIC floor), VIE NCI share, and unconsolidated JV management fees.
- **End-of-lease tenant hall restoration:** white-space demolition and dielectric fluid disposal obligations beyond initial brownfield environmental remediation AROs (`ASC 410-20`).
