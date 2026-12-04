# Five-minute walkthrough

Use the workbook linked from this guide. Open it in desktop Excel and save a working copy. Check that **Formulas → Calculation Options** is set to **Automatic**.

[Workbook for this walkthrough](../workbook/datacenter-neocloud-model.xlsx) · [Example Summary PDF for Deal 1 Base](examples/datacenter-ic-example.pdf) · [Workbook guide](model-guide.md)

## 1. Review the baseline

On **Start Here**, select **Review the baseline** to open Summary. The sample opens on Deal 1, GB300 Self-Build, in the Base Case. On page 1, read the returns, peak debt and its quarter, and the air review below the check results.

## 2. Select a case and edit its drivers

1. Select **Edit case** on Summary. Set `Inputs!C4` to `2` for **GB300 Leased-Colo** and `C5` to `3` for **Downside Case**.
2. Select **Committed chip-hour pricing** and enter `$6.10` in `F51`, the cell named by **Edit F51**. The Downside price multiplier is in `Inputs!G120` in the separate **Scenario drivers** section.
3. Select **Review Summary**. The caption now includes **Custom assumptions**. Downside applies the multiplier as `$6.10 × 0.85 = $5.185` per chip-hour. Pages 1 and 2 show the effective rate. Page 4 shows both generations at that rate and labels the override separately.

## 3. Check exceptions

Select **Open reviews** on Summary or **Check results** on Inputs. Follow the links under **Open reviews and modeled adjustments**. The emissions estimate shows **Pending host data**. Ask the site host for emissions data and floor-load ratings. On either evidence tab, select **Back to open reviews** to continue. A pass for model integrity and required debt coverage can coexist with open reviews. See the [check codes and their meaning](workbook-schedules.md#checks).

## 4. Compare with a reference

On Checks, select **Back to Summary**, then **Compare cases**. Enter `2` for **Deal 2 Base** in `Sensitivities!B66`. Live sponsor IRR is `42.30%`, or 27.44 percentage points below the fixed snapshot. The difference includes both the Downside stress and the price override. The snapshot date is below the table. Select **Review Summary** to prepare the report.

## 5. Export Summary

Select **Summary** alone. In **File → Print**, choose **Active Sheets**, Letter paper, and portrait. Confirm four pages. Look for **GB300 Leased-Colo**, **Downside Case**, and **Custom assumptions** on page 4 before saving a PDF.

To restore the sample, set `Inputs!F51` to `0`. Set `Inputs!C4`, `Inputs!C5`, and `Sensitivities!B66` to `1`.

## Worked examples

The table shows the five unedited deals under Base stress. Use it to check your results after restoring the preset values. For the GPU useful life example below, change `Inputs!E12` on Deal 1 Base and restore it to `5` when finished.

<!-- BEGIN SYNC:DEAL_ANSWER_KEY -->
| Reference deal (`Inputs!C4`) | Mode & cooling | Unit TCO / primary rate | Year 3 gross margins | Unlevered / Levered IRR | Peak debt & combined DSCR | Checks and follow-up |
| --- | --- | --- | --- | --- | --- | --- |
| **1: GB300 Self-Build** | 1: Self-Build Neocloud, Tier 4: ASHRAE W45 DLC | $2.79/chip-hr TCO / $5.450/hr rate | 89.2% GAAP / 55.8% burdened compute | 29.8% / 54.1% (10.66x MOIC) | $2,488.7M / 2.55x | Model integrity and required debt coverage pass · Site air review required |
| **2: GB300 Leased-Colo** | 2: Leased-Colo Neocloud, Tier 3: Chiller DLC | $2.75/chip-hr TCO / $5.450/hr rate | 82.5% GAAP / 54.5% burdened compute | 39.3% / 69.7% (12.61x MOIC) | $1,645.6M / 2.82x | Host slab review · Host review required |
| **3: Rubin Token Factory** | 3: Full-Stack Token Factory, Tier 4: ASHRAE W45 DLC | $0.14/1M tok TCO / $0.49/1M tok API | 93.8% GAAP / 74.1% burdened compute | 49.7% / 70.5% (22.20x MOIC) | $1,814.9M / 5.00x | Model integrity and required debt coverage pass · Site air review required |
| **4: Turnkey PropCo** | 4: Turnkey PropCo Landlord, Tier 3: Chiller DLC | N/A (tenant fleet) / $152/kW-mo NNN | 42.1% property GAAP | 20.0% / 32.7% (10.82x MOIC) | $812.2M / 1.85x | Model integrity and required debt coverage pass · Site air review required |
| **5: Air Retrofit / Custom** | 1: Self-Build Neocloud, Tier 1: Air Hall | $3.28/chip-hr TCO / $5.450/hr rate | 89.0% GAAP / 47.3% burdened compute | 30.6% / 54.7% (10.76x MOIC) | $2,452.2M / 2.55x | `AUTO-RETROFIT`, `SLAB-UPGRADED` · Site air review required |

- **6-month energization delay (`Inputs!C4 = 1`, `Inputs!C5 = 4`):** Unlevered IRR moves to `26.0%`, Levered IRR moves to `44.6%`, Sponsor Common Equity rises to `$1,254.2M`, and combined Years 3–6 DSCR moves to `2.24x`.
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

Use **Edit L/C substitution share** to return to row 23. Set `E23` to `0%` for all cash. Sponsor equity is `$1,058.3M` and sponsor returns are `53.1%`. At `100%` letters of credit, these are `$1,030.7M` and `54.6%`. Restore `65%`.

<a id="corporate-roll-up-scale-a-multi-campus-portfolio"></a>

### Review a portfolio

On **Corporate Roll-Up**, the sample shows `1,200 MW` of managed capacity and `800 MW` of consolidated capacity. The `400 MW` equity-method joint venture appears in managed capacity only. The `2,975 MW` of total power runway includes the managed capacity and `1,775 MW` of pre-construction pipeline.

To test full ownership of that joint venture, set `I9 = 1` and `J9 = 100%`. Consolidated capacity rises to `1,200 MW`. Ten-year consolidated revenue moves from `$153,464.3M` to `$162,802.0M`. Restore `I9 = 3` and `J9 = 25%`.

## Troubleshooting

| If you see this | Try this |
| --- | --- |
| Excel blocks an edit | Use the editable source cell shown beside the row. The calculated **Assumption** column is read-only. |
| Checks flags a pasted input | Open **Check pasted inputs** on Checks and review the flagged range. |
| A workbook link does not activate | Open the destination tab directly. Use the [workbook guide](model-guide.md) to find the section. |

[Desktop verification](model-guide.md#desktop-verification-v031) · [Reported issues](https://github.com/Jon-275/datacenter-cloud-model/issues)
