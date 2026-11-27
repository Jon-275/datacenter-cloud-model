# Datacenter desktop verification

[Contribution plan](contribution-plan.md) · [Enterprise operations](enterprise-operations.md)

## November 27, 2026

We tested the exact synthetic workbook served by GitHub Pages on Apple Silicon macOS 26.7.3 (25G342). The live manifest and the downloaded workbook and report matched the approved source at `75be49e9c17ad2914faafe9605ca8a6a90d2121c`. The manifest has no release tag. [Workbook download](https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-neocloud-model.xlsx) · [Published PDF](https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-ic-example.pdf)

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

## Rebuilt candidate · November 27, 2026

We repeated the desktop checks on the rebuilt synthetic workbook on the same Apple Silicon Mac and application builds listed above. Each app opened on **Start Here**. This evidence applies to the workbook below. The public download still points to the earlier snapshot, whose platform statuses in the release manifest remain unverified. Excel for Windows was unverified for both artifacts.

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
