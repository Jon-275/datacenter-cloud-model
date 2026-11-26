# Documentation

This workbook answers one core capital-allocation question: **given a power envelope, chip generation, cooling design, and contract structure, what unit price and leverage deliver target equity returns without breaching physical or lender limits**? Open it in desktop Excel or LibreOffice Calc with **Automatic** calculation enabled (zero macros required), and save a private copy before entering confidential terms.

## Choose your path (4 roles)

| Role & time budget | Decision you need to make | Start here |
| --- | --- | --- |
| **1. Executive / IC Reader (`5 min`)** | Judge project returns, unit margins, covenants, and check status, then export a 4-page PDF. | [5-minute walkthrough](getting-started.md) · `Summary` |
| **2. Deal Desk & FP&A (`15 min`)** | Compare buy vs. colocate vs. token API vs. landlord deals, price floors, and multi-campus roll-ups. | [Workbook guide](model-guide.md) · [Top-10 & full inputs](input-reference.md) |
| **3. Credit, Grid & Tax Auditor (`30 min`)** | Verify pre-NTP utility collateral, air permits, 40-quarter schedules, GAAP/tax rules, and SEC comps. | [Schedules](workbook-schedules.md) · [Methods](model-methods.md) · [Benchmarks](requirements-and-benchmarks.md) |
| **4. Term & Input Lookup (`1 min`)** | Decode any engineering, grid, credit, or accounting acronym, or check a row's valid bounds. | [Plain-language glossary](glossary.md) · [Inputs reference](input-reference.md) |

## Follow the workbook

| Workbook tab | Decision supported and guide |
| --- | --- |
| Start Here | [Set up a safe working copy and launch the 5-minute walkthrough](getting-started.md) |
| Inputs | [Switch deals and stresses](model-guide.md#inputs) · [Top-10 drivers and full row dictionary](input-reference.md) |
| Summary | [Read the 4-page IC verdict](model-guide.md#summary) · [Print or export PDF](model-guide.md#print-the-four-page-report) |
| Unit Economics | [Compare 9 chips on 100 MW power and set rate floors](model-guide.md#unit-economics) |
| Chip & Cooling Specs | [Match rack kW and cooling tiers to avoid retrofit surprises](model-guide.md#chip-and-cooling-specs) |
| Sensitivities | [Find breakeven pricing, utilization, build cost, and power rates](model-guide.md#sensitivities) |
| Corporate Roll-Up | [Combine Owned, VIE, and JV campuses with HoldCo L/Cs and NOLs](model-guide.md#corporate-roll-up) |
| Appendix | [Audit Pre-NTP & Queue Security plus eight 40-quarter schedules](workbook-schedules.md) |

## Deep reference

- [Glossary of terms and acronyms (`174` plain-English definitions)](glossary.md)
- [Input reference (`Top-10` shortlist + Tab 2, Tab 9, and Tab 7 dictionaries)](input-reference.md)
- [Calculation rules, intuition, and Deal 1 worked checks](model-methods.md)
- [SEC filings, grid tariffs, and hardware benchmark survey](requirements-and-benchmarks.md)
- [Items to estimate separately](model-guide.md#items-to-estimate-separately)

## Maintain and release the project

- [Build, verify and test the workbook](../tests/README.md)
- [Website, PDF rendering, and visual/report design standards](publishing.md)
- [Enterprise release governance and usability protocol](development/enterprise-operations.md)
- [Model contracts and calculation invariants](development/model-contracts.md)
- [Historical Wave-2 architecture record](development/enhancement-plan.md)
