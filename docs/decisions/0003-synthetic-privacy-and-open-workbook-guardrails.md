# 0003: Synthetic-Only Tracked Artifacts, Passwordless Sheet Protection, and Deterministic Packaging

## Decision

Track only synthetic reference benchmarks in committed `.xlsx` and `.pdf` artifacts verified by an automated privacy and metadata gate (`tools/check_workbook_privacy.py`), protect worksheet formulas using passwordless `sheetProtection` with visible formulas (`hidden="0"`) paired with plain-English Excel Data Validation, and emit bit-for-bit deterministic archives.

## Why

Institutional users evaluate the workbook on corporate endpoints where VBA macros and opaque password locks trigger security blocks or prevent auditability, while maintainers must guarantee that personal filesystem paths, document author metadata, printer settings, or confidential deal terms never leak into git history or public downloads.

## How to apply

- Keep the release workbook in macro-free `.xlsx` format (`fullCalcOnLoad="1"`, cached `<v>` values populated on 100% of formula cells).
- Lock formula and label cells (`locked="1" hidden="0"`) and unlock only registered entry cells (`locked="0" hidden="0"`, including all cells of merged entry fields) with **no sheet password**, and mirror every `<dataValidation>` bound in formula checks on `Checks` to catch copy-paste overrides.
- Strip `docProps/core.xml` personal fields, `printerSettings`, comments, external links, and unused shared strings; normalize archive entry ordering and timestamps so two clean builds produce identical SHA-256 digests.
- Fail CI via `check_workbook_privacy.py` if any non-synthetic value, external relationship, email, or local path appears in tracked workbooks or PDFs.

## Scope

Applies to `tools/build_workbook.py`, `tools/workbook_layout.py`, `tools/input_validation.py`, `tools/workbook_protection.py`, `tools/check_workbook_privacy.py`, `workbook/*.xlsx`, and `docs/examples/*.pdf`.

## Date and source

2026-11-25 — Owner productization and enterprise governance directive following `Jon-275/financial-model` adoption review.
