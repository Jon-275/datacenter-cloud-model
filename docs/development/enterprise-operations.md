# Enterprise release governance, desktop deployment and usability protocol

Operational controls for releasing, deploying, auditing, and usability-testing `datacenter-neocloud-model.xlsx`, `datacenter-ic-example.pdf`, and the companion static site.

[Documentation hub](../README.md) · [Glossary](../glossary.md) · [Build and test guide](../../tests/README.md) · [Model contracts](model-contracts.md)

## 1. Roles and separation of duties

Record four sign-offs on the release pull request.

| Role | Responsibility | Required exit evidence |
| --- | --- | --- |
| **Release Maintainer** | Cuts a deterministic release from reviewed `main` and verifies `SHA256SUMS.txt` and site download hashes. | Two clean builds match byte-for-byte. `devloop doctor --check` and CI pass. |
| **Financial & Claims Auditor** | Verifies 3-statement balance, Python/Excel parity across 164+ states, PDF reconciliation, and glossary/claim checks. | `verify_workbook.py`, `test_contracts_and_invariants.py`, `test_prentp_and_corporate_rollup.py`, `test_example_pdf.py`, and `test_docs_and_claims.py` pass. |
| **Enterprise Security & IT Owner** | Verifies macro-free `.xlsx` packaging, stripped metadata, synthetic-only inputs, and desktop compatibility. | `check_workbook_privacy.py --tracked` passes with zero external links, `/JS`, or `/URI` entries. |
| **UX & First-Use Lead** | Checks layout, protection, accessibility and both first-use studies. | `test_workbook_layout.py`, `test_workbook_protection.py`, and separate scorecards record the results. |

The [release sequencing decision](../decisions/0006-v020-first-use-sequencing.md) permitted the v0.2.0 study to follow publication. Its coded results remain outstanding with the UX lead. Keep that record separate from the current candidate. The six tasks and scoring target still apply.

## 2. Deterministic release artifacts and SHA-256 chain of custody

1. **Workbook integrity.** Deliver a macro-free `.xlsx` with visible formulas, automatic calculation, `fullCalcOnLoad="1"` and a verified cached value for every formula. Reject missing or stale values, errors and circular references before replacing a valid file.
2. **Bit-for-bit reproducibility.** GitHub CI rebuilds the workbook, report, and five previews twice on Ubuntu 24.04 x64 with the system Python 3.12 and dependencies in `uv.lock`. It compares both clean builds with the tracked files. Desktop qualification uses those exact workbook bytes.
3. **Release bundle.** Each GitHub Release attaches the workbook, tagged PDF, license, five PNG previews, release manifest, and SHA-256 inventory. The staged site and GitHub release checks reconcile those files to the reviewed source. The deployed-site verifier checks the public files again after Pages activation.

## 3. Desktop IT compatibility and rollback

Use the [current desktop checks](v070-verification.md#desktop-checks) for v0.7.0. Retain the [v0.6.0 desktop evidence](v060-verification.md#desktop-checks) with its matching manifest. For each candidate, record the Excel build, platform, date and workbook digest. Mark a platform verified only after testing that file.

1. Open a fresh copy in a new Excel instance. Record open, edit, full calculation and print times. Measure build times separately for [diagnosis](../decisions/0008-build-timing.md).
2. Check that keyboard navigation reaches the editable cells. Confirm that formula cells remain visible and protected without a password. Try an invalid paste and verify that Checks names the issue. Reset the example, save, reopen and reconcile the results.
3. Select Summary alone. Verify four portrait pages, the active case, evidence, open items and complete figures. Record the paper size and compare the export to the recalculated workbook.
4. If a defect affects the live site, follow [deployment recovery](../publishing.md#recover-a-verified-deployment). Reproduce calculation errors with synthetic inputs and add a regression test before correcting the build.

## 4. Confidentiality and synthetic data controls

- **Tracked privacy gate (`tools/check_workbook_privacy.py`):** Blocks extra staged spreadsheets, `vbaProject.bin`, `externalLinks`, `connections`, `printerSettings`, `comments`, `custom.xml`, populated `core.xml` identity fields, unused `sharedStrings`, local paths (`/Users/`, `C:\`, `OneDrive`), emails, and any input value differing from synthetic `DEAL_PRESETS`.
- **Private deal copies:** Save working deal files outside the git repository before entering customer names, colocation quotes, or lender terms. GitHub issue templates require synthetic 100 MW inputs only.

## 5. Five-participant first-use usability benchmark

Use five first-time evaluators from finance, pricing and credit. Include a keyboard-only run. Each starts with an untouched synthetic workbook. At least **4 of 5** must finish all six tasks correctly within **7 minutes** without hints. Give the evaluator only the task. Keep the expected results with the scorer.

| Task | Scoring check |
| --- | --- |
| 1. Review the baseline | Identify the 100 MW self-build, year-three GAAP and burdened gross margins, project and sponsor returns, model integrity, coverage and debt yield. |
| 2. Compare a lease | Choose Leased colo in `Inputs!C4`. Explain the changes in peak debt, unit cost and burdened margin. |
| 3. Check cooling or useful life | Explain the cooling and floor changes for Retrofit, or compare four and six years of GPU life and distinguish the two margins. |
| 4. Change pre-construction collateral | On Pre-NTP & Queue Security, compare the 3.69 short tons of annual NOx in `D15` to the screen. Explain why air review remains open. Show how changing `E23` from 0% to 100% replaces restricted cash with letters of credit. |
| 5. Reconcile ownership | On Corporate Roll-Up, reconcile 1,200 MW managed to 800 MW consolidated. Set `I9` to Wholly owned and `J9` to 100%. Confirm 1,200 MW consolidated. Restore Equity-method JV and 25%, then verify capacity and cash. |
| 6. Preview Summary | Select only Summary. Show all four portrait pages and locate the key assumptions on page four. |

## 6. Timed investment review

Use ten independent first-time evaluators across finance, credit and operations. Include a keyboard-only run and exclude designers. Give each evaluator a fresh workbook and fictional terms. Keep expected figures with the scorer. Time each task from prompt to correct answer.

| Task | Limit | Scoring check |
| --- | --- | --- |
| Identify the investment | 2 minutes | Name the deal, model, return, peak debt and main open issue. |
| Enter a new offer | 10 minutes | Confirm units, effective rate and missing evidence. Leave other deals unchanged. |
| Compare Base and Downside | 2 minutes | Explain the changes in return, equity and coverage for the same offer. |
| Identify the largest risks | 3 minutes | Rank the drivers and distinguish a failed test from missing evidence. Assign the next action. |
| Prepare the report | 5 minutes | Preview and save all four pages for the active case, including assumptions and open items. |

Report each task separately. The target is **9 of 10** completing every task on time without coaching or technical guides. Record the workbook digest, access method, elapsed times, errors, first obstacle, hints and help consulted. Mark file inspection, assisted work and unavailable interface actions separately from unaided Excel completion. Investigate each incorrect financial conclusion. Retest changes with fresh evaluators. Keep the two scorecards separate.
