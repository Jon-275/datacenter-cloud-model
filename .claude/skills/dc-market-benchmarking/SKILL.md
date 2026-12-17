---
name: dc-market-benchmarking
description: Compare a data center case with dated market evidence for power, construction, GPU pricing, leases or financing. Use to test assumptions, screen comparable quotes or refresh a range.
---

# Data Center Market Benchmarks

Work from the data center model repository root. Read `docs/analyst-skills.md` for setup, request fields and examples. Keep source files and results private. Use a fresh output folder and leave the original workbook untouched.

1. Define the market, date, size, delivery period and contractual basis. For a current market request, look up dated primary sources such as published tariffs, filings and vendor rate cards. Cite a direct URL, document section, date and retrieval date. Use generic public searches. Keep all private terms local. If access is unavailable, state what remains unsupported.
2. Match currency, geography, reliability and load shape for power, shell versus fitted IT MW for cost, accelerator and term for compute, and tenor, leverage, fees and base rate for debt. Separate list prices from contracted rates. Keep at least two independent observations where available. Disclose a single source or stale evidence.
3. Add one `benchmarks` row per observation. For a point quote set low equal to high. Document scope, exclusions and conversion. Set comparable to false for unsuitable bases. Keep unconvertible sources in a separate exclusions list. Preserve the Base terms.
4. Run the study. Review benchmarks.md and identify the strongest outliers, evidence gaps and a defensible stress range. Label estimates. Never describe a sample or unverified quote as market evidence. Record any proposed changes separately for the analyst.

Use `.venv/bin/python tools/analyst.py run private/deal.json --out private/review` for a new study. Replace `run` with `verify` to reproduce it. Adapt the paths to the user's files.
