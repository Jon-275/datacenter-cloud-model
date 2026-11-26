# Workbook guide

Follow the 17 tabs from left to right. Enter assumptions on **Inputs**, read the four-page [Investment Committee](glossary.md#ic) decision packet on **Summary**, compare chips, sensitivities, and multi-campus portfolios on Tabs `4-7`, and trace 40-quarter schedules to the right of **Appendix**.

- **Blue font on light blue fill:** editable inputs and catalog values.
- **Black font:** same-sheet formulas.
- **Dark green font:** cross-sheet formula links pulling from upstream tabs.

[Try the synthetic 100 MW example](getting-started.md) · [Input reference](input-reference.md) · [Glossary](glossary.md) · [Calculation rules](model-methods.md) · [All documentation](README.md)

### Four operating models at a glance

Switching `Inputs!C8` (`1` to `4`) rewires assets, revenue contracts, operating costs, and debt tranches around four business models:

| Operating mode (`Inputs!C8`) | Customer & contract | Unit sold | Assets owned | Main cost base | Debt stack |
| --- | --- | --- | --- | --- | --- |
| **`1: Self-Build Neocloud`** | AI labs & enterprises (`1-6 yr` [take-or-pay](glossary.md#take-or-pay) + spot) | `$/Chip-hr` | Land, shell, [MEP](glossary.md#mep) + GPU fleet | Metered power, facility & GPU [D&A](glossary.md#da) | [PropCo](glossary.md#propco) loan + Preferred + GPU [DDTL](glossary.md#ddtl) |
| **`2: Leased-Colo Neocloud`** | AI labs & enterprises (`1-6 yr` take-or-pay + spot) | `$/Chip-hr` | GPU fleet only (leases turnkey hall) | [ASC 842](glossary.md#asc-842) colo rent, power, GPU D&A | GPU DDTL + customer prepays |
| **`3: Full-Stack Token Factory`** | API developers & enterprise apps (usage + [SLA](glossary.md#sla) tiers) | `$/1M` API tokens | Land, shell, MEP + GPU fleet | Inference power, SRE/R&D, facility & GPU D&A | PropCo loan + Preferred + GPU DDTL |
| **`4: Turnkey PropCo Landlord`** | Hyperscaler or neocloud tenant (`10-20 yr` [NNN](glossary.md#nnn) lease) | `$/kW-mo` IT power | Land, shell, MEP (tenant owns GPUs) | Shell & MEP D&A (power passed through) | PropCo senior loan + Preferred |

### Four return drivers (how the 17 tabs connect)

Every tab maps to one of four non-overlapping branches driving project and equity returns:

```text
Sponsor Equity IRR & NPV (Summary, Valuation & Returns)
  ├── 1. Site & Power Gate    -> Can we energize on time?        (Pre-NTP & Queue Security, Capacity & Power)
  ├── 2. Unit Margin          -> What does 1 MW or 1 chip earn?  (Chip & Cooling Specs, Unit Economics, Revenue & RPO, OpEx & Leases)
  ├── 3. Capital & Tax Shield -> How is build cost financed?     (CapEx & D&A, Debt & Preferred, Three Statements, Sensitivities)
  └── 4. Platform Scale       -> How do campuses consolidate?    (Corporate Roll-Up, Checks)
```

## Start Here

**Decision supported:** Set up a safe private copy before changing assumptions, and jump straight to the right entry tab.

**Start Here** opens first when you launch the workbook. All 17 sheets use passwordless protection so formula cells cannot be overwritten by mistake while blue input cells remain unlocked. Every formula stays visible in the formula bar, and **Review -> Unprotect Sheet** unlocks any sheet with no password in private copies.

## Inputs

**Decision supported:** Choose which business model, chip generation, schedule, and financing structure to underwrite across 40 quarters (`Q1'27` to `Q4'36`).

- **Deal selector (`C4`):** picks `1` through `5` across five reference deal columns (`Cols E:I`) and copies that deal into **Column C (`Active Value`)**.
- **Global stress overlay (`C5`):** applies `1: Base Case`, `2: Upside Case`, `3: Downside Case`, or `4: 6-Mo Energization Delay` across pricing, utilization, CapEx, [RFS](glossary.md#rfs) timing, power rates, and spreads.
- **Cross-deal comparison (`Col D`):** marks whether each row is `SHARED` or `VARIES` across the five preloaded deals.
- **Action:** Start with the [Top-10 high-impact inputs](input-reference.md#top-10-high-impact-assumptions-start-here) before editing detailed rows.

## Summary

**Decision supported:** Approve, re-price, or restructure a 100 MW campus deal from a four-page portrait report (`Cols B:I`, with non-printing jump links in `Col K`).

| Page | Core question answered | Key signals to check |
| --- | --- | --- |
| 1. Verdict & returns | Does the deal clear return hurdles? | Gate banner (`Summary!B5`), Unlevered & Levered [IRR](glossary.md#irr), [NPV](glossary.md#npv), [MOIC](glossary.md#moic), payback, unit [TCO](glossary.md#tco), 10-yr cash chart. |
| 2. Unit margin bridge | Do contracted rates beat full hardware-burdened cost? | `$/Chip-hr` TCO stack, `$/1M` token margin, GAAP vs. [Burdened Compute GM](glossary.md#burdened-gm), breakeven utilization, 9-chip table. |
| 3. Capital & covenants | Does cash flow cover debt service with headroom? | Balanced 10-yr Sources & Uses (`$M`), peak debt, [DSCR](glossary.md#dscr), [Debt Yield](glossary.md#debt-yield), [RPO](glossary.md#rpo)-to-DDTL coverage. |
| 4. Decisions record | Which exact assumptions produced this report? | Two-column ledger of active capacity, RFS dates, chip/cooling, pricing, debt, tax, and `Summary!B148` (`ALL CHECKS PASS`). |

### Print the four-page report

Confirm the active deal (`Inputs!C4`), stress case (`Inputs!C5`), and Page 1 status banner first. Select **Summary** alone and choose **File -> Print -> Active Sheets**. Fixed page breaks keep all four portrait `Letter` (`A4`-compatible) pages aligned while excluding `Col K`. Save a PDF before changing inputs so you can compare deals side by side.

## Unit Economics

**Decision supported:** Pick the lowest-cost accelerator for a 100 MW power budget and set minimum profitable `$/Chip-hr` or `$/1M` token prices.

- **100 MW chip comparison (`Section 1`):** puts all 9 [SKUs](glossary.md#sku) on one **100 MW provisioned utility power** budget, translating [PUE](glossary.md#pue), rack `kW`, [OCP ORW](glossary.md#ocp-orw) width, [CDU](glossary.md#cdu) slots, and [BOM](glossary.md#bom) into billable chips, CapEx, `$/Chip-hr` TCO, `M Tok/s`, and `$/1M` token cost.
- **Deal-desk bridge (`Section 2`):** splits hourly cost (`C18:C23`), net margin (`C24:C26`), campus **[Joules / Token](glossary.md#joules-per-token)** (`C28`), power cost per 1M tokens (`C29`), and spot breakeven utilization (`C33`).
- **SLA speed matrix (`Section 3`):** compares throughput and `$/1M` token cost across all `9 SKUs x 4 SLAs` above two native charts.

<a id="chip-and-cooling-specs"></a>

## Chip & Cooling Specs

**Decision supported:** Verify whether a data hall's cooling loop and concrete slab can host target GPU racks without costly retrofits.

- **Accelerator catalog (`Section 1`, SKUs `1-9`):** chips per rack, rack `kW`, [HBM](glossary.md#hbm) memory, [FP8](glossary.md#bf16-fp8)/[FP4](glossary.md#fp4) compute, liquid heat share, max coolant temperature, wet rack weight, BOM, rental rates, and four SLA speed curves.
- **Cooling tiers (`Section 2`, Tiers `1-4`):** Tier A Air (`<=50 kW`), Tier B Air + [L2A Sidecar](glossary.md#l2a) (`<=145 kW`, `+35%` slots), Tier C Chiller [DLC](glossary.md#dlc) (`<=260 kW`), and Tier D Warm-Water Chillerless DLC ([ASHRAE W45](glossary.md#ashrae-w45), `<=300 kW`).
- **Active resolver (`Section 3`):** enforces the `43 C` warm-water gate, triggers `AUTO-RETROFIT` (`CHK-08`) or `SLAB-UPGRADED` (`CHK-09`) CapEx when racks exceed hall limits, and sizes Year-6 repowering upgrades.

## Sensitivities

**Decision supported:** Locate pricing, utilization, build-cost, and power-tariff breakevens across five live formula-driven 2D matrices (plus a margin curve chart below):

1. **Chip Architecture (`9 SKUs`) x Workload SLA (`4 Profiles`)** -> All-In Serving Cost (`$/1M Blended Tokens`).
2. **Committed Rental Rate (`$/Chip-hr`) x Fleet Utilization (`%`)** -> Burdened Unit Operating Margin (`%`).
3. **GPU GAAP Useful Life (`4 / 5 / 6 yrs`) x Debt Credit Spread (`bps`)** -> Burdened Pre-Tax Margin (`%`).
4. **Turnkey Build Cost (`$M/MW`) x Base NNN Lease Rate (`$/kW-mo`)** -> Stabilized [Site NOI](glossary.md#site-noi) [Yield on Cost](glossary.md#yoc) (`%`).
5. **Facility Cooling Tier (`1-4`) x Blended Power Price (`$/MWh`)** -> Active Chip All-In `$/Chip-hr` TCO.

<a id="corporate-roll-up"></a>

## Corporate Roll-Up

**Decision supported:** Structure a multi-campus platform across wholly-owned sites, consolidated [VIEs](glossary.md#asc-810-vie), and off-balance-sheet [Equity-Method JVs](glossary.md#asc-323) while optimizing parent [HoldCo](glossary.md#holdco) L/Cs and tax shields.

- **5-campus portfolio builder (`Section 1`):** configures up to five regional clusters by reference deal (`0` = live single-campus link; `1..5` = Deals `1..5`), Critical IT MW, [NTP](glossary.md#ntp) year (`FY27-FY34`), and sponsor stake. Each slot picks `1` = Wholly-Owned, `2` = Consolidated VIE with [NCI](glossary.md#nci), or `3` = Equity-Method JV plus HoldCo fees.
- **HoldCo overhead, L/C line, converts and NOLs (`Section 2`):** layers executive G&A, shared R&D, [SBC](glossary.md#sbc), a Revolving [Standby L/C](glossary.md#standby-lc) line unlocking campus cash escrows, [Convertible Notes](glossary.md#convertible-notes), and the [IRC Sec. 172](glossary.md#irc-172) `80%` Federal [NOL](glossary.md#nol) shield.
- **Megawatt funnel and corporate returns (`Sections 3-5`):** tracks the 5-stage power runway above Consolidated Revenue, Adjusted EBITDA, Net Income to Parent, Corporate [FCFE](glossary.md#fcfe), and Platform Equity NPV (`@ Ke`).

## Appendix

**Decision supported:** Route directly to the right 40-quarter schedule (`Tabs 9-16`) or audit flag (`Tab 17`) when verifying numbers behind **Summary**.

**Appendix** shows the live `Appendix!B5` check banner (`ALL CHECKS PASS`) and indexes **Pre-NTP & Queue Security** plus the eight financial schedules by underwriting question. See the [calculation schedules guide](workbook-schedules.md) for row-group details and check fixes.

## Items to estimate separately

Model these deal-specific legal, tax, and treasury items outside the workbook when needed:

- **Cross-border FX and indirect taxes:** non-U.S. [VAT / GST](glossary.md#vat-gst), server import tariffs, withholding taxes, and [FX](glossary.md#fx) hedges.
- **Tenant credit default and remarketing:** mid-contract customer insolvency, parent-guarantee caps, and distressed GPU re-leasing haircuts.
- **Derivative mark-to-market (`ASC 815`):** fair-value swings on interest-rate swaps, caps, collars, and virtual power hedges.
- **Multi-tier GP/LP promote waterfalls:** tiered [GP / LP](glossary.md#gp-lp) IRR catch-ups beyond the modeled `1.80x` preferred floor, VIE NCI share, and JV fees.
- **End-of-lease hall restoration:** white-space strip-out and coolant disposal beyond initial brownfield cleanup [AROs](glossary.md#aro).
