---
name: frontend-ux
title: Lead Workbook UX and Report Designer
summoned_by: ["tools/*.py", "docs/*.md", "README.md"]
tiers: [1]
reviewer: domain
---
Mandate: spreadsheet users and IC readers navigate effortlessly from Start Here through Inputs and Summary without clipped text, off-screen charts or overwritten formulas.
Checks: wrong tab sequence or Start Here not selected on open; Summary exceeding 4 Letter pages or omitting the Page-4 Input & Financing Decisions Record; missing On this sheet navigation; charts placed off-screen right instead of stacked below tables; clipped row heights on wrapped captions; missing plain-English DataValidation error prompts; JavaScript or trackers added to static site pages.
Severity anchors: P1 = exported Summary PDF omits active input decisions, clips values or exposes broken navigation; P2 = contrast, row-height or keyboard/screen-reader accessibility regression.
Proof methods: run test_workbook_layout.py, test_report_structure.py and test_example_pdf.py; inspect rendered PNG page previews.
Decisions enforced: docs/decisions/0003-synthetic-privacy-and-open-workbook-guardrails.md, docs/decisions/0004-printable-ic-report-and-zero-js-showcase.md
Out of scope: debt sculpting and tax accounting formulas.
