# Datacenter desktop verification

[Contribution plan](contribution-plan.md) · [Enterprise operations](enterprise-operations.md)

## November 27, 2026

We tested the exact synthetic workbook served by GitHub Pages on Apple Silicon macOS 26.7.3 (25G342). The live manifest and the downloaded workbook and report matched the approved source at `75be49e9c17ad2914faafe9605ca8a6a90d2121c`. That manifest had no release tag. [Earlier workbook](https://github.com/Jon-275/datacenter-cloud-model/blob/75be49e9c17ad2914faafe9605ca8a6a90d2121c/workbook/datacenter-neocloud-model.xlsx) · [Earlier report](https://github.com/Jon-275/datacenter-cloud-model/blob/75be49e9c17ad2914faafe9605ca8a6a90d2121c/docs/examples/datacenter-ic-example.pdf)

| Artifact | SHA-256 |
| --- | --- |
| Downloaded workbook | `30550fa888d286c94a4522fdcdb2ae395384ded48bd8de64e58843a78e012de4` |
| Published example PDF | `e891a47566f61468499dd7e77811577358916d6408a59a2deb84a16500e79455` |

| Application | Build | Result |
| --- | --- | --- |
| Microsoft Excel for Mac | 16.115.2, bundle build 16.115.26112215 | Scenario values and covenant verdicts matched. Native print qualification is open because page 4 clips the audit line. |
| LibreOffice Calc for Mac | 26.8.3.1 ARM64, build `861effc5289d539f15c4c18d1ba8579ffd78728b` | Covenant verdicts matched. The downside IRRs displayed as zero, and native page 4 clips the audit line. |
| Microsoft Excel for Windows | Unverified | No run. |

### Input, Summary, and covenant

Both apps opened on **Start Here**. On a separate copy per app, we switched from Deal 1 to Deal 2, then returned to Deal 1 and selected Downside. We changed the downside pricing multiplier in `Inputs!G120` from `0.85` to `0.40`, leaving the `1.25x` floor in place. Restoring both inputs recovered the published base values and verdict. Excel used automatic calculation. Calc used a separate desktop profile and recalculated after each edit.

| State | Project IRR | Equity IRR | TCO vs. rate per chip-hour | Stabilized DSCR | Covenant |
| --- | ---: | ---: | --- | ---: | --- |
| Deal 1, self-build base | 29.77% | 54.07% | $2.79 vs. $5.45 | 2.548578x | PASS |
| Deal 2, leased colocation base | 39.27% | 69.73% | $2.75 vs. $5.45 | 2.819852x | PASS |
| Deal 1, downside pricing at 0.40 | −6.91% | −16.35% | $2.94 vs. $2.18 | 0.968139x | REVIEW |
| Restored Deal 1 base | 29.77% | 54.07% | $2.79 vs. $5.45 | 2.548578x | PASS |

The table shows the independent evaluator results, which Excel matched. We compared 348 fields per app across the four states and the two print snapshots. These included Summary headlines, return and unit cost cells, the covenant and master verdicts, and 16 quarters of CFADS and cash debt service. We independently summed the cash flows and debt service before dividing. In the warning case, $1,993.433M of CFADS divided by $2,059.036M of cash debt service gave `0.968139x`. `Checks!D15` showed `REVIEW` and `Checks!D18` showed `REVIEW — COVENANT WARNING` in both apps.

**Calc downside discrepancy.** Calc showed `0.0%` in the Summary headline and both IRR cells. This repeated at export. The other sampled fields reconciled, apart from equivalent capacity display formats such as `100 MW` and `100. MW`. A disposable probe applied raw `IRR` to the same 40 quarterly project and sponsor cash flows. Calc returned error 523 with the default guess. The released formulas in `Valuation & Returns!D19` and `D22` hide that error with `IFERROR(...,0)`. An explicit `-0.05` quarterly guess produced annualized returns of `-6.9101%` and `-16.3492%`, matching Excel and the independent evaluator. This probe changed only the disposable test copy.

### PDF checks

The published, tagged PDF passed the seven report tests and visual review of four portrait Letter pages. Page 1 showed the base return and unit-cost values. Page 3 showed `2.55x` against the `1.25x` floor, and page 4 showed the full audit sign-off and scenario signature.

For the native exports we activated Summary and hid the other tabs in disposable copies, keeping the original `B2:I148` print area. Each baseline and downside export produced four portrait Letter pages. We extracted the figures and inspected the rendered pages.

- Page 1 showed the base values on both apps. Both downside exports printed the covenant warning and `0.97x` against `1.25x`. The Calc downside PDF carried the workbook's incorrect zero IRRs.
- Page 3 showed the base and downside covenant figures against the same floor.
- Page 4 showed the assumptions heading and audit verdict. Both apps visually clipped the trailing scenario signature from the long merged `Summary!B148` line. Excel's PDF text layer retained the full text even where it was clipped on the page.

| Native export | SHA-256 |
| --- | --- |
| Excel baseline | `ebb33f0f3e2f29660ff19ee11391d2369b3ae8cfaea2e39b9e3ab0db1fdc329b` |
| Excel downside | `0608c96582ffc941818b0084c7e8515502bc7d407af3a1132955346694ce1c5f` |
| Calc baseline | `374db96132ad92dcec39f8740be57b556d2ebde04848a5a7fd422726cc94efd1` |
| Calc downside | `8e8af9214a33d283bcb93f81e6b5d66656a1af8e9124c2a7ce1541c19140eca4` |

The release manifest stays unverified for all three platforms. Qualification requires correcting the Calc return calculation and making the full audit signature visible on native prints, then rerunning the tests against the rebuilt artifact. This run covered Letter only.

## Rebuilt candidate, November 27, 2026

We repeated the desktop checks on the rebuilt synthetic workbook on the same Apple Silicon Mac and application builds listed above. Each app opened on **Start Here**. This evidence applies to the workbook below. At the time, the public download pointed to the earlier snapshot, and its manifest listed all platforms as unverified. Excel for Windows was unverified for both artifacts.

| Rebuilt artifact | SHA-256 |
| --- | --- |
| Workbook | `571e0e470e063a2fbe897478e390d6369a32691c7e30e7c4e8fce1bf9420ae98` |
| Tagged example PDF | `cda88ba3f362685b0c6272e1f921f2911942ada3e9edcc862479e9a32def31c2` |

### Calculation and covenant

Both project and equity IRR formulas try the original solve first and retry with a quarterly guess of `-0.05` if it fails. If both solves fail, Valuation and Summary display `N/A`. A solved zero still displays as 0.0% on Summary.

| State | Project IRR | Equity IRR | Stabilized DSCR | Covenant |
| --- | ---: | ---: | ---: | --- |
| Deal 1, self-build base | 29.77% | 54.07% | 2.548578x | PASS |
| Deal 2, leased colocation base | 39.27% | 69.73% | 2.819852x | PASS |
| Deal 1, downside pricing at 0.40 | −6.91% | −16.35% | 0.968139x | REVIEW |
| Deal 1, downside pricing at 0.05 | N/A | N/A | −0.217405x | REVIEW |
| Restored Deal 1 base | 29.77% | 54.07% | 2.548578x | PASS |

Mac Excel and Calc matched the independent evaluator on 413 fields per app across the five states and two Letter print snapshots. The largest absolute numeric differences were `2.43e-11` in Excel and `3.64e-12` in Calc. In the 0.40 downside, summing the 16 stabilized quarters gave $1,993.433M of CFADS and $2,059.036M of cash debt service. Both apps showed `0.968139x` against the `1.25x` floor and returned `REVIEW — COVENANT WARNING`.

### PDF and page 4

We extracted the text and inspected the rendered pages of the base and downside Summary PDFs. Both apps produced four portrait Letter pages. Page 1 showed the base returns or both negative downside returns. Pages 1 and 3 showed the downside covenant warning or its ratio and floor. Page 4 showed the assumptions, the complete scenario signature through `|Life=5y|MW=100.0`, and the matching audit verdict on its own row. The regenerated tagged example PDF also showed the full signature and base verdict on page 4.

| Native Letter export | SHA-256 |
| --- | --- |
| Excel base | `d7255cec20bc4685dc0d88c9976692e3c219bf14053a5b3374873c3be2be1ff4` |
| Excel downside | `ed5d2f31d12582ae22f8866ed67341d32b06960cd6c4acf8dc0743beaad75377` |
| Calc base | `a9472b60ce57ebb5012e606fd957c5de24f288589852f68b723ecd740de7ebf4` |
| Calc downside | `32b7ca64d7805ba2a0f4d0c8835f406d53227aa65054ac1574bfa120bd588e9a` |

We also changed only the Summary paper size to A4 on a disposable copy. Calc produced four portrait A4 pages for both cases and showed the full signature and verdict on page 4. Excel's automation timed out at opening the A4 copy, so Mac Excel print evidence covers Letter.

## Workbook UX candidate

November 27, 2026. We tested the rebuilt synthetic workbook on the same Apple Silicon Mac and app builds listed above. The changes separate model integrity, required DSCR, the debt-yield advisory, and engineering adjustments. At the time, the public download pointed to the earlier workbook. Windows remains unverified, and this run covers Letter paper.

| Rebuilt artifact | SHA-256 |
| --- | --- |
| Workbook | `5808aeb71a0e0d2ab8e086932c17f86956fa054c8760d3d7c5ed9952a3292f9e` |
| Tagged example PDF | `f973f85cb08d8f85dcbcd820424c2e0aae7f574cea831ba61d0de5ee8106d920` |

| Case | Result |
| --- | --- |
| Base and restored base | Model integrity passes, DSCR is 2.55x against 1.25x, and debt yield is 82.95% against 9.50%. |
| DSCR warning only | DSCR shows `REVIEW` at 0.97x against 1.25x. Debt yield passes at 41.31% against 9.50%. |
| Debt-yield advisory only | DSCR passes at 0.97x against 0.90x. Debt yield shows `REVIEW` at 41.31% against 50.00%. The master result in Checks stays `ALL CHECKS PASS`. |
| Both lender reviews | DSCR shows `REVIEW` at 0.97x against 1.25x, and debt yield shows `REVIEW` at 41.31% against 50.00%. |
| Equal when rounded | Both ratios are below their thresholds at full precision. The report marks both displayed comparisons as rounded: 0.97x against 0.97x and 41.31% against 41.31%. |
| Deal 5 engineering case | Both lender checks pass. The report shows `AUTO-RETROFIT` and `SLAB-UPGRADED` separately. |
| All-equity case | The report shows `N/A` for both ratios under the existing materiality rules. Required checks retain their passing result. |
| Invalid input | A direct cell entry of 50.10% for the debt-yield target triggers `CHK-11` and an audit failure. Both lender checks still pass in this case. |

The warning fixtures kept the 0.40 downside pricing multiplier fixed and varied the two active lender thresholds independently. We compared the model results before and after the rebuild across the base and warning fixtures. Numerical values and the underlying check formulas were unchanged.

The final workbook contains 11 Summary links with matching labels and destinations. The Corporate Roll-Up link resolves to its worksheet. Both print instructions have no hyperlink and sit outside the print area. The four-page tagged report uses titles that describe its plotted series. We also built disposable tagged reports for both standalone warnings, the combined and rounded warnings, the engineering flags, all-equity and audit failure.

Mac Excel matched 486 captured values and Calc matched 288 against the independent evaluator. Both restored the base values. Eight Excel exports and nine Calc exports each produced four portrait Letter pages. On pages 1, 3 and 4 we verified yellow fill and explicit text for either lender review, red fill and explicit text for audit failure, and the full scenario context and audit text on page 4. Mac Excel's deepest downside also displayed both IRRs as `N/A`.

| Representative native Letter export | Mac Excel SHA-256 | Calc SHA-256 |
| --- | --- | --- |
| Base | `18c3e16cff12e2b6a709468700a70826b73b762ee23ea3d83d03842ee64d1bf6` | `9a1920b4a5a39af5293fdb477139853060d2f847e457bcfe7a39816bcb7144b9` |
| Advisory only | `b5686e7f0a1365397f0663f805deedb8de8011ac064a1919ffd9c97057cd0f00` | `ec96acb52f85843beb554a5e4f3b79bd8112077e02c84a54f601d61b1f966f75` |
| Both lender reviews | `64e396cd852e78818adcc61c43d8d3337f8e60a6979f9da05c7efcc58adb21c5` | `dad4322a3812fea15ffabc7f2ccc43842ec06d081a56b197e49388ee242a356d` |
| Equal when rounded | `707c4ba9641699228b81fa25c3b792e6b387cedbab8426a3222c4cea10e286b7` | `d1403dcc4bd3f5a03af89f27f95dbc311421f1c28f31c4284b75d3df5325158e` |
| Invalid input | `5c61b3369152af9229952357e521f9b6cd9f981391e3e243ba1be034de6ca318` | `e1059987d97739217ad535ca999c55d5606a02528b780e77e8973b8f5f49f254` |

## Workbook first-use candidate

November 27, 2026. We exercised the rebuilt workbook with synthetic data on the same Apple Silicon Mac and app builds listed above. The prior workbook (`5808aeb71a0e0d2ab8e086932c17f86956fa054c8760d3d7c5ed9952a3292f9e`) is the comparison baseline.

| Rebuilt artifact | SHA-256 |
| --- | --- |
| Workbook | `584c3b413861ebafa27079246aaf5b5fc72cf266fb0dcbb743ca0af24baeffcf` |
| Tagged example PDF | `f973f85cb08d8f85dcbcd820424c2e0aae7f574cea831ba61d0de5ee8106d920` |

**Visual hierarchy.** Start Here reduced its literal copy from 267 words to 75. In Inputs `A1:J126`, occupied cells with solid base fills fell from 708 to 113, and cells with borders on all four sides fell from 1,064 to 2. These counts exclude conditional highlighting. The names beside `C4` and `C5` identify the active deal and scenario and show which columns to edit. All 52 validation rules matched the baseline. So did the editable values and coordinates and the financial formulas. The only formula changes were the two display labels and their positions. Row groups remain expanded during first use.

**Mac Excel.** The workbook opened on Start Here. We followed **Review the sample**, **Edit assumptions**, **Scenario drivers**, and **Review Summary** using the workbook's links. The frozen Inputs controls and section links were visible without horizontal scrolling at 100% and 125% zoom in a 1366 × 768-point window. Deal 2 and Downside named columns F and G, and Excel rendered the selected source fills. Changing `F12` preserved the same row in the other deals and changing `G120` updated Summary. Direct input that simulated a paste triggered `CHK-11`. Fractional selector values displayed explicit invalid labels and cleared the affected source fill. Restoring the selectors and edited values recovered 29.8% project IRR, 54.1% equity IRR and the original DSCR. The Excel scripting interface followed the links, but the desktop did not respond to the injected navigation keys. Keyboard-only operation remains unverified.

**Mac Calc.** All three main Start Here links and six Inputs links fit at 100% and 125% zoom in a 1366 × 768-pixel window. The optional Start Here links require vertical scrolling at 125%. Calc imported and resolved all 13 tested internal links to their expected cells through its controller. Deal 2 and Downside rendered shading in `F12` and `G120`. Editing only `F22` and `G120` changed project IRR from 24.4% to −17.7%. A direct invalid entry triggered an audit failure. Invalid selector values removed their source fills and showed invalid labels. Resetting the edited cells and selectors restored the audit pass and 29.8% project IRR. The disposable workbook saved in Calc. The isolated desktop run verified imported links and their destinations through the Calc controller. Click and keyboard activation remain unverified.

| Native Letter Summary export | SHA-256 |
| --- | --- |
| Mac Excel | `da2f1ac1188358d7af89ea6f657b16dae2ffb05f02d59513c09db28225dfe7ea` |
| Mac Calc | `9d3039a05b52cfefa793d5327315379a43fac3a02ee4e581d7ca5cd0f5cd834f` |

Both native exports contained four portrait Letter pages. The generated PDF and five report previews matched the comparison baseline.

| Mac desktop timing | Prior workbook | First-use candidate |
| --- | ---: | ---: |
| Calc fresh-profile open, median of 10 | 1,491 ms | 1,531 ms |
| Calc warm selector edit and full recalculation, median | 24.05 ms | 23.62 ms |
| Calc warm edit and full recalculation, p95 | 30.83 ms | 29.98 ms |
| Calc save, median of six | 337 ms | 345 ms |
| Calc four-page Letter export, median of six | 67.61 ms | 64.54 ms |
| Excel 30 warm selector edits and Summary reads | 8.13 s | 8.27 s |

The paired Calc runs alternated exact workbook copies and captured 180 warm edits per workbook. The Excel batch measures automation calls and live Summary reads with automatic calculation enabled. Excel was already open with other workbooks. The measurements do not include separate Excel process starts or save timings. The measurements are engineering timings. The five-participant first-use study is still pending, and Excel for Windows remains unverified. At the time of this run, GitHub Pages served the earlier pinned downloads.

## Summary layout candidate

This verification covers the rebuilt repository workbook, the tagged report, and native portrait Letter exports. The layout carries the active deal and scenario on all four pages. It uses the active operating mode to choose the cost and price units. The required Years 3–6 coverage test and Year 3 Q4 debt-yield advisory remain separate.

| Rebuilt layout artifact | SHA-256 |
| --- | --- |
| Workbook | `0c89db2ff1c78567a0d7578b78b1d77946080bf1001becdf983117185beae068` |
| Tagged example PDF | `f0261e6d21afbbd8b1aaef14593f13f22698d2403e9f1516d5ab7555bcb7675c` |
| Native Calc Letter PDF | `035c459702339f5a393b7e87b159f0aea9a8096d3eab22683ec6ebcdac27f19a` |

Calc 26.8.3.1 exported four portrait Letter pages. The active case appears on each page, and the printed assumptions include the full stress, capacity, preferred financing, and terminal value entries. The fourth page retains separate context and audit lines. The tagged report has four bookmarks in page order. Final native chart and plot evidence is for the separate shared-chart build. Windows remains unverified.

## Aligned Summary charts

Workbook SHA-256 `0b9997a8682411cfa8b44c1f708936d9532733985cf4e3943d83e6979265fa0e`. Tagged PDF SHA-256 `2fe0eb31791b730b829296f15f4d0e2c8d461f18bc49cc2597800dc0e9c17440`. Calc base Letter PDF SHA-256 `2569cb292b4f51b846f24d8fb6e5e6a01561b099ec300d512aefeeca3066a83f`.

The workbook and tagged report share fiscal-year and accelerator labels, source values, units and the active DSCR floor. The floor applies to the combined Years 3–6 test. An asterisk marks each year without material debt service. The independent checks use the owning schedules to verify the chart values and PDF positions. Windows remained unverified during this run. The public bundle was still the earlier pinned snapshot.

Calc exported four portrait pages in six Letter cases and one A4 delay case. The full case and audit context and all assumption values remained visible. In the changed-floor case, all ten floor points read 1.70x. In the all-equity case, all ten annual slots were blank and their fiscal labels carried an asterisk.

Excel for Mac 16.115.2 matched 380 chart slots and 135 live Summary cells across five cases. Its three chart anchors fit the intended page sections, and each chart used one value axis. The Excel chart API returns zero for formula-blank inputs. The annual categories flag those periods and the report shows `N/A` in the annual table. Mac Excel exported four portrait Letter pages in each of the base, delayed retrofit, combined lender review, and all-equity cases. All 16 pages were inspected. The fourth pages retained the full context and audit lines. The base export SHA-256 is `cdb3f2f8cb95314e35615371ecbbc9a3cb28528f63c23a71e9eb4a656a391cd0`.

## Supporting-sheet navigation

Workbook SHA-256 `9e2b2c0e9745710251728326f9fd8ae8e1902759dc863ec4b2f74c49c03aebc8`. Two builds matched the tracked workbook. The tagged PDF and all five previews reproduced byte for byte from the candidate.

Mac Excel 16.115.2 followed all 79 sheet links to their expected cells. Calc 26.8.3.1 imported all 79 link destinations and reached those cells through its native controller. The Calc check used controller selection. Physical link clicks were outside its scope.

Capacity & Power opened with all 40 quarterly columns hidden in both apps. Each native outline opened all 40 columns and returned to the annual view on the protected sheet. The annual and quarterly values were preserved. Use outline level `2` before selecting **Quarterly**. The other seven schedules open with their quarterly columns visible.

Both apps exported four portrait Letter Summary pages with complete scenario context and audit text. The base native Excel PDF SHA-256 is `1f993e8ce54907c868ce3330808bf246dc0314d203831091b1234083ed446a15`. The base native Calc PDF SHA-256 is `8a3599c2a03c8cf8a586261d036e56c53a7f35a283233c402543cf8572910863`. Windows remains unverified. The participant study and release qualification are tracked separately.

## Release v0.2.0 desktop qualification

November 27, 2026. The exact release workbook SHA-256 is `9e2b2c0e9745710251728326f9fd8ae8e1902759dc863ec4b2f74c49c03aebc8`. The tagged four-page PDF SHA-256 is `2fe0eb31791b730b829296f15f4d0e2c8d461f18bc49cc2597800dc0e9c17440`. Two clean builds reproduced those artifacts and all five previews byte for byte. The checks used synthetic copies on Apple Silicon macOS 26.7.3 (25G342).

| Application | Tested build | Native print scope | Representative base Letter PDF SHA-256 |
| --- | --- | --- | --- |
| Excel for Mac | 16.115.2 | Nine four-page portrait Letter exports | `7ad96fd1f7fb7b1396a0e4141bcd5c5135ef3a174f2c39c376a9e57f0b26e3f6` |
| LibreOffice Calc for Mac | 26.8.3.1, build `861effc5289d539f15c4c18d1ba8579ffd78728b` | Ten four-page portrait Letter exports and one four-page A4 delay export | `cc24c58daf6fe1ca431057ebc15a6940d68549fcb28b774cdeac4fffa17473b9` |
| Excel for Windows | Unverified | No run | — |

The exports retained the active case, the full assumptions, and both audit lines. The checks included combined and isolated lender warnings, pasted invalid values simulated through direct entry, the delayed retrofit, the landlord case, and unavailable project and equity returns. Excel also printed the restored base case. Calc checked 836 chart slots, including intentional blanks, against the owning schedules. Both apps verified the protected 40-quarter outline. Excel followed all 79 supporting links. Calc verified the 79 imported destinations through its native controller.

Matched engineering timings compared the preceding chart-aligned candidate with the v0.2.0 workbook. The open test uses a fresh workbook copy in an already-running app. Each Calc open uses a fresh profile. Excel warm times include the automation call and the live Summary read. Save and export results are descriptive with three samples per workbook and app.

| Native measurement | Excel prior | Excel v0.2.0 | Calc prior | Calc v0.2.0 |
| --- | ---: | ---: | ---: | ---: |
| Workbook open median, 10 each | 1,419.33 ms | 1,437.86 ms | 1,584.51 ms | 1,561.28 ms |
| Warm edit and recalculate median | 767.62 ms | 771.74 ms | 22.00 ms | 23.23 ms |
| Warm edit and recalculate p95 | 807.04 ms | 809.62 ms | 27.83 ms | 29.40 ms |
| Disposable save median | 402.28 ms | 375.86 ms | 321.04 ms | 341.90 ms |
| Four-page Letter export median | 187.56 ms | 183.24 ms | 70.42 ms | 64.45 ms |

The warm tests used 60 Excel edits and 90 Calc edits per workbook. The five-participant study will use v0.2.0 after publication. The participant scorecard and keyboard-only usability results are pending. [Release sequencing decision](../decisions/0006-v020-first-use-sequencing.md)

## Release v0.2.1 desktop qualification

November 27, 2026. Qualified the exact synthetic workbook from reviewed main commit `ef65aaec9544bda4eb461a1f2eb27d19ac112300`.

| Artifact | SHA-256 |
| --- | --- |
| Workbook | `79849df0954a97fdd98e0603898cfa6d11fd490d40525667b1030e86774cdbf4` |
| Four-page tagged report | `cbba49e61c50c7eb9e67755696c146646b2db64d5b9420627889939302971892` |

Mac Excel 16.115.2 and LibreOffice 26.8.3.1 861effc5289d539f15c4c18d1ba8579ffd78728b ran on Apple Silicon macOS. Excel for Windows remains unverified.

Each desktop engine saved and reopened 42 cases. The native comparison reconciled 42,408 numeric and status values. Excel produced 10 four-page Letter exports. Calc produced 24 four-page Letter exports. The native exports preserved the scenario signature, lender decisions and full audit line.

| Case | Verified result |
| --- | --- |
| Deal 1, Base | 29.76591% project IRR and 54.07374% equity IRR. |
| Eight-quarter GPU debt | Q9 debt ends at $0.00M. Q10 interest is $0.00M. |
| One-quarter contract | The unique annual equity IRR is -4.48094%. |
| Host lease ending at the Q40 exit | 25 MW remains in Q40 and continuing enterprise value is $0.00M. |
| Low-price IRR fallback | Project IRR is -39.02911%. Equity IRR is N/A. |
| Tenant cooling | Tenant design from Q2 requires review. |
| Cooling unit capacity | The 144 kW fixture requires 51 units. |
| Air planning | The 300 MW case estimates 11.08 short tons per year. Site review is required. |

Matched the v0.2.0 baseline and this candidate on the same host. The paired samples met the 10% timing tolerance.

| Measure | Mac Excel, prior → candidate | Calc, prior → candidate |
| --- | --- | --- |
| Fresh open median | 548.17 ms → 571.07 ms | 573.00 ms → 591.79 ms |
| Warm edit median | 34.11 ms → 33.78 ms | 17.15 ms → 18.68 ms |
| Warm edit p95 | 50.42 ms → 50.42 ms | 19.08 ms → 20.41 ms |

The participant study uses the checksum-verified v0.2.0 workbook. Coded results are pending.

## Release v0.3.0 desktop checks

December 4, 2026. Tests used disposable copies of the canonical Ubuntu workbook on Apple Silicon macOS 26.7.3 (25G342).

| Artifact | SHA-256 |
| --- | --- |
| Workbook | `23b7f8c6aa8f5d45bf26cd5209571916de801bd14d319316b07275a7590c612c` |
| Four-page tagged Deal 1 Base report | `afd839f6e406ab865268a27161830ab6a201a05c094cbd6f798d056d52656189` |

**Excel for Mac 16.115.3 (16.115.26112915).** The workbook opened on Start Here. Keyboard navigation reached Summary and Open reviews, returned from Checks, and reached the leased Downside pricing and fixed-reference controls. Editing the committed rate to $6.10 produced an effective $5.185 per chip-hour, 42.30% equity IRR and $1,727.9M peak debt. Saving and reopening the edited copy preserved the four inputs and results. Excel exported four portrait Letter pages. Pages 1, 2 and 4 show $5.185 per chip-hour. Native PDF SHA-256 `b38e671391c0a52c543b7a1be99a70961ffc423c83aef4f96205d32360246dae`. The case selectors, override and reference selection were restored to sample settings. All four long Checks names were readable at 100% zoom. Some navigation used Excel's Go To dialog.

**LibreOffice Calc for Mac 26.8.3.1.** Six cases opened, recalculated, saved, reopened, and exported to four portrait Letter pages. Cases were Deal 1 Base, leased Downside with $6.10 override, the $5.109 rate tie, landlord, delayed retrofit, and debt-free. The leased case printed $5.185 on pages 1, 2 and 4. Base PDF SHA-256 `db0df06e8a3e33d0b995a6b1334025d08e35df01185f66f21100d94475e8ae3c`. Leased Downside PDF SHA-256 `8e0ce6536687bad02acffcde6834b9484515593ce42c5b81087fc333351d75c7`.

**Excel for Windows.** Unverified. A Windows test host was unavailable.

### First-use benchmark

The release owner approved five independent agent evaluators for this release. Each completed all six tasks unaided within seven minutes. Completion times were 1:10, 0:56, 1:40, 1:33 and 1:33. They used the Mac-built workbook `ca8e9641d5d3196f59c56a12e33b5d12ca6f9506eb16c421014b8fa9ab2f5f11`. The canonical release workbook has identical formulas, text, links and layout. Fourteen numeric cache entries differ by at most 1.2e-14. A separate replay confirmed the findings on the canonical workbook. The agent results cover workflow discovery, calculations and saved print setup. Native application and accessibility evidence is recorded separately above.

## Release v0.3.1 desktop checks

December 4, 2026. Tested disposable copies of the Ubuntu 24.04 x64 workbook, SHA-256 `9a0e8318075f4abb639214ec0897494c798d51aec6a5f486f32f0f60faa7cd32`.

**Excel for Mac 16.115.3 (16.115.26112915).** Opened the workbook on Start Here and followed the links from Summary to the inputs and checks. For leased Downside, the $6.10 override produced $5.185 per chip-hour and $1,727.9M of peak debt. Checks and the Pre-NTP tab displayed pending host data. The Pre-NTP comparison threshold displayed N/A. Both evidence tabs linked directly back to open reviews. The Deal 2 Base snapshot returned 69.73% sponsor IRR versus 42.30% live, a gap of 27.44 percentage points. Four portrait Letter pages exported with the full Q7 visible on page 4. Native PDF SHA-256 `13543113ec091808b7354c4d6540be2efca8f969a2e661631c09f31ff3faee66`.

**LibreOffice Calc for Mac 26.8.3.1.** Deal 1 Base, leased Downside with the price override, and delayed retrofit opened, recalculated, saved, reopened, and exported to four portrait Letter pages. The leased case printed both $5.185 effective rates and the full Q7 on page 4. Native PDF SHA-256 `74ff5e8c71f6c4943a4057b5bb870643ab647b5fb021ff1264e3e8664cb4967f`.

**Excel for Windows.** Unverified. A Windows test host was unavailable.

Three agent evaluators independently downloaded the exact workbook from the staged website and followed the guide through edit, review, comparison, print, and reset. The desktop checks above are separate from the agent evaluation.

<a id="release-v040-desktop-checks"></a>

## Release v0.4.0 desktop checks

December 5, 2026. Tested disposable copies of the Ubuntu 24.04 x64 workbook, SHA-256 `afd0a38ab93c1105ea840c58e243756c5b0016c83bd8f7045e4f989913c6bb03`.

**Excel for Mac 16.115.3 (16.115.26112915).** Opened on Start Here in a separate Excel process. A full recalculation matched base sponsor IRR of 53.91%, peak debt of $2,488.7M, portfolio equity cash flow before exit of $33,928.4M, and equity NPV of $32,137.1M. The leased Downside walkthrough returned 42.03% sponsor IRR and $1,727.9M peak debt against the fixed 69.73% IRR. The low-demand self-build case sized the property loan at 22.38% of cost in both the active case and the accelerator benchmark. Restoring the edits returned the original result. Excel printed four Letter pages with the exit, property loan, and tax assumptions visible on page 4. Native PDF SHA-256 `62b5214fe813b8d6d8c177c25103328740e20cf8e614fe731bedb04bb34a0fc7`.

**LibreOfficeDev Calc 26.8.0.0.alpha0.** Seven copies recalculated with their formula caches cleared. The GPU debt spread, blended costs, and zero-demand cases matched the release checks. The low-demand property loan matched the 22.38% result in Excel. Both zero-demand cases kept powered idle load and displayed unavailable unit costs.
