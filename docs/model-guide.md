# Workbook guide

Find the inputs, results, and supporting calculations for your analysis.

[Download the workbook](../workbook/datacenter-neocloud-model.xlsx) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation methods](model-methods.md)

### Four operating models at a glance

`Inputs!C8` shows the operating mode for the selected deal. To change it, edit row 8 in that deal's source column.

| Operating mode | What the customer pays for | What the project owns | Main borrowing |
| --- | --- | --- | --- |
| 1. Self-Build Neocloud | Committed or spot chip-hours | Facility and GPU fleet | Property loan and GPU loan |
| 2. Leased-Colo Neocloud | Committed or spot chip-hours | GPU fleet in a leased hall | GPU loan |
| 3. Full-Stack Token Factory | API usage per million tokens | Facility and GPU fleet | Property loan and hardware financing |
| 4. Turnkey PropCo Landlord | Rent per kilowatt per month | Facility. The tenant owns the fleet. | Property loan |

### What drives returns

```text
                         Project and sponsor returns
  Site and power         Pre-NTP & Queue Security, Capacity & Power
  Unit margin            Chip & Cooling Specs, Unit Economics, Revenue & RPO, OpEx & Leases
  Funding and taxes      CapEx & D&A, Debt & Preferred, Three Statements, Valuation & Returns
  Portfolio ownership    Corporate Roll-Up
```

## Start Here

The workbook opens on **Start Here**. Its links take you from baseline review to case edits, checks, comparison, and export. **Trace the calculations** opens Appendix.

## Inputs

Use `C4` to select a deal and `C5` to select a stress. The names beside these cells tell you which source columns to edit. The pricing links show the exact editable cell at each destination. [Input names, units and ranges](input-reference.md)

Use **Sizing** to find the campus count and capacity by phase. Capacity is entered per data center. Set unused phases to zero. Use **Scenario drivers** to inspect the stress assumptions.

Use [Exit assumptions](input-reference.md#exit-assumptions), [Property loan sizing](input-reference.md#property-loan-sizing), and [IT tax depreciation eligibility](input-reference.md#it-tax-depreciation-eligibility) to review the terms that drive exit cash flow, property debt, and cash taxes.

## Summary

Use **Open reviews** above page 1 to inspect site and engineering actions. On page 1, follow the air review link to Checks and select **Air planning screen** for the emissions evidence. Use **Compare cases** or **Edit case** to continue. Each page shows the active deal and stress. **Custom assumptions** appears when the selected settings differ from the preset. See which edits count in the [Inputs reference](input-reference.md).

| Page | What to read |
| --- | --- |
| 1. Decision and returns | Project and sponsor returns, peak debt and its quarter, and any open reviews. Select peak debt to trace it to the lending schedule. |
| 2. Unit economics | Active pricing and costs use chip-hours, tokens, or rent. The landlord view shows property gross profit and its percentage of revenue. The table shows selected accelerators. The chart shows all nine. |
| 3. Funding and covenants | Ten-year sources and uses and the combined Years 3–6 debt service coverage ratio (DSCR). The chart shows annual ratios for context. A plus sign marks the years in the combined test. |
| 4. Assumptions and checks | The active inputs and check results, including exit, property debt, and equipment tax assumptions. |

The **Sponsor cash-flow bridge** links to equity contributions, interim distributions, and net exit proceeds in Valuation & Returns.

### Print the four-page report

The print area covers columns B through I. The on-screen navigation is outside the print area. Follow the [export steps](getting-started.md#5-export-summary).

## Unit Economics

**Active costs and price** opens the active case's unit cost and margin. Both show N/A when billable volume is zero. **Compare accelerators** compares all nine chips at the same campus utility power. **Token costs** compares serving cost and throughput across four workloads. **Rack fit** opens the hardware and hall limits.

The benchmark includes hardware depreciation, facility or colocation costs, power and water, site operations, and allocated loan interest. Each accelerator uses its own purchase cost and loan sizing. Property interest uses scheduled construction and amortization over the 40-quarter forecast. GPU interest uses the initial hardware loan over its contract. Corporate overhead, financing fees, capitalized construction interest, and later borrowings are outside the benchmark.

<a id="chip-and-cooling-specs"></a>

## Chip & Cooling Specs

The first two sections hold the accelerator and cooling catalogs. **Check active rack fit** shows power, wet rack weight, and floor load for each generation against the hall limits.

Use Checks to see the first affected quarter. It separates modeled upgrades from tenant cooling review, host slab review, and cooling that exceeds the supported design.

## Sensitivities

**Compare reference cases** opens the live case alongside a dated, fixed snapshot. The comparison shows sponsor equity IRR, sponsor capital, peak debt, and required DSCR. Changes use unrounded values. A difference between two percentages is shown in percentage points.

The five formula-driven grids are screening estimates. Read the note beneath each grid before applying the result to a deal.

- **Accelerator and workload** uses the Unit Economics benchmark costs at the active campus, cooling, and utilization settings.
- **Price and utilization** shows unit margin before corporate overhead. In token mode, the price axis follows the active token price.
- **Hardware life and GPU debt spread** includes fixed and variable corporate overhead. The spread changes GPU interest while property interest stays fixed.
- **Build cost and rent** shows stabilized yield on cost for a standalone landlord at the active staff and property costs.
- **Cooling and power** adjusts power and water, cooling and slab depreciation, and property interest on the incremental cost. Property leverage and GPU financing terms stay fixed.

<a id="corporate-roll-up"></a>

## Corporate Roll-Up

Compare managed and consolidated IT capacity in the opening row. Managed capacity includes the equity-method joint venture. Consolidated capacity follows the ownership setting.

Set the number of sites, capacity per site, and ownership for each cluster. Deal 0 links to the live single-campus case. Deals 1–5 use the inputs for that deal and the selected stress. For loan terms, open **Debt & Preferred**. Use the **Checks** link to trace the portfolio reconciliation.

## Appendix

Follow the questions from site planning to operations, financing, and checks. The index opens the dated collateral table, phase handoff, and quarter-end debt evidence directly. The [calculation schedules guide](workbook-schedules.md) explains the periods, rows, and check codes.

## Items to estimate separately

Estimate cross-border taxes and currency hedges, tenant defaults and hardware resale, derivative fair values, investor distribution waterfalls, and end-of-lease restoration for the specific deal.

<a id="desktop-verification-v031"></a>

Mac testing for v0.3.1 on December 4, 2026 covered case edits, checks, and four-page Letter printing in Excel 16.115.3 (16.115.26112915) and LibreOffice Calc 26.8.3.1 on macOS ARM64. Tested workbook SHA-256 `9a0e8318075f4abb639214ec0897494c798d51aec6a5f486f32f0f60faa7cd32`.


<a id="desktop-verification-v040"></a>

Validated on Mac in Excel 16.115.3. Case edits, recalculation, and four-page Letter printing passed for v0.4.0.
