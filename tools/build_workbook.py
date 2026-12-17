"""Build and verify the 17-sheet Data Center, Neocloud & Compute Financial Model (.xlsx)."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any

from openpyxl import Workbook

from deal_setup import build_deal_setup
from live_comparison import build_live_comparison
from decision_workflow import build_decision_workflow
from contracts import TAB_ORDER as _CANONICAL_TABS, WorkbookRegistry
from excel_eval import evaluate_and_inject_cached_values, reserve_workbook_staging_file
from export_metrics import bind_model_metrics, save_metrics
from report_spec import write_report_chart_sources
from sheets_corporate import build_corporate_rollup_sheet, finalize_corporate_navigation
from sheets_core import (
    build_assumptions_sheet,
    build_capacity_sheet,
    build_capex_sheet,
    build_chip_cooling_specs_sheet,
    build_unit_economics_sheet,
    finalize_capex_links,
)
from sheets_exec import build_cover_checks_sheet, build_dashboard_sheet, build_sensitivities_sheet
from sheets_finance import (
    build_debt_preferred_sheet,
    build_opex_leases_sheet,
    build_revenue_rpo_sheet,
    build_three_statements_sheet,
    build_valuation_sheet,
)
from sheets_prentp import build_prentp_sheet
from start_here import build_appendix_sheet, build_start_here_sheet
from workbook_charts import add_all_charts
from workbook_billing_view import build_billing_view
from workbook_financing_views import build_financing_views
from workbook_layout import apply_post_save_layout
from workbook_navigation import build_preset_status
from workbook_phase_handoff import build_phase_handoff

TAB_ORDER: list[str] = list(_CANONICAL_TABS)


def build_model_workbook(output_path: Path) -> dict[tuple[str, str], Any]:
    """Compile all 17 tabs, charts, OOXML guardrails, and cached formula values atomically."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    candidate: Path | None = None
    try:
        wb.remove(wb.active)

        reg = WorkbookRegistry()
        ref: dict[str, Any] = {"reg": reg}

        # 1. Orientation, Core Inputs, Specs, Capacity, Pre-NTP Prerequisites, CapEx & Unit Economics
        build_start_here_sheet(wb, ref)
        build_assumptions_sheet(wb, ref)
        build_chip_cooling_specs_sheet(wb, ref)
        build_capacity_sheet(wb, ref)
        build_prentp_sheet(wb, ref)
        build_preset_status(wb, ref)
        build_capex_sheet(wb, ref)
        build_unit_economics_sheet(wb, ref)

        # 2. Commercial, OpEx/Leases, Debt/Preferred, 3-Statements, Valuation & Corporate Roll-Up
        build_opex_leases_sheet(wb, ref)
        build_revenue_rpo_sheet(wb, ref)
        build_debt_preferred_sheet(wb, ref)
        finalize_capex_links(wb, ref)
        build_three_statements_sheet(wb, ref)
        build_valuation_sheet(wb, ref)
        build_corporate_rollup_sheet(wb, ref)

        # 3. Audit Checks, Appendix Divider, Printable 4-Page IC Summary & Sensitivities
        build_cover_checks_sheet(wb, ref)
        finalize_corporate_navigation(wb, ref)
        build_billing_view(wb, ref)
        build_financing_views(wb, ref)
        build_phase_handoff(wb, ref)
        build_appendix_sheet(wb, ref)
        build_dashboard_sheet(wb, ref)
        build_sensitivities_sheet(wb, ref)
        build_deal_setup(wb, ref)
        build_live_comparison(wb, ref)
        build_decision_workflow(wb, ref)

        # 4. Native stacked-below openpyxl charts
        write_report_chart_sources(wb["Summary"], reg, int(ref["unit"]["tbl_start_r"]))
        bind_model_metrics(wb, reg, int(ref["unit"]["tbl_start_r"]))
        save_metrics(wb, reg)
        add_all_charts(wb, ref)

        # 5. Canonical 17-tab order with Start Here active on open
        wb._sheets = [wb[name] for name in TAB_ORDER]
        for idx, s in enumerate(wb._sheets):
            s.views.sheetView[0].tabSelected = idx == 0
        wb.active = 0

        candidate = reserve_workbook_staging_file(output_path)
        wb.save(candidate)
        wb.close()

        # 6. Single-pass OOXML navigation, print setup, validation and protection
        apply_post_save_layout(candidate, ref)

        # 7. Verify all formulas before the final operation commits the new workbook.
        values = evaluate_and_inject_cached_values(candidate)
        os.replace(candidate, output_path)
        return values
    except BaseException:
        wb.close()
        if candidate is not None:
            candidate.unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=root / "workbook" / "datacenter-neocloud-model.xlsx",
        help="Destination .xlsx path.",
    )
    args = parser.parse_args(argv)
    vals = build_model_workbook(args.output)
    print(f"Built & verified {args.output} ({len(vals):,} evaluated cells across {len(TAB_ORDER)} tabs).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
