"""Builders for Assumptions, Chip/Cooling Specs, Capacity/Space/Power, CapEx/D&A, and Unit Economics tabs."""

from __future__ import annotations

from typing import Any
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from model_data import CHIP_CATALOG, COOLING_TIERS, DEFAULT_INPUTS, SCENARIOS
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    BORDER_GRID,
    BORDER_HDR,
    COL_Q_START,
    FILL_COL_HDR,
    FILL_INPUT,
    FILL_SUBTOTAL,
    FMT_CURR_2,
    FMT_CURR_M,
    FMT_DEC_1,
    FMT_DEC_2,
    FMT_INT,
    FMT_MULT,
    FMT_PCT,
    FMT_PCT_2,
    FONT_NOTE,
    FONT_TBL_HDR,
    add_section_row,
    q_col,
    setup_timeseries_headers,
    style_banner,
    write_cell,
    write_ts_row,
)


def build_assumptions_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("02_Assumptions")
    style_banner(
        ws,
        "02. Global Model Assumptions & Scenario Controls",
        "Single source of truth for physical capacity, CapEx, commercial pricing, OpEx, debt & valuation (Blue = Input)",
        10,
    )
    ws.freeze_panes = "D5"
    widths = {"A": 42, "B": 14, "C": 14, "D": 48, "E": 14, "F": 14, "G": 14, "H": 16, "I": 16, "J": 16}
    for col_l, w in widths.items():
        ws.column_dimensions[col_l].width = w

    for c, txt in [(1, "Parameter / Assumption"), (2, "Units"), (3, "Active Input"), (4, "Benchmark / Modeling Notes")]:
        cell = ws.cell(4, c, txt)
        cell.font = FONT_TBL_HDR
        cell.fill = FILL_COL_HDR
        cell.border = BORDER_HDR
        cell.alignment = ALIGN_CENTER if c in (2, 3) else ALIGN_LEFT

    a_map: dict[str, str] = {}
    ref["assump"] = a_map
    inp = DEFAULT_INPUTS
    r = 5

    def sec(title: str) -> None:
        nonlocal r
        add_section_row(ws, r, title, 10)
        r += 1

    def add_inp(key: str, label: str, unit: str, val: Any, fmt: str, note: str) -> str:
        nonlocal r
        ws.row_dimensions[r].height = 18.5
        write_cell(ws, r, 1, label, border=BORDER_GRID)
        write_cell(ws, r, 2, unit, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, r, 3, val, num_fmt=fmt, is_input=True, bold=True, fill=FILL_INPUT, border=BORDER_GRID)
        c_n = ws.cell(r, 4, note)
        c_n.font = FONT_NOTE
        c_n.border = BORDER_GRID
        coord = f"'02_Assumptions'!$C${r}"
        a_map[key] = coord
        a_map[f"{key}_row"] = str(r)
        r += 1
        return coord

    def add_calc(key: str, label: str, unit: str, formula: str, fmt: str, note: str, bold: bool = False) -> str:
        nonlocal r
        ws.row_dimensions[r].height = 18.5
        write_cell(ws, r, 1, label, bold=bold, fill=FILL_SUBTOTAL if bold else None, border=BORDER_GRID)
        write_cell(ws, r, 2, unit, align=ALIGN_CENTER, fill=FILL_SUBTOTAL if bold else None, border=BORDER_GRID)
        write_cell(ws, r, 3, formula, num_fmt=fmt, bold=bold, fill=FILL_SUBTOTAL if bold else None, border=BORDER_GRID)
        c_n = ws.cell(r, 4, note)
        c_n.font = FONT_NOTE
        if bold:
            c_n.fill = FILL_SUBTOTAL
        c_n.border = BORDER_GRID
        coord = f"'02_Assumptions'!$C${r}"
        a_map[key] = coord
        r += 1
        return coord

    sec("1. Global Operating Mode, Hardware, Cooling & Scenario Selectors")
    add_inp(
        "operating_mode",
        "Operating Mode Selector (1-4)",
        "Code 1-4",
        inp["operating_mode"],
        FMT_INT,
        "1=Self-Build Neocloud, 2=Leased-Colo Neocloud, 3=Full-Stack Token Factory, 4=Pure PropCo Landlord",
    )
    add_inp(
        "primary_chip_id",
        "Gen-1 Primary Chip Architecture (1-9)",
        "SKU 1-9",
        inp["primary_chip_id"],
        FMT_INT,
        "1=H200, 2=B200, 3=GB200 NVL72, 4=GB300 NVL72, 5=Vera Rubin, 6=MI355X, 7=Helios, 8=TPUv7, 9=Trainium3",
    )
    add_inp(
        "refresh_chip_id",
        "Gen-2 Fleet Refresh Chip Architecture (1-9)",
        "SKU 1-9",
        inp["refresh_chip_id"],
        FMT_INT,
        "Deployed at Year-6 fleet refresh (default 5=Vera Rubin NVL72)",
    )
    add_inp(
        "cooling_tier_id",
        "Facility Cooling Architecture Tier (1-4)",
        "Tier 1-4",
        inp["cooling_tier_id"],
        FMT_INT,
        "1=Standard Air, 2=Air+L2A Sidecar, 3=Chiller DLC, 4=Warm-Water Chillerless DLC (ASHRAE W45)",
    )
    add_inp(
        "scenario_id",
        "Active Financial Scenario (1-4)",
        "Scen 1-4",
        inp["scenario_id"],
        FMT_INT,
        "1=Base Case, 2=Upside, 3=Downside, 4=6-Month Energization Delay Stress",
    )
    add_inp(
        "gpu_useful_life_yrs",
        "GPU & Networking GAAP Useful Life",
        "Years",
        inp["gpu_useful_life_yrs"],
        FMT_INT,
        "Peer benchmark: Nebius = 4 yrs, Lambda = 5 yrs, CoreWeave = 6 yrs",
    )
    add_inp(
        "workload_profile_id",
        "Target Inference Workload / SLA Profile (1-4)",
        "Prof 1-4",
        inp["workload_profile_id"],
        FMT_INT,
        "1=Chat 1K/1K @60tps, 2=Reasoning 1K/8K @75tps, 3=Agentic 8K/1K @100tps, 4=Batch @20tps",
    )
    add_inp(
        "use_fp4_precision",
        "Enable Native FP4 / MXFP4 Serving (0/1)",
        "Binary",
        inp["use_fp4_precision"],
        FMT_INT,
        "1=Enable FP4 throughput boost on hardware with native FP4 Tensor/Matrix cores",
    )
    add_inp(
        "enable_yr6_refresh",
        "Enable Mid-Life Fleet Refresh After Contract 1 (0/1)",
        "Binary",
        inp["enable_yr6_refresh"],
        FMT_INT,
        "1=Refresh Gen-1 clusters into Gen-2 SKU after initial 20-qtr contract; 0=Secondary run-off",
    )

    # Derived Mode Flags
    m_row = a_map["operating_mode_row"]
    add_calc(
        "has_propco",
        "Active Flag: Owns / Builds Facility (PropCo)",
        "Flag",
        f"=IF(OR(C{m_row}=1,C{m_row}=3,C{m_row}=4),1,0)",
        FMT_INT,
        "Active in Modes 1, 3, 4",
    )
    add_calc(
        "has_opco",
        "Active Flag: Owns / Operates GPU Fleet (OpCo)",
        "Flag",
        f"=IF(OR(C{m_row}=1,C{m_row}=2,C{m_row}=3),1,0)",
        FMT_INT,
        "Active in Modes 1, 2, 3",
    )
    add_calc(
        "is_leased_colo",
        "Active Flag: Leases Turnkey Colocation (ASC 842)",
        "Flag",
        f"=IF(C{m_row}=2,1,0)",
        FMT_INT,
        "Active in Mode 2",
    )
    add_calc(
        "is_token_mode",
        "Active Flag: Monetizes via Token API (Layer 3)",
        "Flag",
        f"=IF(C{m_row}=3,1,0)",
        FMT_INT,
        "Active in Mode 3",
    )
    add_calc(
        "is_pure_propco",
        "Active Flag: Pure Turnkey Landlord (Layer 1)",
        "Flag",
        f"=IF(C{m_row}=4,1,0)",
        FMT_INT,
        "Active in Mode 4",
    )

    # Scenario Table in Cols E..H on rows 6..13 + Resolved Active Scenario Drivers
    sec("2. Scenario Parameter Matrix & Resolved Active Multipliers")
    scen_hdr_r = r
    ws.cell(scen_hdr_r, 1, "Scenario Driver").font = FONT_TBL_HDR
    ws.cell(scen_hdr_r, 2, "Units").font = FONT_TBL_HDR
    ws.cell(scen_hdr_r, 3, "Active Value").font = FONT_TBL_HDR
    ws.cell(scen_hdr_r, 4, "Scenario Table ->").font = FONT_TBL_HDR
    for c_i in range(1, 5):
        ws.cell(scen_hdr_r, c_i).fill = FILL_COL_HDR
        ws.cell(scen_hdr_r, c_i).border = BORDER_HDR
    for idx_s, sc in enumerate(SCENARIOS):
        col_s = 5 + idx_s
        hc = ws.cell(scen_hdr_r, col_s, f"{sc.scen_id}: {sc.name}")
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_CENTER
        hc.border = BORDER_HDR
    r += 1

    scen_rows = [
        ("scen_price_mult", "Commercial Pricing Multiplier", "x", FMT_DEC_2, [s.price_mult for s in SCENARIOS]),
        ("scen_util_delta", "Spot / Inference Utilization Delta", "%", FMT_PCT, [s.spot_util_delta for s in SCENARIOS]),
        ("scen_capex_mult", "Facility & Hardware CapEx Multiplier", "x", FMT_DEC_2, [s.capex_mult for s in SCENARIOS]),
        (
            "scen_delay_qtrs",
            "Energization / RFS Schedule Slip",
            "Quarters",
            FMT_INT,
            [s.delay_quarters for s in SCENARIOS],
        ),
        ("scen_power_mult", "Electricity Tariff Multiplier", "x", FMT_DEC_2, [s.power_price_mult for s in SCENARIOS]),
        ("scen_spread_bps", "Debt Credit Spread Delta", "bps", FMT_DEC_1, [s.debt_spread_delta_bps for s in SCENARIOS]),
        (
            "scen_retain_delta",
            "Post-Contract Secondary Rate Delta",
            "%",
            FMT_PCT,
            [s.post_contract_retain_delta for s in SCENARIOS],
        ),
    ]
    sc_sel_r = a_map["scenario_id_row"]
    for skey, slbl, sunit, sfmt, svals in scen_rows:
        ws.row_dimensions[r].height = 18.5
        write_cell(ws, r, 1, slbl, border=BORDER_GRID)
        write_cell(ws, r, 2, sunit, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            3,
            f"=INDEX(E{r}:H{r},1,$C${sc_sel_r})",
            num_fmt=sfmt,
            bold=True,
            fill=FILL_SUBTOTAL,
            border=BORDER_GRID,
        )
        write_cell(ws, r, 4, "Selected via INDEX across Cols E:H", border=BORDER_GRID).font = FONT_NOTE
        for idx_s, sv in enumerate(svals):
            write_cell(ws, r, 5 + idx_s, sv, num_fmt=sfmt, is_input=True, fill=FILL_INPUT, border=BORDER_GRID)
        a_map[skey] = f"'02_Assumptions'!$C${r}"
        r += 1

    sec("3. Phased Campus Critical IT Capacity & Base Energization (RFS) Schedule")
    add_inp("phase1_mw", "Phase 1 Critical IT Load", "MW", inp["phase1_mw"], FMT_DEC_1, "Initial anchor data hall")
    add_inp(
        "phase1_rfs_q",
        "Phase 1 Base RFS Quarter (1-40)",
        "Qtr #",
        inp["phase1_rfs_q"],
        FMT_INT,
        "Base energization quarter before delay stress",
    )
    add_inp("phase2_mw", "Phase 2 Critical IT Load", "MW", inp["phase2_mw"], FMT_DEC_1, "Expansion hall 2")
    add_inp(
        "phase2_rfs_q",
        "Phase 2 Base RFS Quarter (1-40)",
        "Qtr #",
        inp["phase2_rfs_q"],
        FMT_INT,
        "Base energization quarter before delay stress",
    )
    add_inp(
        "phase3_mw",
        "Phase 3 Critical IT Load",
        "MW",
        inp["phase3_mw"],
        FMT_DEC_1,
        "Expansion hall 3 (100 MW total campus)",
    )
    add_inp(
        "phase3_rfs_q",
        "Phase 3 Base RFS Quarter (1-40)",
        "Qtr #",
        inp["phase3_rfs_q"],
        FMT_INT,
        "Base energization quarter before delay stress",
    )
    add_calc(
        "total_campus_mw",
        "Total Planned Critical IT Capacity",
        "MW",
        f"=C{a_map['phase1_mw_row']}+C{a_map['phase2_mw_row']}+C{a_map['phase3_mw_row']}",
        FMT_DEC_1,
        "Sum of Phases 1-3",
        bold=True,
    )
    add_calc(
        "eff_p1_rfs_q",
        "Effective Phase 1 RFS Quarter (incl. Delay)",
        "Qtr #",
        f"=C{a_map['phase1_rfs_q_row']}+{a_map['scen_delay_qtrs'].split('!')[1]}",
        FMT_INT,
        "Base RFS + Scenario Delay",
    )
    add_calc(
        "eff_p2_rfs_q",
        "Effective Phase 2 RFS Quarter (incl. Delay)",
        "Qtr #",
        f"=C{a_map['phase2_rfs_q_row']}+{a_map['scen_delay_qtrs'].split('!')[1]}",
        FMT_INT,
        "Base RFS + Scenario Delay",
    )
    add_calc(
        "eff_p3_rfs_q",
        "Effective Phase 3 RFS Quarter (incl. Delay)",
        "Qtr #",
        f"=C{a_map['phase3_rfs_q_row']}+{a_map['scen_delay_qtrs'].split('!')[1]}",
        FMT_INT,
        "Base RFS + Scenario Delay",
    )

    sec("4. Facility Development (PropCo), Tax Exemption & Lease Terms")
    add_inp(
        "land_interconnect_m_mw",
        "Powered Land & Substation Interconnect Cost",
        "$M / MW",
        inp["land_interconnect_m_mw"],
        FMT_CURR_2,
        "NOVA/Prime powered land + substation basis",
    )
    add_inp(
        "core_shell_m_mw",
        "Core & Shell Civil / Structural Cost",
        "$M / MW",
        inp["core_shell_m_mw"],
        FMT_CURR_2,
        "~12-14% of turnkey build (Houlihan Lokey / T&T)",
    )
    add_inp(
        "base_mep_m_mw",
        "Base Electrical & Mechanical (Air Baseline)",
        "$M / MW",
        inp["base_mep_m_mw"],
        FMT_CURR_2,
        "Scaled by Cooling Tier MEP multiplier & CDU loop",
    )
    add_inp(
        "build_quarters",
        "Construction S-Curve Duration per Phase",
        "Quarters",
        inp["build_quarters"],
        FMT_INT,
        "Quarters of construction draw leading up to RFS",
    )
    add_inp(
        "sales_tax_rate",
        "State & Local Statutory Sales Tax Rate",
        "%",
        inp["sales_tax_rate"],
        FMT_PCT_2,
        "Applied to non-exempt MEP & IT equipment",
    )
    add_inp(
        "dc_tax_exemption_pct",
        "Data Center Tax Incentive Exemption Share",
        "%",
        inp["dc_tax_exemption_pct"],
        FMT_PCT,
        "% of qualified MEP/IT gear exempt from sales tax",
    )
    add_calc(
        "eff_sales_tax_mult",
        "Effective After-Exemption Equipment Tax Multiplier",
        "x",
        f"=1+C{a_map['sales_tax_rate_row']}*(1-C{a_map['dc_tax_exemption_pct_row']})",
        FMT_DEC_2,
        "1 + SalesTax * (1 - Exemption%)",
    )
    add_inp(
        "shell_life_yrs",
        "Core & Shell GAAP Useful Life",
        "Years",
        inp["shell_life_yrs"],
        FMT_INT,
        "25-40 yr REIT/PropCo standard",
    )
    add_inp(
        "mep_life_yrs",
        "Electrical, Mechanical & Cooling Useful Life",
        "Years",
        inp["mep_life_yrs"],
        FMT_INT,
        "15 yr MEP useful life",
    )
    add_inp(
        "maint_capex_pct_rev",
        "Recurring Facility Maintenance CapEx (% Rev)",
        "%",
        inp["maint_capex_pct_rev"],
        FMT_PCT_2,
        "Deducted in REIT AFFO & Lender CFADS",
    )
    add_inp(
        "propco_lease_kw_mo",
        "PropCo Base Triple-Net Lease Rate",
        "$/kW-mo",
        inp["propco_lease_kw_mo"],
        FMT_CURR_2,
        "~$1.82M/MW/yr base (APLD/CoreWeave benchmark)",
    )
    add_inp(
        "propco_annual_escalator",
        "Annual Lease Escalator",
        "%",
        inp["propco_annual_escalator"],
        FMT_PCT_2,
        "2-3% standard hyperscale/AI lease escalator",
    )
    add_inp(
        "propco_nnn_passthrough",
        "Electricity Pass-Through Recovery (NNN)",
        "%",
        inp["propco_nnn_passthrough"],
        FMT_PCT,
        "100% metered power pass-through on NNN leases",
    )
    add_inp(
        "cross_connect_rack_mo",
        "Interconnection / Cross-Connect Fee",
        "$/rack-mo",
        inp["cross_connect_rack_mo"],
        FMT_CURR_2,
        "High-margin recurring fiber cross-connects",
    )

    sec("5. Compute Fleet, Backlog / RPO, Prepayments & ASC 842 Colocation")
    add_inp(
        "compute_it_share",
        "Compute Racks Share of Critical IT Power",
        "%",
        inp["compute_it_share"],
        FMT_PCT,
        "Remainder supports spine switches, storage & management",
    )
    add_inp(
        "rma_spare_buffer",
        "Hot-Spare / RMA Non-Billable GPU Buffer",
        "%",
        inp["rma_spare_buffer"],
        FMT_PCT_2,
        "2-5% fleet held for RMA swap & burn-in",
    )
    add_inp(
        "committed_share",
        "Committed Take-or-Pay Capacity Share",
        "%",
        inp["committed_share"],
        FMT_PCT,
        "CoreWeave ~98% committed; blended neocloud 85%",
    )
    add_inp(
        "contract_term_qtrs",
        "Committed Compute Contract Duration",
        "Quarters",
        inp["contract_term_qtrs"],
        FMT_INT,
        "20 quarters = 5-year weighted avg committed term",
    )
    add_inp(
        "customer_prepay_pct",
        "Upfront Customer Prepayment (% Committed CapEx)",
        "%",
        inp["customer_prepay_pct"],
        FMT_PCT,
        "20%-100% CapEx prepay (IREN 20%, Nebius 50-100%)",
    )
    add_inp(
        "spot_base_util",
        "On-Demand / Spot Pool Base Utilization",
        "%",
        inp["spot_base_util"],
        FMT_PCT,
        "Utilization on uncontracted capacity",
    )
    add_inp(
        "secondary_rate_retain",
        "Post-Contract Secondary Rental Rate Retention",
        "%",
        inp["secondary_rate_retain"],
        FMT_PCT,
        "Year 6+ rate retention if unrefreshed",
    )
    add_inp(
        "hw_vendor_deposit_pct",
        "OEM / GPU Vendor Prepayment Deposit",
        "%",
        inp["hw_vendor_deposit_pct"],
        FMT_PCT,
        "Paid 2 quarters prior to tranche RFS",
    )
    add_inp(
        "unpaid_capex_ap_pct",
        "CapEx Incurred-but-Unpaid Quarter-End AP",
        "%",
        inp["unpaid_capex_ap_pct"],
        FMT_PCT,
        "Settled in cash 1 quarter after delivery",
    )
    add_inp(
        "colo_rent_kw_mo",
        "Leased Turnkey Colocation Rate (Mode 2)",
        "$/kW-mo",
        inp["colo_rent_kw_mo"],
        FMT_CURR_2,
        "Paid to third-party landlord when Mode = 2",
    )
    add_inp(
        "colo_lease_term_qtrs",
        "Colocation Lease Term (ASC 842)",
        "Quarters",
        inp["colo_lease_term_qtrs"],
        FMT_INT,
        "40 quarters = 10-year colocation lease",
    )
    add_inp(
        "asc842_discount_rate",
        "ASC 842 Incremental Borrowing Rate",
        "%",
        inp["asc842_discount_rate"],
        FMT_PCT_2,
        "Used to discount ROU Lease Asset & Liability at RFS",
    )

    sec("6. Token Factory / Managed Inference Pricing & Serving Multipliers")
    add_inp(
        "input_price_m_tok",
        "API Uncached Input Token Price",
        "$ / 1M Tok",
        inp["input_price_m_tok"],
        FMT_CURR_2,
        "Enterprise/API blended input rate",
    )
    add_inp(
        "cached_input_disc",
        "Prompt-Cached Input Price Ratio",
        "% of Input",
        inp["cached_input_disc"],
        FMT_PCT,
        "Cached tokens billed at 20% of uncached rate",
    )
    add_inp(
        "output_price_m_tok",
        "API Output Decode Token Price",
        "$ / 1M Tok",
        inp["output_price_m_tok"],
        FMT_CURR_2,
        "Decode bandwidth-bound premium pricing",
    )
    add_inp(
        "output_token_share",
        "Output Tokens Share of Total Token Volume",
        "%",
        inp["output_token_share"],
        FMT_PCT_2,
        "8% decode / 92% prefill input (agentic/coding mix)",
    )
    add_inp(
        "prompt_cache_hit_rate",
        "Prompt Prefix Cache Hit Rate",
        "%",
        inp["prompt_cache_hit_rate"],
        FMT_PCT,
        "65%-90% typical in multi-turn agentic workloads",
    )
    add_inp(
        "fp4_throughput_mult",
        "Native FP4 / MXFP4 Serving Throughput Uplift",
        "x",
        inp["fp4_throughput_mult"],
        FMT_DEC_2,
        "Applied only if chip supports native FP4 & toggle=1",
    )
    add_inp(
        "pd_disagg_mult",
        "Prefill/Decode Disagg + Speculative Decoding Mult",
        "x",
        inp["pd_disagg_mult"],
        FMT_DEC_2,
        "vLLM / SGLang / Dynamo PD-disagg & MTP uplift",
    )
    add_inp(
        "inference_fleet_util",
        "24/7 Latency-Bounded Serving Utilization",
        "%",
        inp["inference_fleet_util"],
        FMT_PCT,
        "Practical diurnal ceiling (~45%-65%) before TTFT spikes",
    )
    add_calc(
        "blended_tok_price",
        "Effective Realized Revenue per 1M Total Tokens",
        "$ / 1M Tok",
        f"=((1-C{a_map['output_token_share_row']})*C{a_map['input_price_m_tok_row']}*((1-C{a_map['prompt_cache_hit_rate_row']})+C{a_map['prompt_cache_hit_rate_row']}*C{a_map['cached_input_disc_row']})+C{a_map['output_token_share_row']}*C{a_map['output_price_m_tok_row']})*{a_map['scen_price_mult'].split('!')[1]}",
        FMT_CURR_2,
        "Blended across input/output mix, cache hits & scenario",
        bold=True,
    )

    sec("7. Power Procurement & Operating Cost Assumptions")
    add_inp(
        "grid_power_mwh",
        "Utility Grid Firm Electricity Tariff",
        "$ / MWh",
        inp["grid_power_mwh"],
        FMT_CURR_2,
        "$62/MWh = $0.062/kWh industrial tariff",
    )
    add_inp(
        "btm_gas_share",
        "Behind-the-Meter (BTM) Gas Generation Share",
        "%",
        inp["btm_gas_share"],
        FMT_PCT,
        "On-site turbine/fuel-cell bridge share",
    )
    add_inp(
        "btm_power_mwh",
        "Behind-the-Meter All-In Generation Cost",
        "$ / MWh",
        inp["btm_power_mwh"],
        FMT_CURR_2,
        "Fuel + O&M per MWh",
    )
    add_inp(
        "power_annual_esc",
        "Annual Electricity Tariff Escalation",
        "%",
        inp["power_annual_esc"],
        FMT_PCT_2,
        "Annual power inflation",
    )
    add_calc(
        "blended_base_mwh",
        "Year-1 Blended Electricity Cost",
        "$ / MWh",
        f"=((1-C{a_map['btm_gas_share_row']})*C{a_map['grid_power_mwh_row']}+C{a_map['btm_gas_share_row']}*C{a_map['btm_power_mwh_row']})*{a_map['scen_power_mult'].split('!')[1]}",
        FMT_CURR_2,
        "Grid + BTM weighted power rate x Scenario",
        bold=True,
    )
    add_inp(
        "water_chem_mwh",
        "Cooling Water, Glycol & Loop Treatment",
        "$ / MWh",
        inp["water_chem_mwh"],
        FMT_CURR_2,
        "WUE & closed-loop dielectric/PG-25 maintenance",
    )
    add_inp(
        "dc_ops_staff_mw_yr",
        "Site Technicians, Critical Ops & Security",
        "$M/MW-yr",
        inp["dc_ops_staff_mw_yr"],
        FMT_CURR_2,
        "24x7 facility & rack hands-on staffing",
    )
    add_inp(
        "rma_maint_pct_it",
        "Hardware Maintenance, Optics & Spare Parts",
        "% IT BOM/yr",
        inp["rma_maint_pct_it"],
        FMT_PCT_2,
        "Annualized % of active gross IT BOM",
    )
    add_inp(
        "prop_tax_ins_mw_yr",
        "Property Tax & Facility Insurance",
        "$M/MW-yr",
        inp["prop_tax_ins_mw_yr"],
        FMT_CURR_2,
        "Incurred when owning facility (has_propco=1)",
    )
    add_inp(
        "sre_infra_pct_rev",
        "Cloud Orchestration & SRE Personnel (% Rev)",
        "%",
        inp["sre_infra_pct_rev"],
        FMT_PCT_2,
        "Reported in Technology & Infrastructure",
    )
    add_inp(
        "rd_base_qtr_m",
        "Platform R&D Fixed Base",
        "$M / Qtr",
        inp["rd_base_qtr_m"],
        FMT_CURR_2,
        "$0 in Pure PropCo Mode 4",
    )
    add_inp(
        "rd_pct_rev",
        "Platform R&D Variable (% Rev)",
        "%",
        inp["rd_pct_rev"],
        FMT_PCT_2,
        "Software, kernel & cluster orchestration R&D",
    )
    add_inp(
        "sga_base_qtr_m",
        "Corporate SG&A Fixed Base",
        "$M / Qtr",
        inp["sga_base_qtr_m"],
        FMT_CURR_2,
        "$1.5M/qtr in Pure PropCo Mode 4",
    )
    add_inp(
        "sga_pct_rev",
        "Sales, Deal-Desk & G&A Variable (% Rev)",
        "%",
        inp["sga_pct_rev"],
        FMT_PCT_2,
        "Includes enterprise sales commissions",
    )
    add_inp(
        "ar_days",
        "Accounts Receivable Days (DSO on Cash Billed)",
        "Days",
        inp["ar_days"],
        FMT_DEC_1,
        "Applied to non-prepaid billed revenue",
    )
    add_inp(
        "ap_days",
        "Operating Accounts Payable Days (DPO)",
        "Days",
        inp["ap_days"],
        FMT_DEC_1,
        "Applied to cash COGS + cash OpEx",
    )

    sec("8. Capital Markets, Lender Covenants, Tax & Valuation Parameters")
    add_inp(
        "base_sofr",
        "Benchmark Reference Rate (SOFR)",
        "%",
        inp["base_sofr"],
        FMT_PCT_2,
        "Base floating rate for project & DDTL debt",
    )
    add_inp(
        "propco_max_ltc",
        "PropCo Construction / Term Loan Max LTC",
        "%",
        inp["propco_max_ltc"],
        FMT_PCT,
        "65-80% LTC market band",
    )
    add_inp(
        "propco_spread_bps",
        "PropCo Debt Credit Spread over SOFR",
        "bps",
        inp["propco_spread_bps"],
        FMT_DEC_1,
        "200-300 bps w/ anchor lease",
    )
    add_inp(
        "propco_amort_qtrs",
        "PropCo Term Loan Amortization Schedule",
        "Quarters",
        inp["propco_amort_qtrs"],
        FMT_INT,
        "80 quarters = 20-yr amortization post-campus RFS",
    )
    add_inp(
        "propco_min_dscr_cov",
        "Lender Minimum DSCR Covenant Target",
        "x",
        inp["propco_min_dscr_cov"],
        FMT_MULT,
        "1.25x minimum coverage threshold",
    )
    add_inp(
        "propco_min_debt_yield",
        "Lender Minimum Debt Yield Target",
        "%",
        inp["propco_min_debt_yield"],
        FMT_PCT_2,
        "Annualized EBITDA/NOI divided by Total Debt",
    )
    add_inp(
        "enable_pref_equity",
        "Enable PropCo Perpetual Preferred Tranche (0/1)",
        "Binary",
        inp["enable_pref_equity"],
        FMT_INT,
        "APLD / Macquarie structured preferred style",
    )
    add_inp(
        "pref_share_of_fac",
        "Preferred Equity Share of Facility Build",
        "%",
        inp["pref_share_of_fac"],
        FMT_PCT,
        "10-20% structured preferred layer",
    )
    add_inp(
        "pref_pik_div_rate",
        "Preferred Dividend Rate (PIK in Build, Cash Post)",
        "%",
        inp["pref_pik_div_rate"],
        FMT_PCT_2,
        "12.75% semi-annual/quarterly benchmark",
    )
    add_inp(
        "pref_moic_floor",
        "Preferred Equity Liquidation MOIC Floor",
        "x",
        inp["pref_moic_floor"],
        FMT_MULT,
        "1.80x minimum multiple at exit",
    )
    add_inp(
        "ddtl_advance_rate",
        "GPU DDTL Advance Rate (% Unprepaid IT CapEx)",
        "%",
        inp["ddtl_advance_rate"],
        FMT_PCT,
        "Gated on signed take-or-pay RPO",
    )
    add_inp(
        "ddtl_spread_bps",
        "GPU DDTL Credit Spread over SOFR",
        "bps",
        inp["ddtl_spread_bps"],
        FMT_DEC_1,
        "SOFR + 225-350 bps (DDTL 4.0 benchmark)",
    )
    add_inp(
        "ddtl_amort_qtrs",
        "GPU DDTL Amortization Tenor",
        "Quarters",
        inp["ddtl_amort_qtrs"],
        FMT_INT,
        "16 qtrs (4 yrs) — amortizes inside 5-yr contract",
    )
    add_inp(
        "debt_upfront_fee_pct",
        "Upfront Debt Arrangement / Structuring Fee",
        "%",
        inp["debt_upfront_fee_pct"],
        FMT_PCT_2,
        "Capitalized & amortized over 20 quarters",
    )
    add_inp(
        "fee_amort_qtrs",
        "Debt Issuance Cost Amortization Period",
        "Quarters",
        inp["fee_amort_qtrs"],
        FMT_INT,
        "20 quarters",
    )
    add_inp(
        "corp_tax_rate",
        "Effective Corporate Income Tax Rate",
        "%",
        inp["corp_tax_rate"],
        FMT_PCT,
        "Federal + blended state corporate rate",
    )
    add_inp(
        "year1_bonus_depr_pct",
        "Year-1 Accelerated Tax Bonus Depreciation",
        "%",
        inp["year1_bonus_depr_pct"],
        FMT_PCT,
        "Creates early cash-tax shield & Deferred Tax Liab",
    )
    add_inp(
        "min_cash_buffer_m",
        "Minimum Operating Cash Balance Floor",
        "$M",
        inp["min_cash_buffer_m"],
        FMT_CURR_M,
        "Sponsor equity auto-funds shortfalls below floor",
    )
    add_inp(
        "cash_sweep_threshold_m",
        "Excess Cash Distribution Threshold",
        "$M",
        inp["cash_sweep_threshold_m"],
        FMT_CURR_M,
        "Surplus cash above threshold swept post-ramp",
    )
    add_inp(
        "common_dist_sweep_pct",
        "Quarterly Distributable Surplus Sweep Share",
        "%",
        inp["common_dist_sweep_pct"],
        FMT_PCT,
        "% of excess cash distributed to Sponsor Equity",
    )
    add_inp(
        "wacc",
        "Weighted Average Cost of Capital (WACC)",
        "%",
        inp["wacc"],
        FMT_PCT_2,
        "Hurdle rate for Unlevered Project NPV",
    )
    add_inp(
        "cost_of_equity",
        "Levered Cost of Equity (Ke)",
        "%",
        inp["cost_of_equity"],
        FMT_PCT_2,
        "Hurdle rate for Levered Sponsor NPV",
    )
    add_inp(
        "exit_cap_rate",
        "PropCo Exit Capitalization Rate",
        "%",
        inp["exit_cap_rate"],
        FMT_PCT_2,
        "Applied to Year-10 NOI in Mode 4 (5.0%-7.25% comp)",
    )
    add_inp(
        "exit_ebitda_mult",
        "Neocloud / Token Terminal EV/EBITDA Multiple",
        "x",
        inp["exit_ebitda_mult"],
        FMT_MULT,
        "Conservative hardware-adjusted terminal multiple",
    )
    add_inp(
        "terminal_method",
        "Terminal Valuation Method (1=Mult/Cap, 2=Salvage)",
        "Code 1-2",
        inp["terminal_method"],
        FMT_INT,
        "Toggle exit multiple/cap rate vs. liquidation run-off",
    )
    add_inp(
        "hw_salvage_pct",
        "End-of-Horizon Hardware Salvage (% Active BOM)",
        "%",
        inp["hw_salvage_pct"],
        FMT_PCT,
        "Used when Terminal Method = 2",
    )


def build_chip_cooling_specs_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("03_Chip_Cooling_Specs")
    style_banner(
        ws,
        "03. Accelerator Token Performance & Facility Cooling Reference Library",
        "Engineering-to-finance specs across 9 chip architectures & 4 cooling tiers — drives space, slab, PUE, CapEx & token output",
        28,
    )
    ws.freeze_panes = "D6"

    s_map: dict[str, Any] = {}
    ref["specs"] = s_map
    a = ref["assump"]

    add_section_row(ws, 4, "1. Accelerator & Rack Architecture Catalog (SKUs 1-9)", 28)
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
    ]
    ws.row_dimensions[5].height = 22
    for c_idx, h_txt in enumerate(chip_headers, start=1):
        hc = ws.cell(5, c_idx, h_txt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_CENTER if c_idx not in (2, 3, 4) else ALIGN_LEFT
        hc.border = BORDER_HDR

    # Put the 4 raw workload TPS columns in Cols AC..AF (cols 29..32) so Col AA (col 27) computes dynamic Eff Tok/s/Chip!
    extra_headers = ["TPS Chat (60)", "TPS Reason (75)", "TPS Agent (100)", "TPS Batch (20)"]
    for idx_e, eh in enumerate(extra_headers, start=29):
        hc = ws.cell(5, idx_e, eh)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_CENTER
        hc.border = BORDER_HDR

    r_chip_start = 6
    for idx, ch in enumerate(CHIP_CATALOG):
        r = r_chip_start + idx
        ws.row_dimensions[r].height = 18.5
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

        # Col 28 (AB): MoE Domain Efficiency
        write_cell(ws, r, 28, ch.moe_domain_factor, num_fmt=FMT_PCT, is_input=True, border=BORDER_GRID)
        # Cols 29..32 (AC..AF): Base TPS across 4 workloads
        for off, tv in enumerate((ch.tps_chat, ch.tps_reasoning, ch.tps_agentic, ch.tps_batch)):
            write_cell(ws, r, 29 + off, tv, num_fmt=FMT_INT, is_input=True, border=BORDER_GRID)

        # Col 27 (AA): Dynamic Effective Tokens/sec/Chip based on active Workload, FP4 toggle, PD-disagg & MoE domain!
        wl = a["workload_profile_id"]
        fp4_on = a["use_fp4_precision"]
        fp4_m = a["fp4_throughput_mult"]
        pd_m = a["pd_disagg_mult"]
        eff_tps_f = (
            f"=INDEX(AC{r}:AF{r},1,{wl})"
            f"*IF(AND({fp4_on}=1,L{r}=1),{fp4_m},1)"
            f"*{pd_m}"
            f"*IF(OR({wl}=2,{wl}=3),AB{r},0.85+0.15*AB{r})"
        )
        write_cell(ws, r, 27, eff_tps_f, num_fmt=FMT_INT, bold=True, fill=FILL_SUBTOTAL, border=BORDER_GRID)

    r_chip_end = r_chip_start + len(CHIP_CATALOG) - 1
    s_map["chip_start_r"] = r_chip_start
    s_map["chip_end_r"] = r_chip_end

    # Section 2: Facility Cooling Tiers (Rows 17..22)
    r_cool_sec = 17
    add_section_row(ws, r_cool_sec, "2. Facility Cooling Architecture Tiers (Tiers 1-4)", 12)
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
    ]
    ws.row_dimensions[18].height = 20
    for c_i, ch_txt in enumerate(cool_headers, start=1):
        hc = ws.cell(18, c_i, ch_txt)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_LEFT if c_i in (2, 3) else ALIGN_CENTER
        hc.border = BORDER_HDR

    r_cool_start = 19
    for idx_c, ct in enumerate(COOLING_TIERS):
        rc = r_cool_start + idx_c
        ws.row_dimensions[rc].height = 18.5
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
        ]
        for c_i, (v, fmt, inp_flag) in enumerate(cvals, start=1):
            write_cell(ws, rc, c_i, v, num_fmt=fmt, is_input=inp_flag, border=BORDER_GRID)
    r_cool_end = r_cool_start + len(COOLING_TIERS) - 1
    s_map["cool_start_r"] = r_cool_start
    s_map["cool_end_r"] = r_cool_end

    # Section 3: Resolved Active Hardware, Cooling & Facility Physics Block (Rows 25+)
    add_section_row(ws, 24, "3. Resolved Active Hardware (Gen-1 & Gen-2) and Facility Engineering Parameters", 10)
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

    rr = 26
    g1_sel = a["primary_chip_id"]
    g2_sel = a["refresh_chip_id"]
    ct_sel = a["cooling_tier_id"]

    def add_res(
        key: str, label: str, unit: str, f_g1: str, f_g2: str | None, fmt: str, note: str, bold: bool = False
    ) -> None:
        nonlocal rr
        ws.row_dimensions[rr].height = 18.5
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
        s_map[key] = f"'03_Chip_Cooling_Specs'!$C${rr}"
        if f_g2 is not None:
            s_map[f"{key}_g2"] = f"'03_Chip_Cooling_Specs'!$D${rr}"
        s_map[f"{key}_r"] = rr
        rr += 1

    cs, ce = r_chip_start, r_chip_end
    ts, te = r_cool_start, r_cool_end

    add_res(
        "chips_per_rack",
        "Chips per Compute Rack",
        "Chips",
        f"=INDEX(E{cs}:E{ce},{g1_sel})",
        f"=INDEX(E{cs}:E{ce},{g2_sel})",
        FMT_INT,
        "Accelerators per rack",
    )
    add_res(
        "rack_it_kw",
        "Steady-State Nameplate IT Power per Rack",
        "kW",
        f"=INDEX(F{cs}:F{ce},{g1_sel})",
        f"=INDEX(F{cs}:F{ce},{g2_sel})",
        FMT_DEC_1,
        "Sets racks per MW & colo kW",
    )
    add_res(
        "rack_weight_kg",
        "Wet Rack Weight (incl. Manifolds/Coolant)",
        "kg",
        f"=INDEX(Q{cs}:Q{ce},{g1_sel})",
        f"=INDEX(Q{cs}:Q{ce},{g2_sel})",
        FMT_INT,
        "Checked against slab rating",
    )
    add_res(
        "width_mult",
        "Rack Enclosure Width Multiplier",
        "x",
        f"=INDEX(S{cs}:S{ce},{g1_sel})",
        f"=INDEX(S{cs}:S{ce},{g2_sel})",
        FMT_DEC_2,
        "1.35x for OCP ORW double-wide",
    )
    add_res(
        "racks_per_cdu",
        "Compute Racks per 1.8 MW In-Row CDU",
        "Racks",
        f"=INDEX(T{cs}:T{ce},{g1_sel})",
        f"=INDEX(T{cs}:T{ce},{g2_sel})",
        FMT_INT,
        "0 if air-cooled",
    )
    add_res(
        "deployed_rack_m",
        "All-In Deployed IT Cost per Rack (BOM + Fabric)",
        "$M / Rack",
        f"=INDEX(U{cs}:U{ce},{g1_sel})+INDEX(V{cs}:V{ce},{g1_sel})",
        f"=INDEX(U{cs}:U{ce},{g2_sel})+INDEX(V{cs}:V{ce},{g2_sel})",
        FMT_CURR_2,
        "Server BOM + switches/optics/storage",
    )
    add_res(
        "commit_rate_hr",
        "Committed Contract Base Rate",
        "$/Chip-hr",
        f"=INDEX(W{cs}:W{ce},{g1_sel})",
        f"=INDEX(W{cs}:W{ce},{g2_sel})",
        FMT_CURR_2,
        "Multi-year take-or-pay rate",
    )
    add_res(
        "spot_rate_hr",
        "On-Demand / Spot Base Rate",
        "$/Chip-hr",
        f"=INDEX(X{cs}:X{ce},{g1_sel})",
        f"=INDEX(X{cs}:X{ce},{g2_sel})",
        FMT_CURR_2,
        "Spot/burst rate",
    )
    add_res(
        "train_lf",
        "Training Workload Thermal Load Factor",
        "% TDP",
        f"=INDEX(Y{cs}:Y{ce},{g1_sel})",
        f"=INDEX(Y{cs}:Y{ce},{g2_sel})",
        FMT_PCT,
        "Avg metered power / TDP",
    )
    add_res(
        "infer_lf",
        "Inference Workload Thermal Load Factor",
        "% TDP",
        f"=INDEX(Z{cs}:Z{ce},{g1_sel})",
        f"=INDEX(Z{cs}:Z{ce},{g2_sel})",
        FMT_PCT,
        "Memory-bound decode power draw",
    )
    add_res(
        "eff_tps",
        "Effective Realized Throughput per Chip",
        "Tok/s/Chip",
        f"=INDEX(AA{cs}:AA{ce},{g1_sel})",
        f"=INDEX(AA{cs}:AA{ce},{g2_sel})",
        FMT_INT,
        "Adjusted for SLA, FP4, PD-disagg & domain",
        bold=True,
    )
    add_res(
        "racks_per_mw",
        "Compute Racks per 1.0 MW Critical IT",
        "Racks/MW",
        f"=(1000*{a['compute_it_share']})/C{s_map['rack_it_kw_r']}",
        f"=(1000*{a['compute_it_share']})/D{s_map['rack_it_kw_r']}",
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

    # Cooling & Facility Structural Resolution
    add_res(
        "max_native_kw",
        "Selected Cooling Tier Native Rack Limit",
        "kW/Rack",
        f"=INDEX(H{ts}:H{te},{ct_sel})",
        None,
        FMT_DEC_1,
        "Above this requires liquid retrofit",
    )
    add_res(
        "needs_retrofit",
        "Cooling Auto-Retrofit Trigger (Rack > Hall Limit)",
        "Flag 0/1",
        f"=IF(AND({a['has_opco']}=1,C{s_map['rack_it_kw_r']}>C{s_map['max_native_kw_r']}),1,0)",
        None,
        FMT_INT,
        "1 = Adds liquid retrofit CapEx & PUE adj",
    )
    add_res(
        "eff_pue",
        "Effective Facility PUE",
        "PUE",
        f"=INDEX(D{ts}:D{te},{ct_sel})-IF(AND(C{s_map['needs_retrofit_r']}=1,{ct_sel}=1),0.08,0)",
        None,
        FMT_DEC_2,
        "Total Utility MW / Critical IT MW",
        bold=True,
    )
    add_res(
        "retrofit_m_mw",
        "Cooling Compatibility Retrofit CapEx Penalty",
        "$M / MW",
        f"=IF(C{s_map['needs_retrofit_r']}=1,IF({ct_sel}=1,0.75,0.35),0)",
        None,
        FMT_CURR_2,
        "Triggered if high-kW DLC rack placed in air tier",
    )
    add_res(
        "slab_rating_kg",
        "Base Hall Structural Slab Rating",
        "kg/Rack",
        f"=INDEX(I{ts}:I{te},{ct_sel})",
        None,
        FMT_INT,
        "Max wet rack weight before slab reinforcement",
    )
    add_res(
        "slab_upg_m_mw",
        "Structural Slab Reinforcement CapEx",
        "$M / MW",
        f"=IF(AND({a['has_opco']}=1,MAX(C{s_map['rack_weight_kg_r']},D{s_map['rack_weight_kg_r']})>C{s_map['slab_rating_kg_r']}),0.18,0)",
        None,
        FMT_CURR_2,
        "Reinforced slab-on-grade upgrade",
    )
    add_res(
        "land_shell_m_mw",
        "Facility Land + Core & Shell Cost per MW",
        "$M / MW",
        f"=({a['land_interconnect_m_mw']}+{a['core_shell_m_mw']})*{a['scen_capex_mult']}+C{s_map['slab_upg_m_mw_r']}",
        None,
        FMT_CURR_2,
        "Includes slab upgrade if triggered",
    )
    add_res(
        "mep_m_mw",
        "Facility Electrical, Mechanical & CDU Cost per MW",
        "$M / MW",
        f"=({a['base_mep_m_mw']}*INDEX(E{ts}:E{te},{ct_sel})+INDEX(F{ts}:F{te},{ct_sel})+C{s_map['retrofit_m_mw_r']})*{a['scen_capex_mult']}*{a['eff_sales_tax_mult']}",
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
        "Year-6 Refresh Busway/CDU Repowering Upgrade",
        "$M / MW",
        f"=MAX(0,(D{s_map['rack_it_kw_r']}-C{s_map['rack_it_kw_r']})/100)*0.45*{a['scen_capex_mult']}",
        None,
        FMT_CURR_2,
        "Incremental MEP when upgrading to higher-kW Gen-2 racks",
    )
    add_res(
        "sidecar_pen",
        "Sidecar CDU Adjacent Rack-Slot Penalty",
        "%",
        f"=INDEX(G{ts}:G{te},{ct_sel})",
        None,
        FMT_PCT,
        "Floor slot loss in Tier B L2A halls",
    )
    add_res(
        "ws_sqft_rack",
        "White-Space SqFt per Rack Position",
        "SqFt",
        f"=INDEX(J{ts}:J{te},{ct_sel})",
        None,
        FMT_DEC_1,
        "Includes hot/cold & rigging aisles",
    )
    add_res(
        "mep_area_ratio",
        "MEP & Yard Support Area Multiplier",
        "x",
        f"=INDEX(K{ts}:K{te},{ct_sel})",
        None,
        FMT_DEC_2,
        "Gross SqFt = WhiteSpace * (1 + Ratio)",
    )

    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 15
    ws.column_dimensions["C"].width = 34
    ws.column_dimensions["D"].width = 14
    ws.column_dimensions["E"].width = 36
    for col_i in range(6, 33):
        ws.column_dimensions[get_column_letter(col_i)].width = 13


def build_capacity_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("04_Capacity_Space_Power")
    setup_timeseries_headers(
        ws,
        "04. Physical Capacity, Space, Cooling & Metered Power Schedule",
        "Quarterly physics-to-finance engine: Utility MW -> PUE -> Critical IT MW -> Racks, CDUs & SqFt -> Billable Chips -> Metered MWh & Tokens",
    )
    c_map: dict[str, int] = {}
    ref["cap"] = c_map
    a = ref["assump"]
    s = ref["specs"]

    r = 6
    add_section_row(ws, r, "1. Phased Campus Energization & Megawatt Envelope")
    r += 1

    # Phase 1, 2, 3 active Critical IT MW
    c_map["p1_mw"] = write_ts_row(
        ws,
        r,
        "Phase 1 Active Critical IT Capacity",
        "MW",
        "Live from Effective Phase 1 RFS",
        lambda q, cl, pl: f"=IF({cl}$5>={a['eff_p1_rfs_q']},{a['phase1_mw']},0)",
        FMT_DEC_1,
        "end",
    )
    r += 1
    c_map["p2_mw"] = write_ts_row(
        ws,
        r,
        "Phase 2 Active Critical IT Capacity",
        "MW",
        "Live from Effective Phase 2 RFS",
        lambda q, cl, pl: f"=IF({cl}$5>={a['eff_p2_rfs_q']},{a['phase2_mw']},0)",
        FMT_DEC_1,
        "end",
    )
    r += 1
    c_map["p3_mw"] = write_ts_row(
        ws,
        r,
        "Phase 3 Active Critical IT Capacity",
        "MW",
        "Live from Effective Phase 3 RFS",
        lambda q, cl, pl: f"=IF({cl}$5>={a['eff_p3_rfs_q']},{a['phase3_mw']},0)",
        FMT_DEC_1,
        "end",
    )
    r += 1
    c_map["active_it_mw"] = write_ts_row(
        ws,
        r,
        "Total Energized Critical IT Load",
        "MW",
        "Sum of Phases 1-3",
        lambda q, cl, pl: f"=SUM({cl}{c_map['p1_mw']}:{cl}{c_map['p3_mw']})",
        FMT_DEC_1,
        "end",
        is_subtotal=True,
    )
    r += 1
    c_map["eff_pue"] = write_ts_row(
        ws,
        r,
        "Effective Facility PUE",
        "PUE",
        "From Cooling Tier & Retrofit Resolver",
        lambda q, cl, pl: f"=IF({cl}{c_map['active_it_mw']}>0,{s['eff_pue']},0)",
        FMT_DEC_2,
        "end",
    )
    r += 1
    c_map["utility_mw"] = write_ts_row(
        ws,
        r,
        "Total Provisioned Utility Power",
        "MW",
        "Critical IT MW x Effective PUE",
        lambda q, cl, pl: f"={cl}{c_map['active_it_mw']}*{s['eff_pue']}",
        FMT_DEC_1,
        "end",
        is_total=True,
    )
    r += 2

    add_section_row(ws, r, "2. Fleet Generation Cohorts (Gen-1 Initial vs. Gen-2 Mid-Life Refresh)")
    r += 1
    ct_q = a["contract_term_qtrs"]
    ref_on = a["enable_yr6_refresh"]
    has_op = a["has_opco"]

    # Gen-1 In-Contract MW, Gen-1 Post-Contract MW, Gen-2 In-Contract MW, Gen-2 Post-Contract MW
    c_map["g1_in_mw"] = write_ts_row(
        ws,
        r,
        "Gen-1 Fleet MW — Under Initial Committed Contract",
        "MW",
        "Active within initial contract window",
        lambda q, cl, pl: (
            f"=IF({has_op}=0,0,"
            f"IF(AND({cl}$5>={a['eff_p1_rfs_q']},{cl}$5<{a['eff_p1_rfs_q']}+{ct_q}),{a['phase1_mw']},0)"
            f"+IF(AND({cl}$5>={a['eff_p2_rfs_q']},{cl}$5<{a['eff_p2_rfs_q']}+{ct_q}),{a['phase2_mw']},0)"
            f"+IF(AND({cl}$5>={a['eff_p3_rfs_q']},{cl}$5<{a['eff_p3_rfs_q']}+{ct_q}),{a['phase3_mw']},0))"
        ),
        FMT_DEC_1,
        "end",
    )
    r += 1
    c_map["g1_post_mw"] = write_ts_row(
        ws,
        r,
        "Gen-1 Fleet MW — Secondary / Post-Contract Run-Off",
        "MW",
        "Active only if Yr-6 Refresh = OFF",
        lambda q, cl, pl: f"=IF(OR({has_op}=0,{ref_on}=1),0,{cl}{c_map['active_it_mw']}-{cl}{c_map['g1_in_mw']})",
        FMT_DEC_1,
        "end",
    )
    r += 1
    c_map["g1_tot_mw"] = write_ts_row(
        ws,
        r,
        "Total Gen-1 Active IT MW",
        "MW",
        "In-contract + Secondary Gen-1",
        lambda q, cl, pl: f"={cl}{c_map['g1_in_mw']}+{cl}{c_map['g1_post_mw']}",
        FMT_DEC_1,
        "end",
        is_subtotal=True,
    )
    r += 1
    c_map["g2_tot_mw"] = write_ts_row(
        ws,
        r,
        "Total Gen-2 Refreshed Active IT MW",
        "MW",
        "Replaces Gen-1 after Contract 1 when Refresh=ON",
        lambda q, cl, pl: f"=IF(OR({has_op}=0,{ref_on}=0),0,{cl}{c_map['active_it_mw']}-{cl}{c_map['g1_tot_mw']})",
        FMT_DEC_1,
        "end",
        is_subtotal=True,
    )
    r += 1
    c_map["g2_in_mw"] = write_ts_row(
        ws,
        r,
        "Gen-2 Fleet MW — Under Refresh Committed Contract",
        "MW",
        "20-quarter refresh contract window",
        lambda q, cl, pl: (
            f"=IF(OR({has_op}=0,{ref_on}=0),0,"
            f"IF(AND({cl}$5>={a['eff_p1_rfs_q']}+{ct_q},{cl}$5<{a['eff_p1_rfs_q']}+2*{ct_q}),{a['phase1_mw']},0)"
            f"+IF(AND({cl}$5>={a['eff_p2_rfs_q']}+{ct_q},{cl}$5<{a['eff_p2_rfs_q']}+2*{ct_q}),{a['phase2_mw']},0)"
            f"+IF(AND({cl}$5>={a['eff_p3_rfs_q']}+{ct_q},{cl}$5<{a['eff_p3_rfs_q']}+2*{ct_q}),{a['phase3_mw']},0))"
        ),
        FMT_DEC_1,
        "end",
    )
    r += 1
    c_map["g2_post_mw"] = write_ts_row(
        ws,
        r,
        "Gen-2 Fleet MW — Post-Contract Secondary",
        "MW",
        "Active after second contract window",
        lambda q, cl, pl: f"=MAX(0,{cl}{c_map['g2_tot_mw']}-{cl}{c_map['g2_in_mw']})",
        FMT_DEC_1,
        "end",
    )
    r += 2

    add_section_row(ws, r, "3. Space, Rack Positions, CDUs & Structural Footprint")
    r += 1
    c_map["compute_racks"] = write_ts_row(
        ws,
        r,
        "Deployed Compute Racks",
        "Racks",
        "Gen-1 + Gen-2 compute racks (or tenant racks in Mode 4)",
        lambda q, cl, pl: (
            f"=IF({has_op}=1,{cl}{c_map['g1_tot_mw']}*{s['racks_per_mw']}+{cl}{c_map['g2_tot_mw']}*{s['racks_per_mw_g2']},{cl}{c_map['active_it_mw']}*(1000*{a['compute_it_share']}/138))"
        ),
        FMT_INT,
        "end",
    )
    r += 1
    c_map["cdus"] = write_ts_row(
        ws,
        r,
        "In-Row / Sidecar Liquid Cooling CDUs",
        "CDUs",
        "1.8MW in-row CDUs (DLC) or 200kW L2A sidecars",
        lambda q, cl, pl: (
            f"=IF({a['cooling_tier_id']}>=3,"
            f"ROUNDUP({cl}{c_map['g1_tot_mw']}*{s['racks_per_mw']}/MAX(1,{s['chips_per_rack']}*0+{s['racks_per_cdu']}),0)"
            f"+ROUNDUP({cl}{c_map['g2_tot_mw']}*{s['racks_per_mw_g2']}/MAX(1,{s['racks_per_cdu_g2']}),0),"
            f"IF({a['cooling_tier_id']}=2,{cl}{c_map['compute_racks']}*0.5,0))"
        ),
        FMT_INT,
        "end",
    )
    r += 1
    c_map["spine_racks"] = write_ts_row(
        ws,
        r,
        "Network Spine, Storage & Management Racks",
        "Racks",
        "14% fabric/storage overhead rack positions",
        lambda q, cl, pl: f"={cl}{c_map['compute_racks']}*0.14",
        FMT_INT,
        "end",
    )
    r += 1
    c_map["whitespace_sqft"] = write_ts_row(
        ws,
        r,
        "Required Data Hall White-Space Footprint",
        "SqFt",
        "Includes ORW width, sidecar slots, CDUs & aisles",
        lambda q, cl, pl: (
            f"=(IF({has_op}=1,{cl}{c_map['g1_tot_mw']}*{s['racks_per_mw']}*{s['width_mult']}+{cl}{c_map['g2_tot_mw']}*{s['racks_per_mw_g2']}*{s['width_mult_g2']},{cl}{c_map['compute_racks']})"
            f"*(1+{s['sidecar_pen']})+({cl}{c_map['cdus']}+{cl}{c_map['spine_racks']}))*{s['ws_sqft_rack']}"
        ),
        FMT_INT,
        "end",
    )
    r += 1
    c_map["gross_sqft"] = write_ts_row(
        ws,
        r,
        "Total Gross Facility Area (incl. MEP & Support)",
        "SqFt",
        "White-space + electrical/mechanical/cooling rooms",
        lambda q, cl, pl: f"={cl}{c_map['whitespace_sqft']}*(1+{s['mep_area_ratio']})",
        FMT_INT,
        "end",
        is_subtotal=True,
    )
    r += 2

    add_section_row(ws, r, "4. Installed vs. Billable Accelerators, Metered Energy & Token Production")
    r += 1
    c_map["installed_chips"] = write_ts_row(
        ws,
        r,
        "Total Installed Physical Accelerators",
        "Chips",
        "Includes hot-spare / RMA buffer",
        lambda q, cl, pl: (
            f"=IF({has_op}=1,{cl}{c_map['g1_tot_mw']}*{s['racks_per_mw']}*{s['chips_per_rack']}+{cl}{c_map['g2_tot_mw']}*{s['racks_per_mw_g2']}*{s['chips_per_rack_g2']},0)"
        ),
        FMT_INT,
        "end",
    )
    r += 1
    c_map["billable_g1"] = write_ts_row(
        ws,
        r,
        "Billable Gen-1 Accelerators (Net of RMA Spares)",
        "Chips",
        "Installed Gen-1 x (1 - SpareBuffer%)",
        lambda q, cl, pl: (
            f"=IF({has_op}=1,{cl}{c_map['g1_tot_mw']}*{s['racks_per_mw']}*{s['chips_per_rack']}*(1-{a['rma_spare_buffer']}),0)"
        ),
        FMT_INT,
        "end",
    )
    r += 1
    c_map["billable_g2"] = write_ts_row(
        ws,
        r,
        "Billable Gen-2 Accelerators (Net of RMA Spares)",
        "Chips",
        "Installed Gen-2 x (1 - SpareBuffer%)",
        lambda q, cl, pl: (
            f"=IF({has_op}=1,{cl}{c_map['g2_tot_mw']}*{s['racks_per_mw_g2']}*{s['chips_per_rack_g2']}*(1-{a['rma_spare_buffer']}),0)"
        ),
        FMT_INT,
        "end",
    )
    r += 1
    c_map["billable_chips"] = write_ts_row(
        ws,
        r,
        "Total Billable Fleet Accelerators",
        "Chips",
        "Gen-1 + Gen-2 billable chips",
        lambda q, cl, pl: f"={cl}{c_map['billable_g1']}+{cl}{c_map['billable_g2']}",
        FMT_INT,
        "end",
        is_subtotal=True,
    )
    r += 1
    c_map["spot_util"] = write_ts_row(
        ws,
        r,
        "Effective On-Demand / Spot Pool Utilization",
        "%",
        "Bounded [25%, 98%]",
        lambda q, cl, pl: f"=MIN(0.98,MAX(0.25,{a['spot_base_util']}+{a['scen_util_delta']}))",
        FMT_PCT,
        "avg",
    )
    r += 1
    c_map["infer_util"] = write_ts_row(
        ws,
        r,
        "Effective Managed Inference Serving Utilization",
        "%",
        "Bounded [25%, 90%] for latency SLA",
        lambda q, cl, pl: f"=MIN(0.90,MAX(0.25,{a['inference_fleet_util']}+{a['scen_util_delta']}))",
        FMT_PCT,
        "avg",
    )
    r += 1
    c_map["blended_util"] = write_ts_row(
        ws,
        r,
        "Blended Active Fleet Utilization",
        "%",
        "Weighted across committed/spot or token mode",
        lambda q, cl, pl: (
            f"=IF({cl}{c_map['active_it_mw']}=0,0,MIN(0.98,MAX(0,IF({a['is_token_mode']}=1,{cl}{c_map['infer_util']},IF({has_op}=1,{a['committed_share']}+(1-{a['committed_share']})*{cl}{c_map['spot_util']},0.95)))))"
        ),
        FMT_PCT,
        "avg",
    )
    r += 1
    c_map["metered_mwh"] = write_ts_row(
        ws,
        r,
        "Metered Facility Electricity Consumption",
        "MWh",
        "Active IT MW x Util x Thermal_LF x PUE x 2,190h",
        lambda q, cl, pl: (
            f"={cl}{c_map['active_it_mw']}*{cl}{c_map['blended_util']}*IF({has_op}=1,IF({a['is_token_mode']}=1,{s['infer_lf']},0.65*{s['train_lf']}+0.35*{s['infer_lf']}),0.80)*{s['eff_pue']}*2190"
        ),
        FMT_INT,
        "sum",
        is_subtotal=True,
    )
    r += 1
    c_map["tokens_bn"] = write_ts_row(
        ws,
        r,
        "Fleet Token Production Capacity (at Serving Util)",
        "Bn Tok",
        "Billable Chips x Eff_TPS x InferUtil x 7.884M sec/qtr",
        lambda q, cl, pl: (
            f"=IF({has_op}=1,({cl}{c_map['billable_g1']}*{s['eff_tps']}+{cl}{c_map['billable_g2']}*{s['eff_tps_g2']})*{cl}{c_map['infer_util']}*2190*3600/1000000000,0)"
        ),
        FMT_DEC_1,
        "sum",
        is_total=True,
    )


def build_capex_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("05_CapEx_Depreciation")
    setup_timeseries_headers(
        ws,
        "05. Capital Expenditures, Vendor Timing, Book D&A & Tax Depreciation",
        "Separates PO vendor deposits, construction S-curves, RFS placed-in-service Book D&A (4/5/6-yr GPU toggle) & Tax MACRS/Bonus",
    )
    x_map: dict[str, int] = {}
    ref["capex"] = x_map
    a = ref["assump"]
    s = ref["specs"]
    ref["cap"]

    r = 6
    add_section_row(ws, r, "1. Facility Construction CapEx (PropCo Core/Shell & MEP S-Curve)")
    r += 1
    hp = a["has_propco"]
    bq = a["build_quarters"]
    p1q, p2q, p3q = a["eff_p1_rfs_q"], a["eff_p2_rfs_q"], a["eff_p3_rfs_q"]
    p1m, p2m, p3m = a["phase1_mw"], a["phase2_mw"], a["phase3_mw"]

    def scurve_f(cl: str, cost_cell: str) -> str:
        # Spreads phase spend evenly across MAX(1, rfs - bq + 1) .. rfs
        return (
            f"=IF({hp}=0,0,"
            f"IF(AND({cl}$5>=MAX(1,{p1q}-{bq}+1),{cl}$5<={p1q}),{p1m}*{cost_cell}/({p1q}-MAX(1,{p1q}-{bq}+1)+1),0)"
            f"+IF(AND({cl}$5>=MAX(1,{p2q}-{bq}+1),{cl}$5<={p2q}),{p2m}*{cost_cell}/({p2q}-MAX(1,{p2q}-{bq}+1)+1),0)"
            f"+IF(AND({cl}$5>=MAX(1,{p3q}-{bq}+1),{cl}$5<={p3q}),{p3m}*{cost_cell}/({p3q}-MAX(1,{p3q}-{bq}+1)+1),0))"
        )

    x_map["fac_land_shell"] = write_ts_row(
        ws,
        r,
        "Land, Interconnection & Core/Shell Spend",
        "$M",
        "4-qtr S-curve prior to each phase RFS",
        lambda q, cl, pl: scurve_f(cl, s["land_shell_m_mw"]),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    ct_q = a["contract_term_qtrs"]
    x_map["fac_mep"] = write_ts_row(
        ws,
        r,
        "Electrical, Mechanical, Liquid Loop & Repowering Spend",
        "$M",
        "Initial MEP S-curve + Yr-6 repowering upgrade",
        lambda q, cl, pl: (
            scurve_f(cl, s["mep_m_mw"])[1:]  # strip '=' then prefix '='
            + f"+IF(AND({hp}=1,{a['has_opco']}=1,{a['enable_yr6_refresh']}=1),"
            f"(IF({cl}$5={p1q}+{ct_q},{p1m},0)+IF({cl}$5={p2q}+{ct_q},{p2m},0)+IF({cl}$5={p3q}+{ct_q},{p3m},0))*{s['repower_m_mw']},0)"
        ),
        FMT_CURR_M,
        "sum",
    )
    # Fix leading '=' on fac_mep
    for q1 in range(1, 41):
        cell_mep = ws.cell(x_map["fac_mep"], COL_Q_START + q1 - 1)
        cell_mep.value = "=" + str(cell_mep.value)
    r += 1

    # Capitalized IDC linked from 09_Debt_Preferred (upstream of PP&E roll-forward; Debt uses raw_fac_spend so zero circularity!)
    x_map["raw_fac_spend"] = write_ts_row(
        ws,
        r,
        "Base Facility Construction CapEx (excl. IDC)",
        "$M",
        "Land/Shell + MEP spend",
        lambda q, cl, pl: f"={cl}{x_map['fac_land_shell']}+{cl}{x_map['fac_mep']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    r += 1

    # Placeholder rows for Capitalized IDC & Maintenance CapEx (formulas finalized once 07_Revenue & 09_Debt rows known!)
    x_map["cap_idc"] = r
    r += 1
    x_map["maint_capex"] = r
    r += 1
    x_map["tot_fac_capex"] = r
    r += 2

    add_section_row(ws, r, "2. IT / GPU Hardware CapEx & Vendor Deposit / AP Cash Timing")
    r += 1
    ho = a["has_opco"]
    x_map["it_g1_add"] = write_ts_row(
        ws,
        r,
        "Gen-1 GPU, Networking & Storage GAAP Additions",
        "$M",
        "Placed in service at Phase 1-3 RFS",
        lambda q, cl, pl: (
            f"=IF({ho}=0,0,(IF({cl}$5={p1q},{p1m},0)+IF({cl}$5={p2q},{p2m},0)+IF({cl}$5={p3q},{p3m},0))*{s['it_capex_per_mw']})"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    x_map["it_g2_add"] = write_ts_row(
        ws,
        r,
        "Gen-2 Fleet Refresh GAAP Additions",
        "$M",
        "Placed in service at Year-6 Tranche Refresh",
        lambda q, cl, pl: (
            f"=IF(OR({ho}=0,{a['enable_yr6_refresh']}=0),0,(IF({cl}$5={p1q}+{ct_q},{p1m},0)+IF({cl}$5={p2q}+{ct_q},{p2m},0)+IF({cl}$5={p3q}+{ct_q},{p3m},0))*{s['it_capex_per_mw_g2']})"
        ),
        FMT_CURR_M,
        "sum",
    )
    r += 1
    x_map["tot_it_add"] = write_ts_row(
        ws,
        r,
        "Total IT Hardware GAAP CapEx Additions",
        "$M",
        "Gen-1 + Gen-2 placed in service",
        lambda q, cl, pl: f"={cl}{x_map['it_g1_add']}+{cl}{x_map['it_g2_add']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    r += 1

    # Vendor deposit paid 2 quarters prior to RFS (clamped at Q1 if RFS <= 2)
    def dep_paid_f(q1: int, cl: str, _pl: str | None) -> str:
        # Look ahead 2 quarters (plus Q1 catches deposits for Q1/Q2 RFS if any)
        terms = []
        if q1 == 1:
            for k in (1, 2, 3):
                terms.append(f"{q_col(k)}{x_map['tot_it_add']}")
        elif q1 + 2 <= 40:
            terms.append(f"{q_col(q1 + 2)}{x_map['tot_it_add']}")
        else:
            return "=0"
        return f"=({'+'.join(terms)})*{a['hw_vendor_deposit_pct']}"

    x_map["dep_paid"] = write_ts_row(
        ws,
        r,
        "OEM Hardware Deposits Paid (Cash Outflow)",
        "$M",
        "Paid 2 quarters ahead of RFS delivery",
        dep_paid_f,
        FMT_CURR_M,
        "sum",
    )
    r += 1
    x_map["dep_applied"] = write_ts_row(
        ws,
        r,
        "OEM Deposits Applied to Delivered Hardware",
        "$M",
        "Applied upon RFS hardware delivery",
        lambda q, cl, pl: f"={cl}{x_map['tot_it_add']}*{a['hw_vendor_deposit_pct']}",
        FMT_CURR_M,
        "sum",
    )
    r += 1
    x_map["vend_dep_end"] = r
    write_ts_row(
        ws,
        r,
        "Ending Equipment Vendor Deposits Asset",
        "$M",
        "Balance Sheet prepaid equipment asset",
        lambda q, cl, pl: (
            f"={cl}{x_map['dep_paid']}-{cl}{x_map['dep_applied']}"
            if q == 1
            else f"={pl}{x_map['vend_dep_end']}+{cl}{x_map['dep_paid']}-{cl}{x_map['dep_applied']}"
        ),
        FMT_CURR_M,
        "end",
    )
    r += 1
    x_map["capex_ap_end"] = write_ts_row(
        ws,
        r,
        "Ending Unpaid CapEx Accounts Payable",
        "$M",
        "Incurred-but-unpaid IT CapEx settled next qtr",
        lambda q, cl, pl: f"={cl}{x_map['tot_it_add']}*{a['unpaid_capex_ap_pct']}",
        FMT_CURR_M,
        "end",
    )
    r += 1
    x_map["cash_it_capex"] = write_ts_row(
        ws,
        r,
        "Cash IT Hardware CapEx Outflow",
        "$M",
        "Deposits paid + Delivery cash net of CapEx AP change",
        lambda q, cl, pl: (
            f"={cl}{x_map['dep_paid']}+({cl}{x_map['tot_it_add']}-{cl}{x_map['dep_applied']})-{cl}{x_map['capex_ap_end']}"
            if q == 1
            else f"={cl}{x_map['dep_paid']}+({cl}{x_map['tot_it_add']}-{cl}{x_map['dep_applied']})-({cl}{x_map['capex_ap_end']}-{pl}{x_map['capex_ap_end']})"
        ),
        FMT_CURR_M,
        "sum",
        is_total=True,
    )
    r += 2

    add_section_row(ws, r, "3. GAAP Straight-Line Depreciation (Starts at RFS) & Tax MACRS/Bonus Schedule")
    r += 1
    # Placeholders finalized after maint_capex & cap_idc are linked
    x_map["fac_shell_da"] = r
    r += 1
    x_map["fac_mep_da"] = r
    r += 1
    x_map["fac_book_da"] = r
    r += 1
    x_map["it_book_da"] = r
    r += 1
    x_map["tot_book_da"] = r
    r += 1
    x_map["tax_da"] = r
    r += 2

    add_section_row(ws, r, "4. Balance Sheet Net PP&E Roll-Forwards")
    r += 1
    x_map["fac_ppe_end"] = r
    r += 1
    x_map["it_ppe_end"] = r
    r += 1
    x_map["tot_ppe_end"] = r


def finalize_capex_links(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    """Populate cross-linked rows in 05_CapEx_Depreciation once Revenue and Debt row numbers exist."""
    ws = wb["05_CapEx_Depreciation"]
    a = ref["assump"]
    s = ref["specs"]
    x = ref["capex"]
    rev = ref["rev"]
    d = ref["debt"]

    write_ts_row(
        ws,
        x["cap_idc"],
        "Capitalized Interest During Construction (IDC)",
        "$M",
        "From PropCo Construction Loan pre-RFS",
        lambda q, cl, pl: f"='09_Debt_Preferred'!{cl}{d['cap_idc']}",
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws,
        x["maint_capex"],
        "Recurring Facility Maintenance CapEx",
        "$M",
        "% of Revenue (deducted in AFFO & CFADS)",
        lambda q, cl, pl: f"='07_Revenue_RPO'!{cl}{rev['tot_rev']}*{a['maint_capex_pct_rev']}",
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws,
        x["tot_fac_capex"],
        "Total Cash Facility CapEx (incl. IDC & Maint)",
        "$M",
        "Flows to Cash Flow from Investing",
        lambda q, cl, pl: f"={cl}{x['raw_fac_spend']}+{cl}{x['cap_idc']}+{cl}{x['maint_capex']}",
        FMT_CURR_M,
        "sum",
        is_total=True,
    )

    # IDC markup ratio across campus build
    idc_mult = f"IF(D{x['raw_fac_spend']}>0,(D{x['raw_fac_spend']}+D{x['cap_idc']})/D{x['raw_fac_spend']},1)"
    sh_q = f"({a['shell_life_yrs']}*4)"
    mp_q = f"({a['mep_life_yrs']}*4)"
    gp_q = f"({a['gpu_useful_life_yrs']}*4)"
    p1q, p2q, p3q = a["eff_p1_rfs_q"], a["eff_p2_rfs_q"], a["eff_p3_rfs_q"]
    p1m, p2m, p3m = a["phase1_mw"], a["phase2_mw"], a["phase3_mw"]
    shell_mw_expr = f"({a['core_shell_m_mw']}*{a['scen_capex_mult']}+{s['slab_upg_m_mw']})"

    write_ts_row(
        ws,
        x["fac_shell_da"],
        "Core & Shell Book Depreciation",
        "$M",
        "30-yr straight-line starting at each phase RFS",
        lambda q, cl, pl: (
            f"=IF({a['has_propco']}=0,0,("
            f"IF(AND({cl}$5>={p1q},{cl}$5<{p1q}+{sh_q}),{p1m},0)"
            f"+IF(AND({cl}$5>={p2q},{cl}$5<{p2q}+{sh_q}),{p2m},0)"
            f"+IF(AND({cl}$5>={p3q},{cl}$5<{p3q}+{sh_q}),{p3m},0))"
            f"*{shell_mw_expr}*{idc_mult}/{sh_q})"
        ),
        FMT_CURR_M,
        "sum",
    )

    def mep_da_f(q1: int, cl: str, _pl: str | None) -> str:
        w_start = q_col(max(1, q1 - 19))
        maint_part = f"SUM({w_start}{x['maint_capex']}:{cl}{x['maint_capex']})/20"
        ct_q = a["contract_term_qtrs"]
        repower_part = (
            f"IF(AND({a['has_propco']}=1,{a['has_opco']}=1,{a['enable_yr6_refresh']}=1),("
            f"IF(AND({cl}$5>={p1q}+{ct_q},{cl}$5<{p1q}+{ct_q}+{mp_q}),{p1m},0)"
            f"+IF(AND({cl}$5>={p2q}+{ct_q},{cl}$5<{p2q}+{ct_q}+{mp_q}),{p2m},0)"
            f"+IF(AND({cl}$5>={p3q}+{ct_q},{cl}$5<{p3q}+{ct_q}+{mp_q}),{p3m},0))*{s['repower_m_mw']}/{mp_q},0)"
        )
        base_mep = (
            f"IF({a['has_propco']}=0,0,("
            f"IF(AND({cl}$5>={p1q},{cl}$5<{p1q}+{mp_q}),{p1m},0)"
            f"+IF(AND({cl}$5>={p2q},{cl}$5<{p2q}+{mp_q}),{p2m},0)"
            f"+IF(AND({cl}$5>={p3q},{cl}$5<{p3q}+{mp_q}),{p3m},0))*{s['mep_m_mw']}*{idc_mult}/{mp_q})"
        )
        return f"={base_mep}+{repower_part}+{maint_part}"

    write_ts_row(
        ws,
        x["fac_mep_da"],
        "Electrical, Mechanical, Cooling & Maint D&A",
        "$M",
        "15-yr MEP D&A + 5-yr Maint CapEx D&A",
        mep_da_f,
        FMT_CURR_M,
        "sum",
    )
    write_ts_row(
        ws,
        x["fac_book_da"],
        "Total Facility Book D&A (in GAAP Cost of Revenue)",
        "$M",
        "Shell D&A + MEP/Cooling D&A",
        lambda q, cl, pl: f"={cl}{x['fac_shell_da']}+{cl}{x['fac_mep_da']}",
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )

    # Dynamic 4 / 5 / 6 yr GPU cohort straight-line depreciation!
    def it_da_f(q1: int, cl: str, _pl: str | None) -> str:
        # Max GPU life is 6 yrs = 24 quarters; sum cohorts placed in service within gpu_useful_life_yrs*4 quarters
        terms = []
        for past_q in range(max(1, q1 - 23), q1 + 1):
            age = q1 - past_q
            if age == 0:
                terms.append(f"{q_col(past_q)}{x['tot_it_add']}")
            else:
                terms.append(f"IF({age}<{gp_q},{q_col(past_q)}{x['tot_it_add']},0)")
        return f"=({'+'.join(terms)})/{gp_q}"

    write_ts_row(
        ws,
        x["it_book_da"],
        "Server, GPU, Switch & Storage Book D&A",
        "$M",
        "Dynamic 4/5/6-yr straight-line from RFS (Tech & Infra)",
        it_da_f,
        FMT_CURR_M,
        "sum",
        is_subtotal=True,
    )
    write_ts_row(
        ws,
        x["tot_book_da"],
        "Total Consolidated Book D&A",
        "$M",
        "Facility D&A + IT Fleet D&A",
        lambda q, cl, pl: f"={cl}{x['fac_book_da']}+{cl}{x['it_book_da']}",
        FMT_CURR_M,
        "sum",
        is_total=True,
    )

    def tax_da_f(q1: int, cl: str, _pl: str | None) -> str:
        w20 = f"SUM({q_col(max(1, q1 - 19))}{x['tot_it_add']}:{cl}{x['tot_it_add']})"
        it_tax = f"({cl}{x['tot_it_add']}*{a['year1_bonus_depr_pct']}+{w20}*(1-{a['year1_bonus_depr_pct']})/20)"
        return f"={it_tax}+{cl}{x['fac_book_da']}"

    write_ts_row(
        ws,
        x["tax_da"],
        "Accelerated Tax Depreciation (Bonus + 5-Yr MACRS)",
        "$M",
        "Year-1 Bonus on IT gear + MACRS remainder",
        tax_da_f,
        FMT_CURR_M,
        "sum",
    )

    write_ts_row(
        ws,
        x["fac_ppe_end"],
        "Ending Net Facility PP&E (incl. CIP & IDC)",
        "$M",
        "Beg + Cash Facility CapEx - Facility Book D&A",
        lambda q, cl, pl: (
            f"={cl}{x['tot_fac_capex']}-{cl}{x['fac_book_da']}"
            if q == 1
            else f"={pl}{x['fac_ppe_end']}+{cl}{x['tot_fac_capex']}-{cl}{x['fac_book_da']}"
        ),
        FMT_CURR_M,
        "end",
    )
    write_ts_row(
        ws,
        x["it_ppe_end"],
        "Ending Net IT / GPU Hardware PP&E",
        "$M",
        "Beg + GAAP IT Additions - IT Book D&A",
        lambda q, cl, pl: (
            f"={cl}{x['tot_it_add']}-{cl}{x['it_book_da']}"
            if q == 1
            else f"={pl}{x['it_ppe_end']}+{cl}{x['tot_it_add']}-{cl}{x['it_book_da']}"
        ),
        FMT_CURR_M,
        "end",
    )
    write_ts_row(
        ws,
        x["tot_ppe_end"],
        "Total Ending Net Property & Equipment",
        "$M",
        "Net Facility PP&E + Net IT PP&E",
        lambda q, cl, pl: f"={cl}{x['fac_ppe_end']}+{cl}{x['it_ppe_end']}",
        FMT_CURR_M,
        "end",
        is_total=True,
    )


def build_unit_economics_sheet(wb: Workbook, ref: dict[str, dict[str, Any]]) -> None:
    ws = wb.create_sheet("06_Unit_Economics_Tokens")
    style_banner(
        ws,
        "06. All-In $/GPU-Hour TCO, Cross-Architecture Tokenomics & Deal-Desk Comparison",
        "Internal Strategic Finance source of truth: compares all 9 chip architectures normalized to 100 MW Utility Power, $/Chip-hr & $/1M Tokens",
        16,
    )
    ws.freeze_panes = "D7"
    u_map: dict[str, str] = {}
    ref["unit"] = u_map
    a = ref["assump"]
    s = ref["specs"]

    add_section_row(
        ws, 4, "1. Cross-Architecture Benchmark Matrix (Normalized to 100 MW Provisioned Utility Power)", 16
    )
    hdrs = [
        "SKU",
        "Architecture Platform",
        "Min Cool Tier",
        "Eff PUE",
        "Crit IT MW",
        "Compute Racks",
        "White-Space SqFt",
        "Billable Chips",
        "IT + Fac CapEx ($M)",
        "HW D&A ($/hr)",
        "Fac+Pwr+Ops ($/hr)",
        "Debt Int ($/hr)",
        "All-In TCO ($/hr)",
        "Commit Rate ($/hr)",
        "M Tok/s / 100MW",
        "TCO ($/1M Tok)",
    ]
    ws.row_dimensions[5].height = 22
    for c_i, h_t in enumerate(hdrs, start=1):
        hc = ws.cell(5, c_i, h_t)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_LEFT if c_i == 2 else ALIGN_CENTER
        hc.border = BORDER_HDR

    cs = s["chip_start_r"]
    ts, te = s["cool_start_r"], s["cool_end_r"]
    r_start = 6
    for idx, ch in enumerate(CHIP_CATALOG):
        r = r_start + idx
        cr = cs + idx  # row in 03_Chip_Cooling_Specs
        ws.row_dimensions[r].height = 19
        write_cell(ws, r, 1, f"='03_Chip_Cooling_Specs'!A{cr}", FMT_INT, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, r, 2, f"='03_Chip_Cooling_Specs'!C{cr}", None, border=BORDER_GRID)
        # Col C (3): Effective cooling tier used (MAX of active cooling tier and chip's min_cooling_tier)
        write_cell(
            ws,
            r,
            3,
            f"=MAX({a['cooling_tier_id']},'03_Chip_Cooling_Specs'!M{cr})",
            FMT_INT,
            align=ALIGN_CENTER,
            border=BORDER_GRID,
        )
        # Col D (4): Effective PUE
        write_cell(ws, r, 4, f"=INDEX('03_Chip_Cooling_Specs'!$D${ts}:$D${te},C{r})", FMT_DEC_2, border=BORDER_GRID)
        # Col E (5): Critical IT MW from 100 MW Utility
        write_cell(ws, r, 5, f"=100/D{r}", FMT_DEC_1, border=BORDER_GRID)
        # Col F (6): Compute Racks
        write_cell(
            ws,
            r,
            6,
            f"=(E{r}*1000*{a['compute_it_share']})/'03_Chip_Cooling_Specs'!F{cr}",
            FMT_DEC_1,
            border=BORDER_GRID,
        )
        # Col G (7): White-Space SqFt
        write_cell(
            ws,
            r,
            7,
            f"=(F{r}*'03_Chip_Cooling_Specs'!S{cr}+F{r}*0.26)*INDEX('03_Chip_Cooling_Specs'!$J${ts}:$J${te},C{r})",
            FMT_INT,
            border=BORDER_GRID,
        )
        # Col H (8): Billable Chips
        write_cell(
            ws, r, 8, f"=F{r}*'03_Chip_Cooling_Specs'!E{cr}*(1-{a['rma_spare_buffer']})", FMT_INT, border=BORDER_GRID
        )
        # Col I (9): All-in Facility + IT CapEx ($M)
        fac_mw_f = f"(({a['land_interconnect_m_mw']}+{a['core_shell_m_mw']}+{a['base_mep_m_mw']}*INDEX('03_Chip_Cooling_Specs'!$E${ts}:$E${te},C{r})+INDEX('03_Chip_Cooling_Specs'!$F${ts}:$F${te},C{r}))*{a['scen_capex_mult']})"
        it_tot_f = f"(F{r}*('03_Chip_Cooling_Specs'!U{cr}+'03_Chip_Cooling_Specs'!V{cr})*{a['scen_capex_mult']}*{a['eff_sales_tax_mult']})"
        write_cell(ws, r, 9, f"=E{r}*{fac_mw_f}+{it_tot_f}", FMT_CURR_M, border=BORDER_GRID)
        # Col J (10): Hardware D&A $/billable-chip-hr (at blended 90% util)
        bl_u = f"({a['committed_share']}+(1-{a['committed_share']})*{a['spot_base_util']})"
        write_cell(
            ws,
            r,
            10,
            f"=({it_tot_f}*1000000)/({a['gpu_useful_life_yrs']}*8760*H{r}*{bl_u})",
            FMT_CURR_2,
            border=BORDER_GRID,
        )
        # Col K (11): Facility D&A / Colo + Metered Power + Ops/RMA ($/chip-hr)
        fac_ann = f"IF({a['is_leased_colo']}=1,E{r}*1000*{a['colo_rent_kw_mo']}*12/1000000,E{r}*{fac_mw_f}/20+E{r}*{a['prop_tax_ins_mw_yr']})"
        pwr_ann = f"(100*'03_Chip_Cooling_Specs'!Z{cr}*8760*({a['blended_base_mwh']}+{a['water_chem_mwh']})/1000000)"
        ops_ann = f"(E{r}*{a['dc_ops_staff_mw_yr']}+{it_tot_f}*{a['rma_maint_pct_it']})"
        write_cell(
            ws, r, 11, f"=(({fac_ann}+{pwr_ann}+{ops_ann})*1000000)/(H{r}*8760*{bl_u})", FMT_CURR_2, border=BORDER_GRID
        )
        # Col L (12): Allocated Debt Interest ($/chip-hr on avg 50% outstanding DDTL+PropCo debt)
        avg_debt_rate = f"({a['base_sofr']}+({a['ddtl_spread_bps']}+{a['scen_spread_bps']})/10000)"
        write_cell(
            ws, r, 12, f"=(I{r}*0.35*{avg_debt_rate}*1000000)/(H{r}*8760*{bl_u})", FMT_CURR_2, border=BORDER_GRID
        )
        # Col M (13): All-In TCO ($/chip-hr)
        write_cell(ws, r, 13, f"=SUM(J{r}:L{r})", FMT_CURR_2, bold=True, fill=FILL_SUBTOTAL, border=BORDER_GRID)
        # Col N (14): Market Committed Rate ($/chip-hr)
        write_cell(ws, r, 14, f"='03_Chip_Cooling_Specs'!W{cr}*{a['scen_price_mult']}", FMT_CURR_2, border=BORDER_GRID)
        # Col O (15): Millions of Tokens/sec per 100 MW Utility (at Serving Utilization)
        inf_u = f"MIN(0.90,MAX(0.25,{a['inference_fleet_util']}+{a['scen_util_delta']}))"
        write_cell(
            ws,
            r,
            15,
            f"=(H{r}*'03_Chip_Cooling_Specs'!AA{cr}*{inf_u})/1000000",
            FMT_DEC_2,
            bold=True,
            border=BORDER_GRID,
        )
        # Col P (16): All-In Serving Cost per 1M Blended Tokens ($/1M Tok)
        write_cell(
            ws,
            r,
            16,
            f"=(M{r}*{bl_u})/('03_Chip_Cooling_Specs'!AA{cr}*{inf_u}*3600/1000000)",
            FMT_CURR_2,
            bold=True,
            fill=FILL_SUBTOTAL,
            border=BORDER_GRID,
        )

    r_end = r_start + len(CHIP_CATALOG) - 1
    u_map["tbl_start_r"] = str(r_start)
    u_map["tbl_end_r"] = str(r_end)

    # Section 2: Active Selected Architecture Deal-Desk Summary & Buy-vs-Colo-vs-OnDemand
    add_section_row(ws, 17, "2. Active Selected Architecture — Deal-Desk Unit Economics & Own-vs-Rent Breakeven", 8)
    g1 = a["primary_chip_id"]
    summary_rows = [
        (
            "active_tco_hr",
            "Active Primary Chip — All-In Burdened Cost",
            "$/Chip-hr",
            f"=INDEX(M{r_start}:M{r_end},{g1})",
            FMT_CURR_2,
            True,
        ),
        (
            "active_hw_da_hr",
            "  of which: Server, GPU, Switch & Storage D&A",
            "$/Chip-hr",
            f"=INDEX(J{r_start}:J{r_end},{g1})",
            FMT_CURR_2,
            False,
        ),
        (
            "active_fac_pwr_hr",
            "  of which: Facility/Colo, Metered Power & Site Ops",
            "$/Chip-hr",
            f"=INDEX(K{r_start}:K{r_end},{g1})",
            FMT_CURR_2,
            False,
        ),
        (
            "active_int_hr",
            "  of which: Allocated Infrastructure Debt Interest",
            "$/Chip-hr",
            f"=INDEX(L{r_start}:L{r_end},{g1})",
            FMT_CURR_2,
            False,
        ),
        (
            "active_price_hr",
            "Target Committed Deal-Desk Contract Rate",
            "$/Chip-hr",
            f"=INDEX(N{r_start}:N{r_end},{g1})",
            FMT_CURR_2,
            True,
        ),
        (
            "active_unit_margin",
            "Unit Net Margin per Billable Chip-Hour (Pre-SG&A/R&D)",
            "$/Chip-hr",
            "=C22-C18",
            FMT_CURR_2,
            True,
        ),
        ("active_unit_margin_pct", "Unit Net Margin %", "%", "=IFERROR(C23/C22,0)", FMT_PCT, True),
        (
            "active_mtoks_100mw",
            "Token Throughput per 100 MW Utility Power",
            "M Tok/s",
            f"=INDEX(O{r_start}:O{r_end},{g1})",
            FMT_DEC_2,
            False,
        ),
        (
            "active_tco_mtok",
            "All-In Serving Cost per 1M Blended Tokens",
            "$/1M Tok",
            f"=INDEX(P{r_start}:P{r_end},{g1})",
            FMT_CURR_2,
            True,
        ),
        (
            "active_rev_mtok",
            "Realized API Price per 1M Blended Tokens",
            "$/1M Tok",
            f"={a['blended_tok_price']}",
            FMT_CURR_2,
            False,
        ),
        (
            "active_tok_gm_pct",
            "Implied Token Gross Margin % (at Serving Util)",
            "%",
            "=IFERROR((C27-C26)/C27,0)",
            FMT_PCT,
            True,
        ),
        (
            "ondemand_be_util",
            "Own-vs-Spot Rental Breakeven Utilization %",
            "%",
            f"=IFERROR(C18/('03_Chip_Cooling_Specs'!$C${s['spot_rate_hr_r']}*{a['scen_price_mult']}),0)",
            FMT_PCT,
            False,
        ),
    ]
    sr = 18
    for ukey, ulbl, uunit, uf, ufmt, ubold in summary_rows:
        ws.row_dimensions[sr].height = 18.5
        write_cell(ws, sr, 1, ulbl, bold=ubold, border=BORDER_GRID)
        write_cell(ws, sr, 2, uunit, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, sr, 3, uf, num_fmt=ufmt, bold=ubold, fill=FILL_SUBTOTAL if ubold else None, border=BORDER_GRID)
        u_map[ukey] = f"'06_Unit_Economics_Tokens'!$C${sr}"
        sr += 1

    ws.column_dimensions["A"].width = 10
    ws.column_dimensions["B"].width = 36
    for ci in range(3, 17):
        ws.column_dimensions[get_column_letter(ci)].width = 15.5
