# 0001: Project Council Roles, Reviewer Budgets, and Proof Bar

## Decision

Establish a nine-role project council in `devloop/council/` grouped into five Tier-1 reviewers (`core`, `security`, `operations`, `claims`, `domain`) and two Tier-2 reviewers (`core`, `security`), with `council.require_status = [1, 2]` and every P0 or P1 finding backed by an executed command and recorded output.

## Why

Financial, physical-infrastructure, and spreadsheet-packaging changes fail silently if reviewed by prose inspection alone: a subtle sign, aggregation, or XML schema ordering mistake can misstate IRR, DSCR, or Balance Sheet conservation without throwing a Python exception. Grouping specialist roles (`architect`, `test-quality`, `security`, `operability`, `claims-docs`, `editor`, `financial-accounting`, `datacenter-physics`, `frontend-ux`) within bounded reviewer passes catches cross-layer defects at design time (`council-build`) and pre-merge (`council-review`) without exceeding reviewer budgets.

## How to apply

- Place role cards in `devloop/council/*.md` and validate them in CI via `devloop doctor --check` and `tests/test_council_health.py` (zero errors and zero drift warnings).
- Route `tools/*`, `tests/*`, `workbook/*`, `devloop/council/*`, and `docs/decisions/*` to Tier 1 so calculation, schema, and governance edits always require full council coverage.
- Run `council-build` before implementing Tier-1 architectural changes and `council-review` before merging Tier-1 or Tier-2 changes. Every P0 or P1 finding must include a reproducible command and output; unexecuted concerns must be labeled hypotheses.
- Keep all repository prose, comments, decision records, and council artifacts free of coding-tool or model-brand attribution.

## Scope

Covers all code, workbook artifacts, workflows, council role cards, and decision records in `datacenter-cloud-model`. Tier-3 documentation-only edits (`docs/**` outside `docs/decisions/*`) enforce automated link, tab-order, row-dictionary, and numerical-claim checks via CI without requiring a manual council status. Revisit quarterly or when accepted review findings cluster in an uncovered domain.

## Date and source

2026-11-25 — Owner project governance directive following `PR #2`.
