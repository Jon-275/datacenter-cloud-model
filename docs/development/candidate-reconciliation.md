# Model reconciliation for the next release

December 16, 2026 · [Calculation methods](../model-methods.md) · [Test procedures](../../tests/README.md)

## What changed for investors

These examples use the same inputs as v0.4.0. Dollar amounts are in millions. The project cash flows exclude construction interest and its depreciation. At sale the project settles unearned customer advances and unpaid equipment bills. A liquidation also collects trade receivables and pays operating invoices at face value.

| Base deal | Prior project NPV | Revised project NPV | Change | Prior project IRR | Revised project IRR | Peak debt | Years 3–6 DSCR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 4,289.22 | 4,255.40 | -33.82 | 29.77% | 29.81% | 2,488.67 | 2.55x |
| 2 | 3,922.91 | 3,883.53 | -39.39 | 39.27% | 39.17% | 1,645.63 | 2.86x |
| 3 | 9,763.09 | 9,778.46 | +15.37 | 49.74% | 49.95% | 1,814.86 | 5.00x |
| 4 | 1,340.36 | 1,355.43 | +15.07 | 19.97% | 20.21% | 812.25 | 1.85x |
| 5 | 4,344.33 | 4,309.83 | -34.49 | 30.58% | 30.63% | 2,452.18 | 2.55x |

Changes use unrounded values. For Deal 1, removing $18.88 of construction interest and its depreciation adds $15.63 to project NPV. Settling $122.56 of deferred revenue at exit costs $49.45 in present value. The change in early cash flows lifts IRR slightly even as NPV falls.

Across all five deals and four standard scenarios, campus sponsor NPV, sponsor IRR, peak debt and combined lender coverage agree with v0.4.0 within 0.000001 in model units. The new quarterly low is a separate diagnostic. For Deal 1 it is 2.12x in Q3 2030. Changing the covenant years disables the difference against a reference that uses another period.

## Parent equity

The model now calculates each campus at its own size and age. It charges management fees to the JV, holds financing proceeds until needed and pays claims before distributing sale proceeds. Expired operating rights carry no continuing earnings without renewal.

| Default portfolio at a 14.5% discount rate | v0.4.0 | Candidate | Change |
| --- | ---: | ---: | ---: |
| Present value of quarters 1–39 | 12,471.12 | 11,789.56 | -681.56 |
| Present value of quarter 40, including sale | 19,666.01 | 20,807.07 | +1,141.06 |
| Equity NPV | 32,137.13 | 32,596.63 | +459.50 |

Total negative quarterly equity flows increased from $5,062.24 to $6,789.32. More value arrives at closing. Parent equity IRR fell from 68.56% to 60.57%. HoldCo cash taxes remain estimates based on book earnings. The model assumes limited liability and displays any unpaid parent claims separately.

## Desktop checks

The source workbook is from [the candidate build](https://github.com/Jon-275/datacenter-cloud-model/commit/f1552a551e9af188bd17bb785fae6971296960e1). Two offline Ubuntu builds matched on the workbook, four-page PDF and five previews. The prior workbook SHA-256 was `afd0a38ab93c1105ea840c58e243756c5b0016c83bd8f7045e4f989913c6bb03`.

| Candidate artifact | SHA-256 |
| --- | --- |
| Workbook | `7ac90aec9c3a7c2ea08d858ae1dc7df80ad198be53c44b643a792490966e0b6d` |
| Summary PDF | `76896e8e28026729ce4e3fa4095ddba8cb63c59d2ec538f67b028ab89cd6549a` |

Excel for Mac 16.118 (16.118.26121439) and LibreOffice Calc 26.8.3.1 each matched 2,356 distinct cell comparisons across 22 cases. Excel recalculated a separate copy, restored the starting values and printed four Summary pages. Calc recalculated copies with all formula caches removed. Each application agreed with the workbook evaluator on the tested statuses and within $0.01 million on cash flows.

The tests covered the base case and walkthrough, expiring and renewed leases, delayed starts, a zero-size profile, an excessive advance, a small site, loan and tax controls, JV and minority ownership, covenant windows, payment at closing and a debt-free case. All cases included the ten annual sale illustrations. Seven cases included every quarter of revenue, tax, parent cash and project and sponsor returns. The [workbook regression tests](../../tests/test_audit_workbook.py) include the original audit failures.
