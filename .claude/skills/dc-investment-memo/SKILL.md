---
name: dc-investment-memo
description: Draft a data center investment committee memo and printable slides from verified campus cases. Use to explain returns, funding, debt coverage, downside risk, open diligence and decision conditions.
---

# Data Center Investment Memo

Work from the data center model repository root. Read `docs/analyst-skills.md` for setup, request fields and examples. Keep source files and results private. Use a fresh output folder and leave the original workbook untouched.

1. Verify the case folder against the original brief. If files differ, stop using their numbers and identify the mismatch. Review audit.md, assumptions.md, benchmarks.md and scenarios.md before drafting.
2. Start with the decision requested and conditions. Explain who pays, what is being built, the forecast period and when capital is needed. Separate project returns, equity returns, cash distributions and sale proceeds. Show the funding peak and date. Identify the largest downside and which lender or investor tests it misses.
3. Use memo.md and slides.html as the numerical draft. Save any edits separately. Add a short assessment based on source evidence, action owners and remaining diligence. Quote material amounts with case, units and workbook references from analysis.json. Identify illustrative assumptions and risks that the model cannot test.
4. Recheck every figure and risk on the slides against the memo and study. Return both with a concise cover note. Do not convert a screen into an approval. Keep a hold visible until discrepancies, required evidence and failed tests are resolved.

Use `.venv/bin/python tools/analyst.py run private/deal.json --out private/review` for a new study. Replace `run` with `verify` to reproduce it. Adapt the paths to the user's files.
