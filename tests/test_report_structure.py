"""Structural, formula, provenance, merge-safety, and chart tests for Workstream 2 views."""

from __future__ import annotations

from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from lxml import etree as ET
import openpyxl
from openpyxl import Workbook
from openpyxl.formula.tokenizer import Tokenizer
from openpyxl.utils.cell import column_index_from_string, coordinate_from_string, get_column_letter, range_boundaries

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from build_workbook import build_model_workbook  # noqa: E402
from contracts import DEAL_PRESETS, TAB_ORDER, WorkbookRegistry, qsheet  # noqa: E402
from excel_eval import compile_workbook, evaluate_workbook_dict, load_workbook_cells, tokenize  # noqa: E402
from irr_policy import annualized_irr  # noqa: E402
from model_data import CHIP_CATALOG, COOLING_TIERS, DEFAULT_INPUTS, SCENARIOS, run_model  # noqa: E402
from render_ic_report import format_cell_display  # noqa: E402
from sheets_corporate import build_corporate_rollup_sheet  # noqa: E402
from sheets_core import (  # noqa: E402
    build_assumptions_sheet,
    build_capex_sheet,
    build_capacity_sheet,
    build_chip_cooling_specs_sheet,
    build_unit_economics_sheet,
    finalize_capex_links,
)
from sheets_exec import (  # noqa: E402
    SUMMARY_PAGE_BREAKS,
    build_cover_checks_sheet,
    build_dashboard_sheet,
    build_sensitivities_sheet,
)
from sheets_finance import (  # noqa: E402
    build_debt_preferred_sheet,
    build_opex_leases_sheet,
    build_revenue_rpo_sheet,
    build_three_statements_sheet,
    build_valuation_sheet,
)
from sheets_prentp import build_prentp_sheet  # noqa: E402
from start_here import (  # noqa: E402
    APPENDIX_SCHEDULE_GROUPS,
    START_HERE_LINKS,
    build_appendix_sheet,
    build_start_here_sheet,
)
from workbook_charts import add_all_charts  # noqa: E402
from xl_styles import fy_col, q_col, setup_timeseries_headers, write_ts_row  # noqa: E402

DRAWING_NS = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
CHART_NS = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
MAIN_DRAW_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def _safe_xml_fromstring(raw: bytes | str) -> ET._Element:
    """Parse untrusted/serialized XML safely with entity/DTD/network expansion disabled."""
    parser = ET.XMLParser(resolve_entities=False, load_dtd=False, no_network=True, huge_tree=False)
    payload = raw.encode("utf-8") if isinstance(raw, str) else raw
    return ET.fromstring(payload, parser=parser)


def _build_real_15_tab_ref() -> tuple[Workbook, dict[str, object]]:
    """Construct the real 15-tab model in-memory to capture symbolic ref and chart objects."""
    wb = Workbook()
    if wb.active is not None:
        wb.remove(wb.active)
    reg = WorkbookRegistry()
    ref: dict[str, object] = {"reg": reg}

    build_start_here_sheet(wb, ref)
    build_assumptions_sheet(wb, ref)
    build_chip_cooling_specs_sheet(wb, ref)
    build_capacity_sheet(wb, ref)
    build_prentp_sheet(wb, ref)
    build_capex_sheet(wb, ref)
    build_unit_economics_sheet(wb, ref)
    build_opex_leases_sheet(wb, ref)
    build_revenue_rpo_sheet(wb, ref)
    build_debt_preferred_sheet(wb, ref)
    finalize_capex_links(wb, ref)
    build_three_statements_sheet(wb, ref)
    build_valuation_sheet(wb, ref)
    build_corporate_rollup_sheet(wb, ref)
    build_cover_checks_sheet(wb, ref)
    build_appendix_sheet(wb, ref)
    build_dashboard_sheet(wb, ref)
    build_sensitivities_sheet(wb, ref)
    wb._sheets = [wb[name] for name in TAB_ORDER]  # type: ignore[attr-defined]
    add_all_charts(wb, ref)
    return wb, ref


def _build_wave2_harness_workbook() -> tuple[Workbook, dict[str, object]]:
    """Construct a complete 15-tab canonical workbook harness matching wave2_interface_contract.md."""
    wb = Workbook()
    if wb.active is not None:
        wb.remove(wb.active)

    reg = WorkbookRegistry()
    ref: dict[str, object] = {"reg": reg}

    # ------------------------------------------------------------------
    # 1. 'Inputs' (5-Deal side-by-side schema per wave2_interface_contract.md)
    # ------------------------------------------------------------------
    ws_in = wb.create_sheet("Inputs")
    ws_in.cell(4, 1, "Active Reference Deal (1-5)")
    ws_in.cell(4, 3, 1)
    ws_in.cell(5, 1, "Global Stress Overlay (1-4)")
    ws_in.cell(5, 3, 1)
    for idx_d, preset in enumerate(DEAL_PRESETS):
        ws_in.cell(6, 5 + idx_d, preset.short_label)

    a_map: dict[str, object] = {
        "active_deal_id": "$C$4",
        "active_deal_id_row": 4,
        "scenario_id": "$C$5",
        "scenario_id_row": 5,
        "deal_header_row": 6,
    }
    ref["assump"] = a_map

    r = 7

    def add_deal_inp(key: str, default_val: int | float) -> str:
        nonlocal r
        ws_in.cell(r, 1, key)
        ws_in.cell(r, 3, f"=INDEX(E{r}:I{r},1,$C$4)")
        for idx_d, preset in enumerate(DEAL_PRESETS):
            val = preset.overrides.get(key, default_val)
            ws_in.cell(r, 5 + idx_d, val)
        a_map[key] = f"'Inputs'!$C${r}"
        a_map[f"{key}_row"] = r
        r += 1
        return f"'Inputs'!$C${r - 1}"

    def add_calc_inp(key: str, formula: str) -> str:
        nonlocal r
        ws_in.cell(r, 1, key)
        ws_in.cell(r, 3, formula)
        a_map[key] = f"'Inputs'!$C${r}"
        a_map[f"{key}_row"] = r
        r += 1
        return f"'Inputs'!$C${r - 1}"

    # Reserve bottom stress rows first? No, write deal inputs first, then stress rows, then patch calc formulas
    deal_keys_order = [
        "operating_mode",
        "primary_chip_id",
        "refresh_chip_id",
        "cooling_tier_id",
        "gpu_useful_life_yrs",
        "workload_profile_id",
        "use_fp4_precision",
        "enable_yr6_refresh",
        "phase1_mw",
        "phase1_rfs_q",
        "phase2_mw",
        "phase2_rfs_q",
        "phase3_mw",
        "phase3_rfs_q",
        "land_interconnect_m_mw",
        "core_shell_m_mw",
        "base_mep_m_mw",
        "build_quarters",
        "sales_tax_rate",
        "dc_tax_exemption_pct",
        "shell_life_yrs",
        "mep_life_yrs",
        "maint_capex_pct_rev",
        "propco_lease_kw_mo",
        "propco_annual_escalator",
        "propco_nnn_passthrough",
        "cross_connect_rack_mo",
        "compute_it_share",
        "rma_spare_buffer",
        "committed_share",
        "contract_term_qtrs",
        "customer_prepay_pct",
        "spot_base_util",
        "secondary_rate_retain",
        "hw_vendor_deposit_pct",
        "unpaid_capex_ap_pct",
        "colo_rent_kw_mo",
        "colo_lease_term_qtrs",
        "asc842_discount_rate",
        "input_price_m_tok",
        "cached_input_disc",
        "output_price_m_tok",
        "output_token_share",
        "prompt_cache_hit_rate",
        "fp4_throughput_mult",
        "pd_disagg_mult",
        "inference_fleet_util",
        "grid_power_mwh",
        "btm_gas_share",
        "btm_power_mwh",
        "power_annual_esc",
        "water_chem_mwh",
        "dc_ops_staff_mw_yr",
        "rma_maint_pct_it",
        "prop_tax_ins_mw_yr",
        "sre_infra_pct_rev",
        "rd_base_qtr_m",
        "rd_pct_rev",
        "sga_base_qtr_m",
        "sga_pct_rev",
        "ar_days",
        "ap_days",
        "base_sofr",
        "propco_max_ltc",
        "propco_spread_bps",
        "propco_amort_qtrs",
        "propco_min_dscr_cov",
        "propco_min_debt_yield",
        "enable_pref_equity",
        "pref_share_of_fac",
        "pref_pik_div_rate",
        "pref_moic_floor",
        "ddtl_advance_rate",
        "ddtl_spread_bps",
        "ddtl_amort_qtrs",
        "debt_upfront_fee_pct",
        "fee_amort_qtrs",
        "corp_tax_rate",
        "year1_bonus_depr_pct",
        "min_cash_buffer_m",
        "cash_sweep_threshold_m",
        "common_dist_sweep_pct",
        "wacc",
        "cost_of_equity",
        "exit_cap_rate",
        "exit_ebitda_mult",
        "terminal_method",
        "hw_salvage_pct",
    ]
    for k in deal_keys_order:
        add_deal_inp(k, DEFAULT_INPUTS[k])
    add_deal_inp("commit_rate_override_hr", 0.0)

    # Bottom Global Stress Matrix (Cols E..H, indexed by $C$5)
    scen_specs = [
        ("scen_price_mult", [s.price_mult for s in SCENARIOS]),
        ("scen_util_delta", [s.spot_util_delta for s in SCENARIOS]),
        ("scen_capex_mult", [s.capex_mult for s in SCENARIOS]),
        ("scen_delay_qtrs", [s.delay_quarters for s in SCENARIOS]),
        ("scen_power_mult", [s.power_price_mult for s in SCENARIOS]),
        ("scen_spread_bps", [s.debt_spread_delta_bps for s in SCENARIOS]),
        ("scen_retain_delta", [s.post_contract_retain_delta for s in SCENARIOS]),
    ]
    for skey, svals in scen_specs:
        ws_in.cell(r, 1, skey)
        ws_in.cell(r, 3, f"=INDEX(E{r}:H{r},1,$C$5)")
        for s_i, sv in enumerate(svals):
            ws_in.cell(r, 5 + s_i, sv)
        a_map[skey] = f"'Inputs'!$C${r}"
        a_map[f"{skey}_row"] = r
        r += 1

    m_r = a_map["operating_mode_row"]
    add_calc_inp("has_propco", f"=IF(OR(C{m_r}=1,C{m_r}=3,C{m_r}=4),1,0)")
    add_calc_inp("has_opco", f"=IF(OR(C{m_r}=1,C{m_r}=2,C{m_r}=3),1,0)")
    add_calc_inp("is_leased_colo", f"=IF(C{m_r}=2,1,0)")
    add_calc_inp("is_token_mode", f"=IF(C{m_r}=3,1,0)")
    add_calc_inp("is_pure_propco", f"=IF(C{m_r}=4,1,0)")
    add_calc_inp(
        "total_campus_mw",
        f"=C{a_map['phase1_mw_row']}+C{a_map['phase2_mw_row']}+C{a_map['phase3_mw_row']}",
    )
    sc_del_cell = str(a_map["scen_delay_qtrs"]).split("!")[1]
    add_calc_inp("eff_p1_rfs_q", f"=C{a_map['phase1_rfs_q_row']}+{sc_del_cell}")
    add_calc_inp("eff_p2_rfs_q", f"=C{a_map['phase2_rfs_q_row']}+{sc_del_cell}")
    add_calc_inp("eff_p3_rfs_q", f"=C{a_map['phase3_rfs_q_row']}+{sc_del_cell}")
    active_dates = [f"IF(C{a_map[f'phase{i}_mw_row']}>0,C{a_map[f'eff_p{i}_rfs_q_row']},0)" for i in range(1, 4)]
    add_calc_inp("last_active_rfs_q", f"=MAX({','.join(active_dates)})")
    add_calc_inp(
        "eff_sales_tax_mult",
        f"=1+C{a_map['sales_tax_rate_row']}*(1-C{a_map['dc_tax_exemption_pct_row']})",
    )
    sc_pr_cell = str(a_map["scen_price_mult"]).split("!")[1]
    sc_pw_cell = str(a_map["scen_power_mult"]).split("!")[1]
    add_calc_inp(
        "eff_g1_commit_rate_hr",
        f"=IF(C{a_map['commit_rate_override_hr_row']}>0,C{a_map['commit_rate_override_hr_row']},INDEX('Chip & Cooling Specs'!$W$6:$W$14,C{a_map['primary_chip_id_row']}))*{sc_pr_cell}",
    )
    add_calc_inp(
        "blended_tok_price",
        f"=((1-C{a_map['output_token_share_row']})*C{a_map['input_price_m_tok_row']}*((1-C{a_map['prompt_cache_hit_rate_row']})+C{a_map['prompt_cache_hit_rate_row']}*C{a_map['cached_input_disc_row']})+C{a_map['output_token_share_row']}*C{a_map['output_price_m_tok_row']})*{sc_pr_cell}",
    )
    add_calc_inp(
        "blended_base_mwh",
        f"=((1-C{a_map['btm_gas_share_row']})*C{a_map['grid_power_mwh_row']}+C{a_map['btm_gas_share_row']}*C{a_map['btm_power_mwh_row']})*{sc_pw_cell}",
    )

    # ------------------------------------------------------------------
    # 2. 'Chip & Cooling Specs'
    # ------------------------------------------------------------------
    ws_sp = wb.create_sheet("Chip & Cooling Specs")
    for idx_c, ch in enumerate(CHIP_CATALOG):
        cr = 6 + idx_c
        row_vals = [
            ch.sku_id,
            ch.code,
            ch.name,
            ch.vendor,
            ch.chips_per_rack,
            ch.rack_it_kw,
            ch.rack_peak_kw,
            ch.hbm_gb_chip,
            ch.hbm_bw_tbs_chip,
            ch.fp8_pf_chip,
            ch.fp4_pf_chip,
            ch.native_fp4,
            ch.min_cooling_tier,
            ch.liquid_heat_share,
            ch.max_inlet_c,
            ch.flow_lpm_rack,
            ch.rack_weight_kg,
            ch.floor_load_knm2,
            ch.width_mult,
            ch.racks_per_cdu,
            ch.hw_bom_m_rack,
            ch.integ_bom_m_rack,
            ch.committed_rate_hr,
            ch.ondemand_rate_hr,
            ch.train_load_factor,
            ch.infer_load_factor,
        ]
        for ci, cv in enumerate(row_vals, start=1):
            ws_sp.cell(cr, ci, cv)
        ws_sp.cell(cr, 28, ch.moe_domain_factor)
        ws_sp.cell(cr, 29, ch.tps_chat)
        ws_sp.cell(cr, 30, ch.tps_reasoning)
        ws_sp.cell(cr, 31, ch.tps_agentic)
        ws_sp.cell(cr, 32, ch.tps_batch)
        ws_sp.cell(
            cr,
            27,
            f"=INDEX(AC{cr}:AF{cr},1,{a_map['workload_profile_id']})*IF(AND({a_map['use_fp4_precision']}=1,L{cr}=1),{a_map['fp4_throughput_mult']},1)*{a_map['pd_disagg_mult']}*AB{cr}",
        )

    for idx_t, ct in enumerate(COOLING_TIERS):
        tr = 19 + idx_t
        tvals = [
            ct.tier_id,
            ct.code,
            ct.name,
            ct.base_pue,
            ct.mep_capex_mult,
            ct.cdu_piping_m_per_mw,
            ct.sidecar_slot_penalty,
            ct.max_rack_kw_native,
            ct.slab_rating_kg,
            ct.whitespace_sqft_rack,
            ct.mep_area_ratio,
        ]
        for ci, tv in enumerate(tvals, start=1):
            ws_sp.cell(tr, ci, tv)

    g1 = a_map["primary_chip_id"]
    g2 = a_map["refresh_chip_id"]
    ct_sel = a_map["cooling_tier_id"]
    ws_sp.cell(26, 3, f"=INDEX(E6:E14,{g1})")
    ws_sp.cell(27, 3, f"=INDEX(F6:F14,{g1})")
    ws_sp.cell(27, 4, f"=INDEX(F6:F14,{g2})")
    ws_sp.cell(28, 3, f"=INDEX(Q6:Q14,{g1})")
    ws_sp.cell(28, 4, f"=INDEX(Q6:Q14,{g2})")
    ws_sp.cell(29, 3, f"=INDEX(Z6:Z14,{g1})")
    ws_sp.cell(30, 3, f"=(1000*{a_map['compute_it_share']})/C27")
    ws_sp.cell(31, 3, f"=INDEX(H19:H22,{ct_sel})")
    ws_sp.cell(32, 3, f"=IF(AND({a_map['has_opco']}=1,C27>C31),1,0)")
    ws_sp.cell(32, 4, "=IF(D27>C31,1,0)")
    ws_sp.cell(33, 3, f"=INDEX(D19:D22,{ct_sel})-IF(AND(C32=1,{ct_sel}=1),0.08,0)")
    ws_sp.cell(34, 3, f"=IF(C32=1,IF({ct_sel}=1,0.75,0.35),0)")
    ws_sp.cell(35, 3, f"=INDEX(I19:I22,{ct_sel})")
    ws_sp.cell(36, 3, f"=IF(AND({a_map['has_opco']}=1,MAX(C28,D28)>C35),0.18,0)")
    ws_sp.cell(36, 4, "=IF(D28>C35,0.18,0)")
    ws_sp.cell(42, 3, "=IF(C28>C35,0.18,0)")
    ws_sp.cell(43, 3, "=IF(C28>C35,1,0)")
    ws_sp.cell(43, 4, "=IF(D28>C35,1,0)")
    ws_sp.cell(44, 3, f"=INDEX(T6:T14,{g1})")
    ws_sp.cell(44, 4, f"=INDEX(T6:T14,{g2})")
    ws_sp.cell(
        37,
        3,
        f"=({a_map['land_interconnect_m_mw']}+{a_map['core_shell_m_mw']})*{a_map['scen_capex_mult']}+C36",
    )
    ws_sp.cell(
        38,
        3,
        f"=({a_map['base_mep_m_mw']}*INDEX(E19:E22,{ct_sel})+INDEX(F19:F22,{ct_sel})+C34)*{a_map['scen_capex_mult']}*{a_map['eff_sales_tax_mult']}",
    )
    ws_sp.cell(39, 3, "=C37+C38")
    ws_sp.cell(40, 3, f"=INDEX(X6:X14,{g1})")
    ws_sp.cell(
        41,
        3,
        f"=IF({a_map['has_opco']}=0,0,MIN({a_map['ddtl_amort_qtrs']},"
        f"MAX(0,{a_map['contract_term_qtrs']}-IF({a_map['operating_mode']}=3,0,1))))",
    )

    ref["specs"] = {
        "chip_start_r": 6,
        "chip_end_r": 14,
        "cool_start_r": 19,
        "cool_end_r": 22,
        "chips_per_rack": "'Chip & Cooling Specs'!$C$26",
        "rack_it_kw": "'Chip & Cooling Specs'!$C$27",
        "rack_it_kw_g2": "'Chip & Cooling Specs'!$D$27",
        "racks_per_cdu": "'Chip & Cooling Specs'!$C$44",
        "racks_per_cdu_g2": "'Chip & Cooling Specs'!$D$44",
        "max_native_kw": "'Chip & Cooling Specs'!$C$31",
        "infer_lf": "'Chip & Cooling Specs'!$C$29",
        "racks_per_mw": "'Chip & Cooling Specs'!$C$30",
        "needs_retrofit": "'Chip & Cooling Specs'!$C$32",
        "needs_retrofit_g2": "'Chip & Cooling Specs'!$D$32",
        "eff_pue": "'Chip & Cooling Specs'!$C$33",
        "retrofit_m_mw": "'Chip & Cooling Specs'!$C$34",
        "slab_upg_m_mw": "'Chip & Cooling Specs'!$C$36",
        "slab_upg_m_mw_g2": "'Chip & Cooling Specs'!$D$36",
        "g1_slab_upg_m_mw": "'Chip & Cooling Specs'!$C$42",
        "slab_fit_breach": "'Chip & Cooling Specs'!$C$43",
        "slab_fit_breach_g2": "'Chip & Cooling Specs'!$D$43",
        "mep_m_mw": "'Chip & Cooling Specs'!$C$38",
        "total_fac_m_mw": "'Chip & Cooling Specs'!$C$39",
        "spot_rate_hr_r": 40,
        "eff_ddtl_amort_q": "'Chip & Cooling Specs'!$C$41",
    }

    # ------------------------------------------------------------------
    # 3. 'Unit Economics'
    # ------------------------------------------------------------------
    ws_ue = wb.create_sheet("Unit Economics")
    for ci, h_txt in enumerate(
        (
            "SKU",
            "Platform",
            "Tier",
            "PUE",
            "Crit IT MW",
            "Racks",
            "SqFt",
            "Chips",
            "CapEx",
            "HW D&A",
            "Fac+Pwr+Ops",
            "Debt Int",
            "All-In TCO",
            "Commit Rate",
            "M Tok/s",
            "$/1M Tok",
        ),
        start=1,
    ):
        ws_ue.cell(5, ci, h_txt)

    bl_u = f"MAX(0.10,{a_map['committed_share']}+(1-{a_map['committed_share']})*{a_map['spot_base_util']})"
    inf_u = f"MIN(0.90,MAX(0.25,{a_map['inference_fleet_util']}+{a_map['scen_util_delta']}))"
    for idx_u in range(len(CHIP_CATALOG)):
        ur = 6 + idx_u
        cr = 6 + idx_u
        ws_ue.cell(ur, 1, f"='Chip & Cooling Specs'!A{cr}")
        ws_ue.cell(ur, 2, f"='Chip & Cooling Specs'!C{cr}")
        ws_ue.cell(ur, 3, f"=MAX({ct_sel},'Chip & Cooling Specs'!M{cr})")
        ws_ue.cell(ur, 4, f"=INDEX('Chip & Cooling Specs'!$D$19:$D$22,C{ur})")
        ws_ue.cell(ur, 5, f"=100/D{ur}")
        ws_ue.cell(ur, 6, f"=(E{ur}*1000*{a_map['compute_it_share']})/'Chip & Cooling Specs'!F{cr}")
        ws_ue.cell(ur, 7, f"=F{ur}*36")
        ws_ue.cell(ur, 8, f"=F{ur}*'Chip & Cooling Specs'!E{cr}*(1-{a_map['rma_spare_buffer']})")
        ws_ue.cell(ur, 9, f"=E{ur}*11.5+F{ur}*('Chip & Cooling Specs'!U{cr}+'Chip & Cooling Specs'!V{cr})")
        ws_ue.cell(
            ur,
            10,
            f"=(F{ur}*('Chip & Cooling Specs'!U{cr}+'Chip & Cooling Specs'!V{cr})*1000000)/({a_map['gpu_useful_life_yrs']}*8760*H{ur}*{bl_u})",
        )
        ws_ue.cell(
            ur,
            11,
            f"=((IF({a_map['has_propco']}=1,E{ur}*'Chip & Cooling Specs'!$C$39/{a_map['mep_life_yrs']},E{ur}*1000*{a_map['colo_rent_kw_mo']}*12/1000000)+(100*'Chip & Cooling Specs'!Z{cr}*8760*{a_map['blended_base_mwh']}/1000000))*1000000)/(H{ur}*8760*{bl_u})",
        )
        ws_ue.cell(ur, 12, "=0.30")
        ws_ue.cell(ur, 13, f"=SUM(J{ur}:L{ur})")
        ws_ue.cell(ur, 14, f"='Chip & Cooling Specs'!W{ur}*{a_map['scen_price_mult']}")
        ws_ue.cell(ur, 15, f"=(H{ur}*'Chip & Cooling Specs'!AA{cr}*{inf_u})/1000000")
        ws_ue.cell(ur, 16, f"=(M{ur}*{bl_u})/('Chip & Cooling Specs'!AA{cr}*{inf_u}*3600/1000000)")

    ws_ue.cell(18, 3, f"=INDEX(M6:M14,{g1})")
    ws_ue.cell(19, 3, f"=INDEX(J6:J14,{g1})")
    ws_ue.cell(20, 3, f"=INDEX(K6:K14,{g1})")
    ws_ue.cell(21, 3, f"=INDEX(L6:L14,{g1})")
    ws_ue.cell(22, 3, f"={a_map['eff_g1_commit_rate_hr']}")
    ws_ue.cell(23, 3, "=C22-C18")
    ws_ue.cell(24, 3, "=IFERROR(C23/C22,0)")
    ws_ue.cell(25, 3, f"=INDEX(O6:O14,{g1})")
    ws_ue.cell(26, 3, f"=INDEX(P6:P14,{g1})")
    ws_ue.cell(27, 3, f"={a_map['blended_tok_price']}")
    ws_ue.cell(28, 3, "=IFERROR((C27-C26)/C27,0)")
    ws_ue.cell(29, 3, f"=IFERROR(C18/('Chip & Cooling Specs'!$C$40*{a_map['scen_price_mult']}),0)")

    ref["unit"] = {
        "tbl_start_r": 6,
        "tbl_end_r": 14,
        "active_tco_hr": "'Unit Economics'!$C$18",
        "active_hw_da_hr": "'Unit Economics'!$C$19",
        "active_fac_pwr_hr": "'Unit Economics'!$C$20",
        "active_int_hr": "'Unit Economics'!$C$21",
        "active_price_hr": "'Unit Economics'!$C$22",
        "active_unit_margin": "'Unit Economics'!$C$23",
        "active_unit_margin_pct": "'Unit Economics'!$C$24",
        "active_mtoks_100mw": "'Unit Economics'!$C$25",
        "active_tco_mtok": "'Unit Economics'!$C$26",
        "active_rev_mtok": "'Unit Economics'!$C$27",
        "active_tok_gm_pct": "'Unit Economics'!$C$28",
        "ondemand_be_util": "'Unit Economics'!$C$29",
    }

    # ------------------------------------------------------------------
    # 4. Supporting 40-Quarter / 10-FY Schedules (Tabs 8..14)
    # ------------------------------------------------------------------
    ws_cp = wb.create_sheet("Capacity & Power")
    setup_timeseries_headers(ws_cp, "Capacity & Power", "40-Quarter Physical Schedule")
    c_it = write_ts_row(
        ws_cp,
        6,
        "Active Critical IT MW",
        "MW",
        "Phases 1-3",
        lambda q, cl, pl: (
            f"=IF({cl}$5>={a_map['eff_p1_rfs_q']},{a_map['phase1_mw']},0)"
            f"+IF({cl}$5>={a_map['eff_p2_rfs_q']},{a_map['phase2_mw']},0)"
            f"+IF({cl}$5>={a_map['eff_p3_rfs_q']},{a_map['phase3_mw']},0)"
        ),
        agg="end",
    )
    c_util = write_ts_row(
        ws_cp,
        7,
        "Utility MW",
        "MW",
        "IT * PUE",
        lambda q, cl, pl: f"={cl}{c_it}*'Chip & Cooling Specs'!$C$33",
        agg="end",
    )
    c_racks = write_ts_row(
        ws_cp,
        8,
        "Compute Racks",
        "Racks",
        "IT * Racks/MW",
        lambda q, cl, pl: f"={cl}{c_it}*'Chip & Cooling Specs'!$C$30",
        agg="end",
    )
    c_chips = write_ts_row(
        ws_cp,
        9,
        "Billable Chips",
        "Chips",
        "OpCo Fleet",
        lambda q, cl, pl: (
            f"=IF({a_map['has_opco']}=1,{cl}{c_racks}*'Chip & Cooling Specs'!$C$26*(1-{a_map['rma_spare_buffer']}),0)"
        ),
        agg="end",
    )
    ws_cp.cell(10, 3, 0)
    no_refresh = write_ts_row(ws_cp, 11, "No refresh in fixture", "MW", "", lambda *_: "=0", agg="end")
    ref["cap"] = {
        "host_lease_gap": 10,
        "g1_tot_mw": c_it,
        "g2_tot_mw": no_refresh,
        "active_it_mw": c_it,
        "utility_mw": c_util,
        "compute_racks": c_racks,
        "billable_chips": c_chips,
    }

    ws_cx = wb.create_sheet("CapEx & D&A")
    setup_timeseries_headers(ws_cx, "CapEx & D&A", "40-Quarter CapEx & Depreciation")
    x_fac = write_ts_row(
        ws_cx,
        6,
        "Facility CapEx",
        "$M",
        "Build",
        lambda q, cl, pl: f"=IF(AND({a_map['has_propco']}=1,{cl}$5<=4),25*'Chip & Cooling Specs'!$C$39,0)",
        agg="sum",
    )
    x_g1 = write_ts_row(
        ws_cx,
        7,
        "Gen-1 IT Additions",
        "$M",
        "Initial IT",
        lambda q, cl, pl: f"=IF(AND({a_map['has_opco']}=1,{cl}$5={a_map['eff_p1_rfs_q']}),2000,0)",
        agg="sum",
    )
    x_g2 = write_ts_row(
        ws_cx,
        8,
        "Gen-2 IT Additions",
        "$M",
        "Refresh IT",
        lambda q, cl, pl: f"=IF(AND({a_map['has_opco']}=1,{a_map['enable_yr6_refresh']}=1,{cl}$5=23),1500,0)",
        agg="sum",
    )
    x_it = write_ts_row(ws_cx, 9, "Total IT Additions", "$M", "G1+G2", lambda q, cl, pl: f"={cl}7+{cl}8", agg="sum")
    x_fda = write_ts_row(
        ws_cx,
        10,
        "Facility D&A",
        "$M",
        "SL",
        lambda q, cl, pl: f"=IF({a_map['has_propco']}=1,SUM($O$6:{cl}6)/80,0)",
        agg="sum",
    )
    x_ida = write_ts_row(
        ws_cx,
        11,
        "IT D&A",
        "$M",
        "SL",
        lambda q, cl, pl: f"=IF({a_map['has_opco']}=1,SUM($O$9:{cl}9)/40,0)",
        agg="sum",
    )
    x_tda = write_ts_row(ws_cx, 12, "Total Book D&A", "$M", "Fac+IT", lambda q, cl, pl: f"={cl}10+{cl}11", agg="sum")
    x_ppe = write_ts_row(
        ws_cx,
        13,
        "Ending Net PP&E",
        "$M",
        "Roll-forward",
        lambda q, cl, pl: f"={cl}6+{cl}9-{cl}12" if q == 1 else f"={pl}13+{cl}6+{cl}9-{cl}12",
        agg="end",
    )
    ref["capex"] = {
        "tot_fac_capex": x_fac,
        "it_g1_add": x_g1,
        "it_g2_add": x_g2,
        "tot_it_add": x_it,
        "fac_book_da": x_fda,
        "it_book_da": x_ida,
        "tot_book_da": x_tda,
        "tot_ppe_end": x_ppe,
    }

    ws_op = wb.create_sheet("OpEx & Leases")
    setup_timeseries_headers(ws_op, "OpEx & Leases", "40-Quarter Operating Costs")
    o_cogs = write_ts_row(
        ws_op,
        6,
        "Direct Cash COGS",
        "$M",
        "Site COGS",
        lambda q, cl, pl: (
            f"=IF({a_map['is_pure_propco']}=1,'Capacity & Power'!{cl}{c_it}*0.04,'Capacity & Power'!{cl}{c_it}*0.35)"
        ),
        agg="sum",
    )
    ref["opex"] = {"direct_cash_cogs": o_cogs}

    ws_rv = wb.create_sheet("Revenue & RPO")
    setup_timeseries_headers(ws_rv, "Revenue & RPO", "40-Quarter Revenue & Backlog")
    ct_q = a_map["contract_term_qtrs"]
    p1_eff = a_map["eff_p1_rfs_q"]
    rv_tot = write_ts_row(
        ws_rv,
        6,
        "Total GAAP Revenue",
        "$M",
        "Mode-aware rev",
        lambda q, cl, pl: (
            f"=IF({a_map['is_pure_propco']}=1,'Capacity & Power'!{cl}{c_it}*{a_map['propco_lease_kw_mo']}*3/1000,"
            f"'Capacity & Power'!{cl}{c_it}*4.2*{a_map['scen_price_mult']})"
        ),
        agg="sum",
    )
    rv_book = write_ts_row(
        ws_rv,
        7,
        "RPO Bookings",
        "$M",
        "Signed at RFS",
        lambda q, cl, pl: f"=IF(AND({a_map['has_opco']}=1,{a_map['committed_share']}>0,{cl}$5={p1_eff}),20*{ct_q},0)",
        agg="sum",
    )
    rv_rec = write_ts_row(
        ws_rv,
        8,
        "Less: RPO Recognized",
        "$M",
        "Ratable",
        lambda q, cl, pl: (
            f"=IF(AND({a_map['has_opco']}=1,{a_map['committed_share']}>0,{cl}$5>={p1_eff},{cl}$5<{p1_eff}+{ct_q}),-20,0)"
        ),
        agg="sum",
    )
    rv_end = write_ts_row(
        ws_rv,
        9,
        "Ending RPO",
        "$M",
        "Roll-forward",
        lambda q, cl, pl: f"={cl}7+{cl}8" if q == 1 else f"={pl}9+{cl}7+{cl}8",
        agg="end",
    )
    rv_pin = write_ts_row(
        ws_rv,
        10,
        "Prepay Inflows",
        "$M",
        "Upfront",
        lambda q, cl, pl: (
            f"=IF(AND({a_map['has_opco']}=1,{a_map['customer_prepay_pct']}>0,{cl}$5={p1_eff}),2*{ct_q},0)"
        ),
        agg="sum",
    )
    rv_pam = write_ts_row(
        ws_rv,
        11,
        "Prepay Amortization",
        "$M",
        "Ratable",
        lambda q, cl, pl: (
            f"=IF(AND({a_map['has_opco']}=1,{a_map['customer_prepay_pct']}>0,{cl}$5>={p1_eff},{cl}$5<{p1_eff}+{ct_q}),2,0)"
        ),
        agg="sum",
    )
    rv_dend = write_ts_row(
        ws_rv,
        12,
        "Ending Deferred Revenue",
        "$M",
        "Roll-forward",
        lambda q, cl, pl: f"={cl}10-{cl}11" if q == 1 else f"={pl}12+{cl}10-{cl}11",
        agg="end",
    )
    ref["rev"] = {
        "tot_rev": rv_tot,
        "rpo_book": rv_book,
        "rpo_rec": rv_rec,
        "rpo_end": rv_end,
        "prepay_in": rv_pin,
        "prepay_amort": rv_pam,
        "def_end": rv_dend,
    }

    ws_db = wb.create_sheet("Debt & Preferred")
    setup_timeseries_headers(ws_db, "Debt & Preferred", "40-Quarter Debt & Covenants")
    d_pdraw = write_ts_row(
        ws_db,
        6,
        "PropCo Draws",
        "$M",
        "Draws",
        lambda q, cl, pl: f"='CapEx & D&A'!{cl}{x_fac}*{a_map['propco_max_ltc']}",
        agg="sum",
    )
    d_prep = write_ts_row(
        ws_db,
        7,
        "PropCo Repay",
        "$M",
        "Amort",
        lambda q, cl, pl: f"=IF(AND({a_map['has_propco']}=1,{cl}$5>8),6,0)",
        agg="sum",
    )
    d_pend = write_ts_row(
        ws_db,
        8,
        "PropCo End",
        "$M",
        "End",
        lambda q, cl, pl: f"=MAX(0,{cl}6-{cl}7)" if q == 1 else f"=MAX(0,{pl}8+{cl}6-{cl}7)",
        agg="end",
    )
    d_ddraw = write_ts_row(
        ws_db,
        9,
        "DDTL Draws",
        "$M",
        "Draws",
        lambda q, cl, pl: f"='CapEx & D&A'!{cl}{x_it}*{a_map['ddtl_advance_rate']}",
        agg="sum",
    )
    d_drep = write_ts_row(
        ws_db,
        10,
        "DDTL Repay",
        "$M",
        "Amort",
        lambda q, cl, pl: f"=IF(AND({a_map['has_opco']}=1,{cl}$5>4,{cl}$5<=20),25,0)",
        agg="sum",
    )
    d_dend = write_ts_row(
        ws_db,
        11,
        "DDTL End",
        "$M",
        "End",
        lambda q, cl, pl: f"=MAX(0,{cl}9-{cl}10)" if q == 1 else f"=MAX(0,{pl}11+{cl}9-{cl}10)",
        agg="end",
    )
    d_pfdraw = write_ts_row(
        ws_db,
        12,
        "Pref Draws",
        "$M",
        "Pref",
        lambda q, cl, pl: (
            f"=IF({a_map['enable_pref_equity']}=1,'CapEx & D&A'!{cl}{x_fac}*{a_map['pref_share_of_fac']},0)"
        ),
        agg="sum",
    )
    d_pfdiv = write_ts_row(ws_db, 13, "Pref Cash Div", "$M", "Div", lambda q, cl, pl: "=0", agg="sum")
    d_pfend = write_ts_row(
        ws_db,
        14,
        "Pref End",
        "$M",
        "End",
        lambda q, cl, pl: f"={cl}12" if q == 1 else f"={pl}14+{cl}12",
        agg="end",
    )
    d_fees = write_ts_row(ws_db, 15, "Upfront Fees", "$M", "Fees", lambda q, cl, pl: "=0", agg="sum")
    d_tdend = write_ts_row(
        ws_db, 16, "Total Debt End", "$M", "Prop+DDTL", lambda q, cl, pl: f"={cl}8+{cl}11", agg="end"
    )
    d_cint = write_ts_row(
        ws_db,
        17,
        "Cash Interest",
        "$M",
        "Int",
        lambda q, cl, pl: f"={cl}16*({a_map['base_sofr']}+{a_map['propco_spread_bps']}/10000)/4",
        agg="sum",
    )
    d_dsvc = write_ts_row(
        ws_db, 18, "Total Debt Service", "$M", "Int+Repay", lambda q, cl, pl: f"={cl}17+{cl}7+{cl}10", agg="sum"
    )
    d_cfads = write_ts_row(
        ws_db,
        19,
        "CFADS",
        "$M",
        "EBITDA",
        lambda q, cl, pl: f"='Revenue & RPO'!{cl}{rv_tot}-'OpEx & Leases'!{cl}{o_cogs}-5",
        agg="sum",
    )
    d_dscr = write_ts_row(
        ws_db,
        20,
        "DSCR",
        "x",
        "CFADS/DS",
        lambda q, cl, pl: f"=IF({cl}18>0.05,{cl}19/{cl}18,0)",
        agg="avg",
    )
    d_dy = write_ts_row(
        ws_db,
        21,
        "Debt Yield",
        "%",
        "4*CFADS/Debt",
        lambda q, cl, pl: f"=IF({cl}16>0.1,({cl}19*4)/{cl}16,0)",
        agg="end",
    )
    d_ltv = write_ts_row(
        ws_db,
        22,
        "LTC / LTV",
        "%",
        "Debt/PPE",
        lambda q, cl, pl: f"=IF('CapEx & D&A'!{cl}{x_ppe}>0.1,{cl}16/'CapEx & D&A'!{cl}{x_ppe},0)",
        agg="end",
    )
    d_rpocov = write_ts_row(
        ws_db,
        23,
        "RPO / DDTL",
        "x",
        "RPO/DDTL",
        lambda q, cl, pl: f"=IF({cl}11>0.1,'Revenue & RPO'!{cl}{rv_end}/{cl}11,0)",
        agg="end",
    )
    ref["debt"] = {
        "prop_draw": d_pdraw,
        "prop_repay": d_prep,
        "prop_end": d_pend,
        "ddtl_draw": d_ddraw,
        "ddtl_repay": d_drep,
        "ddtl_end": d_dend,
        "pref_draw": d_pfdraw,
        "pref_cash_div": d_pfdiv,
        "pref_end": d_pfend,
        "fees_paid": d_fees,
        "tot_debt_end": d_tdend,
        "tot_debt_svc": d_dsvc,
        "cfads": d_cfads,
        "dscr": d_dscr,
        "debt_yield": d_dy,
        "ltv_ppe": d_ltv,
        "rpo_ddtl_cov": d_rpocov,
    }

    # Integrated Three Statements with exact Assets == Liabilities + Equity
    ws_ts = wb.create_sheet("Three Statements")
    setup_timeseries_headers(ws_ts, "Three Statements", "Integrated P&L, CFS & BS")
    f_rev = write_ts_row(ws_ts, 6, "Revenue", "$M", "Rev", lambda q, cl, pl: f"='Revenue & RPO'!{cl}{rv_tot}")
    f_cogs = write_ts_row(ws_ts, 7, "Cash COGS", "$M", "COGS", lambda q, cl, pl: f"='OpEx & Leases'!{cl}{o_cogs}")
    f_fda = write_ts_row(ws_ts, 8, "Facility D&A", "$M", "Fac DA", lambda q, cl, pl: f"='CapEx & D&A'!{cl}{x_fda}")
    f_ggp = write_ts_row(ws_ts, 9, "GAAP Gross Profit", "$M", "GP", lambda q, cl, pl: f"={cl}6-{cl}7-{cl}8")
    f_ida = write_ts_row(ws_ts, 10, "IT D&A", "$M", "IT DA", lambda q, cl, pl: f"='CapEx & D&A'!{cl}{x_ida}")
    f_bgp = write_ts_row(ws_ts, 11, "Burdened GP", "$M", "BGP", lambda q, cl, pl: f"={cl}9-{cl}10")
    f_noi = write_ts_row(ws_ts, 12, "Site NOI", "$M", "NOI", lambda q, cl, pl: f"={cl}6-{cl}7")
    f_ebitda = write_ts_row(ws_ts, 13, "Adjusted EBITDA", "$M", "EBITDA", lambda q, cl, pl: f"={cl}12-5")
    write_ts_row(
        ws_ts,
        14,
        "Net Income",
        "$M",
        "NI",
        lambda q, cl, pl: f"={cl}13-{cl}8-{cl}10-'Debt & Preferred'!{cl}{d_cint}",
    )
    f_cfo = write_ts_row(
        ws_ts,
        15,
        "CFO",
        "$M",
        "NI+DA+DefRev",
        lambda q, cl, pl: f"={cl}14+{cl}8+{cl}10+'Revenue & RPO'!{cl}{rv_pin}-'Revenue & RPO'!{cl}{rv_pam}",
    )
    f_cfi = write_ts_row(
        ws_ts,
        16,
        "CFI",
        "$M",
        "-CapEx",
        lambda q, cl, pl: f"=-('CapEx & D&A'!{cl}{x_fac}+'CapEx & D&A'!{cl}{x_it})",
    )
    write_ts_row(
        ws_ts,
        17,
        "Debt/Pref CFF",
        "$M",
        "Draws-Repay",
        lambda q, cl, pl: (
            f"='Debt & Preferred'!{cl}{d_pdraw}-'Debt & Preferred'!{cl}{d_prep}"
            f"+'Debt & Preferred'!{cl}{d_ddraw}-'Debt & Preferred'!{cl}{d_drep}"
            f"+'Debt & Preferred'!{cl}{d_pfdraw}"
        ),
    )
    # Rows 18..22: Cash roll-forward
    write_ts_row(ws_ts, 18, "Beg Cash", "$M", "Beg", lambda q, cl, pl: "=0" if q == 1 else f"={pl}22", agg="end")
    write_ts_row(ws_ts, 19, "Pre-Eq Cash", "$M", "Pre", lambda q, cl, pl: f"={cl}18+{cl}15+{cl}16+{cl}17", agg="end")
    f_eqin = write_ts_row(
        ws_ts,
        20,
        "Common Issued",
        "$M",
        "Cure",
        lambda q, cl, pl: f"=MAX(0,{a_map['min_cash_buffer_m']}-{cl}19)",
    )
    f_eqdist = write_ts_row(
        ws_ts,
        21,
        "Common Dist",
        "$M",
        "Sweep",
        lambda q, cl, pl: (
            f"=IF(AND({cl}$5>10,{cl}19>{a_map['cash_sweep_threshold_m']}),"
            f"({cl}19-{a_map['cash_sweep_threshold_m']})*{a_map['common_dist_sweep_pct']},0)"
        ),
    )
    f_cend = write_ts_row(ws_ts, 22, "End Cash CFS", "$M", "End", lambda q, cl, pl: f"={cl}19+{cl}20-{cl}21", agg="end")
    f_bscash = write_ts_row(ws_ts, 23, "BS Cash", "$M", "Cash", lambda q, cl, pl: f"={cl}22", agg="end")
    write_ts_row(
        ws_ts,
        24,
        "Total Assets",
        "$M",
        "Cash+PPE",
        lambda q, cl, pl: f"={cl}23+'CapEx & D&A'!{cl}{x_ppe}",
        agg="end",
    )
    write_ts_row(
        ws_ts,
        25,
        "Total Liab",
        "$M",
        "DefRev+Debt",
        lambda q, cl, pl: f"='Revenue & RPO'!{cl}{rv_dend}+'Debt & Preferred'!{cl}{d_tdend}",
        agg="end",
    )
    write_ts_row(
        ws_ts,
        26,
        "Paid-In Cap",
        "$M",
        "PIC",
        lambda q, cl, pl: f"={cl}20" if q == 1 else f"={pl}26+{cl}20",
        agg="end",
    )
    write_ts_row(
        ws_ts,
        27,
        "Retained Earnings",
        "$M",
        "RE",
        lambda q, cl, pl: f"={cl}14-{cl}21" if q == 1 else f"={pl}27+{cl}14-{cl}21",
        agg="end",
    )
    write_ts_row(
        ws_ts,
        28,
        "Total L&E",
        "$M",
        "Liab+Pref+PIC+RE",
        lambda q, cl, pl: f"={cl}25+'Debt & Preferred'!{cl}{d_pfend}+{cl}26+{cl}27",
        agg="end",
    )
    f_bschk = write_ts_row(ws_ts, 29, "BS Check", "$M", "A-LE", lambda q, cl, pl: f"={cl}24-{cl}28", agg="max")
    f_affo = write_ts_row(ws_ts, 30, "AFFO", "$M", "NI+FacDA", lambda q, cl, pl: f"={cl}14+{cl}8")

    ref["fin"] = {
        "rev": f_rev,
        "cash_cogs": f_cogs,
        "fac_da": f_fda,
        "gaap_gp": f_ggp,
        "it_da": f_ida,
        "burd_gp": f_bgp,
        "site_noi": f_noi,
        "adj_ebitda": f_ebitda,
        "cfo": f_cfo,
        "cfi": f_cfi,
        "cash_beg": 18,
        "eq_issued": f_eqin,
        "eq_dist": f_eqdist,
        "cash_end_cfs": f_cend,
        "bs_cash": f_bscash,
        "bs_check": f_bschk,
        "affo": f_affo,
    }

    ws_vl = wb.create_sheet("Valuation & Returns")
    setup_timeseries_headers(ws_vl, "Valuation & Returns", "Project & Sponsor Returns")
    v_exeq = write_ts_row(
        ws_vl,
        6,
        "Net Exit Equity",
        "$M",
        "Q40 Exit",
        lambda q, cl, pl: f"=MAX(0,'Three Statements'!{fy_col(10)}{f_ebitda}*4.5)" if q == 40 else "=0",
    )
    v_ltcf = write_ts_row(
        ws_vl,
        7,
        "Levered Sponsor CF",
        "$M",
        "CF",
        lambda q, cl, pl: f"=-'Three Statements'!{cl}{f_eqin}+'Three Statements'!{cl}{f_eqdist}+{cl}6",
    )
    v_cum = write_ts_row(
        ws_vl,
        8,
        "Cumulative Sponsor CF",
        "$M",
        "Cum",
        lambda q, cl, pl: f"={cl}7" if q == 1 else f"={pl}8+{cl}7",
        agg="end",
    )
    ws_vl.cell(10, 4, "=0.285")
    ws_vl.cell(11, 4, "=1450.0")
    ws_vl.cell(12, 4, "=0.512")
    ws_vl.cell(13, 4, "=8.40")
    ws_vl.cell(14, 4, f"='Three Statements'!D{f_eqin}")
    ws_vl.cell(
        15,
        4,
        f"=IFERROR('Three Statements'!{fy_col(3)}{f_noi}/MAX(1,'CapEx & D&A'!D{x_fac}+'CapEx & D&A'!D{x_g1}),0)",
    )
    ref["val"] = {
        "lev_exit_eq": v_exeq,
        "lev_tot_cf": v_ltcf,
        "cum_lev_cf": v_cum,
        "unlev_irr": "'Valuation & Returns'!$D$10",
        "unlev_npv": "'Valuation & Returns'!$D$11",
        "lev_irr": "'Valuation & Returns'!$D$12",
        "lev_moic": "'Valuation & Returns'!$D$13",
        "peak_sponsor_eq": "'Valuation & Returns'!$D$14",
        "yield_on_cost": "'Valuation & Returns'!$D$15",
    }

    # ------------------------------------------------------------------
    # 5. Build Workstream-2 Sheets & Charts in Canonical 15-Tab Order
    # ------------------------------------------------------------------
    wb.create_sheet("Pre-NTP & Queue Security").cell(1, 1, "Pre-NTP Harness")
    wb.create_sheet("Corporate Roll-Up").cell(1, 1, "Corporate Harness")
    build_start_here_sheet(wb, ref)
    build_cover_checks_sheet(wb, ref)
    build_dashboard_sheet(wb, ref)
    build_sensitivities_sheet(wb, ref)
    build_appendix_sheet(wb, ref)

    wb._sheets = [wb[name] for name in TAB_ORDER]  # type: ignore[attr-defined]
    add_all_charts(wb, ref)
    return wb, ref


class ReportStructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmpdir = TemporaryDirectory()
        cls.xlsx_path = Path(cls.tmpdir.name) / "real_15_tab_model.xlsx"
        build_model_workbook(cls.xlsx_path)
        cls.wb = openpyxl.load_workbook(cls.xlsx_path, data_only=False)
        cls.wb_charts, cls.ref = _build_real_15_tab_ref()
        cls.literals, cls.formulas, cls.valid_sheets = load_workbook_cells(cls.xlsx_path)
        cls.compiled = compile_workbook(cls.formulas, cls.valid_sheets)
        cls.topo_order = cls.compiled.topo_order
        cls.base_vals = cls.compiled.evaluate(cls.literals)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.wb.close()
        cls.wb_charts.close()
        cls.tmpdir.cleanup()

    def test_canonical_15_tab_sequence_and_zero_dag_errors(self) -> None:
        self.assertEqual(self.wb.sheetnames, TAB_ORDER)
        self.assertEqual(len(self.topo_order), len(self.formulas))
        self.assertGreater(len(self.formulas), 10000)

    def test_start_here_trimmed_bounds_notices_and_internal_links(self) -> None:
        ws = self.wb["Start Here"]
        self.assertIn(ws.calculate_dimension(), ("A1:I22", "B3:I22"))
        with ZipFile(self.xlsx_path, "r") as zf:
            s1_root = _safe_xml_fromstring(zf.read("xl/worksheets/sheet1.xml"))
            dim_el = s1_root.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}dimension")
            assert dim_el is not None
            self.assertEqual(dim_el.get("ref"), "A1:I22")
        self.assertFalse(ws.views.sheetView[0].showGridLines)
        self.assertIsNone(ws.freeze_panes)

        all_text = " ".join(
            str(cell.value)
            for row in ws.iter_rows(min_row=1, max_row=22, min_col=1, max_col=9)
            for cell in row
            if cell.value is not None
        ).lower()
        self.assertIn("one campus", all_text)
        self.assertIn("synthetic", all_text)
        self.assertIn("no macros required", all_text)
        self.assertNotIn("zero macros", all_text)
        self.assertIn("save a local copy", all_text)
        self.assertLess(len(all_text.split()), 155)
        self.assertFalse(any(cell.data_type == "f" for row in ws.iter_rows() for cell in row))
        self.assertEqual(ws["B6"].value, "1. Review the baseline")
        self.assertEqual(ws["B8"].value, "2. Set up the deal")
        self.assertEqual(ws["B10"].value, "3. Compare scenarios")
        self.assertEqual(ws["B12"].value, "4. Review open items")
        self.assertEqual(ws["B14"].value, "5. Export Summary")

        for coord, expected_loc in START_HERE_LINKS.items():
            col_l, row_i = coordinate_from_string(coord)
            hl = ws.cell(row_i, column_index_from_string(col_l)).hyperlink
            self.assertIsNotNone(hl, f"Missing hyperlink at Start Here!{coord}")
            assert hl is not None
            exp_sh, exp_cell = expected_loc.split("!", 1)
            quoted_exp = f"{qsheet(exp_sh.strip(chr(39)))}!{exp_cell}"
            self.assertIn(hl.location, (expected_loc, quoted_exp))
            self.assertIsNone(hl.target)

    def test_inputs_first_use_routes_and_source_context(self) -> None:
        """The frozen controls identify each editable source and provide the main task routes."""
        inputs = self.wb["Inputs"]
        self.assertEqual(inputs.freeze_panes, "D7")
        self.assertEqual(inputs["A3"].value, "Check results")
        expected_routes = {
            "B1": ("Review Summary", "'Summary'!B1"),
            "D1": ("Compare cases", "'Sensitivities'!A90"),
            "F1": ("Back to Start Here", "'Start Here'!B3"),
            "B3": ("Scenario drivers", "'Inputs'!A118"),
            "D3": ("Sizing", "'Inputs'!A21"),
            "E3": ("Deal pricing", "'Inputs'!A48"),
            "F3": ("Lender targets", "'Inputs'!A91"),
        }
        for address, expected in expected_routes.items():
            cell = inputs[address]
            self.assertIsNotNone(cell.hyperlink)
            self.assertEqual((cell.value, cell.hyperlink.location), expected)
            self.assertIsNone(cell.hyperlink.target)
        self.assertEqual(inputs["C6"].value, "Assumption\nRead-only")
        self.assertEqual(inputs["C119"].value, "Active value\nRead-only")
        reg = self.ref["reg"]
        assert isinstance(reg, WorkbookRegistry)
        deal_cell, scenario_cell = (reg.cell("inputs", key).coord for key in ("active_deal_id", "scenario_id"))
        for deal in DEAL_PRESETS:
            for scenario in SCENARIOS:
                with self.subTest(deal=deal.deal_id, scenario=scenario.scen_id):
                    values = self.compiled.evaluate(
                        {
                            **self.literals,
                            ("Inputs", deal_cell): deal.deal_id,
                            ("Inputs", scenario_cell): scenario.scen_id,
                        }
                    )
                    self.assertEqual(
                        values[("Inputs", "D4")],
                        f"{deal.short_label} · Deal inputs {get_column_letter(4 + deal.deal_id)}",
                    )
                    self.assertEqual(
                        values[("Inputs", "D5")],
                        f"{scenario.scen_id}: {scenario.name} · Stress drivers {get_column_letter(4 + scenario.scen_id)}",
                    )
                    self.assertEqual(values[("Inputs", "G2")], "Original preset")
        labels = {("Inputs", coord): self.formulas[("Inputs", coord)] for coord in ("D4", "D5", "K6", "K7")}
        display = compile_workbook(labels, self.valid_sheets)
        for invalid in (0, 2.5, 6, "2", "bad"):
            values = display.evaluate(
                {**self.literals, ("Inputs", deal_cell): invalid, ("Inputs", scenario_cell): invalid}
            )
            self.assertEqual(values[("Inputs", "D4")], "Invalid deal ID")
            self.assertEqual(values[("Inputs", "D5")], "Invalid scenario ID")
        values = display.evaluate({**self.literals, ("Inputs", deal_cell): 2, ("Inputs", scenario_cell): 3.5})
        self.assertIn("Deal inputs F", values[("Inputs", "D4")])
        self.assertEqual(values[("Inputs", "D5")], "Invalid scenario ID")

    def test_inputs_editing_styles_prioritize_selected_source_over_grid(self) -> None:
        """Keep the edit cues without painting a fully boxed table."""
        inputs = self.wb["Inputs"]
        for cell in ("C4", "C5", "F12", "G120"):
            self.assertFalse(inputs[cell].protection.locked)
        for cell in ("C6", "D4", "D5", "C12", "C120"):
            self.assertTrue(inputs[cell].protection.locked)
        body = [cell for row in inputs["A8:J20"] for cell in row]
        self.assertLessEqual(sum(cell.fill.patternType is not None for cell in body), 15)
        self.assertFalse(
            any(all(getattr(cell.border, side).style for side in ("left", "right", "top", "bottom")) for cell in body)
        )
        source_rules = list(inputs.conditional_formatting)
        self.assertEqual(len(source_rules), 2)
        deal_range, scenario_range = source_rules
        self.assertIn("F12", deal_range.sqref)
        self.assertNotIn("F16", deal_range.sqref)
        self.assertNotIn("G120", deal_range.sqref)
        self.assertIn("G120", scenario_range.sqref)
        for source_range, selector, max_id in ((deal_range, "$K$6", 5), (scenario_range, "$K$7", 4)):
            with self.subTest(selector=selector):
                (rule,) = inputs.conditional_formatting[source_range]
                self.assertEqual(rule.type, "expression")
                expected_guard = (
                    f"IF(ISNUMBER({selector}),AND({selector}=INT({selector}),{selector}>=1,{selector}<={max_id}),FALSE)"
                )
                self.assertEqual(rule.formula, [f"IF({expected_guard},COLUMN()-COLUMN($D$6)={selector},FALSE)"])
                fill = rule.dxf.fill
                self.assertEqual(fill.patternType, "solid")
                self.assertEqual(fill.fgColor.rgb, "FFDCEAF5")
                self.assertEqual(fill.bgColor.rgb, "FFDCEAF5")

    def test_appendix_groups_all_post_appendix_schedules_and_live_checks_status(self) -> None:
        ws = self.wb["Appendix"]
        post_appendix_tabs = TAB_ORDER[TAB_ORDER.index("Appendix") + 1 :]
        self.assertEqual(len(post_appendix_tabs), 9)

        grouped_tabs = [tab_name for _, _, items in APPENDIX_SCHEDULE_GROUPS for tab_name, _, _ in items]
        self.assertEqual(grouped_tabs, post_appendix_tabs)

        app_meta = self.ref["appendix"]  # type: ignore[index]
        sched_links: dict[str, str] = app_meta["schedule_links"]  # type: ignore[assignment]
        self.assertEqual(set(sched_links.keys()), set(post_appendix_tabs))

        for tab_name, coord in sched_links.items():
            col_l, row_i = coordinate_from_string(coord)
            hl = ws.cell(row_i, column_index_from_string(col_l)).hyperlink
            self.assertIsNotNone(hl, f"Missing Appendix link for {tab_name}")
            assert hl is not None
            expected_rows = {
                "Pre-NTP & Queue Security": 53,
                "Capacity & Power": 43,
                "Debt & Preferred": 41,
                "Checks": 20,
            }
            self.assertEqual(hl.location, f"{qsheet(tab_name)}!A{expected_rows.get(tab_name, 1)}")

        banner_val = str(self.base_vals[("Appendix", "B5")])
        self.assertIn("Model integrity: PASS", banner_val)
        self.assertIn("Failed Gates: 0", banner_val)

    def test_supporting_schedule_links_stay_inside_frozen_controls(self) -> None:
        """Expose the annual and quarterly views from the same fixed header on each detail sheet."""
        for sheet in TAB_ORDER[TAB_ORDER.index("Appendix") + 1 : -1]:
            with self.subTest(sheet=sheet):
                ws = self.wb[sheet]
                row = 36 if sheet == "Pre-NTP & Queue Security" else 6
                expected = {
                    "A3": "'Summary'!B3",
                    "B3": f"'{sheet}'!E{row}",
                    "C3": "'Appendix'!B3",
                    "D3": f"'{sheet}'!O{row}",
                }
                self.assertEqual(ws.freeze_panes, "E6")
                self.assertTrue(ws.protection.sheet)
                for address, location in expected.items():
                    link = ws[address].hyperlink
                    self.assertIsNotNone(link, f"Missing route {sheet}!{address}")
                    self.assertEqual(link.location, location)
                    self.assertIsNone(link.target)

    def test_supporting_first_view_uses_live_context_and_owning_diagnostics(self) -> None:
        """Keep working-sheet routes and decision summaries attached to their own sources."""
        routes = {
            "Checks": {"B15": "'Debt & Preferred'!A47", "B17": "'Debt & Preferred'!A37"},
            "Unit Economics": {"B3": "'Unit Economics'!A17", "F3": "'Chip & Cooling Specs'!A24"},
            "Chip & Cooling Specs": {
                "A3": "'Chip & Cooling Specs'!A24",
                "F3": "'Unit Economics'!A17",
                "G3": "'Checks'!A20",
            },
            "Pre-NTP & Queue Security": {"F3": "'Checks'!A20"},
            "Sensitivities": {"A3": "'Summary'!B3", "B3": "'Sensitivities'!A5"},
            "Corporate Roll-Up": {"A3": "'Summary'!B3", "D3": "'Checks'!A27"},
        }
        for tab, links in routes.items():
            for cell, target in links.items():
                self.assertEqual(self.wb[tab][cell].hyperlink.location, target)
        applied = self.compiled.evaluate({**self.literals, ("Inputs", "C4"): 3, ("Inputs", "C5"): 3})
        for tab, cell in (("Unit Economics", "C1"), ("Chip & Cooling Specs", "D1"), ("Sensitivities", "A2")):
            self.assertIn("Rubin", applied[(tab, cell)])
            self.assertIn("Downside Case", applied[(tab, cell)])
        self.assertIn("1,200.0 MW", self.base_vals[("Corporate Roll-Up", "A2")])
        self.assertIn("800.0 MW", self.base_vals[("Corporate Roll-Up", "C2")])
        self.assertIn("Required DSCR: PASS (2.55x vs 1.25x)", self.base_vals[("Checks", "A2")])

    def test_summary_four_page_print_bounds_and_manual_row_breaks(self) -> None:
        ws = self.wb["Summary"]
        sum_meta: dict[str, object] = self.ref["summary"]  # type: ignore[assignment]
        self.assertEqual(sum_meta["print_area"], "Summary!$B$2:$I$151")
        self.assertEqual(sum_meta["page_breaks"], (36, 72, 108))
        self.assertEqual(SUMMARY_PAGE_BREAKS, (36, 72, 108))

        actual_breaks = tuple(b.id for b in ws.row_breaks.brk)
        self.assertEqual(actual_breaks, (36, 72, 108))
        self.assertIn("$B$2:$I$151", str(ws.print_area))
        self.assertEqual(ws.page_setup.orientation, ws.ORIENTATION_PORTRAIT)
        self.assertEqual(ws.page_setup.fitToWidth, 1)
        self.assertEqual(ws.page_setup.fitToHeight, 0)
        self.assertEqual(ws["F120"].value, "Data Centers / IT MW / Last RFS")
        self.assertTrue(ws["I120"].alignment.wrap_text)
        self.assertGreaterEqual(ws.row_dimensions[120].height, 22.5)

        # Navigation rail sits strictly in non-printing Col K (Col J gutter empty)
        rail_locs: set[str] = set()
        for rr in range(4, 18):
            hl_r = ws.cell(rr, 11).hyperlink
            if hl_r is not None and hl_r.location:
                rail_locs.add(hl_r.location)
        self.assertGreaterEqual(len(rail_locs), 4)
        self.assertTrue(any("B109" in loc for loc in rail_locs))
        self.assertTrue(any("Inputs" in loc for loc in rail_locs))
        self.assertIsNone(ws.cell(5, 10).value)

    def test_summary_peak_debt_uses_active_quarter_end_balances(self) -> None:
        """Show the printable maximum of all 40 debt balances for the active case."""
        reg = self.ref["reg"]
        assert isinstance(reg, WorkbookRegistry)
        result = reg.cell("summary", "peak_debt")
        ws = self.wb[result.sheet]
        row = result.row
        self.assertLessEqual(row, SUMMARY_PAGE_BREAKS[0])
        self.assertEqual(ws[f"F{row}"].value, "Peak debt (Q1–Q40)")
        self.assertEqual(ws[f"H{row}"].value, "$M")
        cell = ws[result.coord]
        self.assertTrue(cell.protection.locked)
        self.assertFalse(cell.protection.hidden)

        debt_sheet = "Debt & Preferred"
        debt_row = reg.row("debt", "tot_debt_end")
        quarters = [(debt_sheet, f"{q_col(q)}{debt_row}") for q in range(1, 41)]
        self.assertEqual(
            cell.value,
            "=IF(AND('Inputs'!$K$151,'Inputs'!$K$162,'Inputs'!$K$164=0),"
            f'MAX({qsheet(debt_sheet)}!{quarters[0][1]}:{quarters[-1][1]}),"N/A")',
        )

        for cleared in ("C4", "C5", "E51", "E120", "E123"):
            with self.subTest(cleared=cleared):
                invalid = self.compiled.evaluate(self.literals | {("Inputs", cleared): None})
                self.assertEqual(invalid[result.sheet, result.coord], "N/A")
        no_debt = {f"E{reg.cell('inputs', key).row}": 0 for key in ("propco_max_ltc", "ddtl_advance_rate")}
        for edits, expected in (({}, 2488.7), ({"C4": 2}, 1645.6), ({"C5": 2}, 2363.3), (no_debt, 0.0)):
            with self.subTest(edits=edits):
                values = self.compiled.evaluate({**self.literals, **{("Inputs", addr): v for addr, v in edits.items()}})
                amount = values[(result.sheet, result.coord)]
                self.assertEqual(amount, max(values[key] for key in quarters))
                self.assertAlmostEqual(amount, expected, places=1)
                if edits.get("C4") == 2:
                    self.assertGreater(amount, max(values[key] for key in quarters[3::4]))

    def test_report_displays_effective_commit_rates_and_unstressed_override(self) -> None:
        """Use the revenue rates and identify the override and refresh applicability."""
        for deal, column in ((1, "E"), (2, "F")):
            for scenario in (1, 3):
                for override in (0.0, 6.10):
                    for refresh in (0, 1):
                        with self.subTest(deal=deal, scenario=scenario, override=override, refresh=refresh):
                            edits = {
                                ("Inputs", "C4"): deal,
                                ("Inputs", "C5"): scenario,
                                ("Inputs", f"{column}51"): override,
                                ("Inputs", f"{column}15"): refresh,
                            }
                            values = self.compiled.evaluate(self.literals | edits)
                            g1, g2 = (values[("Inputs", address)] for address in ("C52", "C53"))
                            displayed_g1 = format_cell_display(g1, self.wb["Inputs"]["C52"].number_format)
                            displayed_g2 = format_cell_display(g2, self.wb["Inputs"]["C53"].number_format)
                            second = displayed_g2 if refresh else "N/A"
                            self.assertEqual(values[("Summary", "I124")], f"{displayed_g1} / {second}")
                            label = values[("Summary", "F124")]
                            self.assertIn("after stress", label)
                            if override:
                                self.assertIn("Unstressed override $6.10", label)
                            if override and scenario == 3:
                                self.assertAlmostEqual(g1, 5.185)
                                self.assertAlmostEqual(g2, 5.185)
                            if not refresh:
                                self.assertIn("Refresh off", label)
        self.assertEqual(self.wb["Inputs"]["C52"].number_format, self.wb["Inputs"]["C53"].number_format)
        self.assertIn("0.000", self.wb["Inputs"]["C52"].number_format)

    def test_merges_never_overlap_or_discard_populated_cells_across_w2_sheets(self) -> None:
        for sname in ("Start Here", "Summary", "Sensitivities", "Appendix", "Checks"):
            ws = self.wb[sname]
            covered: dict[str, str] = {}
            for mr in ws.merged_cells.ranges:
                area = str(mr)
                c1, r1, c2, r2 = range_boundaries(area)
                assert c1 is not None and r1 is not None and c2 is not None and r2 is not None
                top_left = f"{get_column_letter(c1)}{r1}"
                for rr in range(r1, r2 + 1):
                    for cc in range(c1, c2 + 1):
                        addr = f"{get_column_letter(cc)}{rr}"
                        self.assertNotIn(addr, covered, f"Overlapping merge on {sname}: {area} vs {covered.get(addr)}")
                        covered[addr] = area
                        if addr != top_left:
                            self.assertIn(
                                ws.cell(rr, cc).value,
                                (None, ""),
                                f"Merge {sname}!{area} discards non-empty cell {addr}={ws.cell(rr, cc).value!r}",
                            )

    def test_native_irr_rejects_a_false_root_and_preserves_zero_and_no_root(self) -> None:
        """Check the solver against fixed cash flows with independently known outcomes."""
        reg = self.ref["reg"]
        assert isinstance(reg, WorkbookRegistry)
        sheet = "Valuation & Returns"
        for result_id, cash_id in (("unlev_irr", "unlev_tot_cf"), ("lev_irr", "lev_tot_cf")):
            result = reg.cell("val", result_id)
            cash_row = reg.row("val", cash_id)
            keys = [(sheet, f"{q_col(q)}{cash_row}") for q in range(1, 41)]
            formulas = {key: value for key, value in self.formulas.items() if key not in keys}
            evaluate = compile_workbook(formulas, self.valid_sheets)
            status = reg.cell("val", f"{result_id}_status")
            for cash, expected, expected_status in (
                ((-100, 90), 0.9**4 - 1, "Verified"),
                ((-100, 100), 0.0, "Verified"),
                ((0, 0), "N/A", "No cash flows"),
                ((-100, -100), "N/A", "No IRR root"),
                ((-100, 210, -108), "N/A", "Multiple IRR roots"),
                ((-100, 200, -99), "N/A", "Multiple IRR roots"),
                ((-100, 200, -99.99999999), "N/A", "Multiple IRR roots"),
                ((-100, 1.1), 0.011**4 - 1, "Verified"),
                ((-100, 0.9), "N/A", "IRR outside supported range"),
                ((-100, 220, -121), "N/A", "IRR roots unresolved"),
            ):
                with self.subTest(result=result_id, cash=cash):
                    literals = self.literals | dict(zip(keys, [*cash, *([0] * (40 - len(cash)))], strict=True))
                    with patch("excel_eval.npf.irr", return_value=-0.0026):
                        values = evaluate.evaluate(literals)
                    value = values[(sheet, result.coord)]
                    self.assertEqual(values[(sheet, status.coord)], expected_status)
                    if isinstance(expected, str):
                        self.assertEqual(value, expected)
                    else:
                        self.assertAlmostEqual(value, expected, places=10)

        headline = compile_workbook({("Summary", "B3"): self.formulas[("Summary", "B3")]}, self.valid_sheets)
        project_irr = reg.cell("summary", "unlev_irr")
        equity_irr = reg.cell("summary", "lev_irr")
        shown = headline.evaluate(
            {
                ("Inputs", "K4"): True,
                ("Inputs", "K5"): True,
                ("Inputs", "K151"): True,
                ("Inputs", "K162"): True,
                (project_irr.sheet, project_irr.coord): 0.0,
                (equity_irr.sheet, equity_irr.coord): "N/A",
            }
        )
        self.assertIn("N/A Equity IRR (0.0% Project)", shown[("Summary", "B3")])

    def test_reference_irr_recovers_from_an_exception_and_respects_the_search_range(self) -> None:
        """A failed polynomial solver still gives a verified bounded answer."""
        with patch("irr_policy.npf.irr", side_effect=ValueError("No iterative result")):
            rate = annualized_irr((-100, 130))
            self.assertIsNotNone(rate)
            assert rate is not None
            self.assertAlmostEqual(rate, 1.3**4 - 1, places=10)
            self.assertIsNone(annualized_irr((-1e200, 1e-200)))
            self.assertIsNone(annualized_irr((0, 0)))
            self.assertIsNone(annualized_irr((-100, 200, -99)))

    def test_short_contract_and_low_price_irr_survive_an_invalid_engine_claim(self) -> None:
        """Recreate the native divergence and compare both model implementations."""
        short = dict(
            phase1_mw=25,
            phase1_rfs_q=2,
            phase2_mw=0,
            phase2_rfs_q=2,
            phase3_mw=0,
            phase3_rfs_q=2,
            enable_yr6_refresh=0,
            contract_term_qtrs=1,
        )
        reg = self.ref["reg"]
        assert isinstance(reg, WorkbookRegistry)

        def valuation(key: str) -> tuple[str, str]:
            """Resolve the displayed result independently of its position."""
            cell = reg.cell("val", key)
            return cell.sheet, cell.coord

        # Independently solved positive discount-factor roots on valid contracts.
        expected = (
            (short, 0.05, -0.022957257748037696, -0.04635960384337168),
            ({"commit_rate_override_hr": 0.10}, 0, -0.3531534973084558, "N/A"),
        )
        for overrides, advance, project, sponsor in expected:
            with self.subTest(inputs=overrides):
                rows = self.ref["assump"]
                edits = {("Inputs", f"E{rows[key + '_row']}"): value for key, value in overrides.items()}
                unsupported = self.compiled.evaluate(self.literals | edits)
                self.assertGreater(run_model(overrides, 1)["advance_excess_m"], 0)
                for key in ("unlev_irr", "unlev_npv", "lev_irr", "lev_npv"):
                    self.assertEqual(unsupported[valuation(key)], "N/A")
                edits["Inputs", f"E{rows['customer_prepay_pct_row']}"] = advance
                with patch("excel_eval.npf.irr", return_value=-0.0026):
                    vals = self.compiled.evaluate(self.literals | edits)
                    reference = run_model(overrides | {"customer_prepay_pct": advance}, 1)
                self.assertAlmostEqual(reference["unlev_irr"], project, places=9)
                self.assertAlmostEqual(vals[valuation("unlev_irr")], project, places=9)
                if isinstance(sponsor, str):
                    self.assertIsNone(reference["lev_irr"])
                    self.assertEqual(vals[valuation("lev_irr")], sponsor)
                else:
                    self.assertAlmostEqual(reference["lev_irr"], sponsor, places=9)
                    self.assertAlmostEqual(vals[valuation("lev_irr")], sponsor, places=9)
                    self.assertAlmostEqual(vals[valuation("lev_npv")], -616.6892243075333, places=9)
                    self.assertAlmostEqual(vals[valuation("lev_moic")], 0.7083964172686019, places=9)

    def test_page4_signature_has_its_own_wrapped_print_row(self) -> None:
        """Keep the full signature and the verdict visible within the existing print area."""
        summary = self.wb["Summary"]
        merges = {str(area) for area in summary.merged_cells.ranges}
        self.assertIn("B147:I147", merges)
        self.assertIn("B148:I148", merges)
        reg = self.ref["reg"]
        assert isinstance(reg, WorkbookRegistry)
        signature = reg.cell("checks", "context_sig")
        self.assertEqual(
            self.base_vals[("Summary", "B147")],
            f"Scenario context: {self.base_vals[(signature.sheet, signature.coord)]}",
        )
        self.assertIn("Model integrity: PASS", self.base_vals[("Summary", "B148")])
        self.assertNotIn("ModelContracts/v2", self.base_vals[("Summary", "B148")])
        self.assertTrue(summary["B147"].alignment.wrap_text)
        self.assertTrue(summary["B148"].alignment.wrap_text)
        self.assertEqual(summary.row_dimensions[147].height, 22)
        self.assertEqual(summary.row_dimensions[148].height, 22)

    def test_summary_preserves_independent_warning_and_adjustment_states(self) -> None:
        """Workbook report pages show every applicable warning without changing the checks."""
        reg = self.ref["reg"]
        assert isinstance(reg, WorkbookRegistry)
        deal = reg.cell("inputs", "active_deal_id").coord
        stress = reg.cell("inputs", "scenario_id").coord
        price = f"G{reg.cell('inputs', 'scen_price_mult').row}"
        floor = f"E{reg.cell('inputs', 'propco_min_dscr_cov').row}"
        target = f"E{reg.cell('inputs', 'propco_min_debt_yield').row}"
        downside = {stress: 3, price: 0.40}
        cases = (
            ("base", {}, "PASS", "PASS", "PASS", ("Model integrity: PASS",)),
            ("dscr", downside, "REVIEW", "PASS", "REVIEW — COVENANT WARNING", ("0.97x vs 1.25x",)),
            (
                "advisory",
                {**downside, floor: 0.90, target: 0.50},
                "PASS",
                "REVIEW",
                "PASS",
                ("0.97x vs 0.90x", "41.31% vs 50.00%"),
            ),
            (
                "both",
                {**downside, target: 0.50},
                "REVIEW",
                "REVIEW",
                "REVIEW — COVENANT WARNING",
                ("0.97x vs 1.25x", "41.31% vs 50.00%"),
            ),
            (
                "equal when rounded",
                {**downside, floor: 0.97, target: 0.41308},
                "REVIEW",
                "REVIEW",
                "REVIEW — COVENANT WARNING",
                ("0.97x vs 0.97x, rounded", "41.31% vs 41.31%, rounded"),
            ),
            ("engineering", {deal: 5}, "PASS", "PASS", "PASS", ("AUTO-RETROFIT", "SLAB-UPGRADED")),
            ("invalid paste", {target: 0.501}, "PASS", "PASS", "AUDIT FAIL", ("Model integrity: AUDIT FAIL",)),
            (
                "excess advance",
                {**downside, price: 0.05},
                "REVIEW",
                "REVIEW",
                "AUDIT FAIL",
                ("Model integrity: AUDIT FAIL",),
            ),
            (
                "no IRR",
                {
                    **downside,
                    price: 0.05,
                    **{f"{col}{reg.cell('inputs', 'customer_prepay_pct').row}": 0 for col in "EFGHI"},
                },
                "REVIEW",
                "REVIEW",
                "REVIEW — COVENANT WARNING",
                (),
            ),
        )
        check_cells = [reg.cell("checks", key) for key in ("chk_10_status", "debt_yield_status", "master_status")]
        for case, inputs, dscr, advisory, master, text in cases:
            with self.subTest(case=case):
                values = self.compiled.evaluate({**self.literals, **{("Inputs", c): v for c, v in inputs.items()}})
                self.assertEqual([values[(cell.sheet, cell.coord)] for cell in check_cells], [dscr, advisory, master])
                for address in ("B5", "B75", "B148"):
                    banner = values[("Summary", address)]
                    # The raw covenant tests remain visible on Checks. Invalid deal inputs block the report.
                    shown = ("N/A", "N/A") if case == "invalid paste" else (dscr, advisory)
                    for expected in (f"DSCR: {shown[0]}", f"Debt yield advisory: {shown[1]}", *text):
                        self.assertIn(expected, banner)
                    self.assertNotIn("ALL 11", banner)
                self.assertIn(f"Debt yield advisory: {advisory}", values[("Appendix", "B5")])

        no_debt_inputs = {
            ("Inputs", f"E{reg.cell('inputs', key).row}"): 0 for key in ("propco_max_ltc", "ddtl_advance_rate")
        }
        no_debt = self.compiled.evaluate({**self.literals, **no_debt_inputs})
        self.assertEqual(no_debt[(check_cells[2].sheet, check_cells[2].coord)], "PASS")
        for address in ("B5", "B75", "B148"):
            self.assertIn("DSCR: N/A (no material debt service)", no_debt[("Summary", address)])
            self.assertIn("Debt yield advisory: N/A (no material debt balance)", no_debt[("Summary", address)])

        for row in (5, 75, 148):
            rules = self.wb["Summary"].conditional_formatting[f"B{row}:I{row}"]
            self.assertIn("AUDIT FAIL", rules[0].formula[0])
            self.assertIn(": REVIEW", rules[1].formula[0])
            self.assertEqual(rules[0].dxf.fill.bgColor.rgb, "FFFAE7E3")
            self.assertEqual(rules[1].dxf.fill.bgColor.rgb, "FFFFF3CD")
        checks = self.wb["Checks"]
        self.assertIsNone(checks["D17"].fill.patternType)
        advisory_rule = checks.conditional_formatting["D6:D18"][1]
        self.assertIn("REVIEW", advisory_rule.formula[0])
        self.assertEqual(advisory_rule.dxf.fill.bgColor.rgb, "FFFFF3CD")

    def test_summary_navigation_labels_resolve_to_their_own_targets(self) -> None:
        """Validate the final workbook, including the layout pass after the sheet builder."""
        self.assertEqual(self.wb["Summary"]["K2"].value, "On this sheet")
        links = {cell.value: cell.hyperlink.location for cell in self.wb["Summary"]["K"] if cell.hyperlink is not None}
        self.assertEqual(
            links,
            {
                "Edit deal inputs": "'Inputs'!C4",
                "Page 1 · Financial summary": "'Summary'!B2",
                "Page 2 · Unit economics": "'Summary'!B37",
                "Page 3 · Capital and covenants": "'Summary'!B73",
                "Page 4 · Key assumptions": "'Summary'!B109",
                "Open Unit Economics": "'Unit Economics'!A1",
                "Open Pre-NTP & Queue Security": "'Pre-NTP & Queue Security'!A1",
                "Open Corporate Roll-Up": "'Corporate Roll-Up'!A1",
                "Open Sensitivities": "'Sensitivities'!A1",
                "Open Appendix": "'Appendix'!B3",
                "Open Checks": "'Checks'!A1",
                "Compare with a reference case": "'Sensitivities'!A65",
                "Peak debt and lender evidence": "'Debt & Preferred'!A41",
                "Peak collateral and year-end": "'Pre-NTP & Queue Security'!A53",
                "Sponsor cash-flow bridge": "'Valuation & Returns'!A141",
                "Phase handoff": "'Capacity & Power'!A43",
                "Base and Downside": "'Sensitivities'!A90",
                "Annual operating results": "'Three Statements'!A" + str(self.ref["fin"]["rev"]),
                "Sponsor cash flows": "'Valuation & Returns'!A" + str(self.ref["val"]["lev_tot_cf"]),
                "All nine chart cost components": "'Unit Economics'!A5",
                "Active billing basis and price": "'Unit Economics'!E18",
                "Page 1 · Decision": "'Summary'!B2",
                "Page 3 · Funding": "'Summary'!B73",
                "Page 4 · Assumptions": "'Summary'!B109",
            },
        )
        for rows in ((37, 38, 39, 41), (73, 74, 75, 77), (109, 110, 111, 112)):
            self.assertEqual(
                [self.wb["Summary"][f"K{row}"].hyperlink.location for row in rows],
                ["'Summary'!B2", "'Summary'!B37", "'Summary'!B73", "'Summary'!B109"],
            )
        for address in ("K18", "K19"):
            self.assertIn("Print", self.wb["Summary"][address].value)
            self.assertIsNone(self.wb["Summary"][address].hyperlink)

    def test_long_check_labels_fit_without_widening_the_frozen_columns(self) -> None:
        """Keep the complete audit labels readable beside their values and status."""
        checks = self.wb["Checks"]
        self.assertEqual(checks.freeze_panes, "C6")
        self.assertEqual(checks.column_dimensions["B"].width, 40)
        for row, code in ((7, "CHK-02"), (9, "CHK-04"), (10, "CHK-05"), (27, "CHK-13")):
            with self.subTest(code=code):
                label = checks[f"B{row}"]
                self.assertEqual(checks[f"A{row}"].value, code)
                self.assertTrue(label.alignment.wrap_text)
                self.assertFalse(label.alignment.shrink_to_fit)
                self.assertGreaterEqual(checks.row_dimensions[row].height, 30)
        self.assertEqual(checks.row_dimensions[8].height, 20)
        for row in (13, 18):
            with self.subTest(status_row=row):
                status = checks[f"D{row}"]
                self.assertEqual(status.alignment.horizontal, "center")
                self.assertTrue(status.alignment.wrap_text)
                self.assertGreaterEqual(checks.row_dimensions[row].height, 30)

    def test_summary_rates_and_review_routes_agree_for_custom_leased_case(self) -> None:
        """Keep the committed price readable at the same precision on every report page."""
        summary = self.wb["Summary"]
        self.assertEqual(summary["B1"].value, "Open reviews")
        self.assertEqual(summary["B1"].hyperlink.location, "'Checks'!A20")
        air_row = next(cell.row for cell in self.wb["Checks"]["A"] if cell.value == "ADV-02")
        self.assertEqual(summary["B6"].hyperlink.location, f"'Checks'!B{air_row}")
        self.assertIn(self.wb["Checks"]["A3"].hyperlink.location, ("Summary!B1", "'Summary'!B1"))
        self.assertEqual(summary["B24"].font.underline, "single")
        for override, expected in ((6.10, "$5.185"), (6.01, "$5.109")):
            with self.subTest(override=override):
                values = self.compiled.evaluate(
                    {**self.literals, ("Inputs", "C4"): 2, ("Inputs", "C5"): 3, ("Inputs", "F51"): override}
                )
                self.assertEqual(values[("Summary", "B6")], "Air review: Get emissions data from the site host.")
                self.assertIn("confirm rack and floor limits", values["Summary", "F6"])
                self.assertEqual(summary["F6"].hyperlink.location, "'Checks'!D14")
                self.assertIn("before rounding", values["Summary", "B24"])
                for address in ("B3", "B38"):
                    self.assertIn(expected, values[("Summary", address)])
                self.assertEqual(values[("Summary", "I124")], f"{expected} / {expected}")
                for s, addresses in (
                    ("Summary", ("E11", "E46")),
                    ("Unit Economics", ("I23", "N6", "N14")),
                ):
                    for address in addresses:
                        value = values[(s, address)]
                        self.assertAlmostEqual(value, override * 0.85)
                        self.assertEqual(format_cell_display(value, self.wb[s][address].number_format), expected)

    def test_summary_case_labels_and_report_sources_follow_active_inputs(self) -> None:
        """Both renderers can use one data block without changing model calculations."""
        token = self.compiled.evaluate({**self.literals, ("Inputs", "C4"): 3, ("Inputs", "C5"): 3})
        for row in (2, 37, 73, 109):
            context = token[("Summary", f"B{row}")]
            self.assertIn("Rubin", context)
            self.assertIn("Downside Case", context)
        for headline, detail in ((10, 45), (11, 46)):
            self.assertEqual(token[("Summary", f"D{headline}")], "$/1M Tok")
            self.assertEqual(token[("Summary", f"E{headline}")], token[("Summary", f"E{detail}")])
        self.assertEqual(token[("Summary", "F48")], "Burdened Compute Gross Profit")
        self.assertEqual(token["Summary", "B52"], "Rubin")
        self.assertEqual(token["Summary", "G54"], token["Summary", "H42"])
        self.assertEqual(token["Summary", "G55"], token["Summary", "E13"])
        self.assertEqual(self.wb["Summary"]["B18"].hyperlink.location, "'Sensitivities'!A96")
        self.assertEqual(self.wb["Summary"]["B23"].hyperlink.location, "'Sensitivities'!A120")
        cash = self.compiled.evaluate({**self.literals, ("Inputs", "E93"): 0, ("Inputs", "E102"): 0})
        for row in (88, 89, 91):
            self.assertTrue(all(cash[("Summary", f"{col}{row}")] == "N/A" for col in "EFGHI"))
        for idx, col in enumerate("NOPQRSTUVW", 2027):
            self.assertEqual(cash[("Summary", f"{col}16")], f"FY{idx}E*")
            self.assertEqual(cash[("Summary", f"{col}17")], "")
        summary = self.wb["Summary"]
        for row in (114, 116, 117, 118, 119, 127, 134, 137, 139, 140, 146):
            self.assertGreaterEqual(summary.row_dimensions[row].height, 22)
            self.assertTrue(summary[f"E{row}"].alignment.wrap_text)
            self.assertTrue(summary[f"I{row}"].alignment.wrap_text)
        raised = self.compiled.evaluate({**self.literals, ("Inputs", "E96"): 1.70})
        self.assertTrue(all(raised[("Summary", f"{col}18")] == 1.70 for col in "NOPQRSTUVW"))

    def test_summary_charts_share_print_data_and_use_a_single_axis(self) -> None:
        """Verify native chart values, categories and the floor point to the shared report data."""
        regressions = (
            ("Annual revenue and adjusted EBITDA ($M)", 4, "W", 2),
            ("Reference accelerator costs and committed rates ($/chip-hour)", 9, "V", 4),
            ("Annual DSCR diagnostics and covenant floor (x)", 16, "W", 2),
        )
        ws = self.wb["Summary"]
        for chart, (title, row, final_col, count) in zip(ws._charts, regressions, strict=True):
            with self.subTest(title=title):
                self.assertEqual("".join(run.t for p in chart.title.tx.rich.p for run in p.r), title)
                self.assertEqual(len({layer.y_axis.axId for layer in chart._charts}), 1)
                series = [entry for layer in chart._charts for entry in layer.series]
                self.assertEqual(len(series), count)
                for idx, entry in enumerate(series, start=row + 1):
                    self.assertEqual(entry.cat.strRef.f, f"'Summary'!$N${row}:${final_col}${row}")
                    self.assertEqual(entry.val.numRef.f, f"'Summary'!$N${idx}:${final_col}${idx}")
                    self.assertEqual(entry.title.v, ws.cell(idx, 13).value)
        reg = self.ref["reg"]
        assert isinstance(reg, WorkbookRegistry)
        vals = self.base_vals
        floor = reg.cell("inputs", "propco_min_dscr_cov")
        self.assertEqual(vals[("Summary", "N18")], vals[(floor.sheet, floor.coord)])
        self.assertEqual(vals[("Summary", "W18")], vals[(floor.sheet, floor.coord)])
        self.assertNotIn("GB300 lowers", vals[("Summary", "B58")])

    def test_page4_decisions_record_covers_all_inputs_with_live_formulas(self) -> None:
        ws_sum = self.wb["Summary"]
        sum_meta: dict[str, object] = self.ref["summary"]  # type: ignore[assignment]
        self.assertEqual(sum_meta["p4_first_row"], 109)
        self.assertEqual(sum_meta["p4_last_row"], 151)

        data_rows = [*range(113, 123), *range(124, 135), *range(136, 147)]
        self.assertEqual(len(data_rows), 32)

        referenced_input_coords: set[str] = set()
        inp_ref_re = re.compile(r"'Inputs'!\$?([CK])\$?(\d+)")

        for rr in data_rows:
            self.assertTrue(ws_sum[f"B{rr}"].value, f"Missing left label at Summary!B{rr}")
            self.assertTrue(ws_sum[f"F{rr}"].value, f"Missing right label at Summary!F{rr}")
            for vcol in ("E", "I"):
                f_str = ws_sum[f"{vcol}{rr}"].value
                self.assertIsInstance(f_str, str, f"Expected formula at Summary!{vcol}{rr}")
                self.assertTrue(str(f_str).startswith("="), f"Expected '=' formula at Summary!{vcol}{rr}")
                for m in inp_ref_re.finditer(str(f_str)):
                    referenced_input_coords.add(f"${m.group(1)}${m.group(2)}")

        # The unstressed override appears in the live label beside the effective rates.
        referenced_input_coords.update(f"${m.group(1)}${m.group(2)}" for m in inp_ref_re.finditer(ws_sum["F124"].value))

        # The additional decisions read from live inputs in the printable report.
        audit_rows = {
            149: "Expiring host lease renewal off  •  $0.0M renewal  •  $0.0M exit GPU replacement  •  $0.0M closure",
            150: (
                "Integrated property loan sizing  •  Standalone inputs $0.0/kW-mo rent  •  "
                "$0.00M/MW-yr owner cost  •  $0.00M/MW-yr tax and capex reserve"
            ),
            151: "Original GPU bonus eligibility 100%  •  Replacement GPU eligibility 100% at 60% bonus rate",
        }
        merges = {str(rng) for rng in ws_sum.merged_cells.ranges}
        for rr, expected in audit_rows.items():
            coord = f"B{rr}"
            self.assertIn(f"{coord}:I{rr}", merges)
            formula = str(ws_sum[coord].value)
            self.assertTrue(formula.startswith("="))
            self.assertEqual(self.base_vals[("Summary", coord)], expected)
            referenced_input_coords.update(f"${m.group(1)}${m.group(2)}" for m in inp_ref_re.finditer(formula))

        # Sign-off row 148 must also be a live formula referencing Checks
        self.assertTrue(str(ws_sum["B148"].value).startswith("="))
        self.assertIn("'Checks'!", str(ws_sum["B148"].value))

        # Every active deal input & calculated row on the real Inputs sheet must be referenced on Page 4
        a_map: dict[str, object] = self.ref["assump"]  # type: ignore[assignment]
        for k, v in a_map.items():
            if k.endswith("_row") or k == "deal_header_row":
                continue
            coord_part = str(v).split("!")[-1]
            self.assertIn(coord_part, referenced_input_coords, f"Input {k} ({v}) missing from Summary Page 4!")

        ws_inp = self.wb["Inputs"]
        editable_input_rows: set[int] = set()
        # Only economic inputs print. Identify private source records from the generated validation inventory.
        private_rows = {
            row
            for dv in ws_inp.data_validations.dataValidation
            if dv.allow_blank
            for part in dv.sqref.ranges
            for row in range(part.min_row, part.max_row + 1)
        }
        self.assertIn(178, private_rows)
        self.assertIn("$C$176", ws_sum["B110"].value)
        marker = "Private document number 1234"
        private_fields = {
            ("Inputs", cell.coordinate): marker
            for dv in ws_inp.data_validations.dataValidation
            if dv.type == "textLength" and dv.allow_blank
            for part in dv.sqref.ranges
            for row in ws_inp.iter_rows(
                min_row=part.min_row, max_row=part.max_row, min_col=part.min_col, max_col=part.max_col
            )
            for cell in row
        }
        self.assertIn(("Inputs", "E178"), private_fields)
        self.assertIn(("Inputs", "G182"), private_fields)
        edited = self.compiled.evaluate(self.literals | private_fields)
        ref_pattern = re.compile(r"(?:'Inputs'|Inputs)!\$?[A-Z]+\$?(\d+)(?::\$?[A-Z]+\$?(\d+))?", re.I)
        for row in ws_sum.iter_rows(min_row=2, max_row=151, min_col=2, max_col=9):
            for cell in row:
                self.assertNotIn(marker, str(edited.get(("Summary", cell.coordinate))), cell.coordinate)
                if cell.data_type == "f":
                    for start, end in ref_pattern.findall(cell.value):
                        self.assertLess(max(int(start), int(end or start)), min(private_rows), cell.coordinate)
        for rr in range(4, ws_inp.max_row + 1):
            if rr in private_rows:
                self.assertNotIn(f"$C${rr}", referenced_input_coords)
                continue
            if rr == 6:
                continue
            has_unlocked = any(ws_inp.cell(rr, cc).protection.locked is False for cc in range(3, 10))
            if has_unlocked:
                editable_input_rows.add(rr)
        self.assertGreaterEqual(len(editable_input_rows), 88)
        for rr in sorted(editable_input_rows):
            self.assertIn(
                f"$C${rr}",
                referenced_input_coords,
                f"Editable Inputs row {rr} ({ws_inp.cell(rr, 1).value!r}) missing from Summary Page 4!",
            )

    def test_all_5_deals_and_4_stresses_pass_checks_and_mode4_switches_kpis(self) -> None:
        checks_meta: dict[str, object] = self.ref["checks"]  # type: ignore[assignment]
        sum_meta: dict[str, object] = self.ref["summary"]  # type: ignore[assignment]
        master_c = str(checks_meta["master_status"])
        fail_c = str(checks_meta["fail_count"])
        retro_c = str(checks_meta["retrofit_status_cell"])
        slab_c = str(checks_meta["slab_status_cell"])
        tot_src_c = str(sum_meta["tot_sources_cell"])
        tot_use_c = str(sum_meta["tot_uses_cell"])

        for deal_id in (1, 2, 3, 4, 5):
            for scen_id in (1, 2, 3, 4):
                mut = dict(self.literals)
                mut[("Inputs", "C4")] = deal_id
                mut[("Inputs", "C5")] = scen_id
                vals = self.compiled.evaluate(mut)

                self.assertEqual(vals[("Checks", fail_c)], 0.0, f"Unexpected fail on Deal {deal_id} Scen {scen_id}")
                self.assertEqual(
                    vals[("Checks", master_c)],
                    "PASS",
                    f"Expected PASS on Deal {deal_id} Scen {scen_id}",
                )
                self.assertAlmostEqual(
                    float(vals[("Summary", tot_src_c)]),
                    float(vals[("Summary", tot_use_c)]),
                    places=6,
                )

                if deal_id == 2 and scen_id == 1:
                    # Mode 2 Leased-Colo gates PropCo facility build inputs to N/A while activating Colo Rent
                    self.assertEqual(vals[("Summary", "E124")], "N/A")
                    self.assertAlmostEqual(float(vals[("Summary", "I130")]), 165.0, places=4)

                if deal_id == 3 and scen_id == 1:
                    # Mode 3 Token Factory gates bare-metal committed take-or-pay terms to N/A and shows Token unit margin on Page 2
                    self.assertEqual(vals[("Summary", "I125")], "N/A")
                    self.assertEqual(vals[("Summary", "I127")], "N/A")
                    self.assertEqual(vals[("Summary", "B45")], "All-in serving cost")
                    self.assertEqual(vals[("Summary", "B46")], "Realized API price")
                    self.assertEqual(vals[("Summary", "B47")], "Unit contribution / unit price")
                    self.assertEqual(vals[("Summary", "D45")], "$/1M Tok")
                    self.assertEqual(vals[("Summary", "D46")], "$/1M Tok")
                    self.assertAlmostEqual(
                        float(vals[("Summary", "E45")]), float(vals[("Unit Economics", "C30")]), places=9
                    )
                    self.assertAlmostEqual(
                        float(vals[("Summary", "E46")]), float(vals[("Unit Economics", "C31")]), places=9
                    )
                    self.assertAlmostEqual(
                        float(vals[("Summary", "E47")]), float(vals[("Unit Economics", "C32")]), places=9
                    )

                if deal_id == 4 and scen_id == 1:
                    # Mode 4 Pure PropCo Landlord foregrounds NNN Lease Rate & Yield on Cost, and gates GPU TCO & OpCo columns to N/A
                    self.assertEqual(vals[("Summary", "B10")], "Base PropCo NNN Lease Rate")
                    self.assertEqual(vals[("Summary", "D10")], "$/kW-mo")
                    self.assertEqual(vals[("Summary", "B12")], "Stabilized Year-3 NOI Yield on Cost")
                    self.assertEqual(vals[("Summary", "F48")], "Property Gross Profit")
                    self.assertEqual(vals[("Summary", "I48")], vals[("Summary", "I46")])
                    self.assertGreater(vals[("Summary", "E45")], 0)
                    self.assertIn(vals[("Summary", "E46")], ("On", "Off"))
                    self.assertEqual(vals[("Summary", "E47")], vals[("Summary", "E12")])
                    for col in "FGHI":
                        self.assertEqual(vals["Summary", f"{col}52"], "N/A")
                        for row in range(54, 58):
                            self.assertIsInstance(vals["Summary", f"{col}{row}"], (int, float))
                    self.assertEqual(vals[("Summary", "E119")], "N/A")  # GPU useful life gated to N/A in Mode 4

                if deal_id == 5 and scen_id == 1:
                    # Deal 5 Air Retrofit triggers AUTO-RETROFIT & SLAB-UPGRADED while keeping master_status PASS
                    self.assertEqual(vals[("Checks", retro_c)], "AUTO-RETROFIT")
                    self.assertEqual(vals[("Checks", slab_c)], "SLAB-UPGRADED")
                    self.assertIn("AUTO-RETROFIT", str(vals[("Summary", "B5")]))
                    self.assertIn("SLAB-UPGRADED", str(vals[("Summary", "B5")]))

    def test_covenant_warning_paste_guard_and_expired_contract_checks(self) -> None:
        a_map: dict[str, object] = self.ref["assump"]  # type: ignore[assignment]
        checks_meta: dict[str, object] = self.ref["checks"]  # type: ignore[assignment]
        master_c = str(checks_meta["master_status"])
        fail_c = str(checks_meta["fail_count"])

        # 1. Covenant warning when min DSCR target exceeds stabilized DSCR with 0 accounting fails
        dscr_target_r = int(a_map["propco_min_dscr_cov_row"])  # type: ignore[arg-type]
        mut_cov = dict(self.literals)
        mut_cov[("Inputs", f"E{dscr_target_r}")] = 99.0
        vals_cov = self.compiled.evaluate(mut_cov)
        self.assertEqual(vals_cov[("Checks", fail_c)], 0.0)
        self.assertEqual(vals_cov[("Checks", "D15")], "REVIEW")
        self.assertEqual(vals_cov[("Checks", master_c)], "REVIEW — COVENANT WARNING")
        self.assertIn("DSCR: REVIEW", str(vals_cov[("Summary", "B5")]))

        # 2. Input paste guard (CHK-11) triggers AUDIT FAIL when invalid integer pasted
        mode_r = int(a_map["operating_mode_row"])  # type: ignore[arg-type]
        mut_bad = dict(self.literals)
        mut_bad[("Inputs", f"E{mode_r}")] = 9
        vals_bad = self.compiled.evaluate(mut_bad)
        self.assertEqual(vals_bad[("Checks", "D16")], "FAIL")
        self.assertGreaterEqual(float(vals_bad[("Checks", fail_c)]), 1.0)
        self.assertEqual(vals_bad[("Checks", master_c)], "AUDIT FAIL")
        self.assertIn("AUDIT FAIL", str(vals_bad[("Summary", "B5")]))

        # 3. Post-expiry checks use the single active Q2 phase and ignore the unused Q32 dates.
        ct_r = int(a_map["contract_term_qtrs_row"])  # type: ignore[arg-type]
        ref_r = int(a_map["enable_yr6_refresh_row"])  # type: ignore[arg-type]
        mut_exp = dict(self.literals)
        mut_exp[("Inputs", f"E{ct_r}")] = 20
        mut_exp[("Inputs", f"E{ref_r}")] = 0
        for phase, mw, date in ((1, 25, 2), (2, 0, 32), (3, 0, 32)):
            mut_exp[("Inputs", f"E{a_map[f'phase{phase}_mw_row']}")] = mw
            mut_exp[("Inputs", f"E{a_map[f'phase{phase}_rfs_q_row']}")] = date
        vals_exp = self.compiled.evaluate(mut_exp)
        self.assertEqual(vals_exp[("Checks", "D9")], "PASS")
        self.assertEqual(vals_exp[("Checks", "D10")], "PASS")

        mut_zombie_f = dict(self.formulas)
        rv_map: dict[str, int] = self.ref["rev"]  # type: ignore[assignment]
        fin_map: dict[str, int] = self.ref["fin"]  # type: ignore[assignment]
        # Hold both roll-forwards in balance while leaving a residual beyond the contract term.
        for closing, inflow in (("def_end", "prepay_in"), ("rpo_end", "rpo_book")):
            mut_zombie_f[("Revenue & RPO", f"{q_col(40)}{rv_map[closing]}")] = "=1"
            key = ("Revenue & RPO", f"D{rv_map[inflow]}")
            mut_zombie_f[key] += "+1"
        vals_zomb, _ = evaluate_workbook_dict(mut_exp, mut_zombie_f, self.valid_sheets)
        self.assertEqual(vals_zomb[("Checks", "D9")], "FAIL")
        self.assertEqual(vals_zomb[("Checks", "D10")], "FAIL")
        self.assertEqual(vals_zomb[("Checks", master_c)], "AUDIT FAIL")

        # 4. Independent 40-qtr cash conservation (CHK-02) catches simultaneous CFS+BS Q40 cash drift
        mut_cash_f = dict(self.formulas)
        orig_bs_cash = str(mut_cash_f[("Three Statements", f"{q_col(40)}{fin_map['bs_cash']}")])
        mut_cash_f[("Three Statements", f"{q_col(40)}{fin_map['bs_cash']}")] = f"{orig_bs_cash}+5"
        vals_cash, _ = evaluate_workbook_dict(self.literals, mut_cash_f, self.valid_sheets)
        self.assertEqual(vals_cash[("Checks", "D7")], "FAIL")
        self.assertEqual(vals_cash[("Checks", master_c)], "AUDIT FAIL")

    def test_ddtl_spread_does_not_reprice_property_interest(self) -> None:
        """Keep the spread sensitivity flat when the only financed assets are property assets."""
        debt_row = self.ref["debt"]["prop_draw"]
        spread_row = self.ref["sensitivities"]["m3_start_r"] + 1
        sheet = "Sensitivities"
        no_gpu_debt = self.literals | {("Inputs", f"E{self.ref['assump']['ddtl_advance_rate_row']}"): 0}
        result = self.compiled.evaluate(no_gpu_debt)
        self.assertGreater(float(result[("Debt & Preferred", f"D{debt_row}")]), 0.0)
        self.assertGreater(float(result[("Unit Economics", "C21")]), 0.0)
        self.assertAlmostEqual(
            float(result[(sheet, f"C{spread_row}")]), float(result[(sheet, f"G{spread_row}")]), places=12
        )

        funded = self.compiled.evaluate(self.literals)
        self.assertGreater(float(funded[(sheet, f"C{spread_row}")]), float(funded[(sheet, f"G{spread_row}")]))

    def test_benchmark_property_debt_is_sized_from_each_sku(self) -> None:
        """Changing the selected chip must leave a competing SKU's underwriting intact."""
        a_map = self.ref["assump"]
        sku_key = ("Inputs", f"E{a_map['primary_chip_id_row']}")
        dscr_key = ("Inputs", f"E{a_map['propco_min_dscr_cov_row']}")
        constrained = self.literals | {dscr_key: 1.7}
        reference = self.compiled.evaluate(constrained)
        h200 = self.compiled.evaluate(constrained | {sku_key: 1})
        gb300 = self.compiled.evaluate(constrained | {sku_key: 4})
        specs = "Chip & Cooling Specs"
        sheet = "Unit Economics"
        property_ltc = f"C{self.ref['specs']['eff_propco_ltc_r']}"
        self.assertNotAlmostEqual(float(h200[(specs, property_ltc)]), float(gb300[(specs, property_ltc)]))
        self.assertAlmostEqual(float(reference[(sheet, "X6")]), float(h200[(specs, property_ltc)]))
        self.assertAlmostEqual(float(reference[(sheet, "X9")]), float(gb300[(specs, property_ltc)]))
        for cell in ("Q6", "Q9", "X6", "X9"):
            self.assertAlmostEqual(float(h200[(sheet, cell)]), float(gb300[(sheet, cell)]), places=12)

    def test_benchmark_interest_uses_scheduled_opening_balances(self) -> None:
        """Reconcile the normalized property and GPU balances with quarter-by-quarter principal."""
        values = self.compiled.evaluate(self.literals)
        timing = ((25, 3), (35, 5), (40, 8))
        property_balance = 0.0
        opening_balances = []
        for quarter in range(1, 41):
            opening_balances.append(property_balance)
            for capacity, rfs in timing:
                start = max(1, rfs - 4 + 1)
                if start <= quarter <= rfs:
                    property_balance += capacity / 100 / (rfs - start + 1)
            if quarter > 8:
                property_balance -= 1 / 80
        gpu_opening_balances = [max(0, 1 - slot / 16) for slot in range(20)]
        sheet = "Unit Economics"
        self.assertAlmostEqual(float(values[(sheet, "Y2")]), sum(opening_balances) / 40, places=12)
        self.assertAlmostEqual(float(values[(sheet, "Y3")]), sum(gpu_opening_balances) / 20, places=12)
        self.assertAlmostEqual(float(values[(sheet, "C18")]), float(run_model(deal_id=1)["active_tco_hr"]), places=9)

    def test_burdened_margin_includes_fixed_corporate_overhead(self) -> None:
        """Charge fixed R&D and SG&A in Matrix 3 while keeping Matrix 2 a site-cost screen."""
        a_map = self.ref["assump"]
        no_debt = self.literals | {
            ("Inputs", f"E{a_map['propco_max_ltc_row']}"): 0,
            ("Inputs", f"E{a_map['ddtl_advance_rate_row']}"): 0,
        }
        baseline = self.compiled.evaluate(no_debt)
        higher_overhead = dict(no_debt)
        for key, additional_quarterly_cost in (("rd_base_qtr_m", 7), ("sga_base_qtr_m", 13)):
            cell = ("Inputs", f"E{a_map[f'{key}_row']}")
            higher_overhead[cell] = float(baseline[("Inputs", f"C{a_map[f'{key}_row']}")]) + additional_quarterly_cost
        higher = self.compiled.evaluate(higher_overhead)
        m2 = ("Sensitivities", f"E{self.ref['sensitivities']['m2_start_r']}")
        m3 = ("Sensitivities", f"E{self.ref['sensitivities']['m3_start_r']}")
        billable_hours = float(baseline[("Unit Economics", "H9")]) * 8760 * (0.85 + (1 - 0.85) * 0.68)
        revenue = billable_hours * float(baseline[("Unit Economics", "C24")])
        self.assertAlmostEqual(float(baseline[m3]) - float(higher[m3]), 4 * 20_000_000 / revenue, places=10)
        self.assertEqual(baseline[m2], higher[m2])

    def test_cooling_screen_matches_recalculated_cost_with_constant_leverage(self) -> None:
        """Compare off-center cooling CapEx, D&A and interest with independently changed case inputs."""
        a_map = self.ref["assump"]
        sens = self.ref["sensitivities"]
        base = self.compiled.evaluate(self.literals)
        active_power = float(base[("Inputs", f"C{a_map['blended_base_mwh_row']}")])
        screening = self.compiled.evaluate(self.literals | {("Sensitivities", f"D{sens['m5_hdr_r']}"): active_power})
        ltc = ("Chip & Cooling Specs", f"C{self.ref['specs']['eff_propco_ltc_r']}")
        power_cases = (
            ("D", {}),
            ("F", {("Inputs", f"E{a_map[f'{source}_power_mwh_row']}"): 90 for source in ("grid", "btm")}),
        )
        for column, power_overrides in power_cases:
            for tier in (1, 2, 3):
                with self.subTest(tier=tier, column=column):
                    overrides = power_overrides | {("Inputs", f"E{a_map['cooling_tier_id_row']}"): tier}
                    rerun = self.compiled.evaluate(self.literals | overrides)
                    self.assertEqual(screening[ltc], rerun[ltc])
                    off_center = ("Sensitivities", f"{column}{sens['m5_start_r'] + tier - 1}")
                    self.assertAlmostEqual(
                        float(screening[off_center]), float(rerun[("Unit Economics", "C18")]), places=9
                    )

    def test_sensitivities_matrix_1_2_5_parity_with_unit_economics_across_deals_1_to_5(self) -> None:
        a_map: dict[str, object] = self.ref["assump"]  # type: ignore[assignment]
        s_map: dict[str, object] = self.ref["specs"]  # type: ignore[assignment]
        u_map: dict[str, object] = self.ref["unit"]  # type: ignore[assignment]
        pareto_start = int(u_map["pareto_start_r"])  # type: ignore[arg-type]
        eff_pue_r = int(s_map["eff_pue_r"])  # type: ignore[arg-type]
        bl_pwr_r = int(a_map["blended_base_mwh_row"])  # type: ignore[arg-type]

        for deal_id in (1, 2, 3, 4, 5):
            mut = dict(self.literals)
            mut[("Inputs", "C4")] = deal_id
            vals = self.compiled.evaluate(mut)
            py = run_model(deal_id=deal_id)

            if deal_id == 4:
                # Mode 4 Pure PropCo gates Matrices 1, 2, 3, and 5 to N/A
                for rr in range(6, 15):
                    for col in ("B", "C", "D", "E", "F"):
                        self.assertEqual(vals[("Sensitivities", f"{col}{rr}")], "N/A")
                for rr in range(18, 23):
                    for col in ("C", "D", "E", "F", "G"):
                        self.assertEqual(vals[("Sensitivities", f"{col}{rr}")], "N/A")
                for rr in range(26, 29):
                    for col in ("B", "C", "D", "E", "F", "G"):
                        self.assertEqual(vals[("Sensitivities", f"{col}{rr}")], "N/A")
                for rr in range(40, 44):
                    for col in ("C", "D", "E", "F", "G"):
                        self.assertEqual(vals[("Sensitivities", f"{col}{rr}")], "N/A")
                continue

            # Matrix 1 (C6:F14) matches Unit Economics!G37:J45 and model_data active_tco_mtok to 1e-8
            for idx in range(len(CHIP_CATALOG)):
                for wl_i in range(4):
                    s_col = get_column_letter(3 + wl_i)
                    p_col = get_column_letter(7 + wl_i)
                    s_val = float(vals[("Sensitivities", f"{s_col}{6 + idx}")])
                    u_val = float(vals[("Unit Economics", f"{p_col}{pareto_start + idx}")])
                    self.assertLess(abs(s_val - u_val), 1e-9)
            act_sku_idx = int(py["inp"]["primary_chip_id"]) - 1
            act_wl_idx = int(py["inp"]["workload_profile_id"]) - 1
            act_m1 = float(vals[("Sensitivities", f"{get_column_letter(3 + act_wl_idx)}{6 + act_sku_idx}")])
            self.assertLess(abs(act_m1 - float(py["active_tco_mtok"])), 1e-8)

            # Matrix 2 matches Unit Economics active unit/token margin to 1e-8 at active utilization & price
            if deal_id == 3:
                m2_grid = [float(vals[("Sensitivities", f"{c}{r}")]) for r in range(18, 23) for c in "CDEFG"]
                m3_grid = [float(vals[("Sensitivities", f"{c}{r}")]) for r in range(26, 29) for c in "CDEFG"]
                self.assertGreater(min(m2_grid), 0.50)
                self.assertGreater(min(m3_grid), 0.30)
                mut_m2 = dict(mut)
                mut_m2[("Sensitivities", "C17")] = float(py["inp"]["inference_fleet_util"])
                vals_m2 = self.compiled.evaluate(mut_m2)
                self.assertLess(
                    abs(float(vals_m2[("Sensitivities", "C20")]) - float(vals_m2[("Unit Economics", "C32")])),
                    1e-8,
                )
            else:
                spot_eff = min(0.98, max(0.25, float(py["inp"]["spot_base_util"])))
                u_act = min(
                    0.98, float(py["inp"]["committed_share"]) + (1.0 - float(py["inp"]["committed_share"])) * spot_eff
                )
                p_act = float(vals[("Unit Economics", "C24")])
                mut_m2 = dict(mut)
                mut_m2[("Sensitivities", "C17")] = u_act
                mut_m2[("Sensitivities", "A20")] = p_act
                vals_m2 = self.compiled.evaluate(mut_m2)
                self.assertLess(
                    abs(float(vals_m2[("Sensitivities", "C20")]) - float(vals_m2[("Unit Economics", "C26")])),
                    1e-8,
                )

            # Matrix 5 at active cooling tier & active power price matches Unit Economics!C18 to 1e-8
            ct_id = int(py["inp"]["cooling_tier_id"])
            bl_pwr = float(vals[("Inputs", f"C{bl_pwr_r}")])
            mut_m5 = dict(mut)
            mut_m5[("Sensitivities", "D39")] = bl_pwr
            vals_m5 = self.compiled.evaluate(mut_m5)
            self.assertLess(
                abs(float(vals_m5[("Sensitivities", f"D{39 + ct_id}")]) - float(vals_m5[("Unit Economics", "C18")])),
                1e-8,
            )

        # Exhaustive SKU x Cooling Tier Matrix 5 check (including H200 air and GB200/TPUv7 40C on Tier 4)
        g1_r = int(a_map["primary_chip_id_row"])  # type: ignore[arg-type]
        cool_r = int(a_map["cooling_tier_id_row"])  # type: ignore[arg-type]
        for ch in CHIP_CATALOG:
            for ct in COOLING_TIERS:
                mut_sc = dict(self.literals)
                mut_sc[("Inputs", f"E{g1_r}")] = ch.sku_id
                mut_sc[("Inputs", f"E{cool_r}")] = ct.tier_id
                vals_0 = self.compiled.evaluate(mut_sc)
                mut_sc[("Sensitivities", "D39")] = float(vals_0[("Inputs", f"C{bl_pwr_r}")])
                vals_sc = self.compiled.evaluate(mut_sc)
                self.assertLess(
                    abs(
                        float(vals_sc[("Sensitivities", f"B{39 + ct.tier_id}")])
                        - float(vals_sc[("Chip & Cooling Specs", f"C{eff_pue_r}")])
                    ),
                    1e-9,
                )
                self.assertLess(
                    abs(
                        float(vals_sc[("Sensitivities", f"D{39 + ct.tier_id}")])
                        - float(vals_sc[("Unit Economics", "C18")])
                    ),
                    1e-8,
                )

    def test_resilience_when_optional_wave2_ref_keys_omitted(self) -> None:
        wb_min, ref_min = _build_wave2_harness_workbook()
        a_min: dict[str, object] = ref_min["assump"]  # type: ignore[assignment]
        s_min: dict[str, object] = ref_min["specs"]  # type: ignore[assignment]
        for opt_k in ("active_deal_id", "deal_header_row", "commit_rate_override_hr", "eff_g1_commit_rate_hr"):
            a_min.pop(opt_k, None)
        s_min.pop("mep_m_mw", None)

        build_start_here_sheet(wb_min, ref_min)
        build_cover_checks_sheet(wb_min, ref_min)
        build_dashboard_sheet(wb_min, ref_min)
        build_sensitivities_sheet(wb_min, ref_min)
        build_appendix_sheet(wb_min, ref_min)
        add_all_charts(wb_min, ref_min)

        with TemporaryDirectory() as td:
            p = Path(td) / "fallback_model.xlsx"
            wb_min.save(p)
            wb_min.close()
            lits, fmls, vsh = load_workbook_cells(p)
            vals, _ = evaluate_workbook_dict(lits, fmls, vsh)
            self.assertEqual(vals[("Checks", "D18")], "PASS")

    def test_sensitivities_matrix5_includes_mep_cdu_da_delta_and_registry_entries(self) -> None:
        sens_meta: dict[str, int] = self.ref["sensitivities"]  # type: ignore[assignment]
        m5_end = sens_meta["m5_end_r"]
        m5_start = m5_end - len(COOLING_TIERS) + 1

        # At $0/MWh power price (set C39=0), PUE power delta = 0 at $0/MWh if blended_base_mwh = 0;
        # Tiers 1..4 still differ because cooling-tier MEP/CDU/Retrofit book D&A delta is included!
        a_map: dict[str, object] = self.ref["assump"]  # type: ignore[assignment]
        grid_r = int(a_map["grid_power_mwh_row"])  # type: ignore[arg-type]
        btm_r = int(a_map["btm_power_mwh_row"])  # type: ignore[arg-type]
        mut_zero_pwr = dict(self.literals)
        mut_zero_pwr[("Inputs", f"E{grid_r}")] = 0.0
        mut_zero_pwr[("Inputs", f"E{btm_r}")] = 0.0
        mut_zero_pwr[("Sensitivities", f"C{m5_start - 1}")] = 0.0
        vals_zp = self.compiled.evaluate(mut_zero_pwr)

        tier_tcos = [float(vals_zp[("Sensitivities", f"C{rr}")]) for rr in range(m5_start, m5_end + 1)]
        self.assertGreater(len({round(v, 5) for v in tier_tcos}), 1, "Matrix 5 failed to capture MEP/CDU D&A delta!")
        # Active Deal 1 uses Tier 4 (4th row of Matrix 5), which must match active_tco_hr 1:1 when power matches
        active_tco = float(vals_zp[("Unit Economics", "C18")])
        self.assertAlmostEqual(tier_tcos[3], active_tco, places=8)

        reg: WorkbookRegistry = self.ref["reg"]  # type: ignore[assignment]
        sens_unlocked = reg.entry_cells("Sensitivities")
        self.assertGreaterEqual(len(sens_unlocked), 33)
        for coord in sens_unlocked:
            self.assertNotIn(("Sensitivities", coord), self.formulas)

    def test_all_formulas_fit_length_tokenize_and_obey_standing_rules(self) -> None:
        abs_range_re = re.compile(r"ABS\([^()]*:[^()]*\)", re.IGNORECASE)
        unquoted_sheet_re = re.compile(r"(?<![A-Za-z0-9_'])([A-Za-z0-9_]+)!")

        for (sname, coord), f_str in self.formulas.items():
            self.assertLessEqual(len(f_str), 8192, f"Formula exceeds 8192 chars at {sname}!{coord}")
            self.assertLessEqual(len(f_str), 2048, f"Formula exceeds 2048-char budget at {sname}!{coord}")
            toks = tokenize(f_str)
            self.assertGreater(len(toks), 0)
            Tokenizer(f_str)
            self.assertIsNone(abs_range_re.search(f_str), f"Forbidden ABS(range) CSE at {sname}!{coord}: {f_str}")
            if sname in ("Start Here", "Summary", "Sensitivities", "Appendix", "Checks"):
                self.assertIsNone(
                    unquoted_sheet_re.search(f_str),
                    f"Unquoted sheet reference in {sname}!{coord}: {f_str}",
                )

    def test_charts_stacked_below_tables_with_arial_horizontal_ticks_and_alt_text(self) -> None:
        ws_sum = self.wb["Summary"]
        ws_ue_c = self.wb_charts["Unit Economics"]
        ws_sens_c = self.wb_charts["Sensitivities"]

        ws_corp_c = self.wb_charts["Corporate Roll-Up"]
        ws_pr_c = self.wb_charts["Pre-NTP & Queue Security"]

        self.assertEqual(len(ws_sum._charts), 3)  # type: ignore[attr-defined]
        self.assertEqual(len(ws_ue_c._charts), 2)  # type: ignore[attr-defined]
        self.assertEqual(len(ws_sens_c._charts), 1)  # type: ignore[attr-defined]
        self.assertEqual(len(ws_corp_c._charts), 1)  # type: ignore[attr-defined]
        self.assertEqual(len(ws_pr_c._charts), 1)  # type: ignore[attr-defined]

        # Verify Summary chart zones (B25:I36, B59:I72, B95:I108) contain zero cell data
        for r1, r2 in ((25, 36), (59, 72), (95, 108)):
            for rr in range(r1, r2 + 1):
                for cc in range(2, 10):
                    self.assertIsNone(
                        ws_sum.cell(rr, cc).value, f"Cell Summary!{get_column_letter(cc)}{rr} collides with chart"
                    )

        # Verify Unit Economics, Sensitivities & Corporate Roll-Up charts sit strictly below data rows
        for ch in ws_ue_c._charts:  # type: ignore[attr-defined]
            self.assertGreaterEqual(ch.anchor._from.row + 1, 31)
            self.assertLessEqual(ch.anchor.to.col, 9)
        sens_meta: dict[str, int] = self.ref["sensitivities"]  # type: ignore[assignment]
        for ch in ws_sens_c._charts:  # type: ignore[attr-defined]
            self.assertGreater(ch.anchor._from.row + 1, sens_meta["m5_end_r"])
            self.assertLessEqual(ch.anchor.to.col, 7)
        corp_meta: dict[str, int] = self.ref["corp"]  # type: ignore[assignment]
        for ch in ws_corp_c._charts:  # type: ignore[attr-defined]
            self.assertGreater(ch.anchor._from.row + 1, corp_meta["sec5_end_row"])
            self.assertLessEqual(ch.anchor.to.col, 10)
        pr_meta: dict[str, int] = self.ref["prentp"]  # type: ignore[assignment]
        for ch in ws_pr_c._charts:  # type: ignore[attr-defined]
            self.assertGreater(ch.anchor._from.row + 1, pr_meta["aro_liab_end"])
            self.assertLessEqual(ch.anchor.to.col, 10)

        # Inspect serialized OOXML in saved .xlsx using hardened XMLParser (SEC-P2-01)
        chart_refs_seen: list[str] = []
        with ZipFile(self.xlsx_path, "r") as zf:
            chart_parts = sorted(n for n in zf.namelist() if n.startswith("xl/charts/chart") and n.endswith(".xml"))
            drawing_parts = sorted(
                n for n in zf.namelist() if n.startswith("xl/drawings/drawing") and n.endswith(".xml")
            )
            self.assertEqual(len(chart_parts), 8)
            self.assertEqual(len(drawing_parts), 5)

            for cpart in chart_parts:
                croot = _safe_xml_fromstring(zf.read(cpart))
                typefaces = {el.get("typeface") for el in croot.iter(MAIN_DRAW_NS + "latin")}
                self.assertIn("Arial", typefaces, f"Missing Arial typeface in {cpart}")
                cat_body = croot.find(f".//{CHART_NS}catAx/{CHART_NS}txPr/{MAIN_DRAW_NS}bodyPr")
                self.assertIsNotNone(cat_body, f"Missing catAx txPr bodyPr in {cpart}")
                self.assertEqual(cat_body.get("rot"), "0", f"Non-horizontal category ticks in {cpart}")
                for f_el in croot.iter(CHART_NS + "f"):
                    if f_el.text:
                        chart_refs_seen.append(f_el.text)

            # Verify Summary Chart 2 plots 'Unit Economics', never Summary!F52:I57
            self.assertTrue(any("Unit Economics" in r for r in chart_refs_seen))
            self.assertFalse(any("Summary!$F$52" in r or "'Summary'!$F$52" in r for r in chart_refs_seen))

            descr_count = 0
            for dpart in drawing_parts:
                droot = _safe_xml_fromstring(zf.read(dpart))
                for cnv in droot.iter(DRAWING_NS + "cNvPr"):
                    descr = cnv.get("descr")
                    self.assertTrue(descr and len(descr) > 20, f"Missing chart alt-text descr in {dpart}")
                    descr_count += 1
            self.assertEqual(descr_count, 8)


if __name__ == "__main__":
    unittest.main()
