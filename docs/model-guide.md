# Workbook guide

Use this guide with v0.6.0. For a first pass, [work through a leased site](getting-started.md). To investigate a number, start from the page or schedule below.

[Download the workbook](../workbook/datacenter-neocloud-model.xlsx) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation methods](model-methods.md)

## Start Here

Select **Review the baseline**. Note the deal and scenario on Summary before changing anything. Keep an original copy so you can tell which changes came from your assumptions.

## Inputs

Select **Deal Setup** on Inputs. Pick a deal in `C4` and a scenario in `C5`. You can also type their numbers. Use the edit link beside a term to reach the correct blue cell. Return with **Deal Setup**. The list changes with the operating model.

**Sample** means the value matches the original example. **Changed** means the value differs. Check both against your documents. The opening rate shows what the customer pays after the selected scenario adjustment. Use **Advanced terms** for assumptions outside this list.

### Four operating models at a glance

`Inputs!C8` shows the operating mode for the selected deal. To change it, edit row 8 in that deal's source column.

| Operating mode | What the customer pays for | What the project owns | Main borrowing |
| --- | --- | --- | --- |
| 1. Self-Build Neocloud | Committed or spot chip-hours | Facility and GPU fleet | Property loan and GPU loan |
| 2. Leased-Colo Neocloud | Committed or spot chip-hours | GPU fleet in a leased hall | GPU loan |
| 3. Full-Stack Token Factory | API usage per million tokens | Facility and GPU fleet | Property loan and hardware financing |
| 4. Turnkey PropCo Landlord | Rent per kilowatt per month | Facility. The tenant owns the fleet. | Property loan |

### What drives returns

| Start with | Check | Trace the result |
| --- | --- | --- |
| Size and timing | In **Sizing**, enter MW per data center for each phase. Set unused phases to zero. | [Service dates and power](workbook-schedules.md#capacity-and-power) |
| Revenue and cost | Check the unit for the selected mode. Review **Scenario drivers** after entering a price. | [Unit margin](#unit-economics) |
| Financing and tax | Choose the [loan basis](input-reference.md#property-loan-sizing), review [tax eligibility](input-reference.md#it-tax-depreciation-eligibility) and enter [sale costs](input-reference.md#exit-assumptions) once. | [Project and sponsor cash flows](workbook-schedules.md#valuation-and-returns) |
| Ownership | For a portfolio, confirm who funds each site and who receives the proceeds. | [Corporate Roll-Up](#corporate-roll-up) |

## Summary

Select **Review Summary** after each change. Check the deal and stress on each page. **Custom assumptions** marks edits to the active case. The [Inputs reference](input-reference.md) explains which edits trigger it. Check the covenant years separately, even when the caption says **Original preset**.

| Page | What to read |
| --- | --- |
| 1. Decision and returns | Project and sponsor returns, peak debt and its quarter, and any open reviews. Select the quarter in `B14` to see the property and GPU loan balances. |
| 2. Unit economics | Active pricing and costs use chip-hours, tokens, or rent. The landlord view shows property gross profit and its percentage of revenue. The table shows selected accelerators. The chart shows all nine. |
| 3. Funding and covenants | Compare the combined debt service coverage ratio (DSCR) with the quarterly low. A plus sign marks each year in the test. Select the required DSCR line in `B85` to see the calculation. |
| 4. Assumptions and checks | The active inputs and check results, including exit, property debt, and equipment tax assumptions. |

Project returns measure the investment before financing. The **Sponsor cash-flow bridge** shows what common shareholders put in, receive along the way and take home at sale. For an unavailable return, check **Return Solver Status** on **Valuation & Returns** and the customer advance on **Checks**.

### Follow up before sharing

1. Select **Open reviews**. A pass covers model integrity and required debt coverage. Read the separate debt yield, site and engineering items. Each [check code](workbook-schedules.md#checks) has a suggested next step.
2. Compare the lender's terms with the [selected covenant years](input-reference.md#covenant-years). The combined test can pass even if cash is tight in a particular quarter.
3. Select **Back to Summary**, then **Compare cases** to review the change or **Edit case** to revise the assumptions.

### Print the four-page report

Page 4 and Inputs round some costs. For exact annual staffing and property costs per MW, select the deal's source cells in rows 81 and 83 on Inputs (columns E through I). Read the values in the formula bar.

The print area covers columns B through I. The on-screen navigation is outside the print area. Follow the [export steps](getting-started.md#5-export-summary).

## Unit Economics

**Active costs and price** opens the active case's unit cost and margin. Both show N/A when billable volume is zero. **Compare accelerators** compares all nine chips at the same utility power. A design that needs more cooling leaves less power for computing. **Token costs** compares serving cost and throughput across four workloads. **Rack fit** opens the hardware and hall limits.

The benchmark includes hardware depreciation, facility or colocation costs, power and water, site operations, and allocated loan interest. Each accelerator uses its own purchase cost and loan sizing. Property interest uses scheduled construction and amortization over the 40-quarter forecast. GPU interest uses the initial hardware loan over its contract. Corporate overhead, financing fees, capitalized construction interest, and later borrowings are outside the benchmark.

<a id="chip-and-cooling-specs"></a>

## Chip & Cooling Specs

The first two sections hold the accelerator and cooling catalogs. **Check active rack fit** shows power, wet rack weight, and floor load for each generation against the hall limits.

Treat Tier 4 cooling performance as a planning assumption. Confirm the water temperature and site design with the equipment supplier. Use Checks to see the first affected quarter. It separates modeled upgrades from tenant cooling review, host slab review, and cooling that exceeds the supported design.

## Sensitivities

Select **Compare cases** on Summary or Inputs. Read across **Live scenario comparison** for the same deal and covenant years. The first table shows results. The second shows changes from Base. An IRR difference is in percentage points. If either result is unavailable, the change is also unavailable.

- **Base, Upside, Downside and Delay** use the shared scenario drivers on Inputs. Editing a driver affects all deals that use that scenario. Selecting a scenario changes the active report and portfolio.
- **Custom** uses its own assumptions in `F110:F116`. Start with the values in the Base column. A price multiplier of 0.90 cuts the price by 10%. A utilization change of −5% removes five percentage points. Custom stays on the comparison sheet. It does not change the active report. Reset or review these terms when switching deals.
- Select **Rank shocks** to see which change has the largest effect on equity IRR. Each test changes one Base assumption. Selling price falls 15%, utilization falls 10 percentage points, service starts two quarters later or power costs rise 10%. The [analyst study](analyst-skills.md) tests a wider range and estimates when returns or debt coverage fall below a target.
- **Historical snapshots** opens fixed examples dated December 3, 2026. Use `B66` to select one. Differences can include model changes and different contract terms. When coverage years differ, the DSCR change shows N/A.

The five formula-driven grids are screening estimates. Read the note beneath each grid before applying the result to a deal.

- **Accelerator and workload** uses the Unit Economics benchmark costs at the active campus, cooling, and utilization settings.
- **Price and utilization** shows unit margin before corporate overhead. In token mode, the price axis follows the active token price.
- **Hardware life and GPU debt spread** includes fixed and variable corporate overhead. The spread changes GPU interest while property interest stays fixed.
- **Build cost and rent** shows stabilized yield on cost for a standalone landlord at the active staff and property costs.
- **Cooling and power** adjusts power and water, cooling and slab depreciation, and property interest on the incremental cost. Property leverage and GPU financing terms stay fixed.

<a id="corporate-roll-up"></a>

## Corporate Roll-Up

Compare managed and consolidated IT capacity in the opening row. Managed capacity includes the equity-method joint venture. Consolidated capacity follows the ownership setting.

Set the site count, capacity per site, start year and ownership for each cluster. Deal 0 follows the active deal. Deals 1–5 use the selected deal's inputs. All use the active stress. The model recalculates each campus at its selected size. The 100 MW examples are for comparison.

Check column C for input issues. Resolve any flagged row before relying on the totals. Select **Results** for consolidated revenue in `D38` and parent equity NPV in `D59`. To see what the parent receives, go to **Trace equity cash flow** at `A214`. Check `D240` for unpaid claims.

[Portfolio inputs](input-reference.md#portfolio-inputs) · [Ownership, cash flow and sale proceeds](model-methods.md#multi-campus-corporate-consolidation-and-federal-nol-shield)

## Appendix

Follow the questions from site planning to operations, financing, and checks. The index opens the dated collateral table, phase handoff, and quarter-end debt evidence directly. The [calculation schedules guide](workbook-schedules.md) explains the periods, rows, and check codes.

## Items to estimate separately

Estimate cross-border taxes and currency hedges, tenant defaults and hardware resale, derivative fair values, investor distribution waterfalls, and end-of-lease restoration for the specific deal.

<a id="desktop-verification-v031"></a>
<a id="desktop-verification-v040"></a>
<a id="desktop-verification-v050"></a>

Validated on Mac. Excel 16.118 recalculated the cases and printed the four-page Summary. LibreOffice Calc 26.8.3.1 also matched the tested calculations.
