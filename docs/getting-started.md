# Five-minute walkthrough

Run five quick tests on the preloaded reference cases to see how modular data center sizing, chip choice, permits, and financing change project returns. You do not need Python or source code.

**[Download the Excel workbook (.xlsx)](https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-neocloud-model.xlsx)** · [View the four-page summary (PDF)](https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-ic-example.pdf) · [Workbook guide](model-guide.md) · [Glossary](glossary.md)

## 1. Save a local working copy (`Start Here`)

Open `datacenter-neocloud-model.xlsx` in desktop Excel and set calculation to **Automatic** (`Formulas -> Calculation Options -> Automatic`). The workbook uses standard formulas and requires no macros. The [desktop verification results](development/desktop-verification.md) cover Mac Excel and Calc limitations. Windows remains unverified.

Save a separate local copy before changing cells. Choose **Edit assumptions** on **Start Here** or open the **Inputs** tab. Choose **Review the sample** to open Summary before making any edits.

## 2. Check the baseline summary and modular sizing (`Inputs` -> `Summary`)

Two blue cells at the top of **Inputs** control all single-campus tabs, while **Section 2** scales `1` to `N` modular data centers across any variable megawatt size:

- **Active Reference Deal (`C4`, `1` to `5`):** copies one of five reference columns (`Cols E:I`) into **Column C (`Active Value`)**.
- **Global Stress Overlay (`C5`, `1` to `4`):** applies `1: Base Case`, `2: Upside Case`, `3: Downside Case`, or `4: 6-Mo Energization Delay` to the active case.
- **Modular scale (`Row 22` & `Rows 23-28`):** set **Data Centers in Campus (`1..N`)** (`E22`, default `1`) and per-data-center Phase `1-3` megawatts (`25 / 35 / 40 MW` preloaded baseline, or any custom MW including `0` on unused phases).

The names next to `C4` and `C5` identify the active deal and scenario. The **Edit** cues name their writable columns. Change blue numbers in the named source columns. The **Active value** column is read-only. Use the top links to reach committed pricing, token pricing or landlord rent, then select **Review Summary**. To reset an edited assumption, use Undo or reopen the original sample.

Leave `C4 = 1` (**GB300 Self-Build**) and `C5 = 1` (**Base Case**), then open **Summary**. Page 1 shows model integrity, required DSCR, the debt-yield advisory and the open air review. It also gives peak debt and its calendar quarter. Follow the report links to the owning checks and schedules. Compare `$2.79/chip-hr` all-in [TCO](glossary.md#tco) against the `$5.45/hr` contracted rate (`29.8%` Unlevered / `54.1%` Levered [IRR](glossary.md#irr)). Pages 2 through 4 show the active billing basis and margin bridge, 10-year sources and uses, and the active assumptions. Page 4 shows the effective committed rates after stress and labels any unstressed override separately.

## 3. Compare operating models, delays and useful lives

Step **Inputs!C4** from `1` to `5` and check **Summary** after each change:

<!-- BEGIN SYNC:DEAL_ANSWER_KEY -->
| Reference deal (`Inputs!C4`) | Mode & cooling | Unit TCO / primary rate | Yr-3 GAAP vs. Burdened GM | Unlevered / Levered IRR | Peak debt & combined DSCR | Checks and follow-up |
| --- | --- | --- | --- | --- | --- | --- |
| **1: GB300 Self-Build** | 1: Self-Build Neocloud, Tier 4: ASHRAE W45 DLC | $0.13/chip-hr TCO / $5.45/hr rate | 89.2% GAAP / 55.8% Burdened | 29.8% / 54.1% (10.66x MOIC) | $2,488.7M / 2.55x | `ALL CHECKS PASS` · Site air review required |
| **2: GB300 Leased-Colo** | 2: Leased-Colo Neocloud, Tier 3: Chiller DLC | $0.14/chip-hr TCO / $5.45/hr rate | 82.5% GAAP / 54.5% Burdened | 39.3% / 69.7% (12.61x MOIC) | $1,645.6M / 2.82x | Host slab review · Host review required |
| **3: Rubin Token Factory** | 3: Full-Stack Token Factory, Tier 4: ASHRAE W45 DLC | $0.14/1M tok TCO / $0.49/1M tok API | 93.8% GAAP / 74.1% Burdened | 49.7% / 70.5% (22.20x MOIC) | $1,814.9M / 5.00x | `ALL CHECKS PASS` · Site air review required |
| **4: Turnkey PropCo** | 4: Turnkey PropCo Landlord, Tier 3: Chiller DLC | N/A (tenant fleet) / $152/kW-mo NNN | 42.1% GAAP / 42.1% Burdened | 20.0% / 32.7% (10.82x MOIC) | $812.2M / 1.85x | `ALL CHECKS PASS` · Site air review required |
| **5: Air Retrofit / Custom** | 1: Self-Build Neocloud, Tier 1: Air Hall | $0.15/chip-hr TCO / $5.45/hr rate | 89.0% GAAP / 47.3% Burdened | 30.6% / 54.7% (10.76x MOIC) | $2,452.2M / 2.55x | `AUTO-RETROFIT`, `SLAB-UPGRADED` · Site air review required |

- **6-month energization delay (`Inputs!C4 = 1`, `Inputs!C5 = 4`):** Unlevered IRR moves to `26.0%`, Levered IRR moves to `44.6%`, Sponsor Common Equity rises to `$1,254.2M`, and combined Years 3–6 DSCR moves to `2.24x`.
- **GPU useful life (`4 yr` vs. `6 yr` GAAP life on Deal 1):** All-in unit TCO moves from `$0.13/chip-hr` (`47.5%` Year-3 Burdened GM) at `4` years to `$0.13/chip-hr` (`61.4%` Year-3 Burdened GM) at `6` years, while unburdened Year-3 GAAP Gross Margin (`89.2%`) does not change.
<!-- END SYNC:DEAL_ANSWER_KEY -->

To compare the live case with a recorded synthetic preset, open **Compare with a reference case** on Summary. The panel on **Sensitivities** shows the snapshot date and source beneath the live and reference values.

### What these comparisons reveal

- **Own vs. lease (`Deal 1` vs. `Deal 2`):** Leasing a turnkey hall avoids upfront land, shell, and [MEP](glossary.md#mep) spend, raising Levered IRR from `54.1%` to `69.7%` while reducing Year-3 GAAP [GM](glossary.md#gm) (`89.2%` to `82.5%`) because colocation rent sits in cash [COGS](glossary.md#cogs).
- **Book life vs. cash taxes (`4 yr` vs. `6 yr` GPU life):** Extending GPU book life lifts Year-3 [Burdened Compute Gross Margin](glossary.md#burdened-gm) by `1,390 bps` (`47.5%` to `61.4%`) without changing GAAP GM (`89.2%`) or pre-tax cash flow, because [IRS MACRS](glossary.md#macrs) sets tax depreciation separately.
- **Cost of schedule delays (`Stress 4`):** Slipping [RFS](glossary.md#rfs) by two quarters pushes revenue out while CapEx and debt spreads rise, requiring `$213.8M` more common equity (`$1,040.4M` to `$1,254.2M`) and trimming Levered IRR by `950 bps`.

<a id="pre-ntp-and-queue-security-test-permits-and-utility-collateral"></a>

## 4. Review the air screen and utility collateral (`Tab 9`)

Reset `Inputs!C4 = 1`, `Inputs!C5 = 1`, and open **Pre-NTP & Queue Security** (`Tab 9`, right after **Appendix**):

1. **Review the air screen and schedule (rows 8–19).** At 50 estimated runtime hours per year, generator case 1 estimates 3.69 short tons per year of [NOx](glossary.md#nox) in `D15`. The synthetic comparison in `D16` is 100.00. Site air review is required. The eight-quarter transformer assumption in `D11` sets the modeled pre-build schedule in `D18`.
2. **Swap cash escrows for Standby L/Cs (`Row 23`):** In `Q1'27`, Deal 1 requires `$48.0M` of queue, substation, and retail [ESA](glossary.md#esa) security (`O36`). At the `65%` default [Standby L/C](glossary.md#standby-lc) share (`E23 = 65%`), `$31.2M` is posted via L/Cs (`O37`) and `$16.8M` sits in [Restricted Cash](glossary.md#restricted-cash) (`O38`), requiring `$1,040.4M` of Sponsor Common Equity (`54.1%` Levered IRR).
3. Set `E23` to `0%` (all cash) and Sponsor Equity rises to `$1,058.3M` (`53.1%` Levered IRR). Set `E23` to `100%` (all L/Cs) and Sponsor Equity drops to `$1,030.7M` (`54.6%` Levered IRR). Restore `E23 = 65%`.

Use **Peak collateral and year-end** from Summary to view the three balances side by side at each measurement date. Use **Phase handoff** to trace base and effective dates, provisioned utility power, and the applicable site action. The prerequisite lead time provides planning context for the phase dates.

Replacing cash utility deposits with a `175 bps` Standby L/C facility frees `$27.6M` of upfront common equity (`$1,058.3M` vs. `$1,030.7M`) and adds `150 bps` to Levered IRR.

<a id="corporate-roll-up-scale-a-multi-campus-portfolio"></a>

## 5. Roll up a multi-campus portfolio (`Tab 7`)

Open **Corporate Roll-Up** (`Tab 7`) to scale `1` to `N` variable-size data centers across regional clusters under one parent [HoldCo](glossary.md#holdco):

1. **Managed vs. consolidated megawatts (`Rows 6-11`, `25-31`):** Five active clusters (`13` modular data centers from `50 MW` to `125 MW` each) total `1,200 MW` of managed IT capacity (`D29`) inside a `2,975 MW` development pipeline (`D31`). Because Cluster 4 (`4` data centers x `100 MW` = `400 MW` PropCo) is an unconsolidated `25%` [Equity-Method JV](glossary.md#asc-323) (`I9 = 3`, `J9 = 25%`), GAAP consolidated capacity (`D30`) is `800 MW`.
2. **Switch JV consolidation (`I9` and `J9`):** Change Cluster 4 from `I9 = 3`, `J9 = 25%` to `I9 = 1`, `J9 = 100%` (Wholly-Owned). Consolidated active capacity (`D30`) rises to `1,200 MW` and 10-year Consolidated Revenue (`D38`) increases from `$153,464.3M` to `$162,802.0M`. Restore `I9 = 3` and `J9 = 25%`.

Equity-method JVs (`Mode 3`) keep non-recourse site debt off the parent Balance Sheet while contributing HoldCo management fees (`D18`) and after-tax net earnings (`Row 44`).

## 6. Print or export the four-page summary

Select **Summary** alone, then choose **File -> Print -> Active Sheets** in portrait. Confirm four pages in Print Preview, ending with **Active Model Assumptions**, and save the PDF before testing your next scenario. [Tested paper sizes and app builds](development/desktop-verification.md)

## If something does not work

| Symptom | Fix |
| --- | --- |
| Outputs do not change after editing **Inputs** | Set Excel calculation to **Automatic** (`Formulas -> Calculation Options -> Automatic`). |
| Excel blocks typing in a cell | Edit only blue cells on **Inputs**, **Pre-NTP & Queue Security**, **Corporate Roll-Up**, **Chip & Cooling Specs**, or **Sensitivities** (or click **Review -> Unprotect Sheet** in a local copy). |
| `Summary` or `Checks` shows `AUTO-RETROFIT` or `SLAB-UPGRADED` | Rack `kW` or weight exceeds the hall's native limit (`CHK-08` / `CHK-09`). Select a higher Cooling Tier on **Inputs** or keep the automatic upgrade CapEx. |
| `Checks` shows `REVIEW` or `FAIL` | Look up the code. `CHK-10` tests the required [DSCR](glossary.md#dscr) floor. `ADV-01` advises on [Debt Yield](glossary.md#debt-yield) separately. `CHK-11` flags invalid pasted inputs, `CHK-12` checks collateral and accounting, and `CHK-13` checks the corporate roll-up. `ADV-02` shows the air screen and calls for site review. |
| Jump link does not switch tabs | Click the target tab directly along the bottom worksheet bar. |
| Print preview splits columns across pages | Select **Summary** alone and check portrait orientation and Letter paper size. Confirm four pages in preview. |

[Report an issue](https://github.com/Jon-275/datacenter-cloud-model/issues/new/choose) using synthetic numbers only; never upload private workbooks.
