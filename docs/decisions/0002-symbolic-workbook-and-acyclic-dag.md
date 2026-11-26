# 0002: Symbolic Workbook Registry, Acyclic Formula DAG, and Dual-Lens Economics

## Decision

Drive both the Excel workbook compiler and the independent Python reference engine from a single versioned contract (`ModelContracts/v1` in `tools/contracts.py`) and symbolic coordinate registry (`WorkbookRegistry`), enforcing a strictly acyclic Excel formula graph, exact 1:1 Python-to-Excel numerical parity across all operating modes and architectures, and dual reporting of GAAP vs. Burdened Compute Gross Margin alongside Internal Strategic Finance and External Lender metrics.

## Why

Hardcoded spreadsheet row numbers break whenever headers, navigation blocks, or charts move; circular interest or cash-sweep formulas require fragile iterative calculation settings; and reporting only unburdened GAAP Gross Margin obscures hardware depreciation economics across Self-Build, Leased-Colocation, Token Factory, and PropCo Landlord operating modes.

## How to apply

- Register every referenced cell and time-series row in `WorkbookRegistry` before emitting formulas; never hardcode intra-sheet or cross-sheet row numbers in `tools/sheets_*.py` or `tests/`.
- Size debt interest, construction IDC, and minimum-cash equity cures non-circularly from beginning-of-quarter balances and pre-equity cash flows (`0` cycles in Kahn topological sort).
- Compute annual (`FY1..FY10`) and `10-Yr` percentage margins and `DSCR` strictly as **ratios of period sums** (`Numerator_Sum / Denominator_Sum`), never unweighted averages of quarterly ratios.
- Maintain `< 1e-9` Balance Sheet conservation (`|Assets - (Liabilities + Equity)|`) and `< 1e-6` Python-to-Excel parity across all operating modes, chip architectures, cooling tiers, and schedule-delay scenarios.

## Scope

Applies to `tools/contracts.py`, `tools/excel_eval.py`, `tools/model_data.py`, `tools/sheets_*.py`, `workbook/datacenter-neocloud-model.xlsx`, and all financial/physics verification suites in `tests/`. Revisit only if a new asset class or multi-currency consolidation layer is introduced.

## Date and source

2026-11-25 — Owner analysis-lens and enterprise architecture directives (`PR #1`, `PR #2`).
