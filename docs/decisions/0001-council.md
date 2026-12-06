# 0001: Project Council Roles, Reviewer Budgets, and Proof Bar

## Decision

Establish a nine-role project council in `devloop/council/` grouped into five Tier-1 reviewers (`core`, `security`, `operations`, `claims`, `domain`) and two Tier-2 reviewers (`core`, `security`), with `council.require_status = [1, 2]` and every P0 or P1 finding backed by an executed command and recorded output.

## Why

Financial, physical-infrastructure, and spreadsheet-packaging changes fail silently if reviewed by prose inspection alone: a subtle sign, aggregation, or XML schema ordering mistake can misstate IRR, DSCR, or Balance Sheet conservation without throwing a Python exception. Grouping specialist roles (`architect`, `test-quality`, `security`, `operability`, `claims-docs`, `editor`, `financial-accounting`, `datacenter-physics`, `frontend-ux`) within bounded reviewer passes catches cross-layer defects at design time (`council-build`) and pre-merge (`council-review`) without exceeding reviewer budgets.

## How to apply

- Place role cards in `devloop/council/*.md` and validate them in CI via `devloop doctor --check` and `tests/test_council_health.py` (zero errors and zero drift warnings).
- Route model code, workbook and site artifacts, publication evidence, governance, and tests that enforce model or release safeguards to a reviewed tier. The paths in `devloop.toml` determine the tier for both Gemini and the council. The highest-risk changed path sets the tier for the pull request.
- Run `council-build` before implementing Tier-1 architectural changes and `council-review` before merging Tier-1 or Tier-2 changes. Every P0 or P1 finding must include a reproducible command and output; unexecuted concerns must be labeled hypotheses.
- Keep all repository prose, comments, decision records, and council artifacts free of coding-tool or model-brand attribution.

## Scope

Covers model and release changes, including their workflows and checks. Ordinary documentation and test edits use CI without Gemini or a council round. Documentation checks still cover links, tab order, input definitions, and claims. A path that has no explicit rule requires Tier 2 review. Revisit quarterly or when accepted findings reveal a gap.

## Date and source

2026-11-25 — Owner project governance directive following `PR #2`.

2026-12-05 — Owner directed that Gemini and council reviews apply to model and release changes.
