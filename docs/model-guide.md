# Workbook guide

For your first review, follow the [leased site walkthrough](getting-started.md). For your own deal, start with the signed terms, equipment quotes, utility tariff and proposed loan agreement. Keep a record of the source and date for each figure.

[Download the workbook](../workbook/datacenter-neocloud-model.xlsx) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation methods](model-methods.md)

## Start Here

Save a working copy in desktop Excel. Select **Review the baseline** and note the deal, scenario, sponsor equity and peak debt on **Summary**. These figures give you a starting point for checking edits.

The five numbered links take you through a single investment. For several sites, select **Review a portfolio**. To investigate a figure, select **Trace the calculations**.

## Inputs

1. Choose the closest sample deal in `C4`. Select **Base** in `C5` so you can check your terms before testing a downside.
2. Enter the terms in the highlighted deal column, E through I. The **Show** filter in `D6` starts with **Key** and **Section**. Choose **Select All** for advanced and technical inputs. The forecast covers 2027 through 2036.
3. Select **Deal Setup** in `A1`. Check the unit for each term. **Edit deal** links to the original cell. For a private working copy, enter the site name or location in the matching column of `E178:I178`.
4. Compare **Quote**, **× stress** and **Effective** on row 154. **Edit stress** changes the selected scenario for every deal. A zero chip-hour override uses the catalog rate. If the sheet says **Check**, correct the missing or invalid term before relying on the result.

### Check the evidence

On **Deal Setup**, compare **Changed** in column D with **Open** or **Confirmed** in F. Editing a quote changes the forecast. Confirming it records your review. Use the link in column G to [record the source](input-reference.md#check-the-source).

Check the open count in `C176` before switching scenarios. A contract recorded for Base leaves an estimated Downside term open. A zero catalog override stays open too.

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

Select **Review Summary**. Confirm the deal and scenario at the top of each page. **Custom assumptions** tells you that an active input differs from the sample. This label is separate from the **Custom** column on [Sensitivities](#sensitivities). Check the [covenant years](input-reference.md#covenant-years) even when the report says **Original preset**.

| Page | What to read |
| --- | --- |
| 1. Decision and returns | Read the active case first. Select `B14` for the loan balances. Compare Base in D and Downside in F for the same offer. Column H shows Downside less Base before rounding. Select a measure to see its calculation. |
| 2. Unit economics | Active pricing and costs use chip-hours, tokens, or rent. The landlord view shows property gross profit and its percentage of revenue. Check the primary accelerator and the operating forecast. The chart compares all nine accelerators. |
| 3. Funding and covenants | Compare the combined debt service coverage ratio (DSCR) with the quarterly low. A plus sign marks each year in the test. Select the required DSCR line in `B85` to see the calculation. |
| 4. Assumptions and checks | Check how many key terms still need evidence. Review the active inputs, exit costs, property debt and equipment tax assumptions. |

Project [IRR](glossary.md#irr) measures the return before financing. Sponsor equity IRR reflects when owners contribute cash and when they get it back. Read the **Sponsor cash-flow bridge** to see how much depends on selling the business. If a return is missing, check **Checks** for input errors and excess customer advances, then read **Return Solver Status** on **Valuation & Returns**.

### Follow up before sharing

1. Select **Open reviews**, then **Due diligence**. Resolve each **Stop** item. For each **Review** item, note the owner, what they need to confirm and how it could change the forecast. The [check codes](workbook-schedules.md#checks) explain each test.
2. Read the debt yield and site reviews even when the model and coverage checks pass. Compare combined coverage with the weakest quarter. A tight quarter can fall below the lender's minimum while the combined test still passes.
3. Select **Back to Summary**. Use **Edit case** to revise the assumptions or **Compare cases** to test them.

### Print the four-page report

Page 4 and Inputs round some costs. For exact annual staffing and property costs per MW, select the deal's source cells in rows 81 and 83 on Inputs (columns E through I). Read the values in the formula bar.

The print area covers columns B through I. The on-screen navigation is outside the print area. Follow the [export steps](getting-started.md#5-export-summary).

## Unit Economics

Select **Active costs and price** to compare selling price with cost per chip-hour or per million tokens. Check the unit first. Cost and margin show N/A when there is no billable volume. For a landlord, review property gross profit on **Summary**.

Use **Compare accelerators** to compare nine chips at the same utility power. A design that needs more cooling leaves less power for computing. **Token costs** shows cost and throughput across four workloads. Select **Rack fit** to see the equipment and hall limits.

The benchmark includes hardware depreciation, facility or colocation costs, power and water, site operations, and allocated loan interest. Each accelerator uses its own purchase cost and loan sizing. Property interest uses scheduled construction and amortization over the 40-quarter forecast. GPU interest uses the initial hardware loan over its contract. Corporate overhead, financing fees, capitalized construction interest, and later borrowings are outside the benchmark.

<a id="chip-and-cooling-specs"></a>

## Chip & Cooling Specs

The first two sections hold the accelerator and cooling catalogs. **Check active rack fit** shows power, wet rack weight, and floor load for each generation against the hall limits.

Treat Tier 4 cooling performance as a planning assumption. Confirm the water temperature and site design with the equipment supplier. Use Checks to see the first affected quarter. It separates modeled upgrades from tenant cooling review, host slab review, and cooling that exceeds the supported design.

## Sensitivities

Select **Compare cases** on Summary or Inputs. **Live scenario comparison** holds the deal and covenant years constant. Read rows 94–100 for returns, funding and debt coverage. The next table shows changes from Base. IRR differences use percentage points. If either result is unavailable, so is the difference.

### Compare the same deal under different conditions

**Base**, **Upside**, **Downside** and **Delay** use the [shared scenario drivers](input-reference.md#scenario-drivers-shared-across-all-deals). Choosing one in `Inputs!C5` changes both Summary and the portfolio. The website's Explorer compares five sample deals in Base. It cannot read your working copy.

### Test one change

Use **Custom** in `F110:F116`. Copy the numbers from the Base column as values, then change one entry. For a 10% price cut, enter `0.90` in `F110`. Compare sponsor equity IRR in `F94` with `B94`. For a separate utilization test, restore the Base price multiplier before entering `-5%` in `F111`. This reduces utilization by five percentage points.

Custom stays on this sheet. Check those seven inputs again when you switch deals. To print a case, select one of the four standard scenarios on Inputs.

### Find the biggest risks

Select **Rank shocks**. In `B121`, choose **Equity IRR**, **Equity** or **Coverage**. The largest absolute change comes first. The top two available shocks appear on Summary. Each row changes one Base assumption. The tests cut price by 15%, cut utilization by 10 percentage points, delay service by two quarters or raise power costs by 10%. Compare signed changes in percentage points, millions of dollars or multiples of debt service.

**Historical snapshots** contains fixed examples. Select one in `B66`. Check the contract terms before comparing results. If the coverage years differ, the DSCR change shows N/A.

### Test a break-even limit

Select **Break-even** in `C120`. The trials start from live Base and leave the active report unchanged.

1. In `B144`, choose **Price**, **Power**, **Delay** or **Utilization**. Check the unit in `B145`, step in `D145` and status in `F145`.
2. Enter your sponsor IRR target in `D144`. The sample uses 20%. Enter a common equity limit in millions of dollars in `F144`. Zero uses Base equity.
3. Read rows 149–151 separately for sponsor return, combined lender coverage and funding. Compare **Pass input** with **Fail input** and check the results alongside them. Use the [tested interval](glossary.md#break-even) when negotiating.
4. Review the nine trials in `A155:G163`. **All pass** or **None pass** describes only this range. **Nonmonotone** means the results change direction. If a result is missing, check the Base terms and covenant years. A landlord has no utilization test.

For a delay, `B152` gives the first additional quarter over the funding limit. Zero means Base already exceeds it. For power, `B153` gives the first tested tariff that misses a return or coverage target. Check `C153` for which test failed. See [how each trial works](model-methods.md#break-even-trials).

### Read the sensitivity tables

The five formula-driven grids are screening estimates. Read the note beneath each grid before applying the result to a deal.

- **Accelerator and workload** uses the Unit Economics benchmark costs at the active campus, cooling, and utilization settings.
- **Price and utilization** shows unit margin before corporate overhead. In token mode, the price axis follows the active token price.
- **Hardware life and GPU debt spread** includes fixed and variable corporate overhead. The spread changes GPU interest while property interest stays fixed.
- **Build cost and rent** shows stabilized yield on cost for a standalone landlord at the active staff and property costs.
- **Cooling and power** adjusts power and water, cooling and slab depreciation, and property interest on the incremental cost. Property leverage and GPU financing terms stay fixed.

<a id="corporate-roll-up"></a>

## Corporate Roll-Up

Check `E2` first. If it says **Check slot inputs** or **Portfolio: FAIL**, fix the flagged sites in rows 6–10 before using the totals. The schedules can still show partial revenue in `D38` and partial cash in `N232` when a site is excluded.

Read year-end managed MW in `A2`, consolidated MW in `C2` and fourth-quarter parent cash in `H2` for 2036. Rows 29 and 30 show capacity over time. `D29` and `D30` show the peaks.

1. In rows 6–10, select **Follow active** or a fixed deal in D. Check the source in C. Enter site count in E, MW per site in F and start year in H. All sites use the scenario selected on Inputs.
2. Choose the ownership method in I and the parent's share in J. Column N explains which capacity consolidates. Test the [sample joint venture](getting-started.md#review-a-portfolio) to see how ownership affects cash.
3. Enter the pipeline multiple in K. Each 1.0 adds one more group's worth of planned capacity. Column L shows that pipeline in MW. Keep it separate from operating capacity.
4. Select **Parent cash** in `H3` to trace the balance in `N232` before calls and payouts. A negative value means a funding shortfall. Check `D240` for unpaid claims. Select **Results** to compare ten-year revenue in `D38` with the present value of parent equity cash flows in `D59`.

[Portfolio inputs](input-reference.md#portfolio-inputs) · [Ownership, cash flow and sale proceeds](model-methods.md#multi-campus-corporate-consolidation-and-federal-nol-shield)

## Appendix

Start with the figure you want to explain. For peak borrowing, open [Debt & Preferred](workbook-schedules.md#debt-and-preferred) and compare both loan balances in the same quarter. For a missing return, use [Valuation & Returns](workbook-schedules.md#valuation-and-returns). For an open review, go to [Checks](workbook-schedules.md#checks).

The [schedule index](workbook-schedules.md) covers construction, operations and financing. Use the [calculation methods](model-methods.md#calculation-order) to see how cash moves between schedules.

## Items to estimate separately

Assess tenant default, equipment resale, currency hedges and cross-border taxes for your deal. Confirm how investors share distributions and who pays to restore leased space. Include any costs you model separately only once in the [exit assumptions](input-reference.md#exit-assumptions).

<a id="desktop-verification-v031"></a>
<a id="desktop-verification-v040"></a>
<a id="desktop-verification-v050"></a>

Use desktop Excel with automatic calculation. Check all four pages in Print Preview before sharing.
