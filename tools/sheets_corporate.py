"""Builder for Tab 7: 'Corporate Roll-Up' (Modular Multi-Campus Portfolio & HoldCo Platform)."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from contracts import ValidationRule, WorkbookRegistry, qsheet
from corporate_engine import DEFAULT_CORPORATE_SLOTS, DEFAULT_HOLDCO
from start_here import _set_internal_link
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_WRAP_LEFT,
    BORDER_GRID,
    BORDER_HDR,
    BORDER_TOTAL,
    COL_FY_END,
    COL_FY_START,
    FILL_COL_HDR,
    FILL_INPUT,
    FILL_SUBTOTAL,
    FMT_CURR_M,
    FMT_DEC_1,
    FMT_INT,
    FMT_MULT,
    FMT_PCT,
    FMT_PCT_2,
    FONT_NOTE,
    FONT_SUBTITLE,
    FONT_TBL_HDR,
    HT_DATA_ROW,
    HT_INPUT_ROW,
    HT_TBL_HDR,
    add_section_row,
    fy_col,
    set_row_height,
    style_banner,
    write_cell,
)

SH_CORP = "Corporate Roll-Up"
SH_INPUTS = "Inputs"
SH_SPECS = "Chip & Cooling Specs"
SH_PRENTP = "Pre-NTP & Queue Security"
SH_CAP = "Capacity & Power"
SH_CAPEX = "CapEx & D&A"
SH_REV = "Revenue & RPO"
SH_OPEX = "OpEx & Leases"
SH_DEBT = "Debt & Preferred"
SH_FIN = "Three Statements"
SH_VAL = "Valuation & Returns"

RULE_BIN = ValidationRule("whole", "between", "0", "1", "Enter 1 to enable this campus slot or 0 to disable it.")
RULE_ARCH = ValidationRule(
    "whole",
    "between",
    "0",
    "5",
    "Choose Archetype 0 (Active Single-Campus Exact Link) or Reference Archetype 1..5.",
)
RULE_DC_COUNT = ValidationRule(
    "whole",
    "between",
    "1",
    "500",
    "Enter 1 to 500 modular data centers in this regional cluster.",
)
RULE_MW = ValidationRule(
    "decimal", "between", "0", "5000", "Enter Critical IT MW per data center between 0 and 5,000 MW."
)
RULE_START_YR = ValidationRule(
    "whole", "between", "1", "8", "Enter NTP Start Fiscal Year between 1 (FY27) and 8 (FY34)."
)
RULE_CONS_MODE = ValidationRule(
    "whole",
    "between",
    "1",
    "3",
    "Choose 1 (100% Consolidated), 2 (Consolidated VIE w/ NCI), or 3 (Unconsolidated Equity-Method JV).",
)
RULE_PCT_0_1 = ValidationRule("decimal", "between", "0", "1", "Enter a percentage between 0% and 100%.")
RULE_NONNEG = ValidationRule("decimal", "greaterThanOrEqual", "0", None, "Enter zero or a positive amount.")
RULE_POS = ValidationRule("decimal", "greaterThan", "0", None, "Enter a strictly positive amount.")
RULE_HURDLE = ValidationRule("decimal", "between", "0.01", "0.50", "Enter a discount rate between 1.0% and 50.0%.")


def build_corporate_rollup_sheet(wb: Workbook, ref: dict[str, Any]) -> None:
    """Build Tab 7 'Corporate Roll-Up' with 5-Cluster Portfolio Builder, HoldCo Platform & 10-Yr Roll-Up."""
    ws = wb.create_sheet(SH_CORP)
    reg: WorkbookRegistry | None = ref.get("reg")
    style_banner(ws, "Corporate Roll-Up", "", COL_FY_END)
    ws.freeze_panes = "E6"
    ref.setdefault("freeze_panes", {})[SH_CORP] = "E6"

    ws.column_dimensions["A"].width = 42
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 32
    ws.column_dimensions["D"].width = 14.5
    for c_i in range(COL_FY_START, COL_FY_END + 1):
        ws.column_dimensions[get_column_letter(c_i)].width = 12.5

    cr: dict[str, Any] = {}
    ref["corp"] = cr
    a = ref["assump"]
    p = ref["prentp"]
    c = ref["cap"]
    x = ref["capex"]
    rv = ref["rev"]
    d = ref["debt"]
    f = ref["fin"]

    q_in = qsheet(SH_INPUTS)
    q_sp = qsheet(SH_SPECS)
    q_pr = qsheet(SH_PRENTP)
    q_cap = qsheet(SH_CAP)
    q_capex = qsheet(SH_CAPEX)
    q_rev = qsheet(SH_REV)
    q_debt = qsheet(SH_DEBT)
    q_fin = qsheet(SH_FIN)

    # ------------------------------------------------------------------
    # Section 1: Modular Multi-Campus Portfolio Builder (Slots 1..8, 1..N DCs x Variable MW/DC)
    # ------------------------------------------------------------------
    r = 4
    add_section_row(ws, r, "1. Configure campuses", COL_FY_END, reg=reg)
    r += 1

    set_row_height(ws, r, HT_TBL_HDR)
    slot_headers = [
        (1, "Regional Campus / Cluster Slot"),
        (2, "Enabled"),
        (3, "Archetype Description"),
        (4, "Archetype (0-5)"),
        (5, "Data Centers (N)"),
        (6, "MW / DC"),
        (7, "Cluster IT MW"),
        (8, "NTP Start Yr"),
        (9, "Consol. Mode"),
        (10, "Sponsor Stake"),
        (11, "Pipeline Mult"),
        (12, "Pre-NTP Queue MW"),
        (13, "Total Runway MW"),
        (14, "Accounting Treatment"),
    ]
    for col_i, h_t in slot_headers:
        hc = ws.cell(r, col_i, h_t)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_LEFT if col_i in (1, 3, 14) else ALIGN_CENTER
        hc.border = BORDER_HDR
    r += 1

    slot_rows: list[int] = []
    for slot in DEFAULT_CORPORATE_SLOTS:
        set_row_height(ws, r, HT_INPUT_ROW)
        slot_rows.append(r)
        write_cell(ws, r, 1, slot.name, bold=True, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            2,
            slot.enabled,
            num_fmt=FMT_INT,
            is_input=True,
            align=ALIGN_CENTER,
            fill=FILL_INPUT,
            border=BORDER_GRID,
        )
        write_cell(
            ws,
            r,
            3,
            f'=IF(D{r}=0,"0: Active Single-Campus Link",IFERROR(INDEX({q_in}!$E$6:$I$6,1,IF(D{r}>=1,D{r},99)),"INVALID"))',
            border=BORDER_GRID,
        )
        write_cell(
            ws,
            r,
            4,
            slot.archetype_id,
            num_fmt=FMT_INT,
            is_input=True,
            align=ALIGN_CENTER,
            fill=FILL_INPUT,
            border=BORDER_GRID,
        )
        write_cell(
            ws,
            r,
            5,
            slot.dc_count,
            num_fmt=FMT_INT,
            is_input=True,
            align=ALIGN_CENTER,
            fill=FILL_INPUT,
            border=BORDER_GRID,
        )
        write_cell(
            ws,
            r,
            6,
            slot.effective_mw_per_dc,
            num_fmt=FMT_DEC_1,
            is_input=True,
            fill=FILL_INPUT,
            border=BORDER_GRID,
        )
        write_cell(
            ws,
            r,
            7,
            f"=IF(B{r}=1,E{r}*F{r},0)",
            num_fmt=FMT_DEC_1,
            bold=True,
            border=BORDER_GRID,
        )
        write_cell(
            ws,
            r,
            8,
            slot.ntp_start_year,
            num_fmt=FMT_INT,
            is_input=True,
            align=ALIGN_CENTER,
            fill=FILL_INPUT,
            border=BORDER_GRID,
        )
        write_cell(
            ws,
            r,
            9,
            slot.consolidation_mode,
            num_fmt=FMT_INT,
            is_input=True,
            align=ALIGN_CENTER,
            fill=FILL_INPUT,
            border=BORDER_GRID,
        )
        write_cell(
            ws, r, 10, slot.sponsor_stake_pct, num_fmt=FMT_PCT, is_input=True, fill=FILL_INPUT, border=BORDER_GRID
        )
        write_cell(ws, r, 11, slot.pipeline_mult, num_fmt=FMT_MULT, is_input=True, fill=FILL_INPUT, border=BORDER_GRID)
        write_cell(ws, r, 12, f"=G{r}*K{r}", num_fmt=FMT_DEC_1, border=BORDER_GRID)
        write_cell(ws, r, 13, f"=G{r}+L{r}", num_fmt=FMT_DEC_1, bold=True, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            14,
            f'=IF(I{r}=1,"100% Consolidated",IF(I{r}=2,"Consolidated VIE (NCI)", "Equity-Method JV + Fee"))',
            align=ALIGN_LEFT,
            border=BORDER_GRID,
        )

        if reg is not None:
            idx_s = slot.slot_id
            reg.register_cell("corp", f"slot_{idx_s}_en", SH_CORP, "B", r, editable=True, rule=RULE_BIN)
            reg.register_cell("corp", f"slot_{idx_s}_arch", SH_CORP, "D", r, editable=True, rule=RULE_ARCH)
            reg.register_cell("corp", f"slot_{idx_s}_dcc", SH_CORP, "E", r, editable=True, rule=RULE_DC_COUNT)
            reg.register_cell("corp", f"slot_{idx_s}_mw", SH_CORP, "F", r, editable=True, rule=RULE_MW)
            reg.register_cell("corp", f"slot_{idx_s}_yr", SH_CORP, "H", r, editable=True, rule=RULE_START_YR)
            reg.register_cell("corp", f"slot_{idx_s}_cmode", SH_CORP, "I", r, editable=True, rule=RULE_CONS_MODE)
            reg.register_cell("corp", f"slot_{idx_s}_stake", SH_CORP, "J", r, editable=True, rule=RULE_PCT_0_1)
            reg.register_cell("corp", f"slot_{idx_s}_pmult", SH_CORP, "K", r, editable=True, rule=RULE_NONNEG)
        r += 1

    # Portfolio Total Row
    s_r1, s_r5 = slot_rows[0], slot_rows[-1]
    cr["slot_rows"] = tuple(slot_rows)
    cr["port_tot_row"] = r
    cr["queue_col"] = "L"
    cr["runway_col"] = "M"
    set_row_height(ws, r, HT_DATA_ROW)
    write_cell(
        ws, r, 1, "Total Configured Corporate Data Center Fleet", bold=True, fill=FILL_SUBTOTAL, border=BORDER_TOTAL
    )
    write_cell(
        ws,
        r,
        2,
        f"=SUM(B{s_r1}:B{s_r5})",
        num_fmt=FMT_INT,
        bold=True,
        align=ALIGN_CENTER,
        fill=FILL_SUBTOTAL,
        border=BORDER_TOTAL,
    )
    write_cell(ws, r, 3, "Active Regional Clusters", fill=FILL_SUBTOTAL, border=BORDER_TOTAL).font = FONT_NOTE
    write_cell(ws, r, 4, "", fill=FILL_SUBTOTAL, border=BORDER_TOTAL)
    write_cell(
        ws,
        r,
        5,
        f"=SUMPRODUCT(B{s_r1}:B{s_r5},E{s_r1}:E{s_r5})",
        num_fmt=FMT_INT,
        bold=True,
        align=ALIGN_CENTER,
        fill=FILL_SUBTOTAL,
        border=BORDER_TOTAL,
    )
    write_cell(
        ws,
        r,
        6,
        f"=IFERROR(G{r}/MAX(1,E{r}),0)",
        num_fmt=FMT_DEC_1,
        bold=True,
        fill=FILL_SUBTOTAL,
        border=BORDER_TOTAL,
    )
    write_cell(
        ws,
        r,
        7,
        f"=SUM(G{s_r1}:G{s_r5})",
        num_fmt=FMT_DEC_1,
        bold=True,
        fill=FILL_SUBTOTAL,
        border=BORDER_TOTAL,
    )
    for cc in (8, 9, 10, 11):
        write_cell(ws, r, cc, "", fill=FILL_SUBTOTAL, border=BORDER_TOTAL)
    write_cell(
        ws, r, 12, f"=SUM(L{s_r1}:L{s_r5})", num_fmt=FMT_DEC_1, bold=True, fill=FILL_SUBTOTAL, border=BORDER_TOTAL
    )
    write_cell(
        ws, r, 13, f"=SUM(M{s_r1}:M{s_r5})", num_fmt=FMT_DEC_1, bold=True, fill=FILL_SUBTOTAL, border=BORDER_TOTAL
    )
    write_cell(
        ws,
        r,
        14,
        '="DCs: "&TEXT(E' + str(r) + ',"#,##0")&" | "&TEXT(G' + str(r) + '/1000,"0.00")&" GW"',
        bold=True,
        align=ALIGN_LEFT,
        fill=FILL_SUBTOTAL,
        border=BORDER_TOTAL,
    )
    if reg is not None:
        reg.register_cell("corp", "active_dc_count", SH_CORP, "E", r, editable=False)
        reg.register_cell("corp", "managed_build_mw", SH_CORP, "G", r, editable=False)
        reg.register_cell("corp", "total_runway_mw", SH_CORP, "M", r, editable=False)
    r += 2

    # ------------------------------------------------------------------
    # Section 2: Corporate HoldCo Overhead, L/C Treasury, Convert & NOL Inputs
    # ------------------------------------------------------------------
    holdco_section = r
    add_section_row(ws, r, "2. Set HoldCo assumptions", COL_FY_END, reg=reg)
    r += 1

    hc_defs = [
        # Left column block (Cols A..D) paired with Right column block (Cols F..I) to keep sheet compact!
        (
            (
                "hc_ga_base",
                "Unallocated HoldCo Executive & Public-Co G&A",
                "$M / Yr",
                DEFAULT_HOLDCO.holdco_ga_base_yr_m,
                FMT_CURR_M,
                RULE_NONNEG,
            ),
            (
                "lc_limit",
                "HoldCo Revolving L/C Facility Commitment",
                "$M",
                DEFAULT_HOLDCO.lc_facility_limit_m,
                FMT_CURR_M,
                RULE_NONNEG,
            ),
            "Public-co G&A + HoldCo L/C line replacing campus cash escrows (CORZ/CRWV/WULF)",
        ),
        (
            (
                "hc_ga_pct",
                "HoldCo Variable G&A (% Consol. Ex-Power Rev)",
                "%",
                DEFAULT_HOLDCO.holdco_ga_pct_rev,
                FMT_PCT_2,
                RULE_PCT_0_1,
            ),
            (
                "lc_sub_pct",
                "Target Campus Cash Escrow L/C Substitution",
                "%",
                DEFAULT_HOLDCO.lc_escrow_sub_target_pct,
                FMT_PCT,
                RULE_PCT_0_1,
            ),
            "Operating leverage as fleet scales + % of restricted cash unlocked via L/Cs",
        ),
        (
            (
                "hc_rd_base",
                "Shared Corporate Platform & Orchestration R&D",
                "$M / Yr",
                DEFAULT_HOLDCO.holdco_rd_base_yr_m,
                FMT_CURR_M,
                RULE_NONNEG,
            ),
            (
                "lc_iss_bps",
                "HoldCo Issued Standby L/C Annual Fee",
                "bps / yr",
                DEFAULT_HOLDCO.holdco_lc_issued_bps,
                FMT_DEC_1,
                RULE_NONNEG,
            ),
            "Multi-cluster scheduling/kernel R&D + issued L/C fronting/spread bps",
        ),
        (
            (
                "hc_sbc_pct",
                "Corporate Stock-Based Compensation (% Rev)",
                "%",
                DEFAULT_HOLDCO.holdco_sbc_pct_rev,
                FMT_PCT_2,
                RULE_PCT_0_1,
            ),
            (
                "lc_und_bps",
                "HoldCo Undrawn L/C Revolver Commitment Fee",
                "bps / yr",
                DEFAULT_HOLDCO.holdco_lc_undrawn_bps,
                FMT_DEC_1,
                RULE_NONNEG,
            ),
            "Non-cash SBC deducted in GAAP EBIT + undrawn revolver commitment fee",
        ),
        (
            (
                "jv_fee_pct",
                "Unconsolidated JV Asset & Dev Mgmt Fee (% Rev)",
                "%",
                DEFAULT_HOLDCO.jv_mgmt_fee_pct_rev,
                FMT_PCT_2,
                RULE_PCT_0_1,
            ),
            (
                "conv_prin",
                "HoldCo Convertible Senior Notes Principal",
                "$M",
                DEFAULT_HOLDCO.holdco_convert_principal_m,
                FMT_CURR_M,
                RULE_NONNEG,
            ),
            "xScale / Hyperscale Fund recurring fee % + Parent convertible notes principal",
        ),
        (
            (
                "open_nol",
                "Opening Federal Net Operating Loss (NOL) Pool",
                "$M",
                DEFAULT_HOLDCO.opening_nol_pool_m,
                FMT_CURR_M,
                RULE_NONNEG,
            ),
            (
                "conv_rate",
                "HoldCo Convertible Senior Notes Coupon",
                "%",
                DEFAULT_HOLDCO.holdco_convert_coupon_pct,
                FMT_PCT_2,
                RULE_PCT_0_1,
            ),
            "Opening corporate NOL carryforward + low-coupon HoldCo convert rate (2.75%)",
        ),
        (
            (
                "nol_cap_pct",
                "IRC Sec. 172 Annual NOL Taxable Offset Cap",
                "%",
                DEFAULT_HOLDCO.nol_offset_cap_pct,
                FMT_PCT,
                RULE_PCT_0_1,
            ),
            (
                "va_flag",
                "ASC 740 Full Valuation Allowance Toggle (0/1)",
                "Binary",
                DEFAULT_HOLDCO.valuation_allowance_flag,
                FMT_INT,
                RULE_BIN,
            ),
            "80% post-TCJA taxable income cap; 1 = Full Valuation Allowance blocks NOL offset",
        ),
        (
            ("corp_ke", "Corporate Sponsor Cost of Equity (Ke)", "%", DEFAULT_HOLDCO.corp_ke, FMT_PCT_2, RULE_HURDLE),
            (
                "corp_mult",
                "Corporate Platform Terminal EV / EBITDA Mult",
                "x",
                DEFAULT_HOLDCO.corp_exit_ebitda_mult,
                FMT_MULT,
                RULE_POS,
            ),
            "Discount rate for Corporate FCFE NPV + diversified platform exit multiple",
        ),
    ]

    for (k1, l1, u1, v1, fmt1, rl1), (k2, l2, u2, v2, fmt2, rl2), note_txt in hc_defs:
        set_row_height(ws, r, HT_INPUT_ROW)
        write_cell(ws, r, 1, l1, border=BORDER_GRID)
        write_cell(ws, r, 2, u1, align=ALIGN_CENTER, border=BORDER_GRID)
        ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=3)
        c_n = ws.cell(r, 3, note_txt)
        c_n.font = FONT_NOTE
        c_n.border = BORDER_GRID
        write_cell(ws, r, 4, v1, num_fmt=fmt1, is_input=True, fill=FILL_INPUT, border=BORDER_GRID)

        ws.merge_cells(start_row=r, start_column=5, end_row=r, end_column=8)
        write_cell(ws, r, 5, l2, align=ALIGN_LEFT, border=BORDER_GRID)
        for cc in range(6, 9):
            ws.cell(r, cc).border = BORDER_GRID
        write_cell(ws, r, 9, u2, align=ALIGN_CENTER, border=BORDER_GRID)
        write_cell(ws, r, 10, v2, num_fmt=fmt2, is_input=True, fill=FILL_INPUT, border=BORDER_GRID)

        ws.merge_cells(start_row=r, start_column=11, end_row=r, end_column=14)
        for cc in range(11, 15):
            ws.cell(r, cc).border = BORDER_GRID

        cr[k1] = f"$D${r}"
        cr[k2] = f"$J${r}"
        if reg is not None:
            reg.register_cell("corp", k1, SH_CORP, "D", r, editable=True, rule=rl1)
            reg.register_cell("corp", k2, SH_CORP, "J", r, editable=True, rule=rl2)
        r += 1

    set_row_height(ws, r, 8.0)
    r += 1

    # ------------------------------------------------------------------
    # Reserve Row Layout for Sections 3, 4, and 5 so Section 3/4 formulas
    # can cleanly INDEX Section 5's 6-Archetype Reference Block (0..5)
    # ------------------------------------------------------------------
    # Helper to write annual 10-year row (Cols A..N: Label | Units | Notes | 10-Yr/Peak | FY27..FY36)
    def write_corp_10y_header(hdr_row: int, title_text: str) -> int:
        add_section_row(ws, hdr_row, title_text, COL_FY_END, reg=reg)
        r_h = hdr_row + 1
        set_row_height(ws, r_h, 21.0)
        for c_i, t_h in (
            (1, "Corporate Platform Line Item"),
            (2, "Units"),
            (3, "Consolidation & Roll-Up Basis"),
            (4, "10-Yr / Peak"),
        ):
            hc = ws.cell(r_h, c_i, t_h)
            hc.font = FONT_TBL_HDR
            hc.fill = FILL_COL_HDR
            hc.alignment = ALIGN_LEFT if c_i in (1, 3) else ALIGN_CENTER
            hc.border = BORDER_HDR
        for y_i in range(1, 11):
            hc = ws.cell(r_h, COL_FY_START + y_i - 1, f"FY{2026 + y_i}E")
            hc.font = FONT_TBL_HDR
            hc.fill = FILL_COL_HDR
            hc.alignment = ALIGN_CENTER
            hc.border = BORDER_HDR
        return r_h + 1

    def write_corp_row(
        row_idx: int,
        key: str,
        label: str,
        unit: str,
        note: str,
        fy_fn: Any,
        fmt: str,
        agg: str = "sum",
        *,
        is_sub: bool = False,
        is_tot: bool = False,
    ) -> int:
        set_row_height(ws, row_idx, HT_DATA_ROW)
        fill_r = FILL_SUBTOTAL if (is_sub or is_tot) else None
        bdr_r = BORDER_TOTAL if is_tot else BORDER_GRID
        bold_r = is_sub or is_tot
        write_cell(ws, row_idx, 1, label, bold=bold_r, fill=fill_r, border=bdr_r)
        write_cell(ws, row_idx, 2, unit, align=ALIGN_CENTER, fill=fill_r, border=bdr_r)
        cn = ws.cell(row_idx, 3, note)
        cn.font = FONT_NOTE
        if fill_r:
            cn.fill = fill_r
        cn.border = bdr_r

        for y_i in range(1, 11):
            col_c = COL_FY_START + y_i - 1
            cl = get_column_letter(col_c)
            pl = get_column_letter(col_c - 1) if y_i > 1 else None
            write_cell(ws, row_idx, col_c, fy_fn(y_i, cl, pl), num_fmt=fmt, bold=bold_r, fill=fill_r, border=bdr_r)

        if agg == "sum":
            tot_f = f"=SUM(E{row_idx}:N{row_idx})"
        elif agg == "max":
            tot_f = f"=MAX(E{row_idx}:N{row_idx})"
        elif agg == "end":
            tot_f = f"=N{row_idx}"
        elif agg.startswith("custom:"):
            tot_f = agg[len("custom:") :]
        else:
            tot_f = f"=AVERAGE(E{row_idx}:N{row_idx})"
        write_cell(ws, row_idx, 4, tot_f, num_fmt=fmt, bold=True, fill=fill_r, border=bdr_r)

        cr[key] = row_idx
        if reg is not None:
            reg.register_cell("corp", f"{key}_tot", SH_CORP, "D", row_idx, editable=False)
        return row_idx + 1

    # Calculate exact row where Section 5 (Standardized 100 MW Archetype Reference Profiles) begins:
    # Sec 3 = 2 header rows + 7 data rows + 1 spacer = 10 rows
    # Sec 4 = 2 header rows + 25 data rows + 1 spacer = 28 rows
    sec3_hdr_row = r
    sec4_hdr_row = sec3_hdr_row + 10
    sec5_hdr_row = sec4_hdr_row + 28

    # ------------------------------------------------------------------
    # Build Section 5 FIRST so we have exact row numbers for the 6x10 tables
    # ------------------------------------------------------------------
    r5 = write_corp_10y_header(sec5_hdr_row, "5. Compare 100 MW archetypes")
    cr["navigation_rows"] = (slot_rows[0], holdco_section, sec3_hdr_row, sec4_hdr_row, sec5_hdr_row)
    sec5_group_start = r5

    # Metrics needed per Archetype (0..5), each is a contiguous 6-row block (row 0 = Active Link, rows 1..5 = Deals 1..5):
    #   act_mw, rev, ex_rev, ebitda, da, spv_int, capex_net, restr_cash, spv_debt
    arch_blocks: dict[str, int] = {}

    # Live annual parametric expressions for Deal column `dc` in ('E','F','G','H','I') on Inputs & Pre-NTP:
    # Driven dynamically by Inputs!{dc}*, Pre-NTP!{dc}*, Chip & Cooling Specs, and Global Stress Overlay Inputs!$C$5!
    sc_price = a["scen_price_mult"]
    sc_util = a["scen_util_delta"]
    sc_capex = a["scen_capex_mult"]
    sc_delay = a["scen_delay_qtrs"]
    sc_pwr = a["scen_power_mult"]
    sc_spr = a["scen_spread_bps"]

    def _d_in(dc: str, key_row: str) -> str:
        return f"{q_in}!${dc}${a[key_row]}"

    def _d_pr(dc: str, key_row: str) -> str:
        return f"{q_pr}!${dc}${p[key_row]}"

    # Write 9 contiguous 6-row archetype tables in Section 5
    metric_specs = [
        ("arch_act_mw", "Active Critical IT MW (100 MW Base)", "MW", FMT_DEC_1, "max"),
        ("arch_rev", "Annual GAAP Revenue (100 MW Base)", "$M", FMT_CURR_M, "sum"),
        ("arch_ex_rev", "Annual Ex-Power Revenue (100 MW Base)", "$M", FMT_CURR_M, "sum"),
        ("arch_ebitda", "Segment Adjusted EBITDA (100 MW Base)", "$M", FMT_CURR_M, "sum"),
        ("arch_da", "Campus Book D&A + ESA Amort + ARO Accretion", "$M", FMT_CURR_M, "sum"),
        ("arch_capex", "Net Cash CapEx Outflow (Excl. Escrow)", "$M", FMT_CURR_M, "sum"),
        ("arch_restr", "Ending Cash Utility & Queue Escrow", "$M", FMT_CURR_M, "end"),
        ("arch_debt", "Ending Non-Recourse SPV Debt + Preferred", "$M", FMT_CURR_M, "end"),
        ("arch_int", "SPV Debt Cash Interest & Fee Amortization", "$M", FMT_CURR_M, "sum"),
        ("arch_op_inc", "Campus Pre-Tax Operating Income (EBITDA - D&A - Int)", "$M", FMT_CURR_M, "sum"),
        ("arch_fcf_pre", "Campus Levered Pre-Tax Cash Flow (EBITDA - CapEx - Int + dDebt)", "$M", FMT_CURR_M, "sum"),
        ("arch_exit_eq", "Campus Net Terminal Equity Value (EBITDA x Mult - Debt)", "$M", FMT_CURR_M, "end"),
    ]

    for m_key, m_lbl, m_unit, m_fmt, m_agg in metric_specs:
        arch_blocks[m_key] = r5

        # Row offset 0: Archetype 0 = Exact 1:1 link to Active Single-Campus Schedules normalized to 100 MW (Cols E..N)
        norm0 = f"(100/MAX(1,{a['total_campus_mw']}))"

        def _active_link_fn(y_i: int, cl: str, _pl: str | None, mk: str = m_key) -> str:
            if mk == "arch_act_mw":
                return f"=({q_cap}!{cl}{c['active_it_mw']})*{norm0}"
            if mk == "arch_rev":
                return f"=({q_rev}!{cl}{rv['tot_rev']})*{norm0}"
            if mk == "arch_ex_rev":
                return f"=({q_rev}!{cl}{rv['ex_pwr_rev']})*{norm0}"
            if mk == "arch_ebitda":
                return f"=({q_fin}!{cl}{f['adj_ebitda']})*{norm0}"
            if mk == "arch_da":
                return (
                    f"=({q_capex}!{cl}{x['tot_book_da']}+{q_pr}!{cl}{p['esa_amort']}+{q_pr}!{cl}{p['aro_acc']})*{norm0}"
                )
            if mk == "arch_int":
                return f"=({q_fin}!{cl}{f['cash_int']}+{q_fin}!{cl}{f['fee_amort']})*{norm0}"
            if mk == "arch_capex":
                return f"=-({q_fin}!{cl}{f['cfi']}-{q_pr}!{cl}{p['cfi_restr_cash']})*{norm0}"
            if mk == "arch_restr":
                return f"=({q_pr}!{cl}{p['restr_cash_end']})*{norm0}"
            if mk == "arch_op_inc":
                return f"={cl}{arch_blocks['arch_ebitda']}-{cl}{arch_blocks['arch_da']}-{cl}{arch_blocks['arch_int']}"
            if mk == "arch_fcf_pre":
                r_db0 = arch_blocks["arch_debt"]
                d_chg = f"{cl}{r_db0}" if y_i == 1 else f"({cl}{r_db0}-{_pl}{r_db0})"
                return (
                    f"={cl}{arch_blocks['arch_ebitda']}-{cl}{arch_blocks['arch_capex']}"
                    f"-{cl}{arch_blocks['arch_int']}+{d_chg}"
                )
            if mk == "arch_exit_eq":
                return f"=MAX(0,{cl}{arch_blocks['arch_ebitda']}*{cr['corp_mult']}-{cl}{arch_blocks['arch_debt']})"
            return f"=({q_debt}!{cl}{d['tot_debt_end']}+{q_debt}!{cl}{d['pref_end']})*{norm0}"

        r5 = write_corp_row(
            r5,
            f"{m_key}_0",
            f"{m_lbl} — [0: Active Schedule]",
            m_unit,
            "Exact 1:1 link to Tabs 9-15 FY columns",
            _active_link_fn,
            m_fmt,
            m_agg,
        )

        # Rows offset 1..5: Deals 1..5 live stress-linked formulas from Inputs!E:I & Pre-NTP!E:I
        for d_idx, dc in enumerate(("E", "F", "G", "H", "I"), start=1):
            md = _d_in(dc, "operating_mode_row")
            sku1 = _d_in(dc, "primary_chip_id_row")
            ct_id = _d_in(dc, "cooling_tier_id_row")
            dcc_d = _d_in(dc, "campus_dc_count_row")
            p1m_d = _d_in(dc, "phase1_mw_row")
            p2m_d = _d_in(dc, "phase2_mw_row")
            p3m_d = _d_in(dc, "phase3_mw_row")
            p1q_d = f"({_d_in(dc, 'phase1_rfs_q_row')}+{sc_delay})"
            p2q_d = f"({_d_in(dc, 'phase2_rfs_q_row')}+{sc_delay})"
            p3q_d = f"({_d_in(dc, 'phase3_rfs_q_row')}+{sc_delay})"

            # Active MW at Q4 of year y_i (q_end = 4*y_i) and average active MW across the 4 quarters of year y_i
            def _end_mw_expr(
                y_i: int,
                p1q_s: str = p1q_d,
                p2q_s: str = p2q_d,
                p3q_s: str = p3q_d,
                m1: str = p1m_d,
                m2: str = p2m_d,
                m3: str = p3m_d,
            ) -> str:
                qe = y_i * 4
                return f"(IF({qe}>={p1q_s},{m1},0)+IF({qe}>={p2q_s},{m2},0)+IF({qe}>={p3q_s},{m3},0))"

            def _qtr_mw_sum_expr(
                y_i: int,
                p1q_s: str = p1q_d,
                p2q_s: str = p2q_d,
                p3q_s: str = p3q_d,
                m1: str = p1m_d,
                m2: str = p2m_d,
                m3: str = p3m_d,
            ) -> str:
                # Number of active quarters in year y_i (0..4) for a phase with RFS pq: MAX(0, MIN(4, 4*y_i - pq + 1))
                return (
                    f"(MAX(0,MIN(4,{y_i * 4}-{p1q_s}+1))*{m1}"
                    f"+MAX(0,MIN(4,{y_i * 4}-{p2q_s}+1))*{m2}"
                    f"+MAX(0,MIN(4,{y_i * 4}-{p3q_s}+1))*{m3})"
                )

            # Chip specs via INDEX on Chip & Cooling Specs rows cs..ce & Cooling Tiers rows ts..te:
            cs, ce = int(ref["specs"]["chip_start_r"]), int(ref["specs"]["chip_end_r"])
            ts, te = int(ref["specs"]["cool_start_r"]), int(ref["specs"]["cool_end_r"])
            c_cpr = f"INDEX({q_sp}!$E${cs}:$E${ce},{sku1})"
            c_rkw = f"INDEX({q_sp}!$F${cs}:$F${ce},{sku1})"
            c_bom = f"(INDEX({q_sp}!$U${cs}:$U${ce},{sku1})+INDEX({q_sp}!$V${cs}:$V${ce},{sku1}))"
            c_crate = f"INDEX({q_sp}!$W${cs}:$W${ce},{sku1})"
            c_srate = f"INDEX({q_sp}!$X${cs}:$X${ce},{sku1})"
            c_tps_r = f"INDEX({q_sp}!$AD${cs}:$AD${ce},{sku1})"
            cool_pue = f"INDEX({q_sp}!$D${ts}:$D${te},{ct_id})"
            cool_mep_m = f"INDEX({q_sp}!$E${ts}:$E${te},{ct_id})"
            cool_cdu_m = f"INDEX({q_sp}!$F${ts}:$F${te},{ct_id})"

            racks_mw = f"(1000*{_d_in(dc, 'compute_it_share_row')}/{c_rkw})"
            chips_mw = f"({racks_mw}*{c_cpr}*(1-{_d_in(dc, 'rma_spare_buffer_row')}))"
            pwr_mwh = f"(((1-{_d_in(dc, 'btm_gas_share_row')})*{_d_in(dc, 'grid_power_mwh_row')}+{_d_in(dc, 'btm_gas_share_row')}*{_d_in(dc, 'btm_power_mwh_row')})*{sc_pwr}+{_d_in(dc, 'water_chem_mwh_row')})"

            def _make_deal_fn(
                mk: str = m_key,
                dc_s: str = dc,
                md_s: str = md,
                chips_s: str = chips_mw,
                racks_s: str = racks_mw,
                crate_s: str = c_crate,
                srate_s: str = c_srate,
                tps_s: str = c_tps_r,
                bom_s: str = c_bom,
                pue_s: str = cool_pue,
                cmep_s: str = cool_mep_m,
                ccdu_s: str = cool_cdu_m,
                pwr_s: str = pwr_mwh,
                p1q_s: str = p1q_d,
                p2q_s: str = p2q_d,
                p3q_s: str = p3q_d,
                dcc_s: str = dcc_d,
                m1_s: str = p1m_d,
                m2_s: str = p2m_d,
                m3_s: str = p3m_d,
            ) -> Any:
                tot_m = f"({dcc_s}*({m1_s}+{m2_s}+{m3_s}))"
                tax_m = f"(1+{_d_in(dc_s, 'sales_tax_rate_row')}*(1-{_d_in(dc_s, 'dc_tax_exemption_pct_row')}))"
                fac_mw_e = (
                    f"IF({md_s}=2,0,({_d_in(dc_s, 'land_interconnect_m_mw_row')}+{_d_in(dc_s, 'core_shell_m_mw_row')}"
                    f"+({_d_in(dc_s, 'base_mep_m_mw_row')}*{cmep_s}+{ccdu_s})*{tax_m})*{sc_capex})"
                )
                it_mw_e = f"IF({md_s}=4,0,{racks_s}*{bom_s}*{sc_capex}*{tax_m})"

                def _fn(y_i: int, cl: str, _pl: str | None) -> str:
                    nm = f"(100/MAX(1,{tot_m}))"
                    qmw = f"({dcc_s}*{_qtr_mw_sum_expr(y_i, p1q_s, p2q_s, p3q_s, m1_s, m2_s, m3_s)}*{nm})"
                    emw = f"({dcc_s}*{_end_mw_expr(y_i, p1q_s, p2q_s, p3q_s, m1_s, m2_s, m3_s)}*{nm})"
                    esc_p = f"((1+{_d_in(dc_s, 'power_annual_esc_row')})^{y_i - 1})"
                    esc_l = f"((1+{_d_in(dc_s, 'propco_annual_escalator_row')})^{y_i - 1})"

                    if mk == "arch_act_mw":
                        return f"={emw}"
                    if mk in ("arch_rev", "arch_ex_rev"):
                        c_sh = _d_in(dc_s, "committed_share_row")
                        s_ut = f"MIN(0.98,MAX(0.25,{_d_in(dc_s, 'spot_base_util_row')}+{sc_util}))"
                        i_ut = f"MIN(0.90,MAX(0.25,{_d_in(dc_s, 'inference_fleet_util_row')}+{sc_util}))"
                        bm_rev_q_mw = f"({chips_s}*2190*({c_sh}*{crate_s}*{sc_price}+(1-{c_sh})*{s_ut}*{srate_s}*{sc_price})/1000000)"
                        tok_p = (
                            f"((1-{_d_in(dc_s, 'output_token_share_row')})*{_d_in(dc_s, 'input_price_m_tok_row')}"
                            f"*((1-{_d_in(dc_s, 'prompt_cache_hit_rate_row')})+{_d_in(dc_s, 'prompt_cache_hit_rate_row')}*{_d_in(dc_s, 'cached_input_disc_row')})"
                            f"+{_d_in(dc_s, 'output_token_share_row')}*{_d_in(dc_s, 'output_price_m_tok_row')})*{sc_price}"
                        )
                        tok_rev_q_mw = f"({chips_s}*{tps_s}*1.55*{i_ut}*2190*3600/1000000*{tok_p}/1000000)"
                        pr_base_q_mw = (
                            f"((1000*{_d_in(dc_s, 'propco_lease_kw_mo_row')}*{sc_price}*{esc_l}*3"
                            f"+{racks_s}*{_d_in(dc_s, 'cross_connect_rack_mo_row')}*3)/1000000)"
                        )
                        pr_pass_q_mw = (
                            f"(0.95*0.80*{pue_s}*2190*{pwr_s}*{esc_p}/1000000*{_d_in(dc_s, 'propco_nnn_passthrough_row')})"
                            if mk == "arch_rev"
                            else "0"
                        )
                        return f"={qmw}*IF({md_s}=4,{pr_base_q_mw}+{pr_pass_q_mw},IF({md_s}=3,{tok_rev_q_mw},{bm_rev_q_mw}))"

                    r_act = arch_blocks["arch_act_mw"] + d_idx
                    r_exr = arch_blocks["arch_ex_rev"] + d_idx

                    if mk == "arch_ebitda":
                        pwr_q_mw = f"(0.82*{pue_s}*2190*{pwr_s}*{esc_p}/1000000)"
                        colo_q_mw = f"IF({md_s}=2,1000*{_d_in(dc_s, 'colo_rent_kw_mo_row')}*3*{esc_l}/1000000,0)"
                        fix_q_mw = (
                            f"(({_d_in(dc_s, 'dc_ops_staff_mw_yr_row')}+IF({md_s}=2,0,{_d_in(dc_s, 'prop_tax_ins_mw_yr_row')})"
                            f"+{it_mw_e}*{_d_in(dc_s, 'rma_maint_pct_it_row')})/4)"
                        )
                        var_pct = f"(IF({md_s}=4,0,{_d_in(dc_s, 'sre_infra_pct_rev_row')}+{_d_in(dc_s, 'rd_pct_rev_row')})+{_d_in(dc_s, 'sga_pct_rev_row')})"
                        base_op_yr = f"IF({cl}{r_act}>0,4*(IF({md_s}=4,0,{_d_in(dc_s, 'rd_base_qtr_m_row')})+{_d_in(dc_s, 'sga_base_qtr_m_row')})*{nm},0)"
                        pr_leak_mw = f"IF({md_s}=4,0.95*0.80*{pue_s}*2190*{pwr_s}*{esc_p}/1000000*(1-{_d_in(dc_s, 'propco_nnn_passthrough_row')}),{pwr_q_mw})"
                        return f"={cl}{r_exr}*(1-{var_pct})-{qmw}*({pr_leak_mw}+{colo_q_mw}+{fix_q_mw})-{base_op_yr}"

                    if mk == "arch_da":
                        fac_da_mw_yr = f"IF({md_s}=2,0,{fac_mw_e}/20)"
                        it_da_mw_yr = f"IF({md_s}=4,0,{it_mw_e}/MAX(1,{_d_in(dc_s, 'gpu_useful_life_yrs_row')}))"
                        return f"=({qmw}/4)*({fac_da_mw_yr}+{it_da_mw_yr})"

                    if mk == "arch_capex":
                        it_add_yr = (
                            f"({cl}{r_act}*{it_mw_e})" if y_i == 1 else f"(MAX(0,{cl}{r_act}-{_pl}{r_act})*{it_mw_e})"
                        )
                        fac_yr = f"(60*{fac_mw_e})" if y_i == 1 else (f"(40*{fac_mw_e})" if y_i == 2 else "0")
                        ref_yr = (
                            f"+IF(AND({md_s}<>4,{_d_in(dc_s, 'enable_yr6_refresh_row')}=1),60*{it_mw_e},0)"
                            if y_i == 6
                            else (
                                f"+IF(AND({md_s}<>4,{_d_in(dc_s, 'enable_yr6_refresh_row')}=1),40*{it_mw_e},0)"
                                if y_i == 7
                                else ""
                            )
                        )
                        maint_yr = f"({cl}{r_exr}*{_d_in(dc_s, 'maint_capex_pct_rev_row')})"
                        return f"={fac_yr}+{it_add_yr}{ref_yr}+{maint_yr}"

                    if mk == "arch_restr":
                        qe = y_i * 4
                        rel_q = f"(MAX({p1q_s},{p2q_s},{p3q_s})+{_d_pr(dc_s, 'release_qtrs_row')})"
                        pre_s = f"(({_d_pr(dc_s, 'study_crd_mw_row')}+{_d_pr(dc_s, 'sub_upg_mw_row')})*IF({md_s}=2,0,1)+{_d_pr(dc_s, 'lease_sec_mw_row')})*{sc_capex}"
                        post_s = f"({_d_pr(dc_s, 'lease_sec_mw_row')}*{sc_capex})"
                        gross_s = f"(MAX(0,100-{cl}{r_act})*{pre_s}+IF({qe}<{rel_q},{cl}{r_act}*{post_s},0))"
                        return f"={gross_s}*(1-{_d_pr(dc_s, 'lc_share_row')})"

                    if mk == "arch_debt":
                        prop_d = f"IF({md_s}=2,0,100*{fac_mw_e}*({_d_in(dc_s, 'propco_max_ltc_row')}+IF({_d_in(dc_s, 'enable_pref_equity_row')}=1,{_d_in(dc_s, 'pref_share_of_fac_row')},0))*MAX(0,1-MAX(0,{y_i}-2)/20))"
                        ddtl_sched = (
                            f"MAX(0,1-({y_i}-1)/4)"
                            if y_i <= 5
                            else f"IF({_d_in(dc_s, 'enable_yr6_refresh_row')}=1,MAX(0,1-({y_i}-6)/4),0)"
                        )
                        ddtl_d = (
                            f"IF({md_s}=4,0,{cl}{r_act}*{it_mw_e}*{_d_in(dc_s, 'ddtl_advance_rate_row')}*{ddtl_sched})"
                        )
                        return f"={prop_d}+{ddtl_d}"

                    if mk == "arch_op_inc":
                        return (
                            f"={cl}{arch_blocks['arch_ebitda'] + d_idx}"
                            f"-{cl}{arch_blocks['arch_da'] + d_idx}"
                            f"-{cl}{arch_blocks['arch_int'] + d_idx}"
                        )
                    if mk == "arch_fcf_pre":
                        r_dbd = arch_blocks["arch_debt"] + d_idx
                        d_chg = f"{cl}{r_dbd}" if y_i == 1 else f"({cl}{r_dbd}-{_pl}{r_dbd})"
                        return (
                            f"={cl}{arch_blocks['arch_ebitda'] + d_idx}-{cl}{arch_blocks['arch_capex'] + d_idx}"
                            f"-{cl}{arch_blocks['arch_int'] + d_idx}+{d_chg}"
                        )
                    if mk == "arch_exit_eq":
                        return (
                            f"=MAX(0,{cl}{arch_blocks['arch_ebitda'] + d_idx}*{cr['corp_mult']}"
                            f"-{cl}{arch_blocks['arch_debt'] + d_idx})"
                        )

                    # arch_int
                    r_dbt = arch_blocks["arch_debt"] + d_idx
                    rate_bl = (
                        f"({_d_in(dc_s, 'base_sofr_row')}+({_d_in(dc_s, 'propco_spread_bps_row')}+{sc_spr})/10000)"
                    )
                    return f"={cl}{r_dbt}*{rate_bl}"

                return _fn

            r5 = write_corp_row(
                r5,
                f"{m_key}_{d_idx}",
                f"  Deal {d_idx} Reference Profile",
                m_unit,
                f"Live Deal {d_idx} x Active Stress",
                _make_deal_fn(),
                m_fmt,
                m_agg,
            )

    if reg is not None:
        reg.register_row_group(SH_CORP, sec5_group_start, r5 - 1)
    cr["sec5_end_row"] = r5 - 1

    # Helper building dynamic 8-slot shifted & scaled expression across Archetypes 0..5 for FY y_i (1..10)
    def _portfolio_sum_expr(
        block_key: str,
        y_i: int,
        *,
        mode_filter: str = "all",  # "all", "cons" (modes 1 & 2), "jv" (mode 3), "vie_nci" (mode 2 * (1-stake)), "jv_stake" (mode 3 * stake)
    ) -> str:
        b_start = arch_blocks[block_key]
        b_end = b_start + 5
        parts: list[str] = []
        for sr in slot_rows:
            tau = f"({y_i}-$H${sr}+1)"
            val_lookup = (
                f"IF(OR({tau}<1,{tau}>10),0,"
                f"IFERROR(INDEX($E${b_start}:$N${b_end},IF($D${sr}>=0,$D${sr}+1,99),{tau}),0))*MAX(0,$G${sr}/100)"
            )
            if mode_filter == "all":
                cond = f"($B${sr}=1)"
                mult = "1"
            elif mode_filter == "cons":
                cond = f"AND($B${sr}=1,$I${sr}<=2)"
                mult = "1"
            elif mode_filter == "jv":
                cond = f"AND($B${sr}=1,$I${sr}=3)"
                mult = "1"
            elif mode_filter == "vie_nci":
                cond = f"AND($B${sr}=1,$I${sr}=2)"
                mult = f"(1-$J${sr})"
            else:  # jv_stake
                cond = f"AND($B${sr}=1,$I${sr}=3)"
                mult = f"$J${sr}"
            parts.append(f"IF({cond},{val_lookup}*{mult},0)")
        return "+".join(parts)

    # ------------------------------------------------------------------
    # Section 3: 5-Stage Corporate Capacity Funnel (MW)
    # ------------------------------------------------------------------
    r3 = write_corp_10y_header(sec3_hdr_row, "3. Review capacity by stage")
    pt_r = cr["port_tot_row"]

    r3 = write_corp_row(
        r3,
        "s1_prosp_mw",
        "Stage 1: Early Prospective & Site-Screening Pipeline",
        "MW",
        "60% of configured Pre-NTP pipeline envelope",
        lambda y_i, cl, pl: f"=L{pt_r}*0.60",
        FMT_DEC_1,
        "max",
    )
    r3 = write_corp_row(
        r3,
        "s2_queue_mw",
        "Stage 2: Land-Controlled & ISO/RTO Queue Study MW",
        "MW",
        "40% of configured Pre-NTP pipeline envelope",
        lambda y_i, cl, pl: f"=L{pt_r}*0.40",
        FMT_DEC_1,
        "max",
    )
    r3 = write_corp_row(
        r3,
        "s3_prebuild_mw",
        "Stage 3: Contracted / Secured Pre-NTP Scheduled MW",
        "MW",
        "Enabled campus MW awaiting NTP start year",
        lambda y_i, cl, pl: "=" + "+".join(f"IF(AND($B${sr}=1,{y_i}<$H${sr}),$G${sr},0)" for sr in slot_rows),
        FMT_DEC_1,
        "max",
    )
    # Pre-register s5_managed_mw so s4_cip_mw can reference active managed MW cleanly
    s4_row_num = r3
    s5_mgd_row_num = r3 + 1
    s5_con_row_num = r3 + 2
    tot_run_row_num = r3 + 3

    write_corp_row(
        s5_mgd_row_num,
        "s5_managed_mw",
        "Stage 5A: Active Energized Critical IT MW (Total Managed)",
        "MW",
        "Wholly-Owned + Consolidated VIE + Equity-Method JVs",
        lambda y_i, cl, pl: f"={_portfolio_sum_expr('arch_act_mw', y_i, mode_filter='all')}",
        FMT_DEC_1,
        "max",
        is_sub=True,
    )
    write_corp_row(
        s4_row_num,
        "s4_cip_mw",
        "Stage 4: Post-NTP Under-Construction (CIP) Critical IT MW",
        "MW",
        "Post-NTP campus MW under S-curve construction",
        lambda y_i, cl, pl: (
            "=MAX(0,("
            + "+".join(f"IF(AND($B${sr}=1,{y_i}>=$H${sr}),$G${sr},0)" for sr in slot_rows)
            + f")-{cl}{s5_mgd_row_num})"
        ),
        FMT_DEC_1,
        "max",
    )
    write_corp_row(
        s5_con_row_num,
        "s5_cons_mw",
        "Stage 5B: Consolidated Active Critical IT MW (GAAP)",
        "MW",
        "Excludes unconsolidated Equity-Method JV campuses",
        lambda y_i, cl, pl: f"={_portfolio_sum_expr('arch_act_mw', y_i, mode_filter='cons')}",
        FMT_DEC_1,
        "max",
        is_sub=True,
    )
    write_corp_row(
        tot_run_row_num,
        "tot_funnel_mw",
        "Total Corporate Platform Power Runway (Stages 1-5A)",
        "MW",
        "Prospective + Queue + Pre-Build + CIP + Active Managed MW",
        lambda y_i, cl, pl: (
            f"={cl}{cr['s1_prosp_mw']}+{cl}{cr['s2_queue_mw']}+{cl}{cr['s3_prebuild_mw']}+{cl}{s4_row_num}+{cl}{s5_mgd_row_num}"
        ),
        FMT_DEC_1,
        "max",
        is_tot=True,
    )
    set_row_height(ws, tot_run_row_num + 1, 8.0)

    # ------------------------------------------------------------------
    # Section 4: Consolidated Corporate P&L, HoldCo L/Cs, NOLs & Returns
    # ------------------------------------------------------------------
    r4 = write_corp_10y_header(sec4_hdr_row, "4. Review financial results")

    r4 = write_corp_row(
        r4,
        "cons_campus_rev",
        "Consolidated Campus Segment Revenue",
        "$M",
        "Modes 1 & 2 consolidated campus revenue",
        lambda y_i, cl, pl: f"={_portfolio_sum_expr('arch_rev', y_i, mode_filter='cons')}",
        FMT_CURR_M,
        "sum",
    )
    r4 = write_corp_row(
        r4,
        "cons_ex_pwr_rev",
        "  Memo: Consolidated Ex-Power Revenue",
        "$M",
        "Drives variable HoldCo G&A",
        lambda y_i, cl, pl: f"={_portfolio_sum_expr('arch_ex_rev', y_i, mode_filter='cons')}",
        FMT_CURR_M,
        "sum",
    )
    r4 = write_corp_row(
        r4,
        "jv_mgmt_fees",
        "Plus: Unconsolidated JV Asset & Development Mgmt Fees",
        "$M",
        "HoldCo fee % x 100% gross JV campus revenue",
        lambda y_i, cl, pl: f"=({_portfolio_sum_expr('arch_rev', y_i, mode_filter='jv')})*{cr['jv_fee_pct']}",
        FMT_CURR_M,
        "sum",
    )
    r4 = write_corp_row(
        r4,
        "corp_tot_rev",
        "Total Consolidated Corporate Revenue",
        "$M",
        "Consolidated Campus Revenue + JV Management Fees",
        lambda y_i, cl, pl: f"={cl}{cr['cons_campus_rev']}+{cl}{cr['jv_mgmt_fees']}",
        FMT_CURR_M,
        "sum",
        is_sub=True,
    )
    r4 = write_corp_row(
        r4,
        "seg_adj_ebitda",
        "Total Consolidated Segment Adjusted EBITDA",
        "$M",
        "Before unallocated HoldCo R&D and G&A",
        lambda y_i, cl, pl: f"={_portfolio_sum_expr('arch_ebitda', y_i, mode_filter='cons')}",
        FMT_CURR_M,
        "sum",
    )
    r4 = write_corp_row(
        r4,
        "holdco_opex",
        "Less: Unallocated HoldCo Platform R&D & Executive G&A",
        "$M",
        "Fixed HoldCo R&D + G&A base + Variable % Ex-Power Rev",
        lambda y_i, cl, pl: (
            f"=IF($B${pt_r}>0,{cr['hc_rd_base']}+{cr['hc_ga_base']},0)+{cl}{cr['cons_ex_pwr_rev']}*{cr['hc_ga_pct']}"
        ),
        FMT_CURR_M,
        "sum",
    )
    r4 = write_corp_row(
        r4,
        "corp_adj_ebitda",
        "Consolidated Corporate Adjusted EBITDA",
        "$M",
        "Segment EBITDA + JV Mgmt Fees - Unallocated HoldCo OpEx",
        lambda y_i, cl, pl: f"={cl}{cr['seg_adj_ebitda']}+{cl}{cr['jv_mgmt_fees']}-{cl}{cr['holdco_opex']}",
        FMT_CURR_M,
        "sum",
        is_sub=True,
    )
    r4 = write_corp_row(
        r4,
        "corp_ebitda_margin",
        "Consolidated Corporate Adjusted EBITDA Margin",
        "%",
        "Demonstrates multi-campus HoldCo operating leverage",
        lambda y_i, cl, pl: f"=IF({cl}{cr['corp_tot_rev']}>0.1,{cl}{cr['corp_adj_ebitda']}/{cl}{cr['corp_tot_rev']},0)",
        FMT_PCT,
        f"custom:=IF(D{cr['corp_tot_rev']}>0.1,D{cr['corp_adj_ebitda']}/D{cr['corp_tot_rev']},0)",
    )
    r4 = write_corp_row(
        r4,
        "cons_da_sbc",
        "Less: Campus D&A, ESA Amort, ARO Accretion & HoldCo SBC",
        "$M",
        "Consolidated D&A + non-cash corporate SBC",
        lambda y_i, cl, pl: (
            f"=({_portfolio_sum_expr('arch_da', y_i, mode_filter='cons')})+{cl}{cr['cons_campus_rev']}*{cr['hc_sbc_pct']}"
        ),
        FMT_CURR_M,
        "sum",
    )
    r4 = write_corp_row(
        r4,
        "jv_eq_inc",
        "Memo: After-Tax Equity in Earnings of Unconsolidated JVs",
        "$M",
        "Sponsor Stake % x Unconsolidated JV Net Earnings (ASC 323)",
        lambda y_i, cl, pl: (
            f"=({_portfolio_sum_expr('arch_op_inc', y_i, mode_filter='jv_stake')})"
            f"*(1-IF(({_portfolio_sum_expr('arch_op_inc', y_i, mode_filter='jv_stake')})>0,{a['corp_tax_rate']},0))"
        ),
        FMT_CURR_M,
        "sum",
    )
    r4 = write_corp_row(
        r4,
        "corp_ebit",
        "Consolidated Corporate GAAP Operating Income (EBIT)",
        "$M",
        "Corporate Adj. EBITDA - Consolidated D&A & HoldCo SBC",
        lambda y_i, cl, pl: f"={cl}{cr['corp_adj_ebitda']}-{cl}{cr['cons_da_sbc']}",
        FMT_CURR_M,
        "sum",
        is_sub=True,
    )

    # Pre-register L/C escrow rows below so interest/fees can reference them cleanly
    r_spv_int = r4
    r_hc_fin = r4 + 1
    r_ebt = r4 + 2
    r_nol_used = r4 + 3
    r_nol_end = r4 + 4
    r_tax = r4 + 5
    r_net_inc = r4 + 6
    r_gross_esc = r4 + 7
    r_lc_sub = r4 + 8
    r_net_esc = r4 + 9
    r_tot_debt = r4 + 10
    r_vie_nci_cf = r4 + 11
    r_fcfe = r4 + 12
    r_exit_eq = r4 + 13

    write_corp_row(
        r_gross_esc,
        "gross_escrow",
        "Gross Consolidated Campus Cash Utility Escrows",
        "$M",
        "Before HoldCo Revolving L/C substitution",
        lambda y_i, cl, pl: f"={_portfolio_sum_expr('arch_restr', y_i, mode_filter='cons')}",
        FMT_CURR_M,
        "max",
    )
    write_corp_row(
        r_lc_sub,
        "lc_sub_escrow",
        "Less: HoldCo Revolving L/C Utility Escrow Substitution",
        "$M",
        "Unlocks trapped restricted cash up to L/C limit",
        lambda y_i, cl, pl: f"=MIN({cr['lc_limit']},{cl}{r_gross_esc}*{cr['lc_sub_pct']})",
        FMT_CURR_M,
        "max",
    )
    write_corp_row(
        r_net_esc,
        "net_escrow",
        "Net Trapped Corporate Utility Restricted Cash",
        "$M",
        "Remaining cash utility escrow on Corporate Balance Sheet",
        lambda y_i, cl, pl: f"=MAX(0,{cl}{r_gross_esc}-{cl}{r_lc_sub})",
        FMT_CURR_M,
        "end",
        is_sub=True,
    )
    write_corp_row(
        r_spv_int,
        "cons_spv_int",
        "Less: Ring-Fenced SPV Debt Interest & Fee Amortization",
        "$M",
        "Non-recourse campus PropCo & GPU DDTL interest",
        lambda y_i, cl, pl: f"={_portfolio_sum_expr('arch_int', y_i, mode_filter='cons')}",
        FMT_CURR_M,
        "sum",
    )
    write_corp_row(
        r_hc_fin,
        "holdco_fin_cost",
        "Less: HoldCo Convertible Coupon & L/C Revolver Fees",
        "$M",
        "Convert coupon + issued/undrawn HoldCo L/C fees",
        lambda y_i, cl, pl: (
            f"=IF($B${pt_r}>0,{cr['conv_prin']}*{cr['conv_rate']},0)"
            f"+{cl}{r_lc_sub}*({cr['lc_iss_bps']}/10000)"
            f"+MAX(0,{cr['lc_limit']}-{cl}{r_lc_sub})*({cr['lc_und_bps']}/10000)"
        ),
        FMT_CURR_M,
        "sum",
    )
    write_corp_row(
        r_ebt,
        "corp_ebt",
        "Consolidated Pre-Tax Income (EBT)",
        "$M",
        "Corporate EBIT - SPV Interest - HoldCo Convert & L/C Cost",
        lambda y_i, cl, pl: f"={cl}{cr['corp_ebit']}-{cl}{r_spv_int}-{cl}{r_hc_fin}",
        FMT_CURR_M,
        "sum",
        is_sub=True,
    )
    write_corp_row(
        r_nol_used,
        "nol_used",
        "Federal NOL Carryforward Utilized (IRC Sec. 172 Cap)",
        "$M",
        "Capped at 80% of positive EBT ($0 if Valuation Allowance=1)",
        lambda y_i, cl, pl: (
            f"=IF(OR({cr['va_flag']}=1,{cl}{r_ebt}<=0),0,MIN({cr['open_nol']},{cl}{r_ebt}*{cr['nol_cap_pct']}))"
            if y_i == 1
            else f"=IF(OR({cr['va_flag']}=1,{cl}{r_ebt}<=0),0,MIN({pl}{r_nol_end},{cl}{r_ebt}*{cr['nol_cap_pct']}))"
        ),
        FMT_CURR_M,
        "sum",
    )
    write_corp_row(
        r_nol_end,
        "nol_end",
        "Ending Corporate Federal NOL Carryforward Pool",
        "$M",
        "Beg NOL + Pre-Tax Losses Generated - NOL Utilized",
        lambda y_i, cl, pl: (
            f"={cr['open_nol']}+MAX(0,-{cl}{r_ebt})-{cl}{r_nol_used}"
            if y_i == 1
            else f"={pl}{r_nol_end}+MAX(0,-{cl}{r_ebt})-{cl}{r_nol_used}"
        ),
        FMT_CURR_M,
        "end",
    )
    write_corp_row(
        r_tax,
        "corp_tax",
        "Consolidated Corporate Cash Income Taxes",
        "$M",
        "Statutory Tax Rate x (Positive EBT - NOL Utilized)",
        lambda y_i, cl, pl: f"=MAX(0,{cl}{r_ebt}-{cl}{r_nol_used})*{a['corp_tax_rate']}",
        FMT_CURR_M,
        "sum",
    )
    write_corp_row(
        r_net_inc,
        "corp_net_inc",
        "Consolidated Net Income Attributable to Parent",
        "$M",
        "EBT - Cash Tax + JV Equity Income - VIE NCI Attribution",
        lambda y_i, cl, pl: (
            f"={cl}{r_ebt}-{cl}{r_tax}+{cl}{cr['jv_eq_inc']}"
            f"-MAX(0,{_portfolio_sum_expr('arch_op_inc', y_i, mode_filter='vie_nci')})*(1-{a['corp_tax_rate']})"
        ),
        FMT_CURR_M,
        "sum",
        is_tot=True,
    )
    write_corp_row(
        r_tot_debt,
        "corp_tot_debt",
        "Total Debt & Preferred (SPV Non-Recourse + HoldCo Convert)",
        "$M",
        "Consolidated SPV Debt/Pref + HoldCo Convertible Notes",
        lambda y_i, cl, pl: (
            f"=({_portfolio_sum_expr('arch_debt', y_i, mode_filter='cons')})+IF($B${pt_r}>0,{cr['conv_prin']},0)"
        ),
        FMT_CURR_M,
        "end",
    )
    write_corp_row(
        r_vie_nci_cf,
        "vie_nci_cf",
        "Less: VIE Noncontrolling Interest Cash Flow Attribution",
        "$M",
        "NCI partner (1 - Stake) share of consolidated VIE levered CF",
        lambda y_i, cl, pl: f"={_portfolio_sum_expr('arch_fcf_pre', y_i, mode_filter='vie_nci')}",
        FMT_CURR_M,
        "sum",
    )

    def _fcfe_fn(y_i: int, cl: str, pl: str | None) -> str:
        cons_capex = f"({_portfolio_sum_expr('arch_capex', y_i, mode_filter='cons')})"
        jv_cf = f"({_portfolio_sum_expr('arch_fcf_pre', y_i, mode_filter='jv_stake')})"
        debt_delta = f"{cl}{r_tot_debt}" if y_i == 1 else f"({cl}{r_tot_debt}-{pl}{r_tot_debt})"
        esc_delta = f"(-{cl}{r_net_esc})" if y_i == 1 else f"(-({cl}{r_net_esc}-{pl}{r_net_esc}))"
        return (
            f"={cl}{cr['corp_adj_ebitda']}-{cl}{r_spv_int}-{cl}{r_hc_fin}-{cl}{r_tax}"
            f"-{cons_capex}+{debt_delta}+{esc_delta}+{jv_cf}-{cl}{r_vie_nci_cf}"
        )

    write_corp_row(
        r_fcfe,
        "corp_fcfe",
        "Annual Levered Free Cash Flow to Corporate Equity (FCFE)",
        "$M",
        "Parent Common OCF - CapEx + Net Debt + L/C Release - VIE NCI",
        _fcfe_fn,
        FMT_CURR_M,
        "sum",
        is_sub=True,
    )
    y10_cl = fy_col(10)
    jv_y10_ev = f"({_portfolio_sum_expr('arch_exit_eq', 10, mode_filter='jv_stake')})"
    vie_y10_ev = f"({_portfolio_sum_expr('arch_exit_eq', 10, mode_filter='vie_nci')})"
    exit_eq_expr = (
        f"MAX(0,MAX(0,{y10_cl}{cr['corp_adj_ebitda']}*{cr['corp_mult']})+{jv_y10_ev}"
        f"+{y10_cl}{r_net_esc}-{y10_cl}{r_tot_debt}-{vie_y10_ev})"
    )
    write_corp_row(
        r_exit_eq,
        "corp_tot_eq_cf",
        "Total Corporate Equity Cash Flow (incl. FY36 Terminal Exit)",
        "$M",
        "Drives Corporate Platform Equity NPV (@ Ke) & MOIC",
        lambda y_i, cl, pl: f"={cl}{r_fcfe}" + (f"+{exit_eq_expr}" if y_i == 10 else ""),
        FMT_CURR_M,
        f"custom:=NPV({cr['corp_ke']},E{r_exit_eq}:N{r_exit_eq})",
        is_tot=True,
    )
    # Clarify Col D note on row r_exit_eq: Col D holds Corporate Levered Equity NPV ($M)!
    ws.cell(r_exit_eq, 3, "Col D = Corporate Equity NPV (@ Ke); Cols E:N = Annual Equity CF").font = FONT_NOTE
    set_row_height(ws, r_exit_eq + 1, 8.0)


def finalize_corporate_navigation(wb: Workbook, ref: dict[str, Any]) -> None:
    """Show portfolio capacity and link to the reconciliation after Checks has been built."""
    ws = wb[SH_CORP]
    ref.setdefault("builder_navigation", set()).add(ws.title)
    corp = ref["corp"]
    check = ref["reg"].cell("checks", "chk_13_status")
    campuses, holdco, capacity, financials, archetypes = corp["navigation_rows"]
    last_year = fy_col(10)
    year_label = f"{last_year}{capacity + 1}"
    corp_sheet = qsheet(ws.title)
    for address, label, target in (
        ("A3", "Back to Summary", "'Summary'!B3"),
        ("B3", "Campuses", f"{corp_sheet}!A{campuses}"),
        ("C3", "HoldCo assumptions", f"{corp_sheet}!A{holdco}"),
        ("D3", "Checks", f"{qsheet(check.sheet)}!A{check.row}"),
        ("E3", "Capacity", f"{corp_sheet}!A{capacity}"),
        ("F3", "Results", f"{corp_sheet}!A{financials}"),
        ("G3", "Archetypes", f"{corp_sheet}!A{archetypes}"),
    ):
        _set_internal_link(ws, address, label, target, label)
    ws.merge_cells("C2:D2")
    ws.merge_cells("E2:G2")
    set_row_height(ws, 2, 28.0)
    set_row_height(ws, 3, 20.0)
    for col, label, key in ((1, "managed IT", "s5_managed_mw"), (3, "consolidated IT", "s5_cons_mw")):
        write_cell(
            ws,
            2,
            col,
            f'={year_label}&" {label}: "&TEXT({last_year}{corp[key]},"#,##0.0")&" MW"',
            align=ALIGN_WRAP_LEFT,
            font=FONT_SUBTITLE,
        )
    write_cell(
        ws,
        2,
        5,
        f'="Funnel, L/C and NOL check: "&{check.abs_ref}',
        align=ALIGN_WRAP_LEFT,
        font=FONT_SUBTITLE,
    )
