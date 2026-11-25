# Data Center, Neocloud & Compute Financial Model

A 13-sheet, 40-quarter (10-year) dynamic Excel financial and capacity model (`workbook/datacenter-neocloud-model.xlsx`) underwriting digital infrastructure from **power and space through GPU clusters and token unit economics**.

Built from an **Internal Strategic Finance, Capacity Planning & Deal-Desk primary lens** with an integrated **External Lender & Capital-Markets underwriting layer** (`CFADS`, `DSCR`, `Debt Yield`, `RPO/DDTL` coverage, PropCo project loans, GPU-backed DDTL SPV debt, and perpetual preferred equity).

## Repository Layout

- `workbook/datacenter-neocloud-model.xlsx` — Compiled 13-tab `.xlsx` workbook (`10,242+` live Excel formulas, `0` circular dependencies, cached values populated).
- `docs/requirements-and-benchmarks.md` — Market survey across SEC filings (`10-K`, `6-K`, `Ex-99.2`), investment banking updates, institutional TCO benchmarks, chip/cooling deployment specs, and Strategic Finance job descriptions.
- `docs/model-guide.md` — Stakeholder workflow guide for Strategic Finance, Deal Desk, and External Lenders.
- `tools/` — Deterministic workbook compiler, styling grid, chip/cooling physics catalogs, and topological Excel formula evaluator (`excel_eval.py`).
- `tests/verify_workbook.py` — Automated DAG validator and 12-scenario multi-mode/chip/cooling/delay Balance Sheet reconciliation suite.

## Quick Start

```bash
uv sync --locked
.venv/bin/python tools/build_workbook.py
.venv/bin/python tests/verify_workbook.py
```
