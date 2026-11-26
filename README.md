# Data center, neocloud and compute financial model

Chip selection sets token revenue per megawatt and facility cooling CapEx at the same time. Underwrite 100 MW phased data center campuses, colocation leases, GPU clusters, RPO backlogs, project debt covenants, and token margins across 40 quarters (10 years) in one macro-free, non-circular Excel workbook. [Scope and items estimated separately](docs/model-guide.md#items-to-estimate-separately)

**[Download the workbook](https://github.com/Jon-275/datacenter-cloud-model/releases/latest/download/datacenter-neocloud-model.xlsx)** · **[View the website](https://jon-275.github.io/datacenter-cloud-model/)** · **[Preview the IC report](docs/examples/datacenter-ic-example.pdf)**

<a href="docs/examples/datacenter-ic-example.pdf"><img src="docs/images/summary.png" alt="Page 1 of the synthetic four-page 100 MW IC report showing check status, IRRs, unit TCO, and cash flows" width="680"></a>

*Page 1 of the four-page synthetic IC report. All preloaded figures are illustrative benchmarks.*

## Before you start

- Open in **desktop Microsoft Excel** (macOS or 64-bit Windows) or **LibreOffice Calc** in `.xlsx` format.
- **Zero macros are required.** Formulas recalculate automatically when **Automatic** calculation is enabled.
- You do not need Python or a copy of the source code. Save a private copy before entering deal terms.

## Start in three steps

Follow the [five-minute walkthrough](docs/getting-started.md): pick a reference deal (`1` to `5`) in **Inputs!C4**, pick a stress case (`1` to `4`) in **Inputs!C5**, and read the four-page decision packet on **Summary**. Save a PDF before editing assumptions.

## Follow the workbook

Move from left to right by decision:

| Tab | Decision or action |
| --- | --- |
| Start Here | Save a private copy and jump to Inputs or Summary. |
| Inputs | Pick a deal (`C4`), apply a stress (`C5`), and edit blue assumptions. |
| Summary | Review returns, TCO, covenants, and print the four-page IC report. |
| Unit Economics | Compare 9 chips on 100 MW power and set price floors. |
| Chip & Cooling Specs | Check rack kW, 4 cooling tiers, PUE, and floor-load limits. |
| Sensitivities | Stress-test five 2D tables across chips, SLAs, life, CapEx, and power. |
| Corporate Roll-Up | Combine regional campuses (Owned, VIE, JV) with HoldCo L/Cs and NOLs. |
| Appendix | Route to Pre-NTP & Queue Security and eight schedules (`Tabs 9-17`). |

[Workbook guide](docs/model-guide.md) · [Input reference](docs/input-reference.md) · [Glossary](docs/glossary.md) · [Calculation rules](docs/model-methods.md) · [All documentation](docs/README.md)

## Help

[Ask a question or report a problem](https://github.com/Jon-275/datacenter-cloud-model/issues/new/choose) with your Excel version, steps taken, and **Checks** status. Share synthetic numbers only; never attach confidential deal files.

## Development

For repository maintainers: [Build and test guide](tests/README.md) · [Enterprise operations](docs/development/enterprise-operations.md) · [Website and releases](docs/publishing.md) · [Apache 2.0 license](LICENSE).
