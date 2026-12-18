# Workbook guide

For a first look, try the [leased site walkthrough](getting-started.md). For your own deal, have the contract, equipment quotes, electricity rates and loan terms handy.

[Download the workbook](../workbook/datacenter-neocloud-model.xlsx) · [Inputs reference](input-reference.md) · [Glossary](glossary.md) · [Calculation methods](model-methods.md)

## Start Here

Save a copy in desktop Excel and set calculation to **Automatic**. Select **Review the baseline**. Note the deal, scenario, sponsor equity and peak debt on **Summary** so you can see what changes.

For several sites, select **Review a portfolio**. To check a figure, select **Trace the calculations**.

## Inputs

1. In `C4`, choose the sample closest to your deal. Start with **Base** in `C5`.
2. Enter your terms in the highlighted column, E through I. Check the units. To see all rows, open **Show** in `D6` and choose **Select All**.
3. Select **Deal Setup** in `A1`. Row 154 shows how the scenario changes your quote. A zero chip-hour override uses the catalog price.
4. Use **Edit deal** to change this offer. **Edit stress** changes the scenario for **every deal**. If you see **Check**, correct the term before using the results.

### Check the evidence

**Changed** in column D means you edited a sample value. Column F tells you whether the term is **Open** or **Confirmed**. Use column G to [record a dated source](input-reference.md#check-the-source).

`C176` counts open terms for this deal and scenario. A contract that supports Base leaves an estimated Downside price open. A zero catalog override also stays open.

Keep source details private. To name a site, use the matching column in `E178:I178`.

### Four operating models at a glance

`Inputs!C8` shows the selected mode. To change it, edit row 8 in the highlighted column.

| Operating mode | Customer pays for | Project owns | Borrowing |
| --- | --- | --- | --- |
| 1. Self-Build Neocloud | Committed or spot chip-hours | Facility and GPUs | Property and GPU loans |
| 2. Leased-Colo Neocloud | Committed or spot chip-hours | GPUs in a leased hall | GPU loan |
| 3. Full-Stack Token Factory | API usage per million tokens | Facility and GPUs | Property and hardware loans |
| 4. Turnkey PropCo Landlord | Rent per kW per month | Facility only | Property loan |

### What drives returns

- **Size and timing.** Enter MW per site for each [phase](workbook-schedules.md#capacity-and-power). Set unused phases to zero. The forecast runs from 2027 through 2036.
- **Revenue and cost.** Compare the effective price with [cost per unit](#unit-economics).
- **Financing and tax.** Check the [loan basis](input-reference.md#property-loan-sizing), [tax eligibility](input-reference.md#it-tax-depreciation-eligibility) and [sale costs](input-reference.md#exit-assumptions).
- **Ownership.** Confirm who funds each site and who receives the [proceeds](#corporate-roll-up).

## Summary

Select **Review Summary** and check the deal and scenario. **Custom assumptions** means an input differs from the sample. **Custom** on [Sensitivities](#sensitivities) is a separate test. Check the [covenant years](input-reference.md#covenant-years) even if the heading says **Original preset**.

| Page | What to look for |
| --- | --- |
| 1. Returns | Compare the same offer in Base (D) and Downside (F). H shows Downside less Base before rounding. Select `B14` for the loan balances at peak debt. |
| 2. Operations | Check the price, cost per unit and forecast. For a landlord, look at property gross profit and margin. |
| 3. Funding | Compare combined debt service coverage (DSCR) with the weakest quarter. A plus sign marks each year in the test. Select `B85` for the calculation. |
| 4. Assumptions | Check open terms, sale costs, property debt and equipment tax treatment. |

Project [IRR](glossary.md#irr) measures returns before financing. Sponsor IRR reflects when owners invest and get paid. The **Sponsor cash-flow bridge** shows what they receive before and at sale.

If a return is missing, look for input errors or excess customer advances on **Checks**. Then read **Return Solver Status** on **Valuation & Returns**.

### Follow up before sharing

Select **Open reviews**, then **Due diligence**. Resolve each **Stop**. For each **Review**, record who will follow up, what evidence you need and how it could affect the deal.

A passing [coverage test](workbook-schedules.md#debt-and-preferred) can mask a weak quarter. Review debt yield and site issues separately.

### Print the four-page report

Select **Back to Summary**. [Preview and print Summary only](getting-started.md#5-export-summary). Columns B through I print. The navigation stays on screen.

Page 4 rounds some costs. For exact amounts, choose **Select All** in the **Show** filter at `Inputs!D6`. Select row 81 for staffing or 83 for property costs in the deal column. The formula bar shows the annual cost per MW.

## Unit Economics

**Active costs and price** compares cost with selling price per chip-hour or million tokens. Without billable volume, cost and margin show N/A. For a landlord, use **Summary**.

- **Compare accelerators** holds utility power constant across nine chips. More power for cooling leaves less for computing.
- **Token costs** compares cost and throughput across four workloads.
- **Rack fit** compares equipment needs with hall limits.

The benchmark includes depreciation, facility costs or rent, utilities, site operations and interest. It uses each chip's cost and loan size. Property interest follows the 40-quarter schedule. GPU interest covers the initial loan only.

Allow separately for corporate overhead, financing fees, capitalized construction interest and later borrowing.

<a id="chip-and-cooling-specs"></a>

## Chip & Cooling Specs

Select **Check active rack fit** to compare power, rack weight with coolant and floor load against hall limits for both generations. Confirm Tier 4 water temperature and cooling performance with the supplier.

**Checks** shows the first affected quarter. Look for an upgrade included in the forecast, tenant cooling review, host slab review or a design that exceeds the cooling limit.

## Sensitivities

Select **Compare cases** on Summary or Inputs. **Live scenario comparison** keeps the deal and covenant years fixed. Rows 94–100 show returns, funding and coverage. The next table shows changes from Base. IRR changes use percentage points. A missing result leaves the difference unavailable.

### Compare the same deal under different conditions

Choose **Base**, **Upside**, **Downside** or **Delay** in `Inputs!C5`. Your [selection](input-reference.md#scenario-drivers-shared-across-all-deals) applies to Summary and the portfolio. Explorer shows only the five sample deals in Base.

### Test one change

1. Copy the Base values in `B110:B116`. Paste as values into **Custom** in `F110:F116`.
2. For a 10% price cut, enter `0.90` in `F110`. Compare sponsor IRR in `F94` with Base in `B94`.
3. Restore the Base price before testing utilization. Enter `-5%` in `F111` to reduce utilization by five percentage points.

Custom stays on this sheet. Recheck the seven values when you switch deals. To print a scenario, choose one of the four standard cases on Inputs.

### Find the biggest risks

Select **Rank shocks** and choose **Equity IRR**, **Equity** or **Coverage** in `B121`. The largest absolute change comes first. Summary shows the top two available results.

Each test changes one Base assumption. The tests cut price by 15%, cut utilization by 10 percentage points, delay service by two quarters or raise power costs by 10%.

For fixed examples, select **Historical snapshots** and choose a case in `B66`. If coverage years differ, the DSCR change shows N/A.

### Test a break-even limit

Select **Break-even** in `C120`. These tests start from Base and leave the report unchanged.

1. Choose **Price**, **Power**, **Delay** or **Utilization** in `B144`. Row 145 shows the unit, step and status. Landlords have no utilization test.
2. Set the sponsor IRR target in `D144` and equity limit in millions of dollars in `F144`. The sample uses 20% IRR. A zero limit uses Base equity.
3. Compare **Pass input** with **Fail input** for returns, coverage and funding in rows 149–151. When adjacent trials pass and fail, use that [range](glossary.md#break-even) in negotiations.

Check all nine trials in `A155:G163`. **All pass** and **None pass** apply only to this range. **Nonmonotone** means results change direction. For missing results, check Base terms and covenant years.

- **Delay.** `B152` shows how many extra quarters it takes to exceed the equity limit. Zero means Base already exceeds the limit.
- **Power.** `B153` gives the first tested electricity rate that misses the return or coverage target. `C153` identifies the failed test.

[How the trials work](model-methods.md#break-even-trials)

### Read the sensitivity tables

The five formula-driven grids are screening estimates. Read the note below each one.

| Grid | What it measures |
| --- | --- |
| Accelerator and workload | Benchmark costs at the selected campus, cooling and utilization settings |
| Price and utilization | Unit margin before corporate overhead, using the token price in token mode |
| Hardware life and GPU debt spread | Margin including overhead, with property interest fixed |
| Build cost and rent | Stabilized landlord yield at the selected staffing and property costs |
| Cooling and power | Utilities, cooling and floor depreciation, and extra property interest with leverage and GPU loan terms fixed |

<a id="corporate-roll-up"></a>

## Corporate Roll-Up

**Check `E2` before using the totals.** If you see **Check slot inputs** or **Portfolio: FAIL**, correct the flagged sites in rows 6–10. Revenue in `D38` and cash in `N232` may omit those sites.

1. Use one row per group in rows 6–10. Enter 1 in B to include it. Choose **Follow active** or a fixed deal in D. Confirm the source in C. All groups share the scenario on Inputs.
2. Enter site count in E, MW per site in F and start year in H.
3. Set ownership in I and the parent's share in J. Column N explains which MW count toward consolidated capacity. Try the [joint venture example](model-methods.md#review-a-portfolio).
4. Enter the pipeline multiple in K. Each 1.0 adds another group of the same size. L shows planned MW. Keep these separate from operating capacity.

| Question | Where to look |
| --- | --- |
| How much capacity do we manage and consolidate? | `A2` and `C2` show year-end 2036. Rows 29 and 30 show the trend. `D29` and `D30` show the peaks. |
| Does the parent need cash? | `H2` shows Q4 2036 cash before calls and payouts. Select **Parent cash** to trace `N232`. A negative balance means a shortfall. `D240` shows unpaid claims. |
| How much is the parent's equity worth? | **Results** shows consolidated ten-year revenue in `D38` and the present value of parent equity cash flows in `D59`. |

[Portfolio inputs](input-reference.md#portfolio-inputs) · [Ownership and cash flows](model-methods.md#portfolio-ownership-and-cash-flow)

## Appendix

Select a question to open the [quarterly schedule](workbook-schedules.md). Use the [calculation methods](model-methods.md#calculation-order) to trace how cash moves between schedules.

<a id="desktop-verification-v031"></a>
<a id="desktop-verification-v040"></a>
<a id="desktop-verification-v050"></a>

## Items to estimate separately

Assess tenant default, equipment resale, currency hedges and cross-border taxes. Confirm how investors split distributions and who pays to restore leased space. Include each [exit cost](input-reference.md#exit-assumptions) once.
