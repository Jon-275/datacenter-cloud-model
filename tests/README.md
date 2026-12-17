# Workbook build and verification guide

Maintainer runbook for building `workbook/datacenter-neocloud-model.xlsx`, running automated checks, and testing releases in desktop Excel. Spreadsheet users do not need these tools; start with the [five-minute user guide](../docs/getting-started.md).

[Documentation hub](../docs/README.md) · [Glossary](../docs/glossary.md) · [Enterprise operations](../docs/development/enterprise-operations.md) · [Website and releases](../docs/publishing.md)

## Set up a local environment

Run all commands from the repository root with **Python 3.12+** and [`uv`](https://docs.astral.sh/uv/):

```sh
uv sync --locked
devloop sync
devloop pr-open --install
```

Keep confidential customer, colocation, or lender files outside the repository folder so private numbers can never be staged.

## Build all release artifacts

Compile all 17 sheets, verify zero circularity and zero formula errors, inject cached `<v>` values, render the four-page Tagged PDF and PNG previews, sync documentation tables, and build the static site:

```sh
.venv/bin/python tools/build_workbook.py
.venv/bin/python tools/render_ic_report.py
.venv/bin/python tools/export_web_fixtures.py --sync-docs
.venv/bin/python tools/build_site.py
```

`tools/build_workbook.py` strips personal `docProps` fields and writes sorted zip entries with fixed timestamps. CI verifies exact hashes from two clean builds in the same environment.

### Prepare the tracked candidate for CI

Use the **Model & Formula Checks** job on GitHub Actions as the source for tracked workbook, report, and preview files. The job runs on Ubuntu 24.04 x64 with the system Python 3.12 interpreter and dependencies from `uv.lock`. Local builds are useful for testing. System math and rendering libraries can change cached IRR digits or preview pixels across platforms.

When a source change legitimately changes the artifacts, prepare a local candidate, sync its web fixtures, and push the PR. If the tracked hashes differ, the job fails and uploads `canonical-generated-artifacts` after both hosted builds match and pass the privacy audit.

1. Open the run for the exact PR commit that generated the candidate. Confirm that the failure names the tracked artifact comparison and that earlier checks succeeded.
2. Download `canonical-generated-artifacts` into a fresh directory. The archive preserves the repository paths for the workbook, PDF, and five previews.
3. Inspect the expected changes to the workbook and report. Copy the seven files to the matching paths and run `.venv/bin/python tools/export_web_fixtures.py --sync-docs` against the copied workbook. Review the resulting diff.
4. Push the updated candidate through the same PR. The job must pass the comparison against both clean builds before merge. Keep the active release manifest pinned until the separate release procedure in the [publishing guide](../docs/publishing.md#cut-a-verified-github-release).

## Run automated verification gates

Run lint, privacy, workbook DAG, and unit test suites before opening or updating a pull request:

```sh
.venv/bin/ruff check tools tests
.venv/bin/ruff format --check tools tests
.venv/bin/python tools/check_workbook_privacy.py --tracked
.venv/bin/python tests/verify_workbook.py
OPENBLAS_NUM_THREADS=1 .venv/bin/python tests/run_suite.py
```

CI uses four processes on one runner. Each module runs together, with its own temporary
directory. The run fails if a test fails or if the results differ from the list of
discovered test IDs. For a serial run, use
`.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v`.

| Test suite | What it verifies |
| --- | --- |
| `tests/verify_workbook.py` & `test_contracts_and_invariants.py` | Zero circularity, zero Excel error tokens, 100% cached `<v>` values, and `< 1e-6 $M` Python/Excel parity across `144` `(chip, cooling, mode)` and `20` `(deal, stress)` states. |
| `test_prentp_and_corporate_rollup.py` & `test_corporate_engine.py` | Pre-NTP `NOx` permit physics (`CHK-12`), queue/ESA collateral, `MPT` deposits, `ARO` accretion, `1..N` Owned/VIE/JV consolidation, and `80%` `IRC Sec. 172` NOL shields (`CHK-13`). |
| `test_contracts.py` & `test_excel_eval.py` | `ModelContracts/v2` 17-tab sequence (`Start Here`..`Checks`), Python active-input digests, and lazy AST formula evaluation. |
| `test_workbook_layout.py`, `test_report_structure.py` & `test_workbook_protection.py` | Non-overlapping merges, explicit row heights, 4-page `Summary` breaks and Page-4 assumption record, stacked charts, `<dataValidations>`, and passwordless `<sheetProtection>`. |
| `test_workbook_privacy.py` & `test_example_pdf.py` | Zero VBA, external links, personal metadata, or non-synthetic values; cell-for-cell reconciliation between the 4-page PDF/PNGs and `Summary`. |
| `test_docs_and_claims.py` | 100% Markdown/HTML links and `#anchors`, tab-order headings, Tab 2/7/9 input dictionaries, glossary acronym coverage, sentence clarity, prose hygiene, and live numerical claims. |
| `test_site_and_explorer.py` & `test_council_health.py` | Zero-JS / zero-tracker HTML, WCAG 2.2 AA landmarks, `SHA-256` download parity, 1:1 Explorer table reconciliation, and `devloop` council config health. |

## Check a changed workbook in desktop Excel

After changing sheet builders or formatting, run three quick checks in desktop Excel (macOS or Windows):

1. **Clean launch:** Open `workbook/datacenter-neocloud-model.xlsx` and confirm zero repair warnings, **Start Here** selected first, and working jump links to **Inputs**, **Summary**, and **Appendix**.
2. **Deal, Pre-NTP and Corporate toggles:** Step `Inputs!C4` across Deals `1..5` and `C5` across Stress `1..4`, test `Pre-NTP & Queue Security!E23`, and toggle a cluster mode on `Corporate Roll-Up`; confirm the scoped result in `Checks!D18` stays `PASS`.
3. **Four-page print preview:** Select **Summary** and open **File -> Print -> Active Sheets** (`Letter` or `A4`); confirm four clean portrait pages ending with Page 4 (**Active Model Assumptions**).

## Pull-request workflow

1. Keep each branch focused within the `800`-line diff limit (`devloop size --base origin/main`), splitting larger changes into stacked PRs merged with `--merge` (retargeting child PRs to `main` before merging parent PRs).
2. Add a changelog fragment in `changes/<slug>.<section>.md` whenever changing `tools/`, `tests/`, `site/`, `.github/`, `pyproject.toml`, `devloop/council/`, or `docs/decisions/`.
3. Run `devloop doctor --check` and `devloop council check` locally, wait for automated reviews on the latest commit, reply to each review comment with `accepted:` or `rejected:`, and push batched fixes once per round.
