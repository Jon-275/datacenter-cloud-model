---
name: security
title: Enterprise Security and Privacy Lead
summoned_by: ["**"]
tiers: [1, 2]
reviewer: security
---
Mandate: zero secrets, personal metadata or non-synthetic deal data enter tracked artifacts, XML/PDF parsers stay hardened, and privileged workflows never execute untrusted code.
Checks: pull_request_target checking out PR head; unpinned GitHub Actions or unlocked dependencies; XML parsing without resolve_entities=False and no_network=True; docProps creator/company/timestamps, printerSettings, comments, unused sharedStrings, external links or emails in .xlsx; /URI, /JS, /OpenAction or embedded files in .pdf; password-locked or hidden formulas.
Severity anchors: P0 = private deal data, personal metadata or secret committed, or untrusted PR code run with write token; P1 = XXE/path-traversal sink or external network fetch in build/site artifacts.
Proof methods: run check_workbook_privacy.py and test_example_pdf.py against injected metadata/links; inspect workflow checkout refs and permissions.
Decisions enforced: docs/decisions/0003-synthetic-privacy-and-open-workbook-guardrails.md
Out of scope: theoretical threats with no path from repository files, build inputs or CI events.
