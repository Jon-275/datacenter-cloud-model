"""Shared chart definitions and workbook-owned report ranges for both Summary outputs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from openpyxl.worksheet.worksheet import Worksheet

from openpyxl.utils.cell import get_column_letter

from contracts import ACCOUNTING, CellRef, WorkbookRegistry, qsheet
from xl_styles import fy_col

SOURCE_COL = 14
SKU_LABELS = ("H200", "B200", "GB200", "GB300", "Rubin", "MI355X", "Helios", "TPU v7", "Trainium3")


@dataclass(frozen=True)
class ReportSeries:
    label: str
    color: str
    kind: Literal["bar", "line", "floor"] = "bar"
    allow_missing: bool = False


@dataclass(frozen=True)
class ReportChart:
    title: str
    caption: str
    alt_text: str
    anchor: tuple[str, str]
    row: int
    count: int
    axis_format: str
    axis_prefix: str
    axis_suffix: str
    series: tuple[ReportSeries, ...]
    stacked: bool = False


REPORT_CHARTS = (
    ReportChart(
        title="Annual revenue and adjusted EBITDA ($M)",
        caption="Fiscal-year forecasts in millions of dollars",
        alt_text="Grouped columns for annual GAAP revenue and adjusted EBITDA in millions of dollars, FY2027E to FY2036E.",
        anchor=("B25", "I36"),
        row=4,
        count=10,
        axis_format="$#,##0",
        axis_prefix="$",
        axis_suffix="M",
        series=(ReportSeries("GAAP revenue", "182C42"), ReportSeries("Adjusted EBITDA", "126761")),
    ),
    ReportChart(
        title="Reference accelerator costs and committed rates ($/chip-hour)",
        caption="All nine accelerators. Pale bars are allocated debt interest.",
        alt_text="Stacked hardware depreciation, facility and operating costs, and debt interest per chip-hour, compared with the committed rate for each of nine accelerator references under the current inputs.",
        anchor=("B59", "I72"),
        row=9,
        count=len(SKU_LABELS),
        axis_format="$#,##0.00",
        axis_prefix="$",
        axis_suffix="",
        series=(
            ReportSeries("Hardware depreciation", "182C42"),
            ReportSeries("Facility, power and ops", "24877E"),
            ReportSeries("Debt interest", "FBE3A8"),
            ReportSeries("Committed rate", "135A9C", "line"),
        ),
        stacked=True,
    ),
    ReportChart(
        title="Annual DSCR diagnostics and covenant floor (x)",
        caption="+ Years in the combined test. * No material debt service.",
        alt_text="Annual debt service coverage from FY2027E to FY2036E. A plus marks each year in the combined covenant window. An asterisk marks years without material debt service.",
        anchor=("B95", "I108"),
        row=16,
        count=10,
        axis_format='0.00"x"',
        axis_prefix="",
        axis_suffix="x",
        series=(
            ReportSeries("Annual DSCR", "126761", allow_missing=True),
            ReportSeries("Covenant floor", "975411", "floor"),
        ),
    ),
)


# Keys correspond to the category range, followed by its plotted series.
CHART_KEYS = (
    ("financial_year", "revenue", "ebitda"),
    ("sku", "hardware", "operations", "interest", "rate"),
    ("coverage_year", "dscr", "floor"),
)


def active_report_guard(reg: WorkbookRegistry) -> str:
    """Use the same validity check for the active forecast, lender banner and charts."""
    return (
        f"AND({reg.cell('review', 'price_valid').abs_ref},{reg.cell('review', 'deal_valid').abs_ref},"
        f"{reg.cell('review', 'stress_errors').abs_ref}=0)"
    )


def write_report_chart_sources(ws: Worksheet, reg: WorkbookRegistry, unit_start: int) -> None:
    """Bind report series to the owning schedule keys and persist their live values outside B:I."""
    financial, benchmark, coverage = REPORT_CHARTS
    valid = active_report_guard(reg)
    fin_header = reg.q_header_row("Three Statements") - 1
    debt_header = reg.q_header_row("Debt & Preferred") - 1
    fin_sheet = qsheet("Three Statements")
    debt_sheet = qsheet("Debt & Preferred")
    unit_sheet = qsheet("Unit Economics")
    floor = reg.cell("inputs", "propco_min_dscr_cov").abs_ref
    first = reg.cell("debt", "dscr_start_year").abs_ref
    last = reg.cell("debt", "dscr_end_year").abs_ref
    required_service = reg.cell("debt", "required_tot_debt_svc").abs_ref
    combined_test = f"{required_service}>{ACCOUNTING.dscr_min_debt_svc_m}"
    for chart, keys, unit, period in zip(
        REPORT_CHARTS, CHART_KEYS, ("$M", "$/chip-hour", "x"), ("FY1:FY10", "case", "FY1:FY10"), strict=True
    ):
        for offset, key in enumerate(keys):
            ref = CellRef(ws.title, get_column_letter(SOURCE_COL), chart.row + offset)
            reg.register_metric("chart", key, ref, unit if offset else "label", period, "series")
    ws.cell(2, SOURCE_COL - 1, "Summary chart data")
    for chart in REPORT_CHARTS:
        ws.cell(chart.row, SOURCE_COL - 1, chart.title)
        for r, series in enumerate(chart.series, start=chart.row + 1):
            ws.cell(r, SOURCE_COL - 1, series.label)
    for i in range(financial.count):
        col = fy_col(i + 1)
        rev = reg.ts_ref("fin", "rev", col)
        ebitda = reg.ts_ref("fin", "adj_ebitda", col)
        dscr = reg.ts_ref("debt", "dscr", col)
        service = reg.ts_ref("debt", "tot_debt_svc", col)
        has_service = f"{service}>{ACCOUNTING.dscr_min_debt_svc_m}"
        tested = f'&IF({combined_test},IF(AND({first}<={i + 1},{last}>={i + 1}),"+",""),"")'
        for row, binding in (
            (financial.row, f"={fin_sheet}!{col}{fin_header}"),
            (financial.row + 1, f"={rev}"),
            (financial.row + 2, f"={ebitda}"),
            (coverage.row, f'={debt_sheet}!{col}{debt_header}{tested}&IF({has_service},"","*")'),
            (coverage.row + 1, f'=IF({has_service},{dscr},"")'),
            (coverage.row + 2, f"={floor}"),
        ):
            ws.cell(row, SOURCE_COL + i, f'=IF({valid},{binding[1:]},"")')
    labels = ",".join(f'"{name}"' for name in SKU_LABELS)
    for i in range(benchmark.count):
        row = unit_start + i
        ws.cell(benchmark.row, SOURCE_COL + i, f"=CHOOSE({unit_sheet}!A{row},{labels})")
        for offset, col in enumerate(("J", "K", "L", "N"), start=1):
            ws.cell(benchmark.row + offset, SOURCE_COL + i, f'=IF({valid},{unit_sheet}!{col}{row},"")')
