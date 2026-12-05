"""Builder for Chip & Cooling Specs (Tab 5): SKUs, cooling tiers, physics, and debt sizing."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from contracts import ACCOUNTING, PHYSICS, ValidationRule, WorkbookRegistry, demand_utilization_formula, qsheet
from model_data import CHIP_CATALOG, COOLING_TIERS
from start_here import _set_internal_link
from workbook_navigation import active_case_caption
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_WRAP_LEFT,
    BORDER_GRID,
    BORDER_HDR,
    FILL_COL_HDR,
    FILL_SUBTOTAL,
    FMT_CURR_2,
    FMT_DEC_1,
    FMT_DEC_2,
    FMT_INT,
    FMT_PCT,
    FMT_PCT_2,
    FONT_NOTE,
    FONT_SUBTITLE,
    FONT_TBL_HDR,
    HT_DATA_ROW,
    HT_TBL_HDR,
    add_section_row,
    set_row_height,
    style_banner,
    write_cell,
)

SH_SPECS = "Chip & Cooling Specs"
SPEC_CHIP_START_ROW = 6
SPEC_CHIP_END_ROW = SPEC_CHIP_START_ROW + len(CHIP_CATALOG) - 1
RULE_BIN = ValidationRule("whole", "between", "0", "1", "Enter 1 to enable this option or 0 to turn it off.")
RULE_COOL = ValidationRule("whole", "between", "1", "4", "Choose Cooling Tier 1, 2, 3, or 4.")
RULE_PCT_0_1 = ValidationRule("decimal", "between", "0", "1", "Enter a percentage between 0% and 100%.")
RULE_NONNEG = ValidationRule("decimal", "greaterThanOrEqual", "0", None, "Enter zero or a positive amount.")
RULE_POS = ValidationRule("decimal", "greaterThan", "0", None, "Enter a strictly positive amount.")


def build_chip_cooling_specs_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    ws = wb.create_sheet(SH_SPECS)
    reg: WorkbookRegistry | None = ref.get("reg")
    q_sp = qsheet(SH_SPECS)

    style_banner(ws, "Chip and cooling specs", "Check hardware fit for the active case.", 32)
    ws.freeze_panes = "D6"

    s_map: dict[str, Any] = {}
    ref["specs"] = s_map
    a = ref["assump"]

    add_section_row(ws, 4, "1. Accelerator and rack catalog", 32, reg=reg)
    chip_headers = [
        "SKU",
        "Code",
        "Architecture / Rack Platform",
        "Vendor",
        "Chips/Rack",
        "Rack IT kW",
        "Peak Bus kW",
        "HBM GB/Chip",
        "HBM BW TB/s",
        "FP8 PF/Chip",
        "FP4 PF/Chip",
        "Native FP4",
        "Min Cool Tier",
        "Liquid Heat %",
        "Max Inlet C",
        "Flow L/min",
        "Wet Wt kg",
        "Slab kN/m2",
        "Width Mult",
        "Racks/CDU",
        "HW BOM $M",
        "Integ $M",
        "Commit $/hr",
        "Spot $/hr",
        "Train LF%",
        "Infer LF%",
        "Eff Tok/s/Chip",
        "MoE Dom Eff",
        "TPS Chat (60)",
        "TPS Reason (75)",
        "TPS Agent (100)",
        "TPS Batch (20)",
    ]
    set_row_height(ws, 5, HT_TBL_HDR)
    for c_idx, h_txt in enumerate(chip_headers, start=1):
        hc = ws.cell(5, c_idx, h_txt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_CENTER if c_idx not in (2, 3, 4) else ALIGN_LEFT
        hc.border = BORDER_HDR

    r_chip_start = SPEC_CHIP_START_ROW
    for idx, ch in enumerate(CHIP_CATALOG):
        r = r_chip_start + idx
        set_row_height(ws, r, HT_DATA_ROW)
        vals = [
            (ch.sku_id, FMT_INT, False),
            (ch.code, None, False),
            (ch.name, None, False),
            (ch.vendor, None, False),
            (ch.chips_per_rack, FMT_INT, True),
            (ch.rack_it_kw, FMT_DEC_1, True),
            (ch.rack_peak_kw, FMT_DEC_1, True),
            (ch.hbm_gb_chip, FMT_DEC_1, True),
            (ch.hbm_bw_tbs_chip, FMT_DEC_2, True),
            (ch.fp8_pf_chip, FMT_DEC_2, True),
            (ch.fp4_pf_chip, FMT_DEC_2, True),
            (ch.native_fp4, FMT_INT, True),
            (ch.min_cooling_tier, FMT_INT, True),
            (ch.liquid_heat_share, FMT_PCT, True),
            (ch.max_inlet_c, FMT_DEC_1, True),
            (ch.flow_lpm_rack, FMT_DEC_1, True),
            (ch.rack_weight_kg, FMT_INT, True),
            (ch.floor_load_knm2, FMT_DEC_1, True),
            (ch.width_mult, FMT_DEC_2, True),
            (ch.racks_per_cdu, FMT_INT, True),
            (ch.hw_bom_m_rack, FMT_CURR_2, True),
            (ch.integ_bom_m_rack, FMT_CURR_2, True),
            (ch.committed_rate_hr, FMT_CURR_2, True),
            (ch.ondemand_rate_hr, FMT_CURR_2, True),
            (ch.train_load_factor, FMT_PCT, True),
            (ch.infer_load_factor, FMT_PCT, True),
        ]
        for c_i, (v, fmt, inp_flag) in enumerate(vals, start=1):
            write_cell(ws, r, c_i, v, num_fmt=fmt, is_input=inp_flag, border=BORDER_GRID)

        write_cell(ws, r, 28, ch.moe_domain_factor, num_fmt=FMT_PCT, is_input=True, border=BORDER_GRID)
        for off, tv in enumerate((ch.tps_chat, ch.tps_reasoning, ch.tps_agentic, ch.tps_batch)):
            write_cell(ws, r, 29 + off, tv, num_fmt=FMT_INT, is_input=True, border=BORDER_GRID)

        wl = a["workload_profile_id"]
        fp4_on = a["use_fp4_precision"]
        fp4_m = a["fp4_throughput_mult"]
        pd_m = a["pd_disagg_mult"]
        eff_tps_f = (
            f"=IFERROR(INDEX(AC{r}:AF{r},1,IF({wl}>=1,{wl},99)),0)"
            f"*IF(AND({fp4_on}=1,L{r}=1),{fp4_m},1)"
            f"*{pd_m}"
            f"*IF(OR({wl}=2,{wl}=3),AB{r},0.85+0.15*AB{r})"
        )
        write_cell(ws, r, 27, eff_tps_f, num_fmt=FMT_INT, bold=True, fill=FILL_SUBTOTAL, border=BORDER_GRID)

    r_chip_end = SPEC_CHIP_END_ROW
    s_map["chip_start_r"] = r_chip_start
    s_map["chip_end_r"] = r_chip_end
    if reg is not None:
        reg.add_editable_range(SH_SPECS, f"E{r_chip_start}:F{r_chip_end}", RULE_POS)
        reg.add_editable_range(SH_SPECS, f"G{r_chip_start}:K{r_chip_end}", RULE_NONNEG)
        reg.add_editable_range(SH_SPECS, f"L{r_chip_start}:L{r_chip_end}", RULE_BIN)
        reg.add_editable_range(SH_SPECS, f"M{r_chip_start}:M{r_chip_end}", RULE_COOL)
        reg.add_editable_range(SH_SPECS, f"N{r_chip_start}:N{r_chip_end}", RULE_PCT_0_1)
        reg.add_editable_range(SH_SPECS, f"O{r_chip_start}:R{r_chip_end}", RULE_NONNEG)
        reg.add_editable_range(SH_SPECS, f"S{r_chip_start}:S{r_chip_end}", RULE_POS)
        reg.add_editable_range(SH_SPECS, f"T{r_chip_start}:X{r_chip_end}", RULE_NONNEG)
        reg.add_editable_range(SH_SPECS, f"Y{r_chip_start}:Z{r_chip_end}", RULE_PCT_0_1)
        reg.add_editable_range(SH_SPECS, f"AB{r_chip_start}:AB{r_chip_end}", RULE_PCT_0_1)
        reg.add_editable_range(SH_SPECS, f"AC{r_chip_start}:AF{r_chip_end}", RULE_POS)

    # Section 2: Facility Cooling Tiers (Rows 17..22; Col L = Slab Rating kN/m2 preserving Cols D..K)
    set_row_height(ws, 15, 8.0)
    set_row_height(ws, 16, 8.0)
    add_section_row(ws, 17, "2. Facility cooling tiers", 12, reg=reg)
    cool_headers = [
        "Tier",
        "Code",
        "Cooling Architecture Description",
        "Base PUE",
        "MEP Cost Mult",
        "CDU/Loop $M/MW",
        "Sidecar Space Pen",
        "Max Native kW/Rack",
        "Slab Rating kg",
        "White-Space SqFt/Rack",
        "MEP Area Ratio",
        "Slab Rating kN/m2",
    ]
    set_row_height(ws, 18, HT_TBL_HDR)
    for c_i, ch_txt in enumerate(cool_headers, start=1):
        hc = ws.cell(18, c_i, ch_txt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_LEFT if c_i in (2, 3) else ALIGN_CENTER
        hc.border = BORDER_HDR

    r_cool_start = 19
    for idx_c, ct in enumerate(COOLING_TIERS):
        rc = r_cool_start + idx_c
        set_row_height(ws, rc, HT_DATA_ROW)
        cvals = [
            (ct.tier_id, FMT_INT, False),
            (ct.code, None, False),
            (ct.name, None, False),
            (ct.base_pue, FMT_DEC_2, True),
            (ct.mep_capex_mult, FMT_DEC_2, True),
            (ct.cdu_piping_m_per_mw, FMT_CURR_2, True),
            (ct.sidecar_slot_penalty, FMT_PCT, True),
            (ct.max_rack_kw_native, FMT_DEC_1, True),
            (ct.slab_rating_kg, FMT_INT, True),
            (ct.whitespace_sqft_rack, FMT_DEC_1, True),
            (ct.mep_area_ratio, FMT_DEC_2, True),
            (ct.slab_rating_knm2, FMT_DEC_1, True),
        ]
        for c_i, (v, fmt, inp_flag) in enumerate(cvals, start=1):
            write_cell(ws, rc, c_i, v, num_fmt=fmt, is_input=inp_flag, border=BORDER_GRID)
    r_cool_end = r_cool_start + len(COOLING_TIERS) - 1
    s_map["cool_start_r"] = r_cool_start
    s_map["cool_end_r"] = r_cool_end
    if reg is not None:
        reg.add_editable_range(SH_SPECS, f"D{r_cool_start}:D{r_cool_end}", RULE_POS)
        reg.add_editable_range(SH_SPECS, f"E{r_cool_start}:F{r_cool_end}", RULE_NONNEG)
        reg.add_editable_range(SH_SPECS, f"G{r_cool_start}:G{r_cool_end}", RULE_PCT_0_1)
        reg.add_editable_range(SH_SPECS, f"H{r_cool_start}:H{r_cool_end}", RULE_POS)
        reg.add_editable_range(SH_SPECS, f"I{r_cool_start}:L{r_cool_end}", RULE_NONNEG)

    # Section 3: Resolved Active Hardware, Cooling, Physics & Non-Circular Debt Sizing
    set_row_height(ws, 23, 8.0)
    add_section_row(ws, 24, "3. Active rack fit, power and sizing", 10, reg=reg)
    set_row_height(ws, 25, HT_TBL_HDR)
    for c_i, txt in [
        (1, "Resolved Parameter"),
        (2, "Units"),
        (3, "Gen-1 / Active"),
        (4, "Gen-2 Refresh"),
        (5, "Engineering / Cost Impact Note"),
    ]:
        hc = ws.cell(25, c_i, txt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.border = BORDER_HDR
        hc.alignment = ALIGN_LEFT if c_i in (1, 5) else ALIGN_CENTER

    rr = 26
    g1_sel = a["primary_chip_id"]
    g2_sel = a["refresh_chip_id"]
    ct_sel = a["cooling_tier_id"]

    def add_res(
        key: str, label: str, unit: str, f_g1: str, f_g2: str | None, fmt: str, note: str, bold: bool = False
    ) -> None:
        nonlocal rr
        set_row_height(ws, rr, HT_DATA_ROW)
        write_cell(ws, rr, 1, label, bold=bold, border=BORDER_GRID)
        write_cell(ws, rr, 2, unit, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, rr, 3, f_g1, num_fmt=fmt, bold=bold, fill=FILL_SUBTOTAL if bold else None, border=BORDER_GRID)
        if f_g2 is not None:
            write_cell(
                ws, rr, 4, f_g2, num_fmt=fmt, bold=bold, fill=FILL_SUBTOTAL if bold else None, border=BORDER_GRID
            )
        else:
            write_cell(ws, rr, 4, "-", align=ALIGN_CENTER, border=BORDER_GRID)
        cn = ws.cell(rr, 5, note)
        cn.font = FONT_NOTE
        cn.border = BORDER_GRID
        s_map[key] = f"{q_sp}!$C${rr}"
        s_map[f"{key}_r"] = rr
        if reg is not None:
            reg.register_cell("specs", key, SH_SPECS, "C", rr, editable=False)
        if f_g2 is not None:
            s_map[f"{key}_g2"] = f"{q_sp}!$D${rr}"
            if reg is not None:
                reg.register_cell("specs", f"{key}_g2", SH_SPECS, "D", rr, editable=False)
        rr += 1

    cs, ce = r_chip_start, r_chip_end
    ts, te = r_cool_start, r_cool_end

    def _ix(rng_expr: str, sel_expr: str, fb: str = "0") -> str:
        return f"IFERROR(INDEX({rng_expr},IF({sel_expr}>=1,{sel_expr},99)),{fb})"

    add_res(
        "chips_per_rack",
        "Chips per Compute Rack",
        "Chips",
        f"={_ix(f'E{cs}:E{ce}', g1_sel)}",
        f"={_ix(f'E{cs}:E{ce}', g2_sel)}",
        FMT_INT,
        "Accelerators per rack",
    )
    add_res(
        "rack_it_kw",
        "Steady-State Nameplate IT Power per Rack",
        "kW",
        f"={_ix(f'F{cs}:F{ce}', g1_sel)}",
        f"={_ix(f'F{cs}:F{ce}', g2_sel)}",
        FMT_DEC_1,
        "Sets racks per MW & colo kW",
    )
    add_res(
        "liquid_heat_pct",
        "Liquid Loop Heat Rejection Share",
        "%",
        f"={_ix(f'N{cs}:N{ce}', g1_sel)}",
        f"={_ix(f'N{cs}:N{ce}', g2_sel)}",
        FMT_PCT,
        "0% for air-cooled racks; 88%-100% for DLC racks",
    )
    add_res(
        "max_inlet_c",
        "Maximum Coolant Inlet Temperature",
        "deg C",
        f"={_ix(f'O{cs}:O{ce}', g1_sel)}",
        f"={_ix(f'O{cs}:O{ce}', g2_sel)}",
        FMT_DEC_1,
        "ASHRAE W45 chillerless requires >= 43 C inlet",
    )
    add_res(
        "rack_weight_kg",
        "Wet Rack Weight (incl. Manifolds/Coolant)",
        "kg",
        f"={_ix(f'Q{cs}:Q{ce}', g1_sel)}",
        f"={_ix(f'Q{cs}:Q{ce}', g2_sel)}",
        FMT_INT,
        "Checked against point-load slab rating (kg)",
    )
    add_res(
        "floor_load_knm2",
        "Distributed Structural Floor Loading",
        "kN/m2",
        f"={_ix(f'R{cs}:R{ce}', g1_sel)}",
        f"={_ix(f'R{cs}:R{ce}', g2_sel)}",
        FMT_DEC_1,
        "Checked against distributed slab rating (kN/m2)",
    )
    add_res(
        "width_mult",
        "Rack Enclosure Width Multiplier",
        "x",
        f"={_ix(f'S{cs}:S{ce}', g1_sel, '1')}",
        f"={_ix(f'S{cs}:S{ce}', g2_sel, '1')}",
        FMT_DEC_2,
        "1.25x for 750mm OCP Open Rack Wide (600mm std)",
    )
    add_res(
        "racks_per_cdu",
        "Compute Racks per 1.8 MW In-Row CDU",
        "Racks",
        f"={_ix(f'T{cs}:T{ce}', g1_sel)}",
        f"={_ix(f'T{cs}:T{ce}', g2_sel)}",
        FMT_INT,
        "0 if native air-cooled",
    )
    add_res(
        "deployed_rack_m",
        "All-In Deployed IT Cost per Rack (BOM + Fabric)",
        "$M / Rack",
        f"={_ix(f'U{cs}:U{ce}', g1_sel)}+{_ix(f'V{cs}:V{ce}', g1_sel)}",
        f"={_ix(f'U{cs}:U{ce}', g2_sel)}+{_ix(f'V{cs}:V{ce}', g2_sel)}",
        FMT_CURR_2,
        "Server BOM + switches/optics/storage",
    )
    add_res(
        "commit_rate_hr",
        "Committed Contract Catalog Base Rate",
        "$/Chip-hr",
        f"={_ix(f'W{cs}:W{ce}', g1_sel)}",
        f"={_ix(f'W{cs}:W{ce}', g2_sel)}",
        FMT_CURR_2,
        "Multi-year take-or-pay catalog rate",
    )
    add_res(
        "spot_rate_hr",
        "On-Demand / Spot Base Rate",
        "$/Chip-hr",
        f"={_ix(f'X{cs}:X{ce}', g1_sel)}",
        f"={_ix(f'X{cs}:X{ce}', g2_sel)}",
        FMT_CURR_2,
        "Spot/burst rate",
    )
    add_res(
        "train_lf",
        "Training Workload Thermal Load Factor",
        "% TDP",
        f"={_ix(f'Y{cs}:Y{ce}', g1_sel)}",
        f"={_ix(f'Y{cs}:Y{ce}', g2_sel)}",
        FMT_PCT,
        "Avg metered power / TDP in training",
    )
    add_res(
        "infer_lf",
        "Inference Workload Thermal Load Factor",
        "% TDP",
        f"={_ix(f'Z{cs}:Z{ce}', g1_sel)}",
        f"={_ix(f'Z{cs}:Z{ce}', g2_sel)}",
        FMT_PCT,
        "Memory-bound decode power draw",
    )
    add_res(
        "eff_tps",
        "Effective Realized Throughput per Chip",
        "Tok/s/Chip",
        f"={_ix(f'AA{cs}:AA{ce}', g1_sel)}",
        f"={_ix(f'AA{cs}:AA{ce}', g2_sel)}",
        FMT_INT,
        "Adjusted for SLA, FP4, PD-disagg & MoE domain",
        bold=True,
    )
    add_res(
        "racks_per_mw",
        "Compute Racks per 1.0 MW Critical IT",
        "Racks/MW",
        f"=(1000*{a['compute_it_share']})/MAX(0.001,C{s_map['rack_it_kw_r']})",
        f"=(1000*{a['compute_it_share']})/MAX(0.001,D{s_map['rack_it_kw_r']})",
        FMT_DEC_2,
        "1,000 kW * ComputeShare / Rack_kW",
    )
    add_res(
        "it_capex_per_mw",
        "After-Tax-Exemption IT Hardware CapEx per MW",
        "$M / MW",
        f"=C{s_map['racks_per_mw_r']}*C{s_map['deployed_rack_m_r']}*{a['scen_capex_mult']}*{a['eff_sales_tax_mult']}",
        f"=D{s_map['racks_per_mw_r']}*D{s_map['deployed_rack_m_r']}*{a['scen_capex_mult']}*{a['eff_sales_tax_mult']}",
        FMT_CURR_2,
        "Deployed IT BOM per Critical IT MW",
        bold=True,
    )

    # Thermodynamic PUE, W45 Inlet Gate, Auto-Retrofit & Dual Slab Resolution
    add_res(
        "max_native_kw",
        "Selected Cooling Tier Native Rack Limit",
        "kW/Rack",
        f"={_ix(f'H{ts}:H{te}', ct_sel, '50')}",
        None,
        FMT_DEC_1,
        "Above this requires liquid/RDHx retrofit",
    )
    add_res(
        "needs_retrofit",
        "Cooling Auto-Retrofit Trigger (Rack > Hall Limit)",
        "Flag 0/1",
        f"=IF(C{s_map['rack_it_kw_r']}>C{s_map['max_native_kw_r']},1,0)",
        f"=IF(D{s_map['rack_it_kw_r']}>C{s_map['max_native_kw_r']},1,0)",
        FMT_INT,
        "1 = Adds liquid retrofit CapEx, CDUs & PUE adj",
    )
    add_res(
        "w45_trim_flag",
        "ASHRAE W45 Trim-Chiller Penalty Flag (<43C Inlet)",
        "Flag 0/1",
        f"=IF(AND({ct_sel}=4,C{s_map['liquid_heat_pct_r']}>0,C{s_map['max_inlet_c_r']}<43),1,0)",
        f"=IF(AND({ct_sel}=4,D{s_map['liquid_heat_pct_r']}>0,D{s_map['max_inlet_c_r']}<43),1,0)",
        FMT_INT,
        "+0.06 PUE trim chiller when DLC max inlet < 43 C on Tier 4",
    )
    add_res(
        "eff_pue",
        "Effective Facility PUE",
        "PUE",
        (
            f"=IF(C{s_map['liquid_heat_pct_r']}=0,"
            f"IF({ct_sel}<=2,1.38-IF(AND(C{s_map['needs_retrofit_r']}=1,{ct_sel}=1),0.08,0),1.34),"
            f"{_ix(f'D{ts}:D{te}', ct_sel, '1.38')}-IF(AND(C{s_map['needs_retrofit_r']}=1,{ct_sel}=1),0.08,0)+IF(C{s_map['w45_trim_flag_r']}=1,0.06,0))"
        ),
        (
            f"=IF(D{s_map['liquid_heat_pct_r']}=0,"
            f"IF({ct_sel}<=2,1.38-IF(AND(D{s_map['needs_retrofit_r']}=1,{ct_sel}=1),0.08,0),1.34),"
            f"{_ix(f'D{ts}:D{te}', ct_sel, '1.38')}-IF(AND(D{s_map['needs_retrofit_r']}=1,{ct_sel}=1),0.08,0)+IF(D{s_map['w45_trim_flag_r']}=1,0.06,0))"
        ),
        FMT_DEC_2,
        "Thermodynamic PUE with air-loop & W45 43C inlet gates",
        bold=True,
    )
    add_res(
        "retrofit_m_mw",
        "Cooling Compatibility Retrofit CapEx Penalty",
        "$M / MW",
        f"=IF(C{s_map['needs_retrofit_r']}=1,IF({ct_sel}=1,0.75,0.35),0)",
        None,
        FMT_CURR_2,
        "Triggered if high-kW rack placed in lower-rated hall",
    )
    add_res(
        "slab_rating_kg",
        "Base Hall Structural Slab Point Rating",
        "kg/Rack",
        f"={_ix(f'I{ts}:I{te}', ct_sel, '1500')}",
        None,
        FMT_INT,
        "Max wet rack weight before slab reinforcement",
    )
    add_res(
        "slab_rating_knm2",
        "Base Hall Distributed Slab Load Rating",
        "kN/m2",
        f"={_ix(f'L{ts}:L{te}', ct_sel, '12')}",
        None,
        FMT_DEC_1,
        "Max distributed floor load before slab reinforcement",
    )
    g1_over_expr = (
        f"OR(C{s_map['rack_weight_kg_r']}>C{s_map['slab_rating_kg_r']},"
        f"C{s_map['floor_load_knm2_r']}>C{s_map['slab_rating_knm2_r']})"
    )
    g2_slab_breach = (
        f"OR(D{s_map['rack_weight_kg_r']}>C{s_map['slab_rating_kg_r']},"
        f"D{s_map['floor_load_knm2_r']}>C{s_map['slab_rating_knm2_r']})"
    )
    g2_over_expr = f"AND({a['has_opco']}=1,{a['enable_yr6_refresh']}=1,{g2_slab_breach})"
    add_res(
        "slab_upg_m_mw",
        "Structural Slab Reinforcement CapEx (Gen-1 & Refresh-Gated)",
        "$M / MW",
        f"=IF(AND({a['has_propco']}=1,OR({g1_over_expr},{g2_over_expr})),0.18,0)",
        f"=IF(AND({a['has_propco']}=1,{g2_over_expr}),0.18,0)",
        FMT_CURR_2,
        "Combined allowance in C. Refresh allowance in D if enabled.",
    )
    add_res(
        "g1_slab_upg_m_mw",
        "Initial Build Causal Slab Reinforcement CapEx",
        "$M / MW",
        f"=IF(AND({a['has_propco']}=1,{g1_over_expr}),0.18,0)",
        None,
        FMT_CURR_2,
        "Applied to Year-1 core/shell build (strictly causal to Gen-1)",
    )
    add_res(
        "land_shell_m_mw",
        "Facility Land + Core & Shell Cost per MW",
        "$M / MW",
        f"=({a['land_interconnect_m_mw']}+{a['core_shell_m_mw']})*{a['scen_capex_mult']}+C{s_map['g1_slab_upg_m_mw_r']}",
        None,
        FMT_CURR_2,
        "Includes Gen-1 slab upgrade if triggered",
    )
    add_res(
        "mep_m_mw",
        "Facility Electrical, Mechanical & CDU Cost per MW",
        "$M / MW",
        f"=({a['base_mep_m_mw']}*{_ix(f'E{ts}:E{te}', ct_sel, '1')}+{_ix(f'F{ts}:F{te}', ct_sel)}+C{s_map['retrofit_m_mw_r']})*{a['scen_capex_mult']}*{a['eff_sales_tax_mult']}",
        None,
        FMT_CURR_2,
        "70%+ of turnkey DC cost; scaled by cooling tier",
    )
    add_res(
        "total_fac_m_mw",
        "Total Turnkey Facility Build Cost per MW (pre-IDC)",
        "$M / MW",
        f"=C{s_map['land_shell_m_mw_r']}+C{s_map['mep_m_mw_r']}",
        None,
        FMT_CURR_2,
        "All-in PropCo build cost per Critical IT MW",
        bold=True,
    )
    add_res(
        "repower_m_mw",
        "Year-6 Refresh Busway/CDU & Slab Repowering Upgrade",
        "$M / MW",
        (
            f"=IF(AND({a['has_opco']}=1,{a['enable_yr6_refresh']}=1),"
            f"MAX(0,(D{s_map['rack_it_kw_r']}-C{s_map['rack_it_kw_r']})/100)*0.45*{a['scen_capex_mult']}"
            f"+IF(AND({a['has_propco']}=1,C{s_map['g1_slab_upg_m_mw_r']}=0,{g2_over_expr}),0.18,0)"
            f"+IF(AND({a['has_propco']}=1,C{s_map['needs_retrofit_r']}=0,D{s_map['needs_retrofit_r']}=1),IF({ct_sel}=1,0.75,0.35)*{a['scen_capex_mult']}*{a['eff_sales_tax_mult']},0),0)"
        ),
        None,
        FMT_CURR_2,
        "Incremental MEP, cooling retrofit & structural upgrade at Year-6 refresh",
    )
    add_res(
        "sidecar_pen",
        "Sidecar CDU Adjacent Rack-Slot Penalty",
        "%",
        f"=IF(C{s_map['liquid_heat_pct_r']}>0,{_ix(f'G{ts}:G{te}', ct_sel)},0)",
        f"=IF(D{s_map['liquid_heat_pct_r']}>0,{_ix(f'G{ts}:G{te}', ct_sel)},0)",
        FMT_PCT,
        "Floor slot loss in Tier B L2A halls for liquid racks",
    )
    add_res(
        "ws_sqft_rack",
        "White-Space SqFt per Rack Position",
        "SqFt",
        f"={_ix(f'J{ts}:J{te}', ct_sel, '36')}",
        None,
        FMT_DEC_1,
        "Includes hot/cold & rigging aisles",
    )
    add_res(
        "mep_area_ratio",
        "MEP & Yard Support Area Multiplier",
        "x",
        f"={_ix(f'K{ts}:K{te}', ct_sel, '1')}",
        None,
        FMT_DEC_2,
        "Gross SqFt = WhiteSpace * (1 + Ratio)",
    )

    # Non-circular 4-way PropCo Facility Debt Sizing (EC-05)
    eff_camp_mw = f"MAX(1,{a['total_campus_mw']})"
    spot_u_s = demand_utilization_formula(a["spot_base_util"], a["scen_util_delta"], 0.98)
    inf_u_s = demand_utilization_formula(a["inference_fleet_util"], a["scen_util_delta"], 0.9)
    chips_mw_s = f"(C{s_map['racks_per_mw_r']}*C{s_map['chips_per_rack_r']}*(1-{a['rma_spare_buffer']}))"
    rev_m4 = f"((1000*{a['propco_lease_kw_mo']}*{a['scen_price_mult']}*12+C{s_map['racks_per_mw_r']}*{a['cross_connect_rack_mo']}*12)/1000000)"
    rev_m3 = f"({chips_mw_s}*C{s_map['eff_tps_r']}*{inf_u_s}*8760*3600/1000000*{a['blended_tok_price']}/1000000)"
    rev_m1 = f"({chips_mw_s}*8760*({a['committed_share']}*{a['eff_g1_commit_rate_hr']}+(1-{a['committed_share']})*{spot_u_s}*C{s_map['spot_rate_hr_r']}*{a['scen_price_mult']})/1000000)"

    add_res(
        "stab_ex_pwr_rev_mw",
        "Stabilized Year-1 Ex-Power Revenue per MW (Underwriting)",
        "$M/MW-yr",
        f"=IF({a['is_pure_propco']}=1,{rev_m4},IF({a['is_token_mode']}=1,{rev_m3},{rev_m1}))",
        None,
        FMT_CURR_2,
        "Mode-specific stabilized annual revenue per MW",
    )
    u_13 = (
        f"IF({a['is_token_mode']}=1,{inf_u_s},MIN(0.98,{a['committed_share']}+(1-{a['committed_share']})*{spot_u_s}))"
    )
    lf_13 = f"IF({a['is_token_mode']}=1,C{s_map['infer_lf_r']},0.65*C{s_map['train_lf_r']}+0.35*C{s_map['infer_lf_r']})"
    metered_load_13 = f"MAX({u_13}*{lf_13},{PHYSICS.powered_idle_it_load_ratio:g})"
    pwr_13 = f"({metered_load_13}*C{s_map['eff_pue_r']}*8760*({a['blended_base_mwh']}+{a['water_chem_mwh']})/1000000)"
    pwr_m4_leak = f"((0.95*0.80*C{s_map['eff_pue_r']}*8760*({a['blended_base_mwh']}+{a['water_chem_mwh']})/1000000)*({a['propco_nnn_passthrough']}-1))"
    ebitda_m4 = (
        f"(C{s_map['stab_ex_pwr_rev_mw_r']}*(1-{a['sga_pct_rev']})+{pwr_m4_leak}"
        f"-{a['dc_ops_staff_mw_yr']}-{a['prop_tax_ins_mw_yr']}-4*{a['sga_base_qtr_m']}/{eff_camp_mw})"
    )
    ebitda_13 = (
        f"(C{s_map['stab_ex_pwr_rev_mw_r']}*(1-{a['sre_infra_pct_rev']}-{a['rd_pct_rev']}-{a['sga_pct_rev']})"
        f"-{pwr_13}-{a['dc_ops_staff_mw_yr']}-C{s_map['it_capex_per_mw_r']}*{a['rma_maint_pct_it']}-{a['prop_tax_ins_mw_yr']}"
        f"-4*({a['rd_base_qtr_m']}+{a['sga_base_qtr_m']})/{eff_camp_mw})"
    )
    add_res(
        "stab_ebitda_mw",
        "Stabilized Year-1 Adjusted EBITDA per MW (Underwriting)",
        "$M/MW-yr",
        f"=IF({a['is_pure_propco']}=1,{ebitda_m4},{ebitda_13})",
        None,
        FMT_CURR_2,
        "Non-circular EBITDA/MW for Debt Yield & DSCR sizing",
    )

    # Contract-backed draws have one fewer payment quarter than the contract term.
    # Token-factory hardware financing retains its separately modeled tenor.
    eff_ddtl_am_s = (
        f"IF({a['has_opco']}=0,0,MAX(0,MIN(MAX(1,{a['ddtl_amort_qtrs']}),"
        f"{a['contract_term_qtrs']}-IF({a['is_token_mode']}=1,0,1))))"
    )
    add_res(
        "eff_ddtl_amort_q",
        "Effective GPU Debt Repayment Quarters",
        "Qtrs",
        f"={eff_ddtl_am_s}",
        None,
        FMT_INT,
        "0 = no GPU loan. For contracted deals, first payment follows the draw quarter.",
    )
    ddtl_am_q = f"C{s_map['eff_ddtl_amort_q_r']}"
    ddtl_init_s = f"IF({ddtl_am_q}=0,0,C{s_map['it_capex_per_mw_r']}*(1-IF({a['is_token_mode']}=1,0,{a['committed_share']}*{a['customer_prepay_pct']}))*{a['ddtl_advance_rate']})"
    ddtl_qr_s = f"(({a['base_sofr']}+({a['ddtl_spread_bps']}+{a['scen_spread_bps']})/10000)/4)"
    ddtl_ds_s = f"IF({ddtl_am_q}=0,0,{ddtl_init_s}*(4*{ddtl_qr_s}+4/{ddtl_am_q}))"
    prop_qr_s = f"(({a['base_sofr']}+({a['propco_spread_bps']}+{a['scen_spread_bps']})/10000)/4)"
    prop_const_s = f"(4*{prop_qr_s}+4/MAX(1,{a['propco_amort_qtrs']}))"
    integrated_ebitda = f"C{s_map['stab_ebitda_mw_r']}"
    integrated_cfads = f"({integrated_ebitda}-C{s_map['stab_ex_pwr_rev_mw_r']}*{a['maint_capex_pct_rev']})"
    standalone_noi = f"({a['propco_underwriting_rent_kw_mo']}*0.012-{a['propco_underwriting_owner_cost_m_mw_yr']})"
    standalone_cfads = f"({standalone_noi}-{a['propco_underwriting_reserve_m_mw_yr']})"
    standalone = f"{a['propco_underwriting_basis']}=2"
    sizing_earnings = f"IF({standalone},{standalone_noi},{integrated_ebitda})"
    sizing_cfads = f"IF({standalone},{standalone_cfads},{integrated_cfads})"
    gpu_principal = f"IF({standalone},0,{ddtl_init_s})"
    gpu_service = f"IF({standalone},0,{ddtl_ds_s})"
    facility_cost = f"C{s_map['total_fac_m_mw_r']}"
    dy_cap_s = (
        f"MAX(0,({sizing_earnings}/MAX(0.001,{a['propco_min_debt_yield']})-{gpu_principal})/MAX(0.001,{facility_cost}))"
    )
    dscr_cap_s = (
        f"MAX(0,({sizing_cfads}/MAX(0.1,{a['propco_min_dscr_cov']})-{gpu_service})"
        f"/MAX(0.001,{prop_const_s}*{facility_cost}))"
    )
    eff_pref_s = f"IF(AND({a['has_propco']}=1,{a['enable_pref_equity']}=1),{a['pref_share_of_fac']},0)"
    equity_cap = f"1-{eff_pref_s}-{ACCOUNTING.min_common_equity_cushion}"

    add_res(
        "eff_propco_ltc",
        "Effective Sized PropCo Facility LTC (4-Way Constrained)",
        "%",
        f"=IF({a['has_propco']}=0,0,MAX(0,MIN({a['propco_max_ltc']},{equity_cap},{dy_cap_s},{dscr_cap_s})))",
        None,
        FMT_PCT_2,
        "MIN(Max LTC, 1-Pref-5%, Debt Yield Cap, Min DSCR Cap)",
        bold=True,
    )
    add_res(
        "slab_fit_breach",
        "Rack Weight or Distributed Slab Limit Exceeded",
        "Flag 0/1",
        f"=IF({g1_over_expr},1,0)",
        f"=IF({g2_slab_breach},1,0)",
        FMT_INT,
        "Physical fit for each generation before any reinforcement",
    )

    add_section_row(ws, rr, "4. Property Loan Cash-Flow Basis and Sizing Caps", 5, reg=reg)
    rr += 1
    for key, label, value, note in (
        (
            "integrated_propco_ebitda_mw",
            "Integrated Operating EBITDA",
            integrated_ebitda,
            "Includes compute when owned.",
        ),
        ("integrated_propco_cfads_mw", "Integrated Sizing CFADS", integrated_cfads, "EBITDA less maintenance CapEx."),
        ("standalone_propco_noi_mw", "Standalone Property NOI", standalone_noi, "Underwritten rent less owner costs."),
        (
            "standalone_propco_cfads_mw",
            "Standalone Sizing CFADS",
            standalone_cfads,
            "NOI less cash tax and CapEx reserve.",
        ),
    ):
        add_res(key, label, "$M/MW-yr", f"={value}", None, FMT_CURR_2, note)
    add_res(
        "selected_propco_underwriting_basis",
        "Selected Property Loan Basis",
        "Basis",
        f'=IF({a["has_propco"]}=0,"N/A",IF({standalone},"Standalone property NOI","Integrated operating cash flow"))',
        None,
        FMT_INT,
        "Sizing only. Consolidated coverage still uses actual project cash flows.",
    )
    for key, label, value in (
        ("propco_ltc_cap", "Maximum Loan-to-Cost", a["propco_max_ltc"]),
        ("propco_equity_cap", "Common Equity Cushion Cap", equity_cap),
        ("propco_dy_cap", "Debt Yield Cap", dy_cap_s),
        ("propco_dscr_cap", "Debt Coverage Cap", dscr_cap_s),
    ):
        add_res(
            key, label, "%", f"=IF({a['has_propco']}=1,{value},0)", None, FMT_PCT_2, "LTC limit on the selected basis."
        )

    ws.merge_cells("D1:F1")
    ws.merge_cells("D2:F2")
    ws["D1"] = active_case_caption(a)
    ws["D2"] = "Blue catalog values are editable in your copy."
    for coord in ("D1", "D2"):
        ws[coord].font = FONT_SUBTITLE
        ws[coord].alignment = ALIGN_WRAP_LEFT

    ref.setdefault("builder_navigation", set()).add(ws.title)
    for coord, label, location, tip in (
        ("A3", "Check active rack fit", f"{q_sp}!A24", "Review cooling and structural fit for the active hardware"),
        ("B3", "Summary", f"{qsheet('Summary')}!B3", "Return to the active-case summary"),
        ("C3", "Accelerator catalog", f"{q_sp}!A6", "Review the nine accelerator and rack specifications"),
        ("D3", "Cooling tiers", f"{q_sp}!A17", "Review the four facility cooling specifications"),
        ("E3", "Edit inputs", f"{qsheet('Inputs')}!C4", "Change the active deal or scenario"),
        ("F3", "Unit costs", f"{qsheet('Unit Economics')}!A17", "Review cost and pricing for the selected accelerator"),
    ):
        _set_internal_link(ws, coord, label, location, tip)

    ws.column_dimensions["A"].width = 40
    ws.column_dimensions["B"].width = 15
    ws.column_dimensions["C"].width = 34
    ws.column_dimensions["D"].width = 14
    ws.column_dimensions["E"].width = 36
    for col_i in range(6, 33):
        ws.column_dimensions[get_column_letter(col_i)].width = 13
