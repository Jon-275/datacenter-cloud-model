# Enterprise Release Governance, Desktop Deployment, and Usability Protocol

This runbook defines Fortune-100 operational controls for releasing, deploying, auditing, and usability-testing `datacenter-neocloud-model.xlsx`, `datacenter-ic-example.pdf`, and the companion static site.

## 1. Roles and Separation of Duties

Every tagged release records four accountable sign-offs on the release pull request:

| Role | Responsibility | Required Exit Evidence |
| --- | --- | --- |
| **Release Maintainer** | Cuts deterministic candidate from reviewed `main`, verifies `SHA256SUMS.txt` and site download parity. | Two clean builds match byte-for-byte; `devloop doctor --check` and CI green. |
| **Financial & Claims Auditor** | Verifies 3-statement conservation, 144-state Python/Excel parity, PDF-to-`Summary` reconciliation, and documented claims. | `verify_workbook.py`, `test_contracts_and_invariants.py`, `test_example_pdf.py`, and `test_docs_and_claims.py` green. |
| **Enterprise Security & IT Owner** | Verifies macro-free `.xlsx` packaging, stripped document metadata, synthetic-only values, and endpoint compatibility. | `check_workbook_privacy.py --tracked` green; zero external links, `/JS`, or `/URI` in artifacts. |
| **UX & First-Use Lead** | Runs layout, protection, accessibility, and 5-participant first-use usability checks. | `test_workbook_layout.py`, `test_workbook_protection.py`, and first-use scorecard pass. |

## 2. Immutable Release Candidate and SHA-256 Chain of Custody

1. **Macro-Free `.xlsx` Distribution:** Shipping pure OOXML `.xlsx` (with `fullCalcOnLoad="1"` and pre-populated XML `<v>` cached values) eliminates VBA `vbaProject.bin` attack surface and Windows/macOS Group Policy macro-trust blocks while preserving full formula auditability.
2. **Bit-for-Bit Reproducibility:** `tools/build_workbook.py` and `tools/render_ic_report.py` scrub timestamps, author/company properties, and nondeterministic XML IDs, writing sorted archive entries with fixed epoch metadata so identical source commits emit identical `SHA-256` hashes across macOS and Linux runners.
3. **Release Bundle:** Every GitHub Release attaches `datacenter-neocloud-model.xlsx`, `datacenter-ic-example.pdf`, `LICENSE.txt`, and `SHA256SUMS.txt`. `tools/build_site.py` verifies `SHA-256` equality between tracked repository artifacts and packaged `site/downloads/` files before deployment.

## 3. Desktop IT Compatibility and Rollback Guidance

- **Supported Spreadsheet Targets:** Microsoft 365 Desktop Excel on macOS (Apple Silicon) and 64-bit Windows, plus headless LibreOffice Calc parity. Excel for the web supports viewing and light assumption edits because zero macros are used.
- **Protected View & Passwordless Sheet Protection:** Files opened from intranet or browser downloads open in Excel Protected View until trusted; once enabled, worksheets prevent accidental formula overwrites via passwordless `<sheetProtection>` while keeping all formulas visible (`hidden="0"`) and allowing `Review → Unprotect Sheet` with no password in private copies.
- **Print Standard:** `Summary` is calibrated to 4 portrait pages (`Cols B:I` at 100% scale on `Letter` and `fitToWidth=1` on `A4`), keeping navigation controls in non-printing `Col K`.
- **Incident Rollback:** If a calculation defect is reported after release, halt distribution of the affected tag, point release links to the prior verified tag, reproduce the defect on synthetic inputs, add a regression test that fails prior to the fix, and cut a new patch version after full council review.

## 4. Confidentiality and Synthetic Artifact Controls

- **Tracked Workbook Gate (`tools/check_workbook_privacy.py`):** Rejects extra staged spreadsheet files, `vbaProject.bin`, `externalLinks`, `connections`, `printerSettings`, `comments`, `custom.xml`, non-empty `core.xml` identity fields, orphaned `sharedStrings`, filesystem paths (`/Users/`, `C:\`, `OneDrive`), emails, and any input value diverging from `DEAL_PRESETS` synthetic baselines.
- **Private Deal Hygiene:** Analysts save private copies outside the git repository (or inside gitignored `private/`) before entering customer names, colocation quotes, or lender term sheets. Issue templates (`.github/ISSUE_TEMPLATE/`) require reproducing questions on the synthetic 100 MW benchmarks.

## 5. Five-Participant First-Use Usability Benchmark Protocol

Recruit five first-time enterprise evaluators (Strategic Finance / FP&A, Compute Deal Desk, Infrastructure Credit / Corp Dev, including keyboard-only / assistive-technology coverage). Use a fresh checksum-verified synthetic workbook and score unaided completion within **5 minutes** (target: **4 of 5** pass all four prompts without moderator hints):

| Task | Moderator Prompt | Verified Synthetic Baseline Behavior |
| --- | --- | --- |
| **1. Base Campus Verdict** | Open the workbook, identify the active reference deal's energized Critical IT MW, Year-3 GAAP vs. Burdened Compute Gross Margin, Unlevered/Levered IRR, and reconciliation status. | Navigating `Start Here -> Summary` locates the 100 MW GB300 Self-Build deal, `ALL 11 ACCOUNTING, PHYSICAL & COVENANT GATES PASS` Page-1 banner (`Summary!B5`, matching `ALL CHECKS PASS` on `Summary!B148` and `Checks!D18`), GAAP vs. Burdened GM split, and project/equity IRRs. |
| **2. Buy vs. Lease Switch** | On `Inputs`, switch from Deal 1 (Self-Build) to Deal 2 (Leased-Colo) and explain what happens to Peak Debt, Unit TCO, and Burdened Gross Margin. | Switching `Inputs` Deal selector to `2` eliminates PropCo senior debt, activates ASC 842 colocation lease balances, and updates `Summary` immediately. |
| **3. Physics & Useful-Life Probe** | Switch to Deal 5 (Air Hall Retrofit) or test a 4-year vs. 6-year GPU useful life; explain which audit flags trigger and why GAAP Gross Margin behaves differently from Burdened Margin. | Deploying `138 kW` liquid racks into a Tier-1 Air Hall surfaces `AUTO-RETROFIT` and `SLAB-UPGRADED`; changing GPU life moves hardware D&A inside Burdened GM while leaving unburdened GAAP GM and pre-tax cash flow intact. |
| **4. IC Package Export** | Prepare the 4-page Investment Committee report for distribution and verify how a reader confirms the assumptions used. | `File → Print → Active Sheets` on `Summary` previews 4 portrait pages, with Page 4 (*Input & Financing Decisions Record*) listing active physical, commercial, and financing assumptions. |
