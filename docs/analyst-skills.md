# Review an investment with the workbook

The [walkthrough](getting-started.md) takes you through a deal in Excel. If you also need a workbook for each scenario, a list of open items and an investment memo, use `$dc-investment-analyst`. Each study covers one campus and leaves the original workbook unchanged.

## Try a first study

Open the project folder in an assistant that supports project skills. Start a new chat with this request.

> Use $dc-investment-analyst with examples/analyst/deal.json. How much more equity do we need in Downside? At what price would we miss the lender's coverage requirement?

Open **Summary** in `case-00.xlsx` for Base and `case-01.xlsx` for Downside. Both use the fictional [$6.10 offer](getting-started.md#3-compare-scenarios).

| Measure | Base | Downside |
| --- | ---: | ---: |
| Sponsor equity | $791.0M | $1,242.1M |
| Sponsor IRR | 84.86% | 42.03% |
| Combined debt coverage | 3.12x | 2.39x |
| Weakest quarter | 2.38x | 1.88x |

The sponsor needs another **$451.0M**. Check `scenarios.md` for the effective price in each case. The $4.00 offer is a separate test.

Read `assumptions.md` and `audit.md` before sharing `memo.md`. Keep the study private. It includes your sources. If you continue in Excel, record the documents you review on **Deal Setup**.

## What could change the decision?

Open `thresholds.md`. Each row in the first table changes one Base assumption. The largest change in sponsor IRR comes first.

The second table shows how low prices can fall before coverage misses a target. In this example, the lender requires 1.25x and the study tests a stricter 1.50x. Compare the minimum prices in those two columns.

This test moves all rental rates together. Before quoting a price, rerun the case at the exact rate you plan to offer.

The study tests more points than the nine in Excel. Prices range from 40% to 150% of Base, power costs from zero to three times Base, delays up to eight quarters and utilization up to its operating limit.

Stay within the tested range. If results are missing or change direction, check the trials in `analysis.json`.

## Focus on one question

| Task | Skill | What to check |
| --- | --- | --- |
| Review the lease and power quote | `$dc-deal-intake` | Compare dates, units, sources and cells in `assumptions.md` with **Inputs**. Resolve conflicts. |
| Compare electricity rates | `$dc-market-benchmarking` | Check dates and scope in `benchmarks.md`. Ask for public research if needed. The workbook has no live price feed. |
| Test a price cut or delay | `$dc-scenario-analysis` | Compare `scenarios.md` with **Summary**. Check equity, peak debt and returns. |
| Investigate a warning | `$dc-model-audit` | Trace differences using `audit.md` and **Checks**. A passing result can still leave site questions open. |
| Prepare a recommendation | `$dc-investment-memo` | Review `memo.md` for figures and open conditions. Open `slides.html` in a browser to present or print. |

For a live deal, use an approved environment. Keep confidential terms out of public searches and the repository. File the original documents and request with the study. Save revisions and manual edits separately.

## Run the example yourself

If you prefer the command line, use Python 3.12 and uv from the project folder. Run `uv sync --locked` once. On Windows, replace `.venv/bin/python` with `.venv/Scripts/python.exe`.

```sh
uv sync --locked
.venv/bin/python tools/analyst.py fields --deal 2
.venv/bin/python tools/analyst.py run examples/analyst/deal.json --out private/example
.venv/bin/python tools/analyst.py verify examples/analyst/deal.json --out private/example
```

Choose a new output folder under `private/` or outside the project. The workbooks start with Base, then follow the order in the [request](../examples/analyst/deal.json). If `receipt.json` is missing, the study is incomplete.

## Prepare a request

Save a new request in `private/deal.json`. These four fields are required.

```json
{
  "version": "v0.7.0",
  "name": "Leased site",
  "as_of": "2026-12-16",
  "deal": 2
}
```

Choose the closest example. Deal 1 builds a campus, 2 leases space, 3 sells tokens, 4 rents a facility to a tenant and 5 models a retrofit. Any term you omit keeps its [sample value](input-reference.md).

### Enter terms and sources

Run `fields` for your deal to see names, units and applicable operating modes. Use the field name as the key in `terms`.

For each term, include `value`, `unit`, `source` with page or section, `date` and `kind`. Choose `contract`, `quoted`, `published`, `estimate` or `sample`. Date each source on or before `as_of`.

- **Units.** Enter 20 with `%` or 0.20 with `fraction`. Both mean 20%. An electricity rate of $0.065/kWh converts to $65/MWh. Separate demand charges and taxes. Use the listed units for other inputs.
- **Prices.** Omit the chip-hour override to use catalog pricing. A quote must be positive.
- **Evidence.** List field names in `required`. Missing values, samples and estimates stay open for that case. An empty list means you requested no evidence checks.
- **Benchmarks.** Add dated ranges under `benchmarks` on the same basis as each input. Record location, term and exclusions in `scope`. Set `comparable` to `false` to show a source separately. Benchmarks leave deal terms unchanged.

### Set scenarios and credit tests

Give each entry under `scenarios` a unique name and a `stress` code. Use 1 for Base, 2 for Upside, 3 for Downside and 4 for a six-month delay. Codes 2–4 change several assumptions. To isolate one change, use 1 and edit a single term.

Each scenario starts from Base. Its own terms replace Base values before the multiplier applies.

Set `years` to the first and last years for combined coverage, such as `[3, 6]`. The weakest-quarter test excludes payments of $50,000 or less. Under `hurdles`, enter `equity_irr` as a decimal and `dscr` as a multiple. These targets apply to every case. The lender's test stays separate.

## What verification covers

The tool checks the original workbook, recalculates each copy and compares cash flows and loan balances with a separate campus calculation. Both use the same assumptions and [methods](model-methods.md).

Run `verify` with the original request and software versions. It rebuilds the study and compares files. Even saving a workbook in Excel can change the file. Keep the toolkit with the study. Use `analysis.json` to check cell references, software versions and file fingerprints.

A match means you can reproduce the results. You still need to confirm the quotes and judge whether the forecast is reasonable.
