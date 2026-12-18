# Review an investment with the workbook

You can complete the [walkthrough](getting-started.md) in Excel alone. For a review that needs separate case files, a list of missing evidence and an investment memo, use `$dc-investment-analyst`. Each study covers one campus and leaves the original workbook unchanged.

## Try a first study

Open the project folder in an assistant that supports project skills. Start a new chat and try this request.

> Use $dc-investment-analyst with examples/analyst/deal.json. How much equity do I need in Downside? What would cause me to miss the lender's coverage requirement?

1. Open **Summary** in `case-00.xlsx` for Base and `case-01.xlsx` for Downside. The sponsor contributes $791.0M in Base and $1,242.1M in Downside. Both use the $6.10 offer from the [walkthrough](getting-started.md#3-compare-scenarios).
2. Check `scenarios.md` for the effective price, returns and debt coverage. In Downside, coverage is 2.39x over the test period and 1.88x in the weakest quarter.
3. Read `assumptions.md` and `audit.md` before sharing `memo.md`. The memo compares the same $6.10 offer in both cases. Downside requires $451.0M more equity and reduces sponsor IRR by 42.83 percentage points. The separate $4.00 offer tests a further price cut.

The example uses fictional terms. The study keeps source details in `assumptions.md`. If you continue in Excel, record the documents you review in Deal Setup. For a live deal, use an approved environment and a new request. Keep the original documents, review every sample assumption and keep confidential terms out of public searches and the repository.

## What could change the decision?

Read `thresholds.md` to see how each risk affects equity returns, cash needed and debt coverage. Each test changes one assumption from Base. The largest change in sponsor IRR appears first. In Excel, you can also rank by equity required or coverage. The size of the shock matters.

The study tests selling prices from 40% to 150% of Base, power costs from zero to three times Base, delays up to eight quarters and utilization up to the operating limit. Excel shows nine tested points. The study checks a finer range and reports an interval when the results cross a target consistently. A result that passes throughout the range can still fail outside it. Review gaps and unavailable results in the report. Check the lender's minimum separately from any targets you set.

## Focus on one question

| Example request | What to review |
| --- | --- |
| Use `$dc-deal-intake` to map my lease and power quote. What is missing? | Compare the source, date, unit and cell in `assumptions.md` with **Inputs**. Resolve conflicts before relying on the case. |
| Use `$dc-market-benchmarking` to check the tariff against local utility rates. | Check scope and dates in `benchmarks.md`. The skill can research public sources when asked. The workbook has no live market feed. |
| Use `$dc-scenario-analysis` to test lower prices and a later start. | Compare **Summary** with `scenarios.md`. Check peak borrowing and equity needed as well as returns. |
| Use `$dc-model-audit` to explain the open checks and test the cash flows. | Start with **Checks** and `audit.md`. Review every discrepancy and advisory. A passing model can still depend on missing site evidence. |
| Use `$dc-investment-memo` to draft the decision and list conditions. | Read `memo.md`. Open `slides.html` in a browser to present or print. Confirm the figures and unresolved risks before sharing. |

You can start at any step with an existing request. Keep the original request and completed study together. Use a new folder for each revision. Save any manual Excel edits or changes to the memo separately.

## Run the example yourself

From the repository root, use Python 3.12 and uv. Run the setup command once. On Windows, replace `.venv/bin/python` with `.venv/Scripts/python.exe`.

```sh
uv sync --locked
.venv/bin/python tools/analyst.py fields --deal 2
.venv/bin/python tools/analyst.py run examples/analyst/deal.json --out private/example
.venv/bin/python tools/analyst.py verify examples/analyst/deal.json --out private/example
```

The first workbook is Base. Each additional workbook follows the order in the [example request](../examples/analyst/deal.json). The output folder must be new. Use a direct path under `private/` or outside this project. Treat a folder without `receipt.json` as incomplete.

## Prepare a request

Start with these four fields in `private/deal.json`. Choose the closest starting point from the [inputs reference](input-reference.md).

```json
{"version": "v0.7.0", "name": "Leased site", "as_of": "2026-12-16", "deal": 2}
```

Deal 1 builds a GPU campus. Deal 2 leases space. Deal 3 sells tokens. Deal 4 leases a facility to a tenant. Deal 5 models a retrofit. The starting point sets the defaults for all terms you leave out.

- **Terms.** Run `fields` for that deal to see editable inputs, allowed operating modes and units. Under `terms`, use the field name as the key. Supply a number, unit, source with page or section, date and evidence type. Use `contract`, `quoted`, `published`, `estimate` or `sample`. Use a date no later than the study date.
- **Units.** Enter 20 with unit `%` or 0.20 with unit `fraction`. The workbook stores both as 0.20. A tariff of $0.065/kWh becomes $65/MWh. Use the exact listed unit for other inputs. Separate demand charges and taxes before comparing rates. For chip-hour pricing, omit the override to use the catalog. An explicit quote must be positive.
- **Evidence.** List material field names under `required`. Each case uses its own terms. If Downside replaces a contracted price with an estimate, the price stays open for Downside. A sample or missing term also stays open. An empty list means you have specified no evidence requirements. Review the remaining sample assumptions even when the list is clear.
- **Benchmarks.** Add dated ranges under `benchmarks`. Use the same basis as the input. Explain the location, contract length and exclusions in `scope`. Set `comparable` to false to show a source separately. A benchmark never changes the deal.
- **Cases.** Each scenario starts with Base terms. Add a unique name and a `stress` code. Use 1 for Base, 2 for Upside, 3 for Downside and 4 for a six-month delay. Codes 2 through 4 change several assumptions together. Scenario terms replace Base inputs before the multiplier applies. For a single sensitivity, choose 1 and edit one term.
- **Credit.** Set `years` to the first and last forecast years for combined coverage, such as `[3, 6]`. The quarterly test excludes debt service of $50,000 or less. Under `hurdles`, use a decimal for `equity_irr` and a multiple for `dscr`. These investment tests apply to every case and leave the workbook's lender test unchanged.

## What verification covers

The tool checks the original workbook, recalculates each copy and compares its cash flows and debt balances with the project's separate campus calculation. Both use the same assumptions. Review the [methods](model-methods.md) for accounting and timing choices.

The `verify` command rebuilds the study from the supplied request and compares the saved files. Use the same software versions and the original request. Reopening and saving in Excel can change the file. A match confirms reproducibility. It cannot confirm the authenticity of a quote or the suitability of a projection. Use `analysis.json` to trace the figures to workbook cells and check the software versions and file fingerprints. Keep a copy of the toolkit with each study you need to reproduce.
