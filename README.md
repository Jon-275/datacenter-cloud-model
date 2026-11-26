# Data center, cloud and compute financial model

Chip choice sets token revenue per megawatt and facility cooling CapEx at the same time. This macro-free Excel workbook models 100 MW phased data center campuses, colocation leases, GPU clusters, [RPO](docs/glossary.md#rpo) backlogs, project debt covenants, and token margins across 40 quarters (10 years). [Scope and items estimated separately](docs/model-guide.md#items-to-estimate-separately)

**[Download the Excel workbook (.xlsx)](workbook/datacenter-neocloud-model.xlsx?raw=1)** · **[View the four-page summary (PDF)](docs/examples/datacenter-ic-example.pdf)** · **[Open the benchmark website](https://jon-275.github.io/datacenter-cloud-model/)**

<a href="docs/examples/datacenter-ic-example.pdf"><img src="docs/images/summary.png" alt="Page 1 of the four-page 100 MW financial summary showing check status, IRRs, unit TCO, and ten-year cash flows" width="680"></a>

*Page 1 of the four-page synthetic financial summary. All preloaded figures are illustrative benchmarks.*

## Before you start

- Open `datacenter-neocloud-model.xlsx` in **desktop Microsoft Excel** (macOS or 64-bit Windows) or **LibreOffice Calc**.
- **Zero macros are required.** All 17 sheets calculate in a single pass when **Automatic** calculation is enabled.
- You do not need Python or a copy of the source code. Save a local copy before entering private numbers.

## Quick start

Follow the [five-minute walkthrough](docs/getting-started.md): select a reference case (`1` to `5`) in **Inputs!C4**, select a stress scenario (`1` to `4`) in **Inputs!C5**, and review the four-page summary on **Summary**. Export a PDF before changing inputs.

## Follow the workbook

Move from left to right across the main tabs:

| Tab | What you do here |
| --- | --- |
| Start Here | Save a local copy and jump to Inputs, Summary, or Corporate Roll-Up. |
| Inputs | Pick a reference case (`C4`), apply a stress (`C5`), and edit blue assumptions. |
| Summary | Check returns, unit costs, covenants, and print the four-page summary. |
| Unit Economics | Compare 9 chips on 100 MW utility power and check cost floors. |
| Chip & Cooling Specs | Review rack kW, 4 cooling tiers, PUE, and floor-load limits. |
| Sensitivities | Test five 2D tables across chips, SLAs, useful life, CapEx, and power. |
| Corporate Roll-Up | Combine Owned, VIE, and JV campuses with parent L/Cs and NOLs. |
| Appendix | Jump to Pre-NTP & Queue Security and eight schedules (`Tabs 9-17`). |

[Workbook guide](docs/model-guide.md) · [Inputs reference](docs/input-reference.md) · [Glossary](docs/glossary.md) · [Calculation methods](docs/model-methods.md) · [All documentation](docs/README.md)

## Help

[Open an issue](https://github.com/Jon-275/datacenter-cloud-model/issues/new/choose) with your Excel version, steps taken, and **Checks** status. Share synthetic numbers only and never attach confidential workbooks.

## Development

Maintainer references: [Build and test guide](tests/README.md) · [Release operations](docs/development/enterprise-operations.md) · [Website and PDF guide](docs/publishing.md) · [Apache 2.0 license](LICENSE).
