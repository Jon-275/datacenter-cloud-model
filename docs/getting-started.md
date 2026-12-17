# Five-minute walkthrough

In this example, you'll change the price of a chip-hour at a leased site, check the effect on returns and save a report.

Open v0.5.0 in desktop Excel. Save a working copy so you can return to the original figures. Set **Formulas → Calculation Options** to **Automatic**.

[Download the workbook](../workbook/datacenter-neocloud-model.xlsx) · [View the summary (PDF)](examples/datacenter-ic-example.pdf) · [Workbook guide](model-guide.md)

## 1. Review the baseline

On **Start Here**, select **Review the baseline**. Check the heading on **Summary**. You should see Deal 1, **GB300 Self-Build**, in the **Base Case**.

Page 1 shows a projected internal rate of return (IRR) of 29.8% before financing and 53.9% on the sponsor's equity. Debt peaks at $2,488.7M in Q4 2028. Select the quarter to see the loan balances, then return to **Summary**. The site still needs an air review.

On page 2, compare the Year 3 margins in `I46` and `I48`. Including equipment depreciation lowers the margin from 89.2% to 55.8%.

## 2. Select a case and edit its drivers

1. Select **Edit case** on Summary. Set `Inputs!C4` to `2` for **GB300 Leased-Colo**. Leave `C5` at `1` to compare the two Base Cases. To continue the example, change `C5` to `3` for **Downside Case**.
2. Select **Committed chip-hour pricing**. Look for **Edit F51** and enter `6.10` in `F51`. Column F holds Deal 2 assumptions. The Downside multiplier is in `Inputs!G120` under **Scenario drivers**.
3. Select **Review Summary**. Look for **Custom assumptions** in the caption. The Downside multiplier gives an effective price of `$6.10 × 0.85 = $5.185` per chip-hour. Pages 1 and 2 show this rate. Page 4 shows the override and the rate for each generation.

## 3. Check exceptions

On Summary, compare combined debt service coverage (2.39x) with the weakest quarter (1.88x in Q1 2029) on page 3. The lender test uses the combined figure.

Select **Open reviews** on Summary or **Check results** on Inputs. Two items need information from the host even when the model and debt checks pass.

1. Select **Air or host review**. Look four rows above the host review at `D15` for **Pending host data**. Ask the host for emissions data. Select **Back to open reviews**.
2. Select **Rack and slab evidence**. Ask the host to confirm the floor can carry the racks. Select **Back to open reviews**.

See [Checks](workbook-schedules.md#checks) for other flags.

## 4. Compare with a reference

On Checks, select **Back to Summary**, then **Compare cases**. Enter `2` for **Deal 2 Base** in `Sensitivities!B66`. This changes only the comparison.

Sponsor equity IRR is `42.03%` versus `69.73%` for the December 3, 2026 Deal 2 Base snapshot. The 27.70 percentage-point gap uses unrounded values and reflects the Downside stress, the price override, and model changes since the snapshot.

For a like-for-like test, save a copy of your current case and change one assumption at a time. Select **Review Summary** to prepare the report.

## 5. Export Summary

Select **Summary** alone. In **File → Print**, choose **Active Sheets**, Letter paper, and portrait. Confirm four pages. Look for **GB300 Leased-Colo**, **Downside Case**, and **Custom assumptions** on page 4 before saving a PDF.

After saving the report, restore the sample. Set `Inputs!F51` to `0` to use the catalog price. Set `Inputs!C4`, `Inputs!C5` and `Sensitivities!B66` to `1`. Confirm the original returns on Summary.

## Worked examples

Use these Base Case results to check an unedited copy. To compare Deal 2 with the historical reference above, look at the second row. The current Base Case uses the catalog price and shows a sponsor IRR of 69.3%.

For the useful life test, select Deal 1 Base and change `Inputs!E12`. Restore it to `5` when finished. For the delay test, set `Inputs!C5` to `4`, then restore it to `1`.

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

On page 2, compare the Year 3 margins in `I46` and `I48`. Including equipment depreciation lowers the margin from 89.2% to 55.8%.

Select **Exposure** to compare balances at the same date. At the Q1 2027 peak, the `$48.0M` requirement includes `$31.2M` in standby letters of credit and `$16.8M` in restricted cash. The sponsor contributes `$1,040.4M` under the default split.

Select **Edit L/C substitution share** to return to row 23. Set `E23` to `0%` for all cash. Sponsor equity is `$1,058.3M` and sponsor IRR is `53.0%`. At `100%` letters of credit, these are `$1,030.7M` and `54.4%`. Restore `65%`.

<a id="corporate-roll-up-scale-a-multi-campus-portfolio"></a>

### Review a portfolio

On **Corporate Roll-Up**, the sample shows `1,200 MW` of managed capacity and `800 MW` of consolidated capacity. The `400 MW` equity-method joint venture appears in managed capacity only. The `2,975 MW` of total power runway includes the managed capacity and `1,775 MW` of pre-construction pipeline.

To test full ownership of that joint venture, set `I9 = 1` and `J9 = 100%`. Consolidated capacity rises to `1,200 MW`. Select **Results** and check `D38`. Ten-year consolidated revenue moves from `$153,529.8M` to `$162,861.0M`. Restore `I9 = 3` and `J9 = 25%`.

## Troubleshooting

To jump to a cell with the keyboard, open **Go To** in Excel and enter a reference such as `Summary!I46`, `'Pre-NTP & Queue Security'!E23` or `'Corporate Roll-Up'!I9`. Keep the single quotes around sheet names that contain spaces.

| If you see this | Try this |
| --- | --- |
| Excel blocks an edit | Use the editable source cell shown beside the row. The calculated **Assumption** column is read-only. |
| Checks flags a pasted input | Open **Check pasted inputs** on Checks and review the flagged range. |
| A link does not open | Open the destination tab directly. Use the [workbook guide](model-guide.md) to find the section. |
