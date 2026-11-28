# Enterprise release governance, desktop deployment and usability protocol

Operational controls for releasing, deploying, auditing, and usability-testing `datacenter-neocloud-model.xlsx`, `datacenter-ic-example.pdf`, and the companion static site.

[Documentation hub](../README.md) · [Glossary](../glossary.md) · [Build and test guide](../../tests/README.md) · [Model contracts](model-contracts.md)

## 1. Roles and separation of duties

Every tagged release records four sign-offs on the release pull request:

| Role | Responsibility | Required exit evidence |
| --- | --- | --- |
| **Release Maintainer** | Cuts a deterministic release from reviewed `main` and verifies `SHA256SUMS.txt` and site download hashes. | Two clean builds match byte-for-byte; `devloop doctor --check` and CI pass. |
| **Financial & Claims Auditor** | Verifies 3-statement balance, Python/Excel parity across 164+ states, PDF reconciliation, and glossary/claim checks. | `verify_workbook.py`, `test_contracts_and_invariants.py`, `test_prentp_and_corporate_rollup.py`, `test_example_pdf.py`, and `test_docs_and_claims.py` pass. |
| **Enterprise Security & IT Owner** | Verifies macro-free `.xlsx` packaging, stripped metadata, synthetic-only inputs, and desktop compatibility. | `check_workbook_privacy.py --tracked` passes with zero external links, `/JS`, or `/URI` entries. |
| **UX & First-Use Lead** | Runs layout, protection, accessibility, and 5-participant first-use usability checks. | `test_workbook_layout.py`, `test_workbook_protection.py`, and first-use scorecard pass. |

The v0.2.0 participant study uses the published workbook under the [release sequencing decision](../decisions/0006-v020-first-use-sequencing.md). The release review records the technical exit evidence and the pending scorecard.

## 2. Deterministic release artifacts and SHA-256 chain of custody

1. **Macro-free `.xlsx` distribution:** Pure OOXML `.xlsx` files (with `fullCalcOnLoad="1"` and cached `<v>` values) avoid VBA `vbaProject.bin` attack surface and IT macro blocks while keeping every formula visible.
2. **Bit-for-bit reproducibility.** GitHub CI rebuilds the workbook, report, and five previews twice on Ubuntu 24.04 x64 with the system Python 3.12 and dependencies in `uv.lock`. It compares both clean builds with the tracked files. Desktop qualification uses those exact workbook bytes.
3. **Release bundle.** Each GitHub Release attaches the workbook, tagged PDF, license, five PNG previews, release manifest, and SHA-256 inventory. The staged site and GitHub release checks reconcile those files to the reviewed source. The deployed-site verifier checks the public files again after Pages activation.

## 3. Desktop IT compatibility and rollback

- **Desktop qualification.** The desktop ledger records results separately for the public download and rebuilt candidates. Windows remains unverified. [Builds and evidence](desktop-verification.md)
- **Protected View and sheet protection:** Downloaded files open in Excel Protected View until trusted. Once enabled, passwordless `<sheetProtection>` prevents accidental formula edits while keeping formulas visible (`hidden="0"`) and allowing `Review -> Unprotect Sheet` with no password in private copies.
- **Print layout.** Select `Summary` alone and confirm four portrait pages in Print Preview. Columns B:I print, and column K holds screen-only directions and links. [Tested paper sizes](desktop-verification.md)
- **Rollback steps:** If a calculation defect surfaces after release, halt distribution of the affected tag and point links to the prior verified tag. Reproduce the issue on synthetic inputs, add a failing regression test, and cut a patch release after council review.

## 4. Confidentiality and synthetic data controls

- **Tracked privacy gate (`tools/check_workbook_privacy.py`):** Blocks extra staged spreadsheets, `vbaProject.bin`, `externalLinks`, `connections`, `printerSettings`, `comments`, `custom.xml`, populated `core.xml` identity fields, unused `sharedStrings`, local paths (`/Users/`, `C:\`, `OneDrive`), emails, and any input value differing from synthetic `DEAL_PRESETS`.
- **Private deal copies:** Save working deal files outside the git repository before entering customer names, colocation quotes, or lender terms. GitHub issue templates require synthetic 100 MW inputs only.

## 5. Five-participant first-use usability benchmark

Test five first-time evaluators across Strategic Finance, Commercial Pricing, and Infrastructure Credit (including keyboard-only coverage). Score unaided completion within **7 minutes** on a fresh synthetic workbook (target: **4 of 5** complete all six tasks without hints):

| Task | Prompt | Expected baseline behavior |
| --- | --- | --- |
| **1. Base campus summary** | Find Deal 1's Critical IT MW, Year-3 GAAP vs. Burdened Gross Margin, Unlevered/Levered IRR, and check status. | `Start Here -> Summary` shows the `100 MW` GB300 Self-Build case, both returns and margins, and separate passes for model integrity, DSCR and the debt-yield advisory. |
| **2. Self-build vs. lease** | Switch `Inputs!C4` from `1` to `2` and state how Peak Debt, Unit TCO, and Burdened Margin move. | Deal `2` removes PropCo debt, turns on `ASC 842` colocation leases, and updates `Summary` immediately. |
| **3. Cooling & useful life** | Switch to Deal `5` (Air Retrofit) or test a 4-year vs. 6-year GPU life; explain which flags change. | Deal `5` triggers `AUTO-RETROFIT` and `SLAB-UPGRADED`; changing GPU life shifts Burdened GM while leaving GAAP GM unchanged. |
| **4. Pre-NTP collateral** | Open **Pre-NTP & Queue Security**. Compare the estimated NOx and synthetic screen and test 0% vs. 100% Standby L/Cs in `E23`. | `D15` shows 3.69 short tons per year. Site air review is required. Shifting `E23` swaps restricted cash for off-balance-sheet L/Cs. |
| **5. Corporate roll-up** | Open `Corporate Roll-Up` (`Tab 7`) and compare Total Managed MW vs. GAAP Consolidated MW across JV modes. | `D29` shows `1,200 MW` managed vs. `800 MW` consolidated (`D30`) with Campus 4 in `Mode 3` Equity-Method JV (`CHK-13 = PASS`). |
| **6. Summary PDF export** | Preview the 4-page summary report for printing and locate the highlighted primary assumptions. | `File -> Print -> Active Sheets` on `Summary` shows 4 portrait pages ending with Page 4 (*Active Model Assumptions*). |
