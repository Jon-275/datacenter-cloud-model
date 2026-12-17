# Data center, cloud and compute financial model

Compare data center investments from a single site to a portfolio. The Excel model forecasts cash flow, borrowing needs and returns over 10 years. The examples cover building a GPU cloud, leasing space, selling tokens and renting a facility to a tenant.

**[Download the workbook](https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-neocloud-model.xlsx)** · **[View the summary (PDF)](https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-ic-example.pdf)** · **[Review the website](https://jon-275.github.io/datacenter-cloud-model/)**

<a href="https://jon-275.github.io/datacenter-cloud-model/downloads/datacenter-ic-example.pdf"><img src="https://jon-275.github.io/datacenter-cloud-model/assets/summary.png" alt="Example summary showing project and sponsor returns, unit costs, and cash flow" width="680"></a>

## Get started

Open a working copy in desktop Excel with calculation set to **Automatic**. Validated on Mac. No macros required.

The examples use [sample assumptions](docs/requirements-and-benchmarks.md#assumption-register). On **Start Here**, select **Review the baseline**. On **Summary**, compare the project return with the sponsor's return after financing. Check when borrowing peaks and which risks still need review.

Follow the [five-minute walkthrough](https://jon-275.github.io/datacenter-cloud-model/guides/getting-started.html). Use the [workbook guide](docs/model-guide.md) to trace a result, compare cases or build a portfolio.

Use the optional [analyst skills](docs/analyst-skills.md) to turn deal documents into a working case, compare scenarios and prepare an investment memo.

## What's changed in v0.5.0

The website links above open the current public version. For this analysis, use the [v0.5.0 workbook](workbook/datacenter-neocloud-model.xlsx) and [matching walkthrough](docs/getting-started.md).

You can set the years for the lender's coverage test and see the weakest quarter. Project returns now exclude construction interest. The portfolio calculates each campus at its own size and start date. [See how the example returns changed](docs/development/candidate-reconciliation.md#what-changed-for-investors).

[All guides](docs/README.md) · [Inputs reference](docs/input-reference.md) · [Calculation methods](docs/model-methods.md) · [Glossary](docs/glossary.md)

## Help

[Open an issue](https://github.com/Jon-275/datacenter-cloud-model/issues/new/choose) with your Excel version, steps, and **Checks** status. Share fictional figures only.

## Development

[Build and test guide](tests/README.md) · [Release operations](docs/development/enterprise-operations.md) · [Website and PDF guide](docs/publishing.md) · [Apache 2.0 license](LICENSE)
