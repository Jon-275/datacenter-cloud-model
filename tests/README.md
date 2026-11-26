# Workbook build and verification guide

Maintainer runbook for compiling `workbook/datacenter-neocloud-model.xlsx`, running automated accounting, physics, layout, privacy, documentation, and static-site gates, and verifying releases in desktop Excel. Spreadsheet evaluators do not need these tools; see the [five-minute user guide](../docs/getting-started.md).

[Documentation hub](../docs/README.md) · [Enterprise operations](../docs/development/enterprise-operations.md) · [Website and releases](../docs/publishing.md)

## Set up a local development environment

Run all commands from the repository root with **Python 3.12+** and [`uv`](https://docs.astral.sh/uv/). Install locked dependencies, refresh managed skill blocks, and install the local `.git/hooks/pre-push` guard once per clone:

```sh
uv sync --locked
devloop sync
devloop pr-open --install
```

Keep confidential customer, colocation, or lender workbooks outside the repository directory tree so private assumptions can never be staged.

## Build the workbook deterministically

Compile all 17 sheets, evaluate the formula DAG (`0` cycles, `0` errors), inject XML `<v>` cached values with `fullCalcOnLoad="1"`, render the four-page Tagged PDF and preview PNGs, synchronize web/documentation fixtures, and assemble the static site:

```sh
.venv/bin/python tools/build_workbook.py
.venv/bin/python tools/render_ic_report.py
.venv/bin/python tools/export_web_fixtures.py --sync-docs
.venv/bin/python tools/build_site.py
```

`tools/build_workbook.py` scrubs personal `docProps` metadata and writes sorted archive entries with fixed epoch timestamps so two clean builds from the same commit produce identical `SHA-256` checksums.

## Run the automated verification gates

Execute linting, the standalone privacy audit, and every verification suite before opening or updating a pull request:

```sh
.venv/bin/ruff check tools tests
.venv/bin/ruff format --check tools tests
.venv/bin/python tools/check_workbook_privacy.py --tracked
.venv/bin/python tests/verify_workbook.py
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
```

What each automated gate enforces:

- **`tests/verify_workbook.py` and `tests/test_contracts_and_invariants.py`:** parse every formula across the workbook into a topological DAG (asserting zero circularity, zero `#REF!`/`#DIV/0!`/`#VALUE!`/`#NAME?` tokens, and 100% cached `<v>` population) and verify 1:1 cross-engine parity (`< 1e-6 $M`) and Balance Sheet conservation across all `144` `(chip, cooling, mode)` states and `20` `(deal, stress)` presets.
- **Workbook contracts, AST evaluator, corporate engine, layout, views, and protection suites (`tests/test_contracts.py`, `tests/test_corporate_engine.py`, `tests/test_prentp_and_corporate_rollup.py`, `tests/test_excel_eval.py`, `tests/test_workbook_layout.py`, `tests/test_report_structure.py`, `tests/test_workbook_protection.py`):** enforce the 17-tab sequence (`Start Here`..`Checks`), `ModelContracts/v2` active input digests, Pre-NTP EPA NOx/collateral/ARO physics, `1..N` multi-campus corporate consolidation & Federal NOL invariants, pre-compiled AST evaluation, non-overlapping merges, explicit row heights, four-page `Summary` page breaks and Page-4 assumption provenance, stacked-below native charts, internal hyperlinks, plain-English `<dataValidations>`, and passwordless `<sheetProtection>` (`hidden="0"`).
- **Privacy and PDF reconciliation gates (`tests/test_workbook_privacy.py`, `tests/test_example_pdf.py`):** reject VBA binaries, external links, personal metadata, unused shared strings, or non-synthetic values via `tools/check_workbook_privacy.py`, and verify the four-page tagged PDF (`docs/examples/datacenter-ic-example.pdf`) and `1160x1500` / `1280x640` PNG previews match cached `Summary` values.
- **`tests/test_docs_and_claims.py`:** verifies 100% of Markdown and HTML relative links and `#fragment` anchors, documented tab-order parity against `contracts.TAB_ORDER`, monotonic row-by-row `Inputs` dictionary bijection (zero duplicate `param_key` mappings and 100% `DEFAULT_INPUTS` coverage), zero prohibited tool attribution, curly quotes, or emojis across text and `.xlsx` XML, and cell-backed numerical claims across docs and `site/explorer.html`.
- **`tests/test_site_and_explorer.py` and `tests/test_council_health.py`:** verify zero `<script>`/`@font-face`/tracker tags, WCAG 2.2 AA landmarks, skip-links, sticky-column scrollable tables, `SHA-256` download parity, 1:1 W1 Explorer figure parity (including per-SKU `Joules / Tok` against `Unit Economics!C28`), and `devloop` council configuration health.

## Verify a changed workbook in desktop Excel

Before cutting a release after modifying workbook builders or styles, complete three manual checks in desktop Microsoft Excel (macOS or 64-bit Windows):

1. **Clean open and navigation:** open a fresh copy of `workbook/datacenter-neocloud-model.xlsx`; confirm zero repair banners, **Start Here** selected on open, and working jumps to **Inputs**, **Summary**, and **Appendix**.
2. **Live deal and stress switching:** on **Inputs**, step `C4` across Deals `1` through `5` and `C5` across Stress `1` through `4`; confirm **Summary** KPIs, native charts, `Summary!B5` (`ALL 11 ACCOUNTING, PHYSICAL & COVENANT GATES PASS ...` on Deals `1-4`; `ALL 11 GATES PASS ... ENGINEERING RETROFIT: AUTO-RETROFIT / SLAB-UPGRADED Applied ...` on Deal `5`), and **Checks** flags (`ALL CHECKS PASS` on `Checks!D18`) update immediately.
3. **Four-page portrait pagination:** select **Summary** and open **File -> Print -> Active Sheets** on `Letter` and `A4`; verify all four portrait pages render without horizontal column splitting and Page 4 displays the complete **Input & Financing Decisions Record**.

## Development workflow with devloop

1. Keep one logical concern per branch within the `800`-line source diff budget (`devloop size --base origin/main`), splitting larger initiatives into stacked pull requests merged via merge commits (`--merge`, never squash) before deleting predecessor branches.
2. Add a changelog fragment in `changes/<slug>.<section>.md` (`breaking`, `added`, `changed`, `fixed`, or `security`) when modifying `tools/`, `tests/`, `site/`, `.github/`, `pyproject.toml`, `devloop/council/`, or `docs/decisions/`.
3. Run `devloop doctor --check` and `devloop council check` locally, wait for automated reviewers on the latest commit, reply to every review thread starting with `accepted:` or `rejected:`, and push batched fixes once per round.
