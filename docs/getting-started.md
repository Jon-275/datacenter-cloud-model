# Five-minute walkthrough

A customer offers $6.10 per chip-hour at a leased site. How much equity would you need if prices and utilization fell? Use the example below to compare the offer under Base and Downside, check the risks and print your report.

[Download the workbook](../workbook/datacenter-neocloud-model.xlsx) · [View the summary (PDF)](examples/datacenter-ic-example.pdf) · [Workbook guide](model-guide.md)

Open the workbook in desktop Excel and save a working copy. On the **Formulas** tab, set **Calculation Options** to **Automatic**. The sample PDF shows the starting case. It stays the same when you edit the workbook.

## 1. Review the baseline

On **Start Here**, select **Review the baseline**. Check the heading on **Summary**. You should see Deal 1, **GB300 Self-Build**, in the **Base Case**.

Page 1 shows a projected internal rate of return (IRR) of 29.8% before financing and 53.9% on the sponsor's equity. Debt peaks at $2,488.7M in Q4 2028. Select the quarter to see the loan balances, then return to **Summary**. The site still needs an air review.

On page 2, compare the Year 3 margins in `I46` and `I48`. Including equipment depreciation lowers the margin from 89.2% to 55.8%.

## 2. Set up the deal

1. Select **Edit case** on Summary. On **Inputs**, choose **Leased colo** in `C4` and **Downside** in `C5`. Check that the deal name reads **GB300 Leased-Colo**.
2. In the highlighted column F, enter `6.10` in `F51` for the committed price per chip-hour. Select **Deal Setup** at the top left.
3. Look for **Changed** beside **Committed price override**. On row 154, check the quote of $6.10 per chip-hour. Downside applies the multiplier in `Inputs!G120`, so the effective rate is `$6.10 × 0.85 = $5.185`.

Leave the multiplier alone. Changing `F51` changes this deal's quote. Changing `G120` affects every deal in Downside.

## 3. Compare scenarios

Select **Review Summary**. On page 1, read **Same deal and terms**. Compare Base in column D with Downside in column F. The heading shows the active report, Downside.

| Measure | Base | Downside |
| --- | ---: | ---: |
| Project IRR | 42.83% | 24.16% |
| Sponsor common equity | $791.0M | $1,242.1M |
| Peak quarter-end debt | $1,645.6M | $1,727.9M |
| First quarter at peak debt | Q3 2028 | Q3 2028 |
| Combined debt service coverage ratio (DSCR) | 3.12x | 2.39x |
| Weakest quarterly DSCR | 2.38x in Q1 2030 | 1.88x in Q1 2029 |

The sponsor needs another $451.0M of equity, calculated before rounding. Sponsor equity IRR falls from `84.86%` in Base to `42.03%` in Downside. The 42.83 percentage-point gap uses unrounded values.

Both cases use the same offer and start on time. Along with the price cut, Downside changes utilization, capital costs, the electricity tariff, borrowing spreads and the rate after the first contract. Select **Compare cases** to open **Live scenario comparison** on **Sensitivities**. Select **Rank shocks**. Under **Equity IRR**, the two biggest changes come from **Selling price −15%** and **Service delay +2 quarters**. These are separate tests. Each changes one assumption from Base. Leave Downside selected for the report.

## 4. Review open items

Select **Compare live scenarios**, then **Review Summary** below the comparison. On page 3, compare coverage over the full test period (2.39x) with the weakest quarter (1.88x in Q1 2029). The workbook tests the combined figure against the lender's minimum.

Select **Open reviews**. The model and debt checks pass, but two questions remain for the host.

1. **What are the site's emissions?** Select **Air or host review**. The sheet shows **Pending host data**. Ask the host for annual [NOx emissions](glossary.md#nox) and the limit that applies to the site. Select **Back to open reviews**.
2. **Can the floor carry the replacement racks?** Read `Checks!F14`. Each rack weighs 1,800 kg, below the 2,000 kg limit. The load on the floor reaches 25 kN/m², above the 24 kN/m² limit. Select **Rack and slab evidence** to see both ratings. Ask the host to confirm the limits and any reinforcement needed. Select **Back to open reviews**.

On **Checks**, select **Due diligence**. Note the owner and evidence needed for each open item. Select a review to trace the result or look up the [check code](workbook-schedules.md#checks). The **Key terms** review shows 19 key terms still open. The offer is fictional, so leave the price evidence open. For a real offer, [record the source](model-guide.md#check-the-evidence) separately for each scenario.

## 5. Export Summary

1. From **Due diligence**, select **Back to Summary**. Check the heading for **GB300 Leased-Colo**, **Downside Case** and **Custom assumptions**. That last label records your price edit.
2. If you see **AUDIT FAIL**, stop and open **Checks**. With missing inputs, Excel can draw an empty chart series as a zero line. Page 4 may show partial totals. Correct the inputs and recalculate before sharing the report.
3. Choose **File** and then **Print**. Print only the active **Summary** sheet. Select Letter paper and portrait orientation.
4. Preview all four pages. Check the $451.0M increase on page 1, the funding figures on page 3 and the open terms on page 4. On Mac, open the **PDF** menu in the print window and choose **Save as PDF**. Save the report with your working copy.

### Restore the sample

After saving your work, reopen the untouched download or undo the three edits. Enter `0` in `Inputs!F51` to use the catalog price. Set `Inputs!C4` and `Inputs!C5` to `1`. Check for Deal 1 Base and the original returns on **Summary**.

## Worked examples

The table shows each deal in Base with its sample terms. Deal 2 uses the catalog price, so its sponsor IRR is 69.3%. The walkthrough used a different quote.

To test equipment life, select Deal 1 Base. Open the **Show** filter in `Inputs!D6` and choose **Select All**. Change `Inputs!E12`. Restore it to `5` when finished. To test a delay, set `Inputs!C5` to `4`, then restore it to `1`.

<!-- BEGIN SYNC:DEAL_ANSWER_KEY -->
| Reference deal (`Inputs!C4`) | Mode & cooling | Unit TCO / primary rate | Year 3 gross margins | Unlevered / Levered IRR | Peak debt & combined DSCR | Checks and follow-up |
| --- | --- | --- | --- | --- | --- | --- |
| **1: GB300 Self-Build** | 1: Self-Build Neocloud, Tier 4: ASHRAE W45 DLC | $2.80/chip-hr TCO / $5.450/hr rate | 89.2% GAAP / 55.8% burdened compute | 29.8% / 53.9% (10.66x MOIC) | $2,488.7M / 2.55x | Model integrity and required debt coverage pass · Site air review required |
| **2: GB300 Leased-Colo** | 2: Leased-Colo Neocloud, Tier 3: Chiller DLC | $2.73/chip-hr TCO / $5.450/hr rate | 82.5% GAAP / 54.5% burdened compute | 39.2% / 69.3% (12.18x MOIC) | $1,645.6M / 2.86x | Host slab review · Host review required |
| **3: Rubin Token Factory** | 3: Full-Stack Token Factory, Tier 4: ASHRAE W45 DLC | $0.14/1M tok TCO / $0.49/1M tok API | 93.8% GAAP / 74.1% burdened compute | 50.0% / 70.5% (22.20x MOIC) | $1,814.9M / 5.00x | Model integrity and required debt coverage pass · Site air review required |
| **4: Turnkey PropCo** | 4: Turnkey PropCo Landlord, Tier 3: Chiller DLC | N/A (tenant fleet) / $152/kW-mo NNN | 42.1% property GAAP | 20.2% / 32.7% (10.82x MOIC) | $812.2M / 1.85x | Model integrity and required debt coverage pass · Site air review required |
| **5: Air Retrofit / Custom** | 1: Self-Build Neocloud, Tier 1: Air Hall | $3.29/chip-hr TCO / $5.450/hr rate | 89.0% GAAP / 47.3% burdened compute | 30.6% / 54.5% (10.76x MOIC) | $2,452.2M / 2.55x | `AUTO-RETROFIT`, `SLAB-UPGRADED` · Site air review required |

- **6-month energization delay (`Inputs!C4 = 1`, `Inputs!C5 = 4`):** Unlevered IRR moves to `26.0%`, Levered IRR moves to `44.5%`, Sponsor Common Equity rises to `$1,244.1M`, and combined Years 3–6 DSCR moves to `2.24x`.
- **GPU useful life (`4 yr` vs. `6 yr` GAAP life on Deal 1):** All-in unit TCO moves from `$3.28/chip-hr` (`47.5%` Year-3 Burdened GM) at `4` years to `$2.47/chip-hr` (`61.4%` Year-3 Burdened GM) at `6` years, while unburdened Year-3 GAAP Gross Margin (`89.2%`) does not change.
<!-- END SYNC:DEAL_ANSWER_KEY -->

### What these comparisons reveal

- **Own or lease.** Leasing the hall avoids the upfront build cost. Rent counts as a direct cost, which lowers gross margin in the leased example.
- **Hardware book life.** A longer book life spreads depreciation over more years. The model calculates cash taxes using a separate schedule.
- **Delayed energization.** Moving service dates back postpones revenue and raises the sponsor equity requirement in the delay example.

<a id="pre-ntp-and-queue-security-test-permits-and-utility-collateral"></a>

### Review air and collateral

Return to Deal 1 Base. On **Pre-NTP & Queue Security**, the air screen compares `3.69` short tons of annual emissions with the synthetic `100.00` threshold. The site still needs an air review.

Select **Exposure** to compare balances at the same date. At the Q1 2027 peak, the `$48.0M` requirement includes `$31.2M` in standby letters of credit and `$16.8M` in restricted cash. The sponsor contributes `$1,040.4M` under the default split.

Select **Edit L/C substitution share** to return to row 23. Set `E23` to `0%` for all cash. Sponsor equity is `$1,058.3M` and sponsor IRR is `53.0%`. At `100%` letters of credit, these are `$1,030.7M` and `54.4%`. Restore `65%`.

<a id="corporate-roll-up-scale-a-multi-campus-portfolio"></a>

### Review a portfolio

On **Corporate Roll-Up**, the sample shows `1,200 MW` of managed capacity and `800 MW` of consolidated capacity. The `400 MW` equity-method joint venture appears in managed capacity only. The `2,975 MW` of total power runway includes the managed capacity and `1,775 MW` of pre-construction pipeline.

Check row 9. The pipeline multiple of 1.5 adds `600 MW` of planned capacity to the venture's 400 MW. In the untouched sample, `H2` shows `-$498M` to the nearest million. Select **Parent cash** to trace the shortfall before capital calls and payouts.

To test full ownership of that joint venture, choose **Wholly owned** in `I9` and set `J9` to `100%`. Consolidated capacity rises to `1,200 MW`. Select **Results** and check `D38`. Ten-year consolidated revenue moves from `$153,529.8M` to `$162,861.0M`. Restore **Equity-method JV** in `I9` and `25%` in `J9`. Check that consolidated capacity and parent cash return to their starting values.

## Troubleshooting

To jump to a cell with the keyboard, open **Go To** in Excel and enter a reference such as `Summary!I46`, `'Pre-NTP & Queue Security'!E23` or `'Corporate Roll-Up'!I9`. Keep the single quotes around sheet names that contain spaces.

| If you see this | Try this |
| --- | --- |
| Excel rejects a percentage | If Excel has already added the % sign, enter just the number. Check that the cell shows the intended percentage before moving on. |
| Excel blocks an edit | On **Inputs**, follow **Edit deal** in **Deal Setup** to the blue input cell. For hidden rows, open **Show** in `D6` and choose **Select All**. |
| The quote is right but the effective price differs | Check the scenario in `Inputs!C5` and the multiplier on **Opening rate**. |
| The printed case differs from the comparison | Check the active deal and scenario on **Summary**. Custom only appears on **Sensitivities**. |
| A return is unavailable | Review **Checks** for invalid inputs or excess customer advances. Then check **Return Solver Status** on **Valuation & Returns**. |
| Checks flags a pasted value | Select **Check pasted inputs** on **Checks**. Correct the flagged range using the [input limits](input-reference.md). |
| A link does not open | Use **Go To** or open the sheet directly. The [workbook guide](model-guide.md) lists the sections. |
