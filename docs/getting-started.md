# Try the synthetic 100 MW example

Use the preloaded synthetic benchmarks for your first five-minute run. You do not need Python or a copy of the source code.

[Download the `.xlsx` workbook](https://github.com/Jon-275/datacenter-cloud-model/releases/latest/download/datacenter-neocloud-model.xlsx) · [Preview the four-page IC report](examples/datacenter-ic-example.pdf) · [Workbook guide](model-guide.md)

## Start Here: save a working copy

Open `datacenter-neocloud-model.xlsx` in desktop Excel (macOS or Windows) or LibreOffice Calc. Confirm that workbook calculation is set to **Automatic** (`Formulas -> Calculation Options -> Automatic`). Zero macros are used, so you do not need to enable VBA permissions.

Save a private local copy before testing edits. On **Start Here**, select **Open Inputs**, or click the **Inputs** tab at the bottom of the window.

## Inputs and Summary: inspect the base deal

On **Inputs**, two blue control cells at the top drive the entire 17-tab workbook:

- **Active Reference Deal (`C4`, values `1` to `5`):** selects one of five side-by-side 100 MW deal columns (`Cols E:I`) and copies its parameters into **Column C (`Active Value`)**.
- **Global Stress Overlay (`C5`, values `1` to `4`):** applies `1: Base Case`, `2: Upside Case`, `3: Downside Case`, or `4: 6-Mo Energization Delay` across pricing, utilization, CapEx, RFS timing, power tariffs, and credit spreads.

Keep `C4 = 1` (**100 MW GB300 Self-Build**) and `C5 = 1` (**Base Case**), then open **Summary**. Confirm that the Page 1 banner (`Summary!B5`) displays `ALL 11 ACCOUNTING, PHYSICAL & COVENANT GATES PASS` (matching `ALL CHECKS PASS` on `Summary!B148`, `Appendix!B5`, and `Checks!D18`), review Unlevered and Levered IRRs alongside All-In `$/Chip-hr` TCO, and scroll down Pages 2 through 4 to see the unit margin bridge, balanced 10-year Sources and Uses, and the Page 4 assumption record.

## Compare the five reference deals and stress overlays

Return to **Inputs**, change **C4** from `1` through `5`, and check **Summary** after each switch. Reconcile your copy against the reference answer key below:

<!-- BEGIN SYNC:DEAL_ANSWER_KEY -->
| Reference deal (`Inputs!C4`) | Mode & cooling | Unit TCO / primary rate | Yr-3 GAAP vs. Burdened GM | Unlevered / Levered IRR | Peak debt & Avg DSCR | Audit status |
| --- | --- | --- | --- | --- | --- | --- |
| **1: GB300 Self-Build** | 1: Self-Build Neocloud, Tier 4: ASHRAE W45 DLC | $2.79/chip-hr TCO / $5.45/hr rate | 89.2% GAAP / 55.8% Burdened | 29.8% / 54.1% (10.66x MOIC) | $2,488.7M / 2.55x | `ALL CHECKS PASS` |
| **2: GB300 Leased-Colo** | 2: Leased-Colo Neocloud, Tier 3: Chiller DLC | $2.75/chip-hr TCO / $5.45/hr rate | 82.5% GAAP / 54.5% Burdened | 39.3% / 69.7% (12.61x MOIC) | $1,645.6M / 2.82x | `ALL CHECKS PASS` |
| **3: Rubin Token Factory** | 3: Full-Stack Token Factory, Tier 4: ASHRAE W45 DLC | $0.14/1M tok TCO / $0.49/1M tok API | 93.8% GAAP / 74.1% Burdened | 49.7% / 70.5% (22.20x MOIC) | $1,814.9M / 5.00x | `ALL CHECKS PASS` |
| **4: Turnkey PropCo** | 4: Turnkey PropCo Landlord, Tier 3: Chiller DLC | N/A (tenant fleet) / $152/kW-mo NNN | 42.1% GAAP / 42.1% Burdened | 20.0% / 32.7% (10.82x MOIC) | $812.2M / 1.85x | `ALL CHECKS PASS` |
| **5: Air Retrofit / Custom** | 1: Self-Build Neocloud, Tier 1: Air Hall | $3.28/chip-hr TCO / $5.45/hr rate | 89.0% GAAP / 47.3% Burdened | 30.6% / 54.7% (10.76x MOIC) | $2,452.2M / 2.55x | `AUTO-RETROFIT`, `SLAB-UPGRADED` |

- **Global stress overlay probe (`Inputs!C4 = 1`, `Inputs!C5 = 4` 6-Mo Energization Delay):** Unlevered IRR shifts to `26.0%`, Levered IRR shifts to `44.6%`, Sponsor Common Equity rises to `$1,254.2M`, and Average Stabilized DSCR moves to `2.24x`.
- **GPU useful life probe on Deal 1 (`4 yr` vs. `6 yr` GAAP life):** All-in unit TCO shifts from `$3.28/chip-hr` (`47.5%` Year-3 Burdened GM) at `4` years to `$2.47/chip-hr` (`61.4%` Year-3 Burdened GM) at `6` years, while unburdened Year-3 GAAP Gross Margin (`89.2%`) remains unchanged.
<!-- END SYNC:DEAL_ANSWER_KEY -->

## Summary: print or export the four-page IC report

Select **Summary** only, then choose **File -> Print -> Active Sheets** (`Letter` or `A4` portrait). Verify in Print Preview that all four pages appear cleanly, ending with Page 4 (**Input & Financing Decisions Record**), and save as a PDF before switching to the next deal.

## If something does not work

| Problem | What to do |
| --- | --- |
| Values do not update after editing **Inputs** | Set Excel calculation to **Automatic** (`Formulas -> Calculation Options -> Automatic`). |
| Excel blocks typing in a formula cell | Edit only blue unlocked cells on **Inputs**, **Pre-NTP & Queue Security**, **Corporate Roll-Up**, **Chip & Cooling Specs**, or **Sensitivities**. To customize formulas in a private copy, choose **Review -> Unprotect Sheet** (no password is set). |
| **Summary** or **Checks** shows `AUTO-RETROFIT` or `SLAB-UPGRADED` | Selected rack density (`kW`) or wet mass (`kg`) exceeds the hall's native limit (`CHK-08` / `CHK-09`). Upgrade the Cooling Tier on **Inputs** or keep the auto-applied retrofit CapEx. |
| **Checks** shows `REVIEW` on `CHK-10` or `ADV-01`, or `FAIL` on `CHK-11` | `CHK-10` / `ADV-01` indicate stabilized DSCR or Year-3 Debt Yield fell below lender targets; reduce leverage, lower spread, or raise contracted rates. `CHK-11 = FAIL` means a pasted value violated valid input bounds on **Inputs**. |
| An internal jump link does not move selection | Click the target worksheet tab directly along the bottom tab bar. |
| Printed PDF spans extra horizontal pages | Select **Summary** alone (`Print Active Sheets`) and keep portrait orientation at 100% Letter scale (or `Fit All Columns on One Page` on A4). |

[Report an issue](https://github.com/Jon-275/datacenter-cloud-model/issues/new/choose) with synthetic inputs only; never upload proprietary workbooks.
