# Documentation

Use desktop Microsoft Excel on macOS or 64-bit Windows, or LibreOffice Calc, with `.xlsx` calculation set to **Automatic** (zero macros required). Save a private local copy before entering proprietary pricing, customer RPO schedules, or lender terms, and use synthetic figures when asking for help on GitHub.

## Follow the workbook

| Workbook tab | Guide |
| --- | --- |
| Start Here | [Try the synthetic 100 MW example](getting-started.md) |
| Inputs | [Configure a deal](model-guide.md#inputs) · [Input reference in row order](input-reference.md) |
| Summary | [Read the four-page IC report](model-guide.md#summary) · [Print it](model-guide.md#print-the-four-page-report) |
| Unit Economics | [Set pricing floors and compare chips](model-guide.md#unit-economics) |
| Chip & Cooling Specs | [Review hardware and cooling specs](model-guide.md#chip-and-cooling-specs) |
| Sensitivities | [Stress-test rates, SLAs and build costs](model-guide.md#sensitivities) |
| Corporate Roll-Up | [Scale multi-campus portfolios and HoldCo capital](model-guide.md#corporate-roll-up) |
| Appendix | [Inspect Pre-NTP & Queue Security and the 40-quarter schedules](workbook-schedules.md) |

## Deep methodology and market benchmarks

- [Calculation rules and accounting methods](model-methods.md)
- [Pre-NTP permitting, EPA NOx physics and queue collateral](model-methods.md#pre-ntp-permitting-epa-nox-physics-and-queue-collateral)
- [Multi-campus corporate consolidation and Federal NOL shield](model-methods.md#multi-campus-corporate-consolidation-and-federal-nol-shield)
- [GAAP versus burdened compute gross margin](model-methods.md#gaap-versus-burdened-compute-gross-margin)
- [PropCo debt, GPU DDTL and preferred waterfall](model-methods.md#propco-facility-debt-and-four-constraint-underwriting)
- [Token throughput and interactivity Pareto math](model-methods.md#token-throughput-and-interactivity-pareto-math)
- [SEC filings and hardware benchmark survey](requirements-and-benchmarks.md)
- [Items to estimate separately](model-guide.md#items-to-estimate-separately)

## Maintain and govern the project

- [Build, verify and test the workbook](../tests/README.md)
- [Enterprise release governance, IT deployment and usability protocol](development/enterprise-operations.md)
- [Model contracts and calculation invariants](development/model-contracts.md)
- [Maintain the website and GitHub releases](publishing.md)
- [Master architecture and delivery ledger](development/enhancement-plan.md)
