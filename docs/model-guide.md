# Workbook guide

The workbook is organized across 17 tabs from left to right. Set your assumptions on **Inputs**, review the four-page summary on **Summary**, compare chips, sensitivities, and multi-site portfolios on Tabs `4-7`, and inspect the 40-quarter financial schedules to the right of **Appendix**.

- **Blue numbers** identify editable inputs and catalog assumptions. On the rebuilt Inputs sheet, shading highlights the selected deal and scenario sources. The **Active value** column is read-only.
- **Black font:** same-sheet formulas.
- **Dark green font:** cross-sheet formula links pulling from upstream tabs.

**[Download the Excel workbook (.xlsx)](https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-neocloud-model.xlsx)** · [5-minute walkthrough](getting-started.md) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation methods](model-methods.md) · [All documentation](README.md)

The workbook shows model integrity, required DSCR, and the debt-yield advisory separately on Summary and Appendix. The underlying results are on **Checks**.

### Four operating models at a glance

Use `Inputs!C4` to select a reference deal. The protected `C8` cell displays its operating mode. To customize a copy, change the blue mode input in that deal's column in `E8:I8`.

| Operating mode (`Inputs!C8`) | Customer & contract | Unit sold | Assets owned | Main cost base | Debt stack |
| --- | --- | --- | --- | --- | --- |
| **`1: Self-Build Neocloud`** | AI labs & enterprises (`1-6 yr` [take-or-pay](glossary.md#take-or-pay) + spot) | `$/Chip-hr` | Land, shell, [MEP](glossary.md#mep) + GPU fleet | Metered power, facility & GPU [D&A](glossary.md#da) | [PropCo](glossary.md#propco) loan + Preferred + GPU [DDTL](glossary.md#ddtl) |
| **`2: Leased-Colo Neocloud`** | AI labs & enterprises (`1-6 yr` take-or-pay + spot) | `$/Chip-hr` | GPU fleet only (leases turnkey hall) | [ASC 842](glossary.md#asc-842) colo rent, power, GPU D&A | GPU DDTL + customer prepays |
| **`3: Full-Stack Token Factory`** | API developers & enterprise apps (usage + [SLA](glossary.md#sla) tiers) | `$/1M` API tokens | Land, shell, MEP + GPU fleet | Inference power, SRE/R&D, facility & GPU D&A | PropCo loan + Preferred + GPU hardware financing |
| **`4: Turnkey PropCo Landlord`** | Hyperscaler or neocloud tenant (`10-20 yr` [NNN](glossary.md#nnn) lease) | `$/kW-mo` IT power | Land, shell, MEP (tenant owns GPUs) | Shell & MEP D&A (power passed through) | PropCo senior loan + Preferred |

### Four return drivers (how the 17 tabs connect)

Each tab feeds one of four main drivers behind project and sponsor equity returns:

```text
Sponsor Equity IRR & NPV (Summary, Valuation & Returns)
  ├── 1. Site & Power Gate    -> Can we energize on time?        (Pre-NTP & Queue Security, Capacity & Power)
  ├── 2. Unit Margin          -> What does 1 MW or 1 chip earn?  (Chip & Cooling Specs, Unit Economics, Revenue & RPO, OpEx & Leases)
  ├── 3. Capital & Tax Shield -> How is build cost financed?     (CapEx & D&A, Debt & Preferred, Three Statements, Sensitivities)
  └── 4. Platform Scale       -> How do campuses consolidate?    (Corporate Roll-Up, Checks)
```

## Start Here

**Start Here** opens first when you launch the file, gives a quick orientation to the workbook, and links directly to the main input, summary, and schedule tabs. All 17 sheets use passwordless protection so formula cells cannot be overwritten by accident while blue input cells stay unlocked. Every formula remains visible in the formula bar, and **Review -> Unprotect Sheet** unlocks any tab without a password in your local copy.

## Inputs

**Inputs** holds every operating, hardware, schedule, and financing assumption across the 40-quarter horizon (`Q1'27` to `Q4'36`), scaling cleanly from a single variable-size data center to `1` to `N` modular data centers.

- **Deal selector (`C4`):** chooses `1` through `5` across five reference case columns (`Cols E:I`) and copies that column into **Column C (`Active Value`)**.
- **Modular scale (`Section 2`):** sets `1` to `N` modular data centers (`Row 22`) and variable Phase `1-3` Critical IT megawatts per data center (`Rows 23-27`; set unused phases to `0` for single-hall sites).
- **Global stress overlay (`C5`):** layers `1: Base Case`, `2: Upside Case`, `3: Downside Case`, or `4: 6-Mo Energization Delay` across pricing, utilization, CapEx, [RFS](glossary.md#rfs) timing, power rates, and debt spreads.
- **Cross-case marker (`Col D`):** shows whether each row is `SHARED` or `VARIES` across the five preloaded cases. The rebuilt workbook shows the selected deal and scenario names next to `C4` and `C5`. It also identifies the source columns to edit.
- **Where to begin:** test the [key assumptions](input-reference.md#key-assumptions-start-here) before adjusting detailed working-capital or overhead rows.

## Summary

**Summary** brings project returns, unit margins, debt coverage, and active model settings together on four printable portrait pages (`Cols B:I`, with non-printing jump links in `Col K`).

| Page | Question answered | Key metrics |
| --- | --- | --- |
| 1. Decision and returns | How does this case perform, and what needs review? | Project and equity [IRR](glossary.md#irr), case pricing, and separate integrity and lender results. |
| 2. Unit economics | What drives margin for the active operating mode? | Chip-hour cost and rate, token cost and price, or landlord rent. The accelerator comparison uses the active assumptions as a reference. |
| 3. Funding and covenants | How much capital is needed, and where is coverage tight? | Sources and uses, required [DSCR](glossary.md#dscr) over Years 3–6, and the separate Year 3 Q4 [debt-yield advisory](glossary.md#debt-yield). |
| 4. Assumptions and checks | Which inputs produced these numbers? | Active capacity, schedule, hardware, pricing and debt settings, followed by the full audit context and verdict. |

These page headings describe the rebuilt repository workbook. Each page shows its deal and scenario. The rebuilt workbook and tagged PDF use the same annual revenue and EBITDA, reference accelerator costs and rates, and annual DSCR with the active floor. Asterisks mark years without material debt service. Open **Checks** for the underlying calculations and verdicts in either workbook.

### Print the four-page report

Check the active case (`Inputs!C4`), stress scenario (`Inputs!C5`), and Page 1 status banner first. If it shows a host lease gap, open `CHK-14` on **Checks** and review the committed compute term and colocation lease term on **Inputs**. Select **Summary** alone and choose **File -> Print -> Active Sheets** in portrait. Confirm four pages in Print Preview. The print area excludes the navigation in column K. Export a PDF before editing inputs so you can compare scenarios side by side. [Tested paper sizes and app builds](development/desktop-verification.md)

## Unit Economics

On the rebuilt workbook, **Active costs and price** opens the selected case. **Compare accelerators** and **Token costs** open the two comparison views. Return to **Summary** or open **Rack fit** from the same controls.

**Unit Economics** places all nine accelerators on the active campus utility power envelope (`MAX(1, Total Planned Campus MW)`) so you can compare hourly cluster costs, deployed chip counts, and token serving floors at your exact project scale.

- **Cross-SKU table (`Section 1`):** scales all 9 [SKUs](glossary.md#sku) to the active campus utility power envelope, converting [PUE](glossary.md#pue), rack `kW`, [OCP ORW](glossary.md#ocp-orw) rack width, [CDU](glossary.md#cdu) slots, and [BOM](glossary.md#bom) into billable chips, CapEx, `$/Chip-hr` TCO, `M Tok/s`, and `$/1M` token cost.
- **Active chip cost bridge (`Section 2`):** breaks out hourly cost (`C18:C23`), net unit margin (`C24:C26`), campus **[Joules / Token](glossary.md#joules-per-token)** (`C28`), electricity cost per 1M tokens (`C29`), and spot breakeven utilization (`C33`).
- **SLA speed matrix (`Section 3`):** compares token throughput and `$/1M` token cost across all `9 SKUs x 4 SLAs` above two native Excel charts.

<a id="chip-and-cooling-specs"></a>

## Chip & Cooling Specs

**Chip & Cooling Specs** stores the hardware and cooling catalogs and checks whether your chosen data hall can support target rack power and floor weight without physical upgrades.

- **Accelerator catalog (`Section 1`, SKUs `1-9`):** chips per rack, rack `kW`, [HBM](glossary.md#hbm) capacity, [FP8](glossary.md#bf16-fp8)/[FP4](glossary.md#fp4) compute, liquid heat share, max coolant inlet temperature, wet rack weight, BOM, rental rates, and four SLA speed curves.
- **Cooling tiers (`Section 2`, Tiers `1-4`):** Tier A Air (`<=50 kW`), Tier B Air + [L2A Sidecar](glossary.md#l2a) (`<=145 kW`, `+35%` rack slots), Tier C Chiller [DLC](glossary.md#dlc) (`<=260 kW`), and Tier D Warm-Water Chillerless DLC ([ASHRAE W45](glossary.md#ashrae-w45), `<=300 kW`).
- **Physical resolver (`Section 3`):** applies the `43 C` warm-water inlet gate and sizes Year-6 repowering upgrades. `CHK-08` identifies modeled cooling adjustments and flags tenant cooling review for landlord models. `CHK-09` identifies modeled reinforcement and flags host slab review for leased halls. Checks names the affected generation and first affected quarter.

## Sensitivities

Use the links above the five tests and read the note below each grid for the assumptions held fixed. In token mode, the rental-rate axis indexes the active token price. The adjacent revenue column is in millions of dollars per megawatt-year.

**Sensitivities** shows how margins, unit costs, and yields move across five live formula-driven 2D matrices (plus a margin chart stacked below):

1. **Chip Architecture (`9 SKUs`) x Workload SLA (`4 Profiles`)** -> All-In Serving Cost (`$/1M Blended Tokens`).
2. **Committed Rental Rate (`$/Chip-hr`) x Fleet Utilization (`%`)** -> Burdened Unit Operating Margin (`%`).
3. **GPU GAAP Useful Life (`4 / 5 / 6 yrs`) x Debt Credit Spread (`bps`)** -> Burdened Pre-Tax Margin (`%`).
4. **Turnkey Build Cost (`$M/MW`) x Base NNN Lease Rate (`$/kW-mo`)** -> Stabilized [Site NOI](glossary.md#site-noi) [Yield on Cost](glossary.md#yoc) (`%`).
5. **Facility Cooling Tier (`1-4`) x Blended Power Price (`$/MWh`)** -> Active Chip All-In `$/Chip-hr` TCO.

<a id="corporate-roll-up"></a>

## Corporate Roll-Up

The opening row shows managed and consolidated critical IT capacity for the same forecast year. **Checks** takes you to the portfolio check covering capacity stages, letter-of-credit limits and the tax loss balance.

**Corporate Roll-Up** scales `1` to `N` variable-size data centers across regional clusters (`Wholly-Owned`, consolidated [VIEs](glossary.md#asc-810-vie), and off-balance-sheet [Equity-Method JVs](glossary.md#asc-323)), then layers on parent [HoldCo](glossary.md#holdco) L/Cs, convertible notes, and tax loss carryforwards.

Deal 0 links to the active deal's detailed debt schedule. Reference Deals 1–5 use normalized portfolio estimates, including a modeled four-year GPU debt term. Use **Debt & Preferred** for the detailed contract maturity.

- **Modular cluster & data center builder (`Section 1`):** configures regional clusters by archetype (`0` = live single-campus link; `1..5` = Deals `1..5`), `1` to `N` data centers (`Col E`), and variable megawatts per data center (`Col F`). Each row also sets the [NTP](glossary.md#ntp) start year (`FY27-FY34`) and ownership mode (`1` = Wholly-Owned, `2` = Consolidated VIE with [NCI](glossary.md#nci), `3` = Equity-Method JV), and unused rows can be disabled (`Enabled = 0`) to collapse to a single site.
- **Parent overhead, L/Cs, converts and NOLs (`Section 2`):** models corporate G&A, shared R&D, [SBC](glossary.md#sbc), a Revolving [Standby L/C](glossary.md#standby-lc) line that replaces site cash escrows, [Convertible Notes](glossary.md#convertible-notes), and the [IRC Sec. 172](glossary.md#irc-172) `80%` Federal [NOL](glossary.md#nol) cap.
- **Power pipeline and corporate cash flows (`Sections 3-5`):** tracks the 5-stage megawatt funnel above Consolidated Revenue, Adjusted EBITDA, Net Income to Parent, Corporate [FCFE](glossary.md#fcfe), and Platform Equity NPV (`@ Ke`).

## Appendix

**Appendix** shows model integrity, engineering adjustments, DSCR and the debt-yield advisory in its banner. It links to the detailed schedules and **Checks**. See the [calculation schedules guide](workbook-schedules.md) for row details and check diagnostics.

## Items to estimate separately

The following project-specific legal, tax, and treasury items are left outside the standard workbook:

- **Cross-border FX and indirect taxes:** non-U.S. [VAT / GST](glossary.md#vat-gst), server import tariffs, withholding taxes, and [FX](glossary.md#fx) hedges.
- **Tenant default and hardware remarketing:** mid-contract customer insolvency, parent-guarantee caps, and distressed GPU re-leasing discounts.
- **Derivative mark-to-market (`ASC 815`):** fair-value accounting on interest-rate swaps, caps, collars, and virtual power purchase agreements.
- **Multi-tier GP/LP promote waterfalls:** tiered [GP / LP](glossary.md#gp-lp) IRR catch-ups beyond the modeled `1.80x` preferred floor, VIE NCI share, and JV management fees.
- **End-of-lease hall restoration:** white-space strip-out and coolant disposal beyond initial brownfield cleanup [AROs](glossary.md#aro).
