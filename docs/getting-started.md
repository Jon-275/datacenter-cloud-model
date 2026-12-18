# Five-minute walkthrough

A customer offers $6.10 per chip-hour at a leased site. If prices and utilization fall, how much more equity will the sponsor need?

[Download the workbook](../workbook/datacenter-neocloud-model.xlsx) · [View the summary (PDF)](examples/datacenter-ic-example.pdf) · [Workbook guide](model-guide.md)

Save a copy in desktop Excel. Under **Formulas**, set **Calculation Options** to **Automatic**. The PDF shows the starting case. Your changes appear in Excel.

## 1. Review the baseline

On **Start Here**, select **Review the baseline**. Check that **Summary** shows **GB300 Self-Build** and **Base Case**.

- Page 1 shows a 29.8% project return and a 53.9% return on sponsor equity. Debt peaks at $2,488.7M in Q4 2028. Select the quarter to see the loan balances.
- On page 2, including depreciation lowers the Year 3 gross margin from 89.2% to 55.8% (`I46` and `I48`).

## 2. Set up the deal

Select **Edit case** on Summary. Change three cells on **Inputs**.

| Cell | Choose or enter |
| --- | --- |
| `C4` | Leased colo |
| `C5` | Downside |
| `F51` | 6.10 |

Open **Deal Setup**. Look for **Changed** in `D158` beside **Committed price override**. Row 154 shows the $6.10 quote and the Downside rate of `$6.10 × 0.85 = $5.185` per chip-hour.

Leave `Inputs!G120` alone. It sets the price adjustment for every deal in Downside.

## 3. Compare scenarios

Select **Review Summary**. Under **Same deal and terms**, compare Base in column D with Downside in column F.

**The sponsor needs another $451.0M.** Sponsor equity IRR falls from `84.86%` in Base to `42.03%` in Downside. The 42.83 percentage-point gap uses unrounded values.

| Measure | Base | Downside |
| --- | ---: | ---: |
| Sponsor common equity | $791.0M | $1,242.1M |
| Project IRR | 42.83% | 24.16% |
| Peak quarter-end debt | $1,645.6M | $1,727.9M |
| First quarter at peak debt | Q3 2028 | Q3 2028 |
| Combined debt service coverage ratio (DSCR) | 3.12x | 2.39x |
| Weakest quarterly DSCR | 2.38x in Q1 2030 | 1.88x in Q1 2029 |

Both cases use the same offer and start on time. Downside changes the price, utilization, equipment costs, electricity rate, borrowing spreads and the share of the price retained after the contract ends.

Select **Compare cases** to open **Live scenario comparison**. Choose **Rank shocks**. The largest hits to equity IRR are **Selling price −15%** and **Service delay +2 quarters**. Each test changes one assumption from Base. Leave Downside selected.

## 4. Review open items

Select **Compare live scenarios**, then **Review Summary**. On page 3, the loan test uses combined coverage (2.39x). Coverage falls in the weakest quarter (1.88x in Q1 2029).

Select **Open reviews**. The debt checks pass. Ask the host two questions.

| Review | What to confirm |
| --- | --- |
| **Air or host review** | What are annual [NOx emissions](glossary.md#nox) and the site limit? The workbook shows **Pending host data**. |
| **Rack and slab evidence** | Can the floor take 25 kN/m²? Its rating is 24 kN/m². Each rack weighs 1,800 kg, within the 2,000 kg limit. Ask whether the floor needs reinforcement. |

Select **Back to open reviews** after each check. Open **Due diligence** to see who owns each item. All 19 key terms are open because the offer is fictional. For a real deal, [record the source](model-guide.md#check-the-evidence) for each scenario.

## 5. Export Summary

1. Select **Back to Summary**. Check for **GB300 Leased-Colo**, **Downside Case** and **Custom assumptions**. The last label reflects the new quote.
2. If you see **AUDIT FAIL**, stop. Open **Checks**, correct the inputs and recalculate. Excel may draw a zero line for missing values or show partial totals on page 4.
3. Choose **File** then **Print**. Print only **Summary** on Letter paper in portrait. Preview all four pages. Check the equity increase on page 1 and open terms on page 4.
4. On Mac, choose **Save as PDF** from the **PDF** menu. Save the report with your workbook.

### Restore the sample

Reopen the original download, or set `Inputs!F51` to `0` for catalog pricing and both `Inputs!C4` and `Inputs!C5` to `1`. Check that sponsor IRR returns to 53.9%.

## Worked examples

<a id="what-these-comparisons-reveal"></a>
<a id="pre-ntp-and-queue-security-test-permits-and-utility-collateral"></a>
<a id="review-air-and-collateral"></a>
<a id="corporate-roll-up-scale-a-multi-campus-portfolio"></a>
<a id="review-a-portfolio"></a>

The five examples use the original prices. Deal 2 uses the catalog rate in place of the $6.10 quote.

[Compare the five deals](model-methods.md#worked-examples) · [Test utility collateral](model-methods.md#review-air-and-collateral) · [Buy out a joint venture](model-methods.md#review-a-portfolio)

## Troubleshooting

| Problem | What to check |
| --- | --- |
| A link selects a cell but goes no further | Open the sheet directly. In **Go To**, enter a reference such as `Summary!I46`. Press Tab if the recent addresses are selected. |
| An input is hidden or locked | Follow **Edit** on **Deal Setup**. For hidden rows, choose **Select All** in the **Show** filter at `Inputs!D6`. |
| Excel rejects a percentage | If Excel already shows %, enter just the number. Check the result. |
| A quote or printed result looks wrong | Check the active scenario and **Opening rate**. Custom appears only on **Sensitivities**. |
| A return is missing | Review [Checks](workbook-schedules.md#checks) for missing inputs or excess advances. Then check **Return Solver Status** on **Valuation & Returns**. |
| A paste triggers a warning | Select **Check pasted inputs** and correct the flagged [values](input-reference.md). |
