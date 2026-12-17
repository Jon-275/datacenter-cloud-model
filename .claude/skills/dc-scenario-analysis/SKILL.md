---
name: dc-scenario-analysis
description: Compare data center base, upside, downside, delayed start and severe cases. Use for one-variable sensitivities, financing pressure, funding peaks or the effect of pricing and timing on returns.
---

# Data Center Scenario Analysis

Work from the data center model repository root. Read `docs/analyst-skills.md` for setup, request fields and examples. Keep source files and results private. Use a fresh output folder and leave the original workbook untouched.

1. Identify the Base request and which decision is being tested. Keep the same deal and coverage period. Use the user's thresholds. Leave unspecified thresholds unset.
2. Add named scenarios. Read the preset drivers in the guide. The delay preset also changes costs, utilization and spreads. Use stress 1 with one changed input per sensitivity. For a severe case document each extra shock and its interaction with the preset. Check for double counting. Keep price overrides before the multiplier.
3. Run the study and inspect scenarios.md, assumptions.md and audit.md. Trace a material change to the workbook. Compare equity invested, project and sponsor IRR, equity NPV, peak debt, combined DSCR and the weakest quarter. Check excluded quarters and unavailable metrics.
4. Report changes from Base in percentage points and dollars. Rank the isolated sensitivities separately from combined stresses. Explain the size of each shock and which case first misses each test. Return the comparison and the relevant workbooks. Avoid attributing a combined move to one driver.

Use `.venv/bin/python tools/analyst.py run private/deal.json --out private/review` for a new study. Replace `run` with `verify` to reproduce it. Adapt the paths to the user's files.
