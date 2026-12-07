# 0007. Add devloop's financial-modeling council reviewer

## Decision

devloop 0.15 suggests its library's `financial-modeling` reviewer for a project that uses openpyxl. Asked whether to decline it, since the project's own `financial-accounting` card reviews the workbook, or to add it, the owner answered "Add the pack" on 2026-12-07.

## Why

The pack's checks (statement tie-outs, circular formulas, fixed-scale assumptions, cached values that disagree with evaluated formulas) are spread across this project's architect, test-quality and financial-accounting cards; one card that owns them makes a workbook change reviewed against all of them together.

## How to apply

`devloop/council/financial-modeling.md` is a tier-1 domain reviewer, summoned by the workbook and the Python that builds, evaluates or feeds it (`workbook/*`, `tools/build_workbook.py`, `tools/sheets_*.py`, `tools/excel_eval.py`, `tools/corporate_engine.py`, `tools/model_*.py`, `tools/benchmark_finance.py`, `tools/irr_policy.py`, `tools/check_rebuild_parity.py`, `tools/workbook_*.py`, `tools/export_web_fixtures.py`, `tests/verify_workbook.py`, and any `.xlsx`). Tier 1 still summons at most five reviewers (`[council] max_reviewers`). The card enforces this decision and decision 0002.

## Scope

Council review of workbook and model changes. Pricing judgement and layout stay out of its scope, as the card says.

## Date and source

2026-12-07, the owner's answer during the move to devloop v0.15.0.
