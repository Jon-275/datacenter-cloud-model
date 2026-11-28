# 0004: Decision-First Workbook Route, Four-Page Self-Contained IC Report, and Zero-JS Showcase

## Decision

Organize the workbook left-to-right around user decisions (`Start Here → Inputs → Summary → Unit Economics → Chip & Cooling Specs → Sensitivities → Appendix → Schedules`), format `Summary` as a 4-page `Letter`/`A4` portrait report ending with a complete **Input & Financing Decisions Record**, separate spreadsheet-user guides from maintainer build docs in exact tab order, and serve downloads and read-only scenario comparisons from a dependency-free static HTML/CSS website.

## Why

Executives, deal desks, and external lenders need immediate orientation (`Start Here`), side-by-side scenario comparison (`Inputs`), and a printable Investment Committee package (`Summary` + exported PDF) that carries its own assumption provenance—without installing Python, enabling macros, or sending deal assumptions to external servers or browser trackers.

## How to apply

- Keep `Start Here` selected on open (`tabSelected="1"`) with one-click jumps to `Inputs`, `Summary`, and `Appendix`, and put consistent navigation controls in the first view of supporting sheets. Keep charts below the data tables.
- Constrain `Summary` print geometry to 4 portrait pages (`Cols B:I`, non-printing navigation rail in `Col K`), with Page 4 echoing active `Inputs` cells via live formulas, and reconcile `docs/examples/datacenter-ic-example.pdf` cell-for-cell against cached `Summary` values.
- Keep `README.md` and `docs/` user-first and ordered strictly by workbook tab sequence, verified by `tests/test_docs_and_claims.py`.
- Build `site/index.html` and `site/explorer.html` with pure HTML5 and CSS3—zero `<script>` tags, zero external web fonts, zero analytics, WCAG 2.2 AA contrast/reflow, and SHA-256 parity on packaged downloads.

## Scope

Applies to workbook tab layout, `Summary`, `docs/`, `README.md`, `docs/examples/datacenter-ic-example.pdf`, `docs/images/*.png`, and `site/`. Any future interactive client-side calculator (`W2`) requires a separate owner decision after `ModelContracts/v1` parity and usability evidence are established.

## Date and source

2026-11-25 — Owner UX, website, and documentation productization directive (`PR #2`).
