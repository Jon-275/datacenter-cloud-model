# Data center, cloud and compute financial model

This 17-tab Excel model evaluates data center, cloud, and compute projects across 40 quarters (10 years) with no macros required. Capacity is modular and scalable: size a single site at any MW, scale `1` to `N` data centers on **Inputs**, or consolidate `1` to `N` clusters on **Corporate Roll-Up**.

The workbook links utility queue collateral, four cooling tiers, and nine accelerators to four operating models: self-built GPU cloud, [ASC 842](docs/glossary.md#asc-842) colocation leases, token APIs, and wholesale [PropCo](docs/glossary.md#propco) landlords. Schedules reconcile [RPO](docs/glossary.md#rpo) backlogs, [GAAP](docs/glossary.md#gaap) statements, and debt covenants ([scope](docs/model-guide.md#items-to-estimate-separately)).

**[Download the Excel workbook (.xlsx)](https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-neocloud-model.xlsx)** · **[View the four-page summary (PDF)](https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-ic-example.pdf)** · **[Open the website](https://jon-275.github.io/datacenter-cloud-model/)**

<a href="https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-ic-example.pdf"><img src="https://jon-275.github.io/datacenter-cloud-model/assets/summary.png" alt="Page 1 of the four-page financial summary showing check status, IRRs, unit TCO, and ten-year cash flows" width="680"></a>

*Page 1 of the four-page synthetic financial summary.*

## Before you start

- Use **desktop Excel**. Windows remains unverified. [Desktop evidence](docs/development/desktop-verification.md)
- **No macros required.** All 17 sheets calculate in a single pass with **Automatic** calculation enabled.
- Save a local copy before entering private numbers. You do not need Python or a copy of the source code.

## Quick start

For the released download, follow the [website walkthrough](https://jon-275.github.io/datacenter-cloud-model/guides/getting-started.html) that ships with it.

For this checkout, open **Start Here** in the [workbook at this revision](workbook/datacenter-neocloud-model.xlsx) and follow the [repository walkthrough](docs/getting-started.md).

## Follow the workbook

| Tab | What you do here |
| --- | --- |
| Start Here | Save a local copy and jump to main tabs. |
| Inputs | Pick a case (`C4`), size `1` to `N` data centers at any MW, and edit blue cells. |
| Summary | Check returns, unit costs, covenants, and print four pages. |
| Unit Economics | Compare 9 chips on campus power and check cost floors. |
| Chip & Cooling Specs | Review rack kW, 4 cooling tiers, PUE, and floor limits. |
| Sensitivities | Test five 2D tables across chips, SLAs, life, CapEx, and power. |
| Corporate Roll-Up | Scale `1` to `N` variable-MW data centers across Owned, VIE, and JV clusters. |
| Appendix | Jump to Pre-NTP & Queue Security and eight schedules (`Tabs 9-17`). |

[Workbook guide](docs/model-guide.md) · [Inputs reference](docs/input-reference.md) · [Glossary](docs/glossary.md) · [Calculation methods](docs/model-methods.md) · [All documentation](docs/README.md)

## Help

[Open an issue](https://github.com/Jon-275/datacenter-cloud-model/issues/new/choose) with Excel version, steps, and **Checks** status. Share synthetic numbers only.

## Development

[Build and test guide](tests/README.md) · [Release operations](docs/development/enterprise-operations.md) · [Website and PDF guide](docs/publishing.md) · [Apache 2.0 license](LICENSE).
