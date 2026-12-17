---
name: dc-model-audit
description: Review a data center study independently for input errors, formula integrity, accounting, cash flow, debt coverage and unsupported conclusions. Use before relying on a study or when numbers disagree.
---

# Data Center Model Audit

Work from the data center model repository root. Read `docs/analyst-skills.md` for setup, request fields and examples. Keep source files and results private. Use a fresh output folder and leave the original workbook untouched.

1. Get the original request from the analyst and the study folder. Run verify against that request. Treat a mismatch as a blocker. Preserve the disputed files and reproduce separately. For a hand-edited workbook, report the scope of any read-only comparison. The study verifier cannot certify arbitrary files.
2. Read audit.md and trace the material results using analysis.json locations. Review all nonpassing checks, differences and excluded quarters. Spot-check one period directly from underlying figures. Challenge idle power, refresh timing, working capital, lease accounting, interest during construction, cash available for debt service, exit proceeds and the separation of sponsor and project returns.
3. Cross-check dated source terms, units, mode, overrides, quoted versus effective prices, covenant years and the definition of coverage. Separate the combined test, weak quarters and advisory debt yield. Two calculations can share a mistaken assumption.
4. Return prioritized exceptions with case, cell, expected and observed values, effect, supporting evidence and corrective action. Put calculation discrepancies first, then underwriting risks and missing evidence. Name untested areas. A successful reproduction alone gives no assurance on source terms or investment quality.

Use `.venv/bin/python tools/analyst.py run private/deal.json --out private/review` for a new study. Replace `run` with `verify` to reproduce it. Adapt the paths to the user's files.
