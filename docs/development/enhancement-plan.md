# Data Center & Neocloud Model Productization Plan

Status on November 25, 2026. This plan captures the product, workbook UI/UX, documentation, website, and release-engineering practices proven across `Jon-275/financial-model` (`PR #1` through `PR #35`) and adapts them into a sequenced, `devloop`-sized delivery plan for `datacenter-cloud-model`.

## 1. Baseline & What `financial-model` Taught Us

`datacenter-cloud-model` (`main` @ `4a74379`) has a verified calculation spine: 13 tabs, 10,242 non-circular formulas, cached XML values, 9 accelerator platforms, 4 cooling tiers, 4 operating modes, and 12 automated multi-mode/delay Balance Sheet reconciliation cases (`< 1e-11` variance).

However, its current presentation is still a V1 analyst build (`00_Cover_Checks`, `01_Dashboard_IC`, `02_Assumptions` ... `12_Sensitivities`). Across 35 pull requests on `Jon-275/financial-model`, five major product iterations turned a complex spreadsheet engine into an approachable, self-documenting tool:

| Evolution in `financial-model` | Problem Solved | Concrete Mechanism Adopted |
| --- | --- | --- |
| **Workbook Redesign & Printable Plan (`PR #8`, `#12`, `#14`)** | Raw schedules forced readers to hunt across tabs, and exported summaries lacked the assumptions behind the numbers. | Reordered tabs around user tasks (`Start Here → Inputs → Summary → Working Decision Tabs → Appendix → Schedules`) and formatted `Summary` into a fixed-page-break printable report ending with an **Input & Financing Decisions Record**. |
| **Working-Tab Navigation & Guardrails (`PR #13`, `#29`)** | Working tabs were cramped, editable cells blended into formulas, charts sat off-screen to the right, and formulas could be overwritten accidentally. | Added a consistent **`On this sheet`** hyperlink index (`Back to Summary`, active scenario context formula, section jumps, *"Blue cells are editable"*), placed charts *below* comparison tables, added plain-English **Excel Data Validation**, and applied **passwordless worksheet protection** (`locked="1"` formulas visible, `locked="0"` inputs). |
| **Tab-Ordered User Docs Split (`PR #6`, `#26`, `#28`, `#30`)** | Early `README.md` mixed Python developer commands with user instructions, and a single 3,100-word guide duplicated setup steps. | Made `README.md` user-first (*"You do not need Python or source code"*), added a 5-minute **`Try the example`** walkthrough (`docs/getting-started.md`), trimmed `docs/model-guide.md` to ~1,200 words in exact tab order, split row-level inputs into `docs/input-reference.md` and schedules into `docs/workbook-schedules.md`, and moved build/test docs to `tests/README.md` + `docs/publishing.md`. |
| **Static Showcase Site & Verified Downloads (`PR #27`, `#30`)** | Visitors could not evaluate what the model produced before downloading and opening Excel. | Built a zero-JavaScript, zero-tracker static site (`site/index.html`, `site/styles.css`, `tools/build_site.py`, `.github/workflows/pages.yml`) showing rendered PNG pages of the synthetic example PDF alongside SHA-256-verified `.xlsx` and `.pdf` downloads and compatibility FAQs. |
| **Privacy, Layout Tests & Evidence-Gated Web (`PR #15`, `#32`, `#33`)** | Layout edits risked breaking merges/links, shared workbooks risked leaking private inputs, and premature web calculators risked drifting from Excel. | Added automated tests for row heights, non-overlapping merges, internal hyperlinks, formula lengths, synthetic-only workbook checks, confidentiality-safe issue templates, and gated browser UI (`W1/W2`) behind versioned `ModelContracts` parity. |

---

## 2. Target Workbook & Documentation Architecture

### 2.1 Left-to-Right Workbook Route (Decision-First Tab Order)

Replace raw `00_..12_` engineering prefixes with a left-to-right workflow tailored to Strategic Finance, Capacity FP&A, Deal Desk, and External Lenders while preserving stable formula compilation in `tools/`:

| Order | Tab Name | Role & UX Standard | Current Source Tab |
| ---: | --- | --- | --- |
| 1 | **`Start Here`** | Opens selected (`tabSelected="1"`), trailing blank rows trimmed; states scope, synthetic 100 MW GB300 reference deal, and one-click links (`Open Inputs`, `Open Summary`, `Open Appendix`). | New (`tools/start_here.py`) |
| 2 | **`Inputs`** | Side-by-side named deal columns (Col `E` *100 MW GB300 Neocloud*, Col `F` *Leased-Colo Comparison*, Col `G` *Token Factory*, Col `H` *Turnkey PropCo Landlord*) feeding Active Value (Col `C`); frozen headers, collapsible row groups, Excel Data Validation picklists/bounds, `"Jump to"` links, and `"How to edit"` callout. | `02_Assumptions` |
| 3 | **`Summary`** | 4-page print-ready Investment Committee & Deal-Desk report (`Letter` / `A4` page breaks): **Page 1** Executive Verdict, Returns & Audit Status; **Page 2** Unit Economics (`$/GPU-hr`, `$/1M tokens`) & Buy-vs-Colo-vs-Rent Bridge; **Page 3** Capital Stack, Sources & Uses, and Lender Covenants (`CFADS`, `DSCR`, `Debt Yield`, `RPO/DDTL`); **Page 4** **Input & Financing Decisions Record** echoing active assumptions so every exported PDF is self-contained. | `01_Dashboard_IC` + new Page 4 record |
| 4 | **`Unit Economics`** | Interactive deal-desk pricing floor, GAAP vs. burdened compute gross margin bridge, and workload SLA (`tok/s/chip` vs. `tok/s/user`) table with **`On this sheet`** navigation and charts stacked below tables. | `06_Unit_Economics_Tokens` |
| 5 | **`Chip & Cooling Specs`** | Reference & custom-override table for the 9 accelerator SKUs and 4 cooling tiers (rack kW, PUE, slab loading, CDU sizing, retrofit triggers) with **`On this sheet`** index. | `03_Chip_Cooling_Specs` |
| 6 | **`Sensitivities`** | Operating-mode matrix, chip/cooling matrix, and rate-vs-utilization / delay stress tables with **`On this sheet`** navigation back to `Summary`. | `12_Sensitivities` |
| 7 | **`Appendix`** | Clean visual divider grouping all underlying 40-quarter / 10-FY schedules by the **question they answer**, with one-click internal links and audit status summary. | New + `00_Cover_Checks` |
| 8–14 | **Post-Appendix Schedules** | `Capacity & Power` (`04`), `CapEx & D&A` (`05`), `Revenue & RPO` (`07`), `OpEx & Leases` (`08`), `Debt & Preferred` (`09`), `Three Statements` (`10`), `Valuation & Returns` (`11`), and `Checks` (`00`). Each carries top-left caption notes and a `Back to Summary` / `Back to Appendix` link. | `04`..`11` + `00` |

### 2.2 Entry Guardrails & Accessibility Standards

1. **Excel Data Validation (`tools/input_validation.py`):**
   - Dropdown / integer validation with plain-language prompt and error alert text on Operating Mode (`1..4`), Chip Platform (`1..9`), Cooling Tier (`1..4`), Scenario (`1..4`), percentages (`0%..100%`), positive power/pricing/CapEx inputs, and bounded schedule delays (`0..8` quarters).
2. **Passwordless Worksheet Protection (`tools/workbook_protection.py`):**
   - Lock all formula, header, and schedule cells (`locked="1"`, `hidden="0"`); unlock only editable cells on `Inputs` and designated comparison selectors (`locked="0"`, unlocking every constituent cell of any merged input area). Apply sheet protection **without a password** so users cannot overwrite formulas by accident while auditors can inspect every formula or unprotect freely.
3. **Typography, Contrast & Tab Colors:**
   - Consistent `Arial` sizing hierarchy (`24pt` report title, `13pt` section headers, `11pt` body/data, `10pt` muted captions), high-contrast ink (`#182C42`) and accent teal (`#126761`) / input blue (`#0000FF`), semantic tab color bands, explicit row heights preventing clipped captions, and frozen row/column panes (`Inputs` cols `A:C`, quarterly schedules cols `A:N` + header rows).

### 2.3 User vs. Maintainer Documentation Architecture

Organize documentation around **who is reading** and **the exact left-to-right tab order of the workbook**:

- **`README.md` (Spreadsheet User Entry Point):**
  - 2-sentence overview of what decisions the model supports (Strategic Finance capacity sizing, GPU/token pricing floors, buy-vs-colo-vs-rent, and PropCo/DDTL debt sizing) → **Download `.xlsx` · View Website · Preview Example IC Report PDF** → Page-1 visual preview (`docs/images/summary.png`) → *"Before you start"* Excel notes (*"You do not need Python or a copy of the source code"*) → *"Compare scenarios"* prompt → *"Follow the workbook"* left-to-right tab table → Help link → brief Development footer.
- **`docs/README.md` (Tab-Ordered Documentation Hub):**
  - Maps `Start Here`, `Inputs`, `Summary`, `Unit Economics`, `Chip & Cooling Specs`, `Sensitivities`, and `Appendix` to focused guides; separates deep methodology (`docs/requirements-and-benchmarks.md`, `docs/model-methods.md`) and maintainer operations (`tests/README.md`, `docs/publishing.md`).
- **`docs/getting-started.md` ("Try the synthetic 100 MW example"):**
  - 5-minute guided walkthrough: open a private copy → inspect the default *100 MW GB300 Self-Build Neocloud* on `Summary` → switch to *Leased Colo* and *Vera Rubin Token Factory* on `Inputs` → observe automatic liquid-cooling retrofit flags, burdened margin shifts, and `DSCR` / `IRR` impacts → print `Summary` to PDF → *"If something does not work"* table.
- **`docs/model-guide.md` (~1,200 words):**
  - Streamlined walkthrough in exact tab order and 4-page `Summary` report order.
- **`docs/input-reference.md`:**
  - Row-by-row dictionary following `Inputs` from top to bottom (exact row numbers, units, valid ranges, mode applicability—e.g., which inputs apply only in Mode 2 Leased Colo, Mode 3 Token Factory, or Mode 4 PropCo Landlord).
- **`docs/workbook-schedules.md`:**
  - Post-`Appendix` schedule guide grouped by question answered (*"Where do power and racks bottleneck?"*, *"Why does cash CapEx lead depreciation?"*, *"How do RPO and customer prepayments amortize?"*, *"How are PropCo debt and GPU DDTL sized?"*).
- **`tests/README.md` & `docs/publishing.md`:**
  - Maintainer build, DAG verification, layout/link checks, synthetic privacy check, website build, and release checksum workflow.

### 2.4 Dependency-Free Website & Companion Web Strategy

1. **Static Product & Benchmark Showcase (`site/index.html`, `site/styles.css`, `tools/build_site.py`, `.github/workflows/pages.yml`):**
   - Plain HTML and CSS—no JavaScript, external web fonts, cookies, or analytics.
   - Sections: Hero with `.xlsx` download + synthetic 4-page IC PDF preview (`assets/summary.png`) → *"What you can underwrite"* 3-column grid (*Buy vs. Lease vs. Rent*, *Chip Physics to Token Margins*, *PropCo & GPU Debt Sizing*) → Rendered report page previews (`assets/unit-economics.png`, `assets/lender-covenants.png`, `assets/input-decisions.png`) → 4-step *"Get started"* walkthrough → `<details>` Compatibility & Scope FAQ + social preview card (`assets/social-preview.png`).
   - `tools/build_site.py` verifies SHA-256 parity on packaged downloads, validates every local `href`/`src` path, writes `.nojekyll`, and guards output directories with a `.datacenter-model-site` marker.
   - *(Note on visibility: GitHub Pages on private repositories requires GitHub Enterprise or making the repository public when ready to publish the URL; `.github/workflows/pages.yml` builds and validates the site artifact on every PR regardless, and deploys automatically once Pages is enabled.)*
2. **Evidence-Gated Interactive Web Track (`W1 → W2`):**
   - **W1 (Read-Only Synthetic Deal Explorer):** Static, accessible (`WCAG 2.2 AA`) scenario and chip-comparison views pre-generated from reconciled `tools/model_data.py` + `.xlsx` outputs—zero user data entry or storage.
   - **W2 (Offline Client-Side Deal Sizer):** Only if user workflows warrant browser editing after `U1`–`S1`, run a versioned calculation contract (`docs/development/model-contracts.md`) inside a local Web Worker verified 1:1 against Excel and `model_data.py`, with zero network transmission of proprietary deal assumptions.

---

## 3. Sequenced Delivery Ledger (`devloop`-Sized PRs)

Every row below is scoped to stay cleanly modular and verifiable under `devloop`'s PR workflow (`<= 800` lines of reviewed code per PR wherever feasible, independent tests per step, changelog fragments on code PRs):

| ID | Branch / PR Scope | Dependencies | Key Files | Exit Evidence & Automated Gates | State |
| --- | --- | --- | --- | --- | --- |
| **P0** | Productization & UX/Docs/Site roadmap (this document) | `PR #1` | `docs/development/enhancement-plan.md` | Required CI + review gates green on `main` | In Review |
| **U1** | Workbook navigation & tab architecture: `Start Here`, side-by-side scenario columns on `Inputs`, `Appendix` divider, and `On this sheet` links across working tabs | `P0` | `tools/start_here.py`, `tools/sheets_core.py`, `tools/sheets_exec.py`, `tools/xl_styles.py`, `tests/test_workbook_layout.py` | All 10,242+ formulas & 12 stress cases pass; internal hyperlink & tab-order tests pass | Planned |
| **U2** | 4-page printable IC `Summary` report + Page-4 **Input & Financing Decisions Record**, native Excel charts, Data Validation, and passwordless sheet protection | `U1` | `tools/sheets_exec.py`, `tools/input_validation.py`, `tools/workbook_protection.py`, `tests/test_report_structure.py`, `tests/test_workbook_protection.py` | Non-overlapping merge tests, validation rule tests, unlocked-input protection tests, and 4-page print-area checks pass | Planned |
| **D1** | User vs. Maintainer documentation overhaul in exact tab order + automated Markdown link & row-alignment checker | `U2` | `README.md`, `docs/README.md`, `docs/getting-started.md`, `docs/model-guide.md`, `docs/input-reference.md`, `docs/workbook-schedules.md`, `tests/README.md`, `tests/test_docs_links.py` | 100% local Markdown links/anchors verified; documented tab names and `Inputs` row numbers asserted against `.xlsx` | Planned |
| **R1** | Synthetic example IC PDF + PNG report previews, workbook confidentiality checker, Apache 2.0 / MIT license, and GitHub issue forms | `U2`, `D1` | `docs/examples/datacenter-ic-example.pdf`, `docs/images/*.png`, `tools/check_workbook_privacy.py`, `.github/ISSUE_TEMPLATE/*.yml`, `docs/publishing.md` | PDF-to-`Summary` value reconciliation test passes; privacy check confirms zero non-synthetic strings in tracked `.xlsx` | Planned |
| **S1** | Dependency-free static showcase website (`site/`) + `tools/build_site.py` + `.github/workflows/pages.yml` | `R1` | `site/index.html`, `site/styles.css`, `site/favicon.svg`, `tools/build_site.py`, `.github/workflows/pages.yml` | `build_site.py` verifies all local links/assets and exact SHA-256 match for packaged `.xlsx` and `.pdf`; responsive/accessibility check passes | Planned |
| **W1** | *(Optional, gated)* Versioned `ModelContracts` spec + static read-only Chip & Mode Comparison web companion | `S1` | `docs/development/model-contracts.md`, `tools/export_web_fixtures.py`, `site/` | Exported JSON/HTML tables match `.xlsx` cached values across all 4 modes and 9 chip SKUs | Gated |
