# Try the synthetic 100 MW example

Use the preloaded synthetic benchmarks for your first five-minute run. You do not need Python or a copy of the source code.

[Download the `.xlsx` workbook](https://github.com/Jon-275/datacenter-cloud-model/releases/latest/download/datacenter-neocloud-model.xlsx) · [Preview the four-page IC report](examples/datacenter-ic-example.pdf) · [Workbook guide](model-guide.md) · [Glossary](glossary.md)

## Start Here: save a working copy

Open `datacenter-neocloud-model.xlsx` in desktop Excel (macOS or Windows) or LibreOffice Calc. Confirm that workbook calculation is set to **Automatic** (`Formulas -> Calculation Options -> Automatic`). Zero macros are used, so you do not need to enable VBA permissions.

Save a private local copy before testing edits. On **Start Here**, select **Open Inputs**, or click the **Inputs** tab along the bottom tab bar.

## Inputs and Summary: inspect the base deal

On **Inputs**, two blue cells at the top control the single-campus model:

- **Active Reference Deal (`C4`, values `1` to `5`):** selects one of five 100 MW deal columns (`Cols E:I`) and copies its assumptions into **Column C (`Active Value`)**.
- **Global Stress Overlay (`C5`, values `1` to `4`):** applies `1: Base Case`, `2: Upside Case`, `3: Downside Case`, or `4: 6-Mo Energization Delay` across pricing, utilization, CapEx, RFS timing, power rates, and loan spreads.

Keep `C4 = 1` (**100 MW GB300 Self-Build**) and `C5 = 1` (**Base Case**), then open **Summary**. Check that the Page 1 banner (`Summary!B5`) and `Checks!D18` both show `ALL CHECKS PASS`. Review Unlevered and Levered [IRRs](glossary.md#irr) alongside All-In `$/Chip-hr` [TCO](glossary.md#tco) on Page 1. Scroll through Pages 2 to 4 to inspect the unit margin bridge, balanced 10-year Sources and Uses, and the Page 4 assumption record.

## Compare the five reference deals and stress overlays

Return to **Inputs**, step **C4** from `1` through `5`, and check **Summary** after each switch. Compare your copy against the answer key below:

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

<a id="pre-ntp-and-queue-security-test-permits-and-utility-collateral"></a>

## Pre-NTP & Queue Security: test permits and utility collateral

Keep `Inputs!C4 = 1` and open **Pre-NTP & Queue Security** (`Tab 9`, right after **Appendix**):

1. **Check air permits and lead times (`Rows 8-19`):** Deal 1 uses Tier-4 [SCR](glossary.md#scr) backup generators (`D12 = 1`), emitting `3.7` tons/yr of [NOx](glossary.md#nox) (`D15`) well below the `100` tons/yr [Title V](glossary.md#title-v) cap (`D16`). High-voltage transformer delivery (`D11 = 8` quarters) sets the critical-path pre-construction timeline (`D18`).
2. **Test Standby L/C vs. cash escrow (`Row 23`):** In `Q1'27`, Deal 1 requires `$48.0M` of gross utility queue, substation, and retail [ESA](glossary.md#esa) security (`O36`). At the `65%` default [Standby L/C](glossary.md#standby-lc) share (`E23 = 65%`), `$31.2M` sits off-balance-sheet in L/Cs (`O37`) and `$16.8M` sits in [Restricted Cash](glossary.md#restricted-cash) (`O38`), requiring `$1,040.4M` of Sponsor Common Equity (`54.1%` Levered IRR on `Summary`).
3. Change `E23` to `0%` (all cash escrow) and see Sponsor Common Equity rise to `$1,058.3M` (`53.1%` Levered IRR). Change `E23` to `100%` (all L/Cs) and see equity drop to `$1,030.7M` (`54.6%` Levered IRR). Restore `E23` to `65%` when finished.

<a id="corporate-roll-up-scale-a-multi-campus-portfolio"></a>

## Corporate Roll-Up: scale a multi-campus portfolio

Open **Corporate Roll-Up** (`Tab 7`) to evaluate multiple regional campuses under one parent [HoldCo](glossary.md#holdco):

1. **Inspect the 5-campus fleet (`Rows 6-11` and `25-31`):** Five regional clusters total `1,200 MW` of active managed capacity (`D29`) inside a `2,975 MW` total development runway (`D31`). Because Campus 4 (`400 MW` Turnkey PropCo) is set to an unconsolidated `25%` [Equity-Method JV](glossary.md#asc-323) (`G9 = 3`, `H9 = 25%`), GAAP consolidated capacity (`D30`) equals `800 MW`.
2. **Test consolidation modes (`G9` and `H9`):** Change Campus 4 from `G9 = 3`, `H9 = 25%` to `G9 = 1`, `H9 = 100%` (Wholly-Owned). Consolidated active capacity (`D30`) rises from `800 MW` to `1,200 MW`, and 10-year Consolidated Corporate Revenue (`D38`) increases from `$153,464.3M` to `$162,802.0M`. Restore `G9 = 3` and `H9 = 25%` afterward.

## Summary: print or export the four-page IC report

Select **Summary** only, then choose **File -> Print -> Active Sheets** (`Letter` or `A4` portrait). Check Print Preview to confirm that all four pages fit cleanly, ending with Page 4 (**Input & Financing Decisions Record**). Save a PDF copy before switching to the next deal.

## If something does not work

| Problem | What to do |
| --- | --- |
| Values do not update after editing **Inputs** | Set Excel calculation to **Automatic** (`Formulas -> Calculation Options -> Automatic`). |
| Excel blocks typing in a formula cell | Edit only blue unlocked cells on **Inputs**, **Pre-NTP & Queue Security**, **Corporate Roll-Up**, **Chip & Cooling Specs**, or **Sensitivities**. To edit formulas in a private copy, choose **Review -> Unprotect Sheet** (no password is required). |
| **Summary** or **Checks** shows `AUTO-RETROFIT` or `SLAB-UPGRADED` | Selected rack power (`kW`) or weight (`kg`) exceeds the hall's native limit (`CHK-08` / `CHK-09`). Choose a higher Cooling Tier on **Inputs** or keep the automatic retrofit CapEx. |
| **Checks** shows `REVIEW` or `FAIL` | `CHK-10` / `ADV-01` mean [DSCR](glossary.md#dscr) or [Debt Yield](glossary.md#debt-yield) fell below lender targets. `CHK-11` flags an out-of-range pasted input, `CHK-12` flags a [NOx](glossary.md#nox) air-permit cap breach on Tab 9, and `CHK-13` flags a corporate [NOL](glossary.md#nol) or L/C limit error on Tab 7. |
| An internal jump link does not move selection | Click the target worksheet tab directly along the bottom tab bar. |
| Printed PDF spans extra horizontal pages | Select **Summary** alone (`Print Active Sheets`) in portrait mode at 100% Letter scale (or `Fit All Columns on One Page` on A4). |

[Report an issue](https://github.com/Jon-275/datacenter-cloud-model/issues/new/choose) with synthetic inputs only; never upload proprietary workbooks.
