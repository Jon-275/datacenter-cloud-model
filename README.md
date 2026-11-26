# Data center, neocloud and compute financial model

Underwrite 100 MW phased data center campuses, colocation leases, GPU clusters, take-or-pay RPO backlogs, project debt covenants, and token margins across 40 quarters (10 years) in Excel. Compare PropCo landlords, leased-colocation neoclouds, self-built clusters, and managed token APIs in one non-circular workbook. [Scope and items estimated separately](docs/model-guide.md#items-to-estimate-separately)

**[Download the workbook](https://github.com/Jon-275/datacenter-cloud-model/releases/latest/download/datacenter-neocloud-model.xlsx)** · **[View the website](https://jon-275.github.io/datacenter-cloud-model/)** · **[Preview the IC report](docs/examples/datacenter-ic-example.pdf)**

<a href="docs/examples/datacenter-ic-example.pdf"><img src="docs/images/summary.png" alt="Page 1 of the synthetic four-page 100 MW IC report showing check status, IRRs, unit TCO, and cash flows" width="680"></a>

*Page 1 of the four-page synthetic IC report. All preloaded figures are illustrative benchmarks.*

## Before you start

- Use **desktop Microsoft Excel** (macOS or 64-bit Windows) or **LibreOffice Calc** in native `.xlsx` format.
- **Zero macros are required.** Outputs update via standard formulas with **Automatic** calculation enabled.
- You do not need Python or a copy of the source code. Save a private copy before entering proprietary deal terms.

## Compare operating modes and architectures

Start with the [synthetic 100 MW example](docs/getting-started.md). On **Inputs**, switch the reference deal selector in **C4** (`1` to `5`) and the global stress overlay in **C5** (`1` to `4`), then inspect **Summary**. Save or print a PDF copy before changing deal assumptions.

## Follow the workbook

Follow the tabs from left to right:

| Tab | What to do |
| --- | --- |
| Start Here | Save a private copy and open Inputs or Summary. |
| Inputs | Select a reference deal (`C4`), choose a stress overlay (`C5`), and edit blue assumptions. |
| Summary | Read the four-page Investment Committee report and export it as a PDF. |
| Unit Economics | Compare 9 accelerator SKUs on 100 MW utility power and set deal-desk price floors. |
| Chip & Cooling Specs | Review silicon specs, 4 facility cooling tiers, PUE, and structural slab limits. |
| Sensitivities | Test five two-way matrices across chip SKUs, SLAs, useful life, build cost, and power. |
| Appendix | Open the eight 40-quarter financial schedules and audit checks (`Tabs 8-15`). |

[Workbook guide](docs/model-guide.md) · [Input reference](docs/input-reference.md) · [Calculation rules](docs/model-methods.md) · [All documentation](docs/README.md)

## Help

[Ask a question or report a problem](https://github.com/Jon-275/datacenter-cloud-model/issues/new/choose). Include your Excel version, exact steps, and any status message on **Checks**. Use synthetic figures only; never attach a confidential deal workbook or customer report.

## Development

For repository maintainers: [Build and test guide](tests/README.md) · [Enterprise operations](docs/development/enterprise-operations.md) · [Website and releases](docs/publishing.md) · [Apache 2.0 license](LICENSE).
