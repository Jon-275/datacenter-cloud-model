"""Native openpyxl stacked-below charts for Summary, Unit Economics, and Sensitivities."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.axis import ChartLines
from openpyxl.chart.series import SeriesLabel
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.text import RichText, Text
from openpyxl.chart.title import Title
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, SpreadsheetDrawing, TwoCellAnchor
from openpyxl.drawing.text import (
    CharacterProperties,
    Font as DrawingFont,
    Paragraph,
    ParagraphProperties,
    RegularTextRun,
    RichTextProperties,
)
from openpyxl.utils.cell import column_index_from_string, coordinate_from_string
from openpyxl.worksheet.worksheet import Worksheet

from model_data import CHIP_CATALOG


INK = "182C42"
TEAL = "126761"
BLUE = "135A9C"
SLATE_TEAL = "3E686A"
SLATE_MID = "48617A"
SLATE_MUTED = "718090"
SLATE_LIGHT = "94A3B8"
AXIS_GRAY = "455A6C"
GRID_GRAY = "CBD5E1"


def _install_alt_text_serializer() -> None:
    """Ensure openpyxl SpreadsheetDrawing emits cNvPr[@descr] alt-text for accessible charts."""
    if getattr(SpreadsheetDrawing, "_alt_text_hook_installed", False):
        return

    orig_to_tree = SpreadsheetDrawing.to_tree

    def _to_tree_with_alt_text(
        self: SpreadsheetDrawing, tagname: str | None = None, idx: int | None = None, namespace: str | None = None
    ) -> Any:
        all_anchors = list(self.twoCellAnchor) + list(self.oneCellAnchor) + list(self.absoluteAnchor)
        for chart_obj, anchor in zip(self.charts, all_anchors):
            frame = getattr(anchor, "graphicFrame", None)
            if frame is None:
                continue
            cnv = frame.nvGraphicFramePr.cNvPr
            alt_descr = getattr(chart_obj, "alt_text", None)
            if alt_descr:
                cnv.descr = str(alt_descr)
            shape_title = getattr(chart_obj, "shape_name", None)
            if shape_title:
                cnv.name = str(shape_title)
        return orig_to_tree(self, tagname=tagname, idx=idx, namespace=namespace)

    SpreadsheetDrawing.to_tree = _to_tree_with_alt_text  # type: ignore[method-assign]
    SpreadsheetDrawing._alt_text_hook_installed = True  # type: ignore[attr-defined]


def _arial_rich_text(
    text: str | None = None,
    *,
    size_pt: float = 8.5,
    bold: bool = False,
    color: str = AXIS_GRAY,
    rot_deg: int = 0,
) -> RichText:
    cp = CharacterProperties(
        latin=DrawingFont(typeface="Arial"),
        sz=int(round(size_pt * 100)),
        b=bold,
        solidFill=color,
    )
    body_pr = RichTextProperties(rot=int(rot_deg * 60000))
    if text is not None:
        para = Paragraph(
            pPr=ParagraphProperties(defRPr=cp),
            r=[RegularTextRun(rPr=cp, t=text)],
        )
    else:
        para = Paragraph(pPr=ParagraphProperties(defRPr=cp), endParaRPr=cp)
    return RichText(bodyPr=body_pr, p=[para])


def _set_chart_title(chart: BarChart | LineChart, text: str) -> None:
    chart.title = Title(
        tx=Text(rich=_arial_rich_text(text, size_pt=10.0, bold=True, color=INK, rot_deg=0)),
        overlay=False,
    )


def _style_axes_and_legend(
    chart: BarChart | LineChart,
    *,
    y_num_fmt: str | None = None,
    legend_pos: str = "b",
) -> None:
    chart.visible_cells_only = False
    chart.x_axis.delete = False
    chart.x_axis.axPos = "b"
    chart.x_axis.majorTickMark = "none"
    chart.x_axis.minorTickMark = "none"
    chart.x_axis.txPr = _arial_rich_text(size_pt=8.5, bold=False, color=AXIS_GRAY, rot_deg=0)
    chart.x_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill=GRID_GRAY, w=9525))

    chart.y_axis.delete = False
    chart.y_axis.axPos = "l"
    chart.y_axis.majorTickMark = "none"
    chart.y_axis.minorTickMark = "none"
    chart.y_axis.txPr = _arial_rich_text(size_pt=8.5, bold=False, color=AXIS_GRAY, rot_deg=0)
    chart.y_axis.majorGridlines = ChartLines(spPr=GraphicalProperties(ln=LineProperties(solidFill=GRID_GRAY, w=6350)))
    chart.y_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(noFill=True))
    if y_num_fmt:
        chart.y_axis.number_format = y_num_fmt

    if chart.legend is not None:
        chart.legend.position = legend_pos
        chart.legend.overlay = False
        chart.legend.txPr = _arial_rich_text(size_pt=8.5, bold=False, color=INK, rot_deg=0)


def _style_secondary_y_axis(line_chart: LineChart, *, y_num_fmt: str | None = None) -> None:
    line_chart.y_axis.axId = 200
    line_chart.y_axis.crosses = "max"
    line_chart.y_axis.delete = False
    line_chart.y_axis.axPos = "r"
    line_chart.y_axis.majorTickMark = "none"
    line_chart.y_axis.minorTickMark = "none"
    line_chart.y_axis.majorGridlines = None
    line_chart.y_axis.txPr = _arial_rich_text(size_pt=8.5, bold=False, color=AXIS_GRAY, rot_deg=0)
    line_chart.y_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(noFill=True))
    if y_num_fmt:
        line_chart.y_axis.number_format = y_num_fmt


def _color_bar_series(series: Any, fill_hex: str) -> None:
    series.graphicalProperties.solidFill = fill_hex
    series.graphicalProperties.line = LineProperties(solidFill=fill_hex, w=6350)


def _color_line_series(
    series: Any,
    line_hex: str,
    *,
    width_emu: int = 25400,
    marker_symbol: str = "circle",
    dashed: bool = False,
) -> None:
    ln = LineProperties(solidFill=line_hex, w=width_emu)
    if dashed:
        ln.prstDash = "dash"
    series.graphicalProperties.line = ln
    series.smooth = False
    series.marker.symbol = marker_symbol
    series.marker.size = 6
    series.marker.graphicalProperties.solidFill = line_hex
    series.marker.graphicalProperties.line = LineProperties(solidFill=line_hex, w=9525)


def _two_cell_anchor(start_coord: str, end_coord: str) -> TwoCellAnchor:
    """Create a TwoCellAnchor spanning inclusive cell range start_coord:end_coord."""
    c1_ltr, r1 = coordinate_from_string(start_coord)
    c2_ltr, r2 = coordinate_from_string(end_coord)
    col_from = column_index_from_string(c1_ltr) - 1
    row_from = r1 - 1
    col_to = column_index_from_string(c2_ltr)
    row_to = r2
    return TwoCellAnchor(
        editAs="twoCell",
        _from=AnchorMarker(col=col_from, colOff=38100, row=row_from, rowOff=25400),
        to=AnchorMarker(col=col_to, colOff=-38100, row=row_to, rowOff=-25400),
    )


def _attach_chart(
    ws: Worksheet,
    chart: BarChart | LineChart,
    start_coord: str,
    end_coord: str,
    *,
    shape_name: str,
    alt_text: str,
) -> dict[str, Any]:
    setattr(chart, "shape_name", shape_name)
    setattr(chart, "alt_text", alt_text)
    ws.add_chart(chart)
    setattr(chart, "anchor", _two_cell_anchor(start_coord, end_coord))
    return {
        "sheet": ws.title,
        "range": f"{start_coord}:{end_coord}",
        "name": shape_name,
        "alt_text": alt_text,
    }


def _sheet_or_none(wb: Workbook, name: str) -> Worksheet | None:
    if name in wb.sheetnames:
        ws = wb[name]
        if isinstance(ws, Worksheet):
            return ws
    return None


def _build_tco_stack_vs_rate_chart(
    ws_ue: Any,
    ws_specs: Any | None,
    *,
    u_start_r: int,
    u_end_r: int,
    c_start_r: int,
    c_end_r: int,
    title_text: str,
) -> BarChart:
    hdr_r = u_start_r - 1
    bar = BarChart()
    bar.type = "col"
    bar.grouping = "stacked"
    bar.overlap = 100
    bar.gapWidth = 110
    _set_chart_title(bar, title_text)

    bar.add_data(
        Reference(ws_ue, min_col=10, max_col=12, min_row=hdr_r, max_row=u_end_r),
        titles_from_data=True,
    )
    if ws_specs is not None:
        cats = Reference(ws_specs, min_col=2, min_row=c_start_r, max_row=c_end_r)
    else:
        cats = Reference(ws_ue, min_col=2, min_row=u_start_r, max_row=u_end_r)
    bar.set_categories(cats)

    palette = (INK, SLATE_TEAL, SLATE_MUTED)
    for idx, ser in enumerate(bar.series):
        _color_bar_series(ser, palette[idx % len(palette)])

    _style_axes_and_legend(bar, y_num_fmt="$#,##0.00")

    line = LineChart()
    line.add_data(
        Reference(ws_ue, min_col=14, max_col=14, min_row=hdr_r, max_row=u_end_r),
        titles_from_data=True,
    )
    if line.series:
        _color_line_series(line.series[0], TEAL, marker_symbol="diamond")
    bar += line
    return bar


def add_all_charts(wb: Workbook, ref: dict[str, Any]) -> list[dict[str, Any]]:
    """Attach native stacked-below charts across Summary, Unit Economics, and Sensitivities."""
    _install_alt_text_serializer()
    placed: list[dict[str, Any]] = []

    f_map = ref.get("fin", {})
    v_map = ref.get("val", {})
    d_map = ref.get("debt", {})
    u_map = ref.get("unit", {})
    s_map = ref.get("specs", {})
    sens_map = ref.get("sensitivities", {})

    ws_ts = _sheet_or_none(wb, "Three Statements")
    ws_val = _sheet_or_none(wb, "Valuation & Returns")
    ws_debt = _sheet_or_none(wb, "Debt & Preferred")
    ws_ue = _sheet_or_none(wb, "Unit Economics")
    ws_specs = _sheet_or_none(wb, "Chip & Cooling Specs")
    ws_sum = _sheet_or_none(wb, "Summary")
    ws_sens = _sheet_or_none(wb, "Sensitivities")

    u_start_r = int(u_map.get("tbl_start_r", 6))
    u_end_r = int(u_map.get("tbl_end_r", u_start_r + len(CHIP_CATALOG) - 1))
    c_start_r = int(s_map.get("chip_start_r", 6))
    c_end_r = int(s_map.get("chip_end_r", c_start_r + len(CHIP_CATALOG) - 1))

    # 1. Summary Charts 1..3 (B25:I36, B59:I72, B95:I108)
    if ws_sum is not None:
        ws_sum._charts.clear()  # type: ignore[attr-defined]

        if ws_ts is not None and ws_val is not None:
            rev_r = int(f_map.get("rev", 7))
            ebitda_r = int(f_map.get("adj_ebitda", 19))
            cum_cf_r = int(v_map.get("cum_lev_cf", 15))

            ch1 = BarChart()
            ch1.type = "col"
            ch1.grouping = "clustered"
            ch1.gapWidth = 125
            _set_chart_title(ch1, "Stabilized Revenue & Adjusted EBITDA Scale to Pay Back Equity by Mid-Term ($M)")

            ch1.add_data(
                Reference(ws_ts, min_col=5, max_col=14, min_row=rev_r, max_row=rev_r),
                from_rows=True,
                titles_from_data=False,
            )
            ch1.series[0].title = SeriesLabel(v="Total GAAP Revenue ($M)")
            _color_bar_series(ch1.series[0], INK)

            ch1_ebitda = BarChart()
            ch1_ebitda.add_data(
                Reference(ws_ts, min_col=5, max_col=14, min_row=ebitda_r, max_row=ebitda_r),
                from_rows=True,
                titles_from_data=False,
            )
            ch1.series.append(ch1_ebitda.series[0])
            ch1.series[1].title = SeriesLabel(v="Adjusted EBITDA ($M)")
            _color_bar_series(ch1.series[1], TEAL)

            ch1.set_categories(Reference(ws_ts, min_col=5, max_col=14, min_row=4, max_row=4))
            _style_axes_and_legend(ch1, y_num_fmt="$#,##0")

            lch1 = LineChart()
            lch1.add_data(
                Reference(ws_val, min_col=5, max_col=14, min_row=cum_cf_r, max_row=cum_cf_r),
                from_rows=True,
                titles_from_data=False,
            )
            lch1.series[0].title = SeriesLabel(v="Cumulative Sponsor Cash Flow ($M)")
            _color_line_series(lch1.series[0], BLUE, marker_symbol="circle")
            _style_secondary_y_axis(lch1, y_num_fmt="$#,##0")
            ch1 += lch1

            placed.append(
                _attach_chart(
                    ws_sum,
                    ch1,
                    "B25",
                    "I36",
                    shape_name="Summary Financial Trajectory Chart",
                    alt_text=(
                        "Combo column and line chart showing 10-year annual GAAP revenue, Adjusted EBITDA, "
                        "and cumulative levered sponsor cash flow ($M) from FY2027E through FY2036E."
                    ),
                )
            )

        if ws_ue is not None:
            ch2 = _build_tco_stack_vs_rate_chart(
                ws_ue,
                ws_specs,
                u_start_r=u_start_r,
                u_end_r=u_end_r,
                c_start_r=c_start_r,
                c_end_r=c_end_r,
                title_text="Hardware D&A Dominates $/Chip-hr TCO While Committed Rates Preserve Spread",
            )
            placed.append(
                _attach_chart(
                    ws_sum,
                    ch2,
                    "B59",
                    "I72",
                    shape_name="Summary Unit TCO Stack Chart",
                    alt_text=(
                        "Stacked column and marker chart comparing hardware depreciation, facility/power/ops, "
                        "and debt interest per chip-hour against committed rental rates across 9 accelerator SKUs."
                    ),
                )
            )

        if ws_debt is not None:
            debt_end_r = int(d_map.get("tot_debt_end", 32))
            dscr_r = int(d_map.get("dscr", 36))

            ch3 = BarChart()
            ch3.type = "col"
            ch3.grouping = "clustered"
            ch3.gapWidth = 135
            _set_chart_title(ch3, "Senior & DDTL Debt Amortize Cleanly While DSCR Holds Above Lender Floor (x)")
            ch3.add_data(
                Reference(ws_debt, min_col=5, max_col=14, min_row=debt_end_r, max_row=debt_end_r),
                from_rows=True,
                titles_from_data=False,
            )
            ch3.series[0].title = SeriesLabel(v="Ending Senior + SPV Debt ($M)")
            _color_bar_series(ch3.series[0], SLATE_LIGHT)
            ch3.set_categories(Reference(ws_debt, min_col=5, max_col=14, min_row=4, max_row=4))
            _style_axes_and_legend(ch3, y_num_fmt="$#,##0")

            lch3 = LineChart()
            lch3.add_data(
                Reference(ws_debt, min_col=5, max_col=14, min_row=dscr_r, max_row=dscr_r),
                from_rows=True,
                titles_from_data=False,
            )
            lch3.series[0].title = SeriesLabel(v="Consolidated DSCR (x)")
            _color_line_series(lch3.series[0], TEAL, marker_symbol="circle")
            _style_secondary_y_axis(lch3, y_num_fmt='0.00"x"')
            ch3 += lch3

            placed.append(
                _attach_chart(
                    ws_sum,
                    ch3,
                    "B95",
                    "I108",
                    shape_name="Summary Debt & DSCR Chart",
                    alt_text=(
                        "Combo column and line chart tracking ending senior PropCo plus GPU DDTL debt ($M) "
                        "and consolidated annual DSCR coverage (x) across FY2027E to FY2036E."
                    ),
                )
            )

    # 2. Unit Economics Stacked-Below Charts (strictly below all tables, within Cols A..I)
    if ws_ue is not None:
        ws_ue._charts.clear()  # type: ignore[attr-defined]
        ue_last_table_row = max(ws_ue.max_row, 29)
        ue_c1_top = max(32, ue_last_table_row + 2)
        ue_c1_bot = ue_c1_top + 15
        ue_c2_top = ue_c1_bot + 2
        ue_c2_bot = ue_c2_top + 15

        ue_ch1 = _build_tco_stack_vs_rate_chart(
            ws_ue,
            ws_specs,
            u_start_r=u_start_r,
            u_end_r=u_end_r,
            c_start_r=c_start_r,
            c_end_r=c_end_r,
            title_text="100 MW Benchmark — Hardware D&A Drives $/Chip-hr TCO Across All 9 SKUs",
        )
        placed.append(
            _attach_chart(
                ws_ue,
                ue_ch1,
                f"A{ue_c1_top}",
                f"I{ue_c1_bot}",
                shape_name="Unit Economics TCO Stack Chart",
                alt_text=(
                    "Stacked column and line chart of all-in $/Chip-hr TCO components versus committed "
                    "market rental rates across all 9 accelerator SKUs on a 100 MW utility basis."
                ),
            )
        )

        ue_ch2 = BarChart()
        ue_ch2.type = "col"
        ue_ch2.grouping = "clustered"
        ue_ch2.gapWidth = 115
        _set_chart_title(ue_ch2, "100 MW Benchmark — Rack-Scale Liquid-Cooled SKUs Cut $/1M Token Cost >80% vs. H200")
        ue_ch2.add_data(
            Reference(ws_ue, min_col=16, max_col=16, min_row=u_start_r - 1, max_row=u_end_r),
            titles_from_data=True,
        )
        if ws_specs is not None:
            ue_cats2 = Reference(ws_specs, min_col=2, min_row=c_start_r, max_row=c_end_r)
        else:
            ue_cats2 = Reference(ws_ue, min_col=2, min_row=u_start_r, max_row=u_end_r)
        ue_ch2.set_categories(ue_cats2)
        if ue_ch2.series:
            _color_bar_series(ue_ch2.series[0], TEAL)
        _style_axes_and_legend(ue_ch2, y_num_fmt="$#,##0.00")

        placed.append(
            _attach_chart(
                ws_ue,
                ue_ch2,
                f"A{ue_c2_top}",
                f"I{ue_c2_bot}",
                shape_name="Unit Economics Token TCO Chart",
                alt_text=(
                    "Column chart comparing all-in serving cost per 1 million blended tokens ($/1M Tok) "
                    "across all 9 accelerator SKUs normalized to 100 MW utility power."
                ),
            )
        )

    # 3. Sensitivities Stacked-Below Chart (strictly below Matrix 5, within Cols A..G)
    if ws_sens is not None:
        ws_sens._charts.clear()  # type: ignore[attr-defined]
        m2_hdr_r = int(sens_map.get("m2_hdr_r", 17))
        m2_start_r = int(sens_map.get("m2_start_r", 18))
        m2_end_r = int(sens_map.get("m2_end_r", 22))
        m5_end_r = int(sens_map.get("m5_end_r", ws_sens.max_row))
        s_top = max(int(sens_map.get("chart_start_row", 46)), m5_end_r + 2)
        s_bot = s_top + 16

        s_ch = BarChart()
        s_ch.type = "col"
        s_ch.grouping = "clustered"
        s_ch.gapWidth = 120
        _set_chart_title(s_ch, "Rate Compression Dominates Utilization Swings in Burdened Unit Margin (%)")
        s_ch.add_data(
            Reference(ws_sens, min_col=3, max_col=7, min_row=m2_hdr_r, max_row=m2_end_r),
            titles_from_data=True,
        )
        s_ch.set_categories(Reference(ws_sens, min_col=1, min_row=m2_start_r, max_row=m2_end_r))
        sens_colors = (SLATE_LIGHT, SLATE_MID, BLUE, TEAL, INK)
        for idx, ser in enumerate(s_ch.series):
            _color_bar_series(ser, sens_colors[idx % len(sens_colors)])
        _style_axes_and_legend(s_ch, y_num_fmt="0.0%")

        placed.append(
            _attach_chart(
                ws_sens,
                s_ch,
                f"A{s_top}",
                f"G{s_bot}",
                shape_name="Sensitivities Margin Matrix Chart",
                alt_text=(
                    "Clustered column chart showing burdened unit operating margin (%) across committed "
                    "$/Chip-hr rental rates ($3.50 to $7.50/hr) and fleet utilization levels (65% to 95%)."
                ),
            )
        )

    # 4. Corporate Roll-Up Stacked-Below Chart (strictly below Section 5, within Cols A..N)
    ws_corp = _sheet_or_none(wb, "Corporate Roll-Up")
    corp_map = ref.get("corp", {})
    if ws_corp is not None and isinstance(corp_map, dict) and "corp_tot_rev" in corp_map:
        ws_corp._charts.clear()  # type: ignore[attr-defined]
        sec5_end = int(corp_map.get("sec5_end_row", ws_corp.max_row))
        c_top = sec5_end + 2
        c_bot = c_top + 16
        rev_c_r = int(corp_map["corp_tot_rev"])
        ebitda_c_r = int(corp_map["corp_adj_ebitda"])
        mw_c_r = int(corp_map["s5_managed_mw"])
        fy_hdr_r = int(corp_map["s1_prosp_mw"]) - 1

        c_ch = BarChart()
        c_ch.type = "col"
        c_ch.grouping = "clustered"
        c_ch.gapWidth = 95
        _set_chart_title(c_ch, "Multi-Campus Portfolio — Consolidated Revenue & Adj. EBITDA ($M) vs. Managed IT MW")
        for r_ser, lbl_ser, col_hex in (
            (rev_c_r, "Consolidated Corporate Revenue ($M)", BLUE),
            (ebitda_c_r, "Consolidated Corporate Adj. EBITDA ($M)", INK),
        ):
            c_ch.add_data(
                Reference(ws_corp, min_col=5, max_col=14, min_row=r_ser, max_row=r_ser),
                from_rows=True,
                titles_from_data=False,
            )
            c_ch.series[-1].title = SeriesLabel(v=lbl_ser)
            _color_bar_series(c_ch.series[-1], col_hex)
        c_ch.set_categories(Reference(ws_corp, min_col=5, max_col=14, min_row=fy_hdr_r, max_row=fy_hdr_r))
        _style_axes_and_legend(c_ch, y_num_fmt="$#,##0")

        l_corp = LineChart()
        l_corp.add_data(
            Reference(ws_corp, min_col=5, max_col=14, min_row=mw_c_r, max_row=mw_c_r),
            from_rows=True,
            titles_from_data=False,
        )
        l_corp.series[0].title = SeriesLabel(v="Active Managed Critical IT MW")
        _color_line_series(l_corp.series[0], TEAL, marker_symbol="circle")
        _style_secondary_y_axis(l_corp, y_num_fmt='#,##0" MW"')
        c_ch += l_corp

        placed.append(
            _attach_chart(
                ws_corp,
                c_ch,
                f"A{c_top}",
                f"J{c_bot}",
                shape_name="Corporate Portfolio Roll-Up Chart",
                alt_text=(
                    "Combo column and line chart tracking consolidated multi-campus corporate revenue ($M), "
                    "consolidated corporate adjusted EBITDA ($M), and active managed critical IT MW across FY2027E to FY2036E."
                ),
            )
        )

    # 5. Pre-NTP & Queue Security Stacked-Below Chart (strictly below Section 2, within Cols A..J)
    ws_pr = _sheet_or_none(wb, "Pre-NTP & Queue Security")
    pr_map = ref.get("prentp", {})
    if (
        ws_pr is not None
        and isinstance(pr_map, dict)
        and "restr_cash_end" in pr_map
        and "lc_posted" in pr_map
        and "mpt_end" in pr_map
    ):
        ws_pr._charts.clear()  # type: ignore[attr-defined]
        pr_last_r = max(int(pr_map.get("aro_liab_end", ws_pr.max_row)), ws_pr.max_row)
        pr_top = pr_last_r + 2
        pr_bot = pr_top + 15
        pr_hdr_r = int(pr_map["gross_sec"]) - 1

        pr_ch = BarChart()
        pr_ch.type = "col"
        pr_ch.grouping = "stacked"
        pr_ch.overlap = 100
        pr_ch.gapWidth = 105
        _set_chart_title(pr_ch, "Standby L/Cs Shift Queue Security Off-Balance-Sheet & Release After Energization ($M)")
        for r_ser, lbl_ser, col_hex in (
            (int(pr_map["restr_cash_end"]), "Restricted Cash Queue Escrow ($M)", INK),
            (int(pr_map["lc_posted"]), "Off-B/S Standby L/C & Surety Posted ($M)", TEAL),
            (int(pr_map["mpt_end"]), "HV Transformer Slot Deposits ($M)", SLATE_LIGHT),
        ):
            pr_ch.add_data(
                Reference(ws_pr, min_col=5, max_col=14, min_row=r_ser, max_row=r_ser),
                from_rows=True,
                titles_from_data=False,
            )
            pr_ch.series[-1].title = SeriesLabel(v=lbl_ser)
            _color_bar_series(pr_ch.series[-1], col_hex)
        pr_ch.set_categories(Reference(ws_pr, min_col=5, max_col=14, min_row=pr_hdr_r, max_row=pr_hdr_r))
        _style_axes_and_legend(pr_ch, y_num_fmt="$#,##0")

        placed.append(
            _attach_chart(
                ws_pr,
                pr_ch,
                f"A{pr_top}",
                f"J{pr_bot}",
                shape_name="Pre-NTP Queue Collateral Chart",
                alt_text=(
                    "Stacked column chart comparing ending restricted cash utility queue escrows, off-balance-sheet "
                    "Standby L/C security, and HV transformer slot deposits ($M) across FY2027E to FY2036E."
                ),
            )
        )

    ref["charts"] = placed
    return placed
