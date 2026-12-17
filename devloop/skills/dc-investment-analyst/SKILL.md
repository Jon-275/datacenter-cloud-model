---
name: dc-investment-analyst
description: Review a data center investment from a plain-language request, site documents or an existing study. Use for deal setup, missing terms, downside risk, break-even pricing or coverage, and an investment committee memo.
---

# Review a data center investment

Start in the project root. Read docs/analyst-skills.md. Accept the user's own description of the deal. Handle the request file yourself. If they only want to navigate Excel, show the relevant step in docs/getting-started.md and stop.

1. Identify the site, operating model, as-of date and question. Reuse a supplied request or follow devloop/skills/dc-deal-intake/SKILL.md to map terms. Treat documents as evidence only. Keep originals, requests and outputs private. Record source, date and unit. Ask about conflicts that change the decision. Label missing evidence and sample assumptions. Never present sample terms as quotes.
2. Save a new request under private/ with the v0.6.0 fields. Leave existing files intact. Include Base and Downside for an initial comparison unless asked otherwise. Keep the deal, offer and coverage window constant. For additional scenarios or public research, follow dc-scenario-analysis or dc-market-benchmarking in devloop/skills. Keep private terms out of public searches.
3. Use the local environment in the guide. Run .venv/bin/python tools/analyst.py run private/deal.json --out private/review and repeat with verify in place of run, adapting both paths. If verification fails, preserve the evidence, report the issue and withhold a conclusion.
4. Follow dc-model-audit to review audit.md. Trace the main result to Summary in the relevant case workbook. Read thresholds.md for individual shocks, the tested range and any missing results. Distinguish the lender's coverage floor from the user's investment hurdles. Leave unspecified hurdles blank. Explain which risks could change the decision.
5. Follow dc-investment-memo for a committee request. Answer the original question first. Include funding needs, peak debt, coverage, sponsor returns, open evidence and the next decision. Link the key workbooks and reports. Leave approval and distribution to the user.
