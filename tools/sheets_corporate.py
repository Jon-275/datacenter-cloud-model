"""Builder for Tab 7: 'Corporate Roll-Up' (Modular Multi-Campus Portfolio & HoldCo Platform)."""

from __future__ import annotations

from typing import Any

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from contracts import DEAL_PRESETS, ValidationRule, WorkbookRegistry, qsheet
from excel_eval import norm_addr, split_sheet_ref
from corporate_engine import DEFAULT_CORPORATE_SLOTS, DEFAULT_HOLDCO
from sheets_core import DEAL_CHOICES, selector_rule
from sheets_corporate_financials import CASH_FLOW_BRIDGE, write_corporate_financials
from start_here import _set_internal_link
from workbook_portfolio import FOLLOW_ACTIVE, OWNERSHIP, START_YEARS, exit_grid, project_slots
from workbook_case_formulas import build_numbered_cases
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_WRAP_CENTER,
    ALIGN_WRAP_LEFT,
    BORDER_GRID,
    BORDER_HDR,
    BORDER_TOTAL,
    COL_FY_END,
    COL_FY_START,
    COL_Q_START,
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
    add_section_row,
    fy_col,
    q_col,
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
RULE_DC_COUNT = ValidationRule(
    "whole",
    "between",
    "1",
    "200",
    "Enter 1 to 200 modular data centers in this regional cluster.",
)
RULE_MW = ValidationRule(
    "decimal", "between", "0", "5000", "Enter Critical IT MW per data center between 0 and 5,000 MW."
)
DEALS = (FOLLOW_ACTIVE, *DEAL_CHOICES)
RULE_DEAL = ValidationRule(
    "list",
    None,
    ",".join((*DEALS, *(str(i) for i in range(len(DEALS))))),
    None,
    "Choose Follow active or a named deal.",
    "Deal selection",
    "Follow active (0) tracks Inputs. A named deal (1–5) keeps its selection. All use the same scenario.",
)
RULE_START_YR = selector_rule(START_YEARS)
RULE_CONS_MODE = selector_rule(OWNERSHIP)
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
    ws.column_dimensions["D"].width = 17
    for c_i in range(COL_FY_START, COL_FY_END + 1):
        ws.column_dimensions[get_column_letter(c_i)].width = 12.5
    ws.column_dimensions["I"].width = 21
    ws.column_dimensions["N"].width = 21
    for quarter in range(1, 41):
        ws.column_dimensions[q_col(quarter)].width = 14.0

    cr: dict[str, Any] = {}
    ref["corp"] = cr
    a = ref["assump"]
    p = ref["prentp"]
    c = ref["cap"]
    x = ref["capex"]
    rv = ref["rev"]
    d = ref["debt"]
    f = ref["fin"]

    # ------------------------------------------------------------------
    # Section 1: Modular Multi-Campus Portfolio Builder (Slots 1..5, 1..N DCs x Variable MW/DC)
    # ------------------------------------------------------------------
    r = 4
    add_section_row(ws, r, "1. Configure campuses", COL_FY_END, reg=reg)
    r += 1

    set_row_height(ws, r, 34)
    slot_headers = [
        (1, "Campus group"),
        (2, "Include (1 = yes)"),
        (3, "Deal source or issue"),
        (4, "Deal"),
        (5, "Site count"),
        (6, "MW per site"),
        (7, "Group IT MW"),
        (8, "Start year"),
        (9, "Ownership method"),
        (10, "Parent share (%)"),
        (11, "Pipeline multiple (×)"),
        (12, "Pipeline MW"),
        (13, "Total MW incl. pipeline"),
        (14, "Capacity treatment"),
    ]
    for col_i, h_t in slot_headers:
        hc = ws.cell(r, col_i, h_t)
        hc.font = FONT_TBL_HDR
        hc.fill = FILL_COL_HDR
        hc.alignment = ALIGN_WRAP_LEFT if col_i in (1, 3, 14) else ALIGN_WRAP_CENTER
        hc.border = BORDER_HDR
    r += 1

    slot_rows: list[int] = []
    for slot in DEFAULT_CORPORATE_SLOTS:
        set_row_height(ws, r, 34)
        slot_rows.append(r)
        write_cell(ws, r, 1, slot.name, bold=True, align=ALIGN_WRAP_LEFT, border=BORDER_GRID)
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
        write_cell(ws, r, 3, "", align=ALIGN_WRAP_LEFT, border=BORDER_GRID)
        write_cell(
            ws,
            r,
            4,
            DEALS[int(slot.archetype_id)],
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
            f"=IF(AND(B{r}=1,ISNUMBER(E{r}),ISNUMBER(F{r})),E{r}*F{r},0)",
            num_fmt=FMT_DEC_1,
            bold=True,
            border=BORDER_GRID,
        )
        write_cell(
            ws,
            r,
            8,
            START_YEARS[slot.ntp_start_year - 1],
            is_input=True,
            align=ALIGN_CENTER,
            fill=FILL_INPUT,
            border=BORDER_GRID,
        )
        write_cell(
            ws,
            r,
            9,
            OWNERSHIP[slot.consolidation_mode - 1],
            is_input=True,
            align=ALIGN_CENTER,
            fill=FILL_INPUT,
            border=BORDER_GRID,
        )
        write_cell(
            ws, r, 10, slot.sponsor_stake_pct, num_fmt=FMT_PCT, is_input=True, fill=FILL_INPUT, border=BORDER_GRID
        )
        write_cell(ws, r, 11, slot.pipeline_mult, num_fmt=FMT_MULT, is_input=True, fill=FILL_INPUT, border=BORDER_GRID)
        write_cell(ws, r, 12, f"=IF(ISNUMBER(K{r}),G{r}*K{r},0)", num_fmt=FMT_DEC_1, border=BORDER_GRID)
        write_cell(ws, r, 13, f"=G{r}+L{r}", num_fmt=FMT_DEC_1, bold=True, border=BORDER_GRID)
        write_cell(ws, r, 14, "", align=ALIGN_WRAP_LEFT, border=BORDER_GRID)
        if reg is not None:
            idx_s = slot.slot_id
            reg.register_cell("corp", f"slot_{idx_s}_en", SH_CORP, "B", r, editable=True, rule=RULE_BIN)
            reg.register_cell("corp", f"slot_{idx_s}_arch", SH_CORP, "D", r, editable=True, rule=RULE_DEAL)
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
    write_cell(ws, r, 1, "Configured sites and capacity", bold=True, fill=FILL_SUBTOTAL, border=BORDER_TOTAL)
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
    write_cell(ws, r, 3, "Included groups", fill=FILL_SUBTOTAL, border=BORDER_TOTAL).font = FONT_NOTE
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
            "Set cap to 0% to block deductions. Allowance affects book tax only.",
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
    def write_corp_10y_header(hdr_row: int, title_text: str, *, quarters: bool = False) -> int:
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
        if quarters:
            for quarter in range(1, 41):
                year, quarter_in_year = divmod(quarter - 1, 4)
                cell = ws.cell(r_h, COL_Q_START + quarter - 1, f"FY{2027 + year} Q{1 + quarter_in_year}")
                cell.font = FONT_TBL_HDR
                cell.fill = FILL_COL_HDR
                cell.alignment = ALIGN_CENTER
                cell.border = BORDER_HDR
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
            if key in {"s5_managed_mw", "s5_cons_mw", "tot_funnel_mw"}:
                tot_f = f'=IF({cr["profile_errors"]}>0,"Check slots",{tot_f[1:]})'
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
    r5 = write_corp_10y_header(sec5_hdr_row, "5. Compare 100 MW archetypes", quarters=True)
    cr["navigation_rows"] = (slot_rows[0], holdco_section, sec3_hdr_row, sec4_hdr_row, sec5_hdr_row)
    sec5_group_start = r5

    exit_row = exit_grid(wb, ref)
    # Metrics needed per Archetype (0..5), each is a contiguous 6-row block (row 0 = Active Link, rows 1..5 = Deals 1..5):
    #   act_mw, rev, ex_rev, ebitda, da, spv_int, capex_net, restr_cash, spv_debt
    arch_blocks: dict[str, int] = {}

    metric_specs = [
        ("arch_act_mw", "Active Critical IT MW (100 MW Base)", "MW", FMT_DEC_1, "max"),
        ("arch_rev", "Annual GAAP Revenue (100 MW Base)", "$M", FMT_CURR_M, "sum"),
        ("arch_ex_rev", "Annual Ex-Power Revenue (100 MW Base)", "$M", FMT_CURR_M, "sum"),
        ("arch_ebitda", "Segment Adjusted EBITDA (100 MW Base)", "$M", FMT_CURR_M, "sum"),
        ("arch_da", "Campus Book D&A + ESA Amort + ARO Accretion", "$M", FMT_CURR_M, "sum"),
        ("arch_capex", "Net Cash CapEx Outflow (Excl. Escrow)", "$M", FMT_CURR_M, "sum"),
        ("arch_restr", "Ending Cash Utility & Queue Escrow", "$M", FMT_CURR_M, "end"),
        ("arch_debt", "Ending Non-Recourse SPV Debt + Preferred", "$M", FMT_CURR_M, "end"),
        ("arch_cash_int", "Campus Cash Interest", "$M", FMT_CURR_M, "sum"),
        ("arch_wc", "Campus Working Capital & Prepayment Cash Flow", "$M", FMT_CURR_M, "sum"),
        ("arch_lease_cfo", "Campus Operating Lease Cash Flow Adjustment", "$M", FMT_CURR_M, "sum"),
        ("arch_int", "SPV Debt Cash Interest & Fee Amortization", "$M", FMT_CURR_M, "sum"),
        ("arch_op_inc", "Campus Earnings Before Tax", "$M", FMT_CURR_M, "sum"),
        ("arch_fcf_pre", "Campus Levered Cash Flow Before Cash Taxes (Excl. Escrow)", "$M", FMT_CURR_M, "sum"),
        ("arch_exit_eq", "Campus Net Terminal Equity Value (at sale)", "$M", FMT_CURR_M, "end"),
        ("arch_cfo", "Campus Operating Cash Flow", "$M", FMT_CURR_M, "sum"),
        ("arch_tax", "Campus Cash Taxes", "$M", FMT_CURR_M, "sum"),
        ("arch_book_nol", "Ending Campus Book Tax Loss Carryforward", "$M", FMT_CURR_M, "end"),
        ("arch_cash_nol", "Ending Campus Cash Tax Loss Carryforward", "$M", FMT_CURR_M, "end"),
        ("arch_draws", "Campus Senior and GPU Debt Draws", "$M", FMT_CURR_M, "sum"),
        ("arch_principal", "Campus Senior and GPU Principal Payments", "$M", FMT_CURR_M, "sum"),
        ("arch_financing", "Campus Financing Cash Flow Before Common Equity", "$M", FMT_CURR_M, "sum"),
        ("arch_net_inc", "Campus Net Income Available to Common", "$M", FMT_CURR_M, "sum"),
        ("arch_eq_contrib", "Campus Sponsor Common Equity Contributions", "$M", FMT_CURR_M, "sum"),
        ("arch_eq_dist", "Campus Sponsor Common Equity Distributions", "$M", FMT_CURR_M, "sum"),
    ]
    # Fiscal-year columns already sum or take the closing quarter on their owning schedule.
    # Keep sources and signs identical for the active case and all five numbered cases.
    cash_financing = ((SH_FIN, f["cff"], 1), (SH_FIN, f["eq_issued"], -1), (SH_FIN, f["eq_dist"], 1))
    profile_sources = {
        "arch_act_mw": ((SH_CAP, c["active_it_mw"], 1),),
        "arch_rev": ((SH_REV, rv["tot_rev"], 1),),
        "arch_ex_rev": ((SH_REV, rv["ex_pwr_rev"], 1),),
        "arch_ebitda": ((SH_FIN, f["adj_ebitda"], 1),),
        "arch_da": ((SH_CAPEX, x["tot_book_da"], 1), (SH_PRENTP, p["esa_amort"], 1), (SH_PRENTP, p["aro_acc"], 1)),
        "arch_capex": ((SH_FIN, f["cfi"], -1), (SH_PRENTP, p["cfi_restr_cash"], 1)),
        "arch_restr": ((SH_PRENTP, p["restr_cash_end"], 1),),
        "arch_debt": ((SH_DEBT, d["tot_debt_end"], 1), (SH_DEBT, d["pref_end"], 1)),
        "arch_cash_int": ((SH_FIN, f["cash_int"], 1),),
        "arch_wc": ((SH_FIN, f["cfo_wc"], 1),),
        "arch_lease_cfo": ((SH_OPEX, ref["opex"]["cfo_lease_adj"], 1),),
        "arch_int": ((SH_FIN, f["cash_int"], 1), (SH_FIN, f["fee_amort"], 1)),
        "arch_op_inc": ((SH_FIN, f["ebt"], 1),),
        "arch_fcf_pre": (
            (SH_FIN, f["cfo"], 1),
            (SH_FIN, f["cash_tax"], 1),
            (SH_FIN, f["cfi"], 1),
            (SH_PRENTP, p["cfi_restr_cash"], -1),
            *cash_financing,
        ),
        "arch_cfo": ((SH_FIN, f["cfo"], 1),),
        "arch_tax": ((SH_FIN, f["cash_tax"], 1),),
        "arch_book_nol": ((SH_FIN, f["book_nol_end"], 1),),
        "arch_cash_nol": ((SH_FIN, f["tax_nol_end"], 1),),
        "arch_draws": ((SH_DEBT, d["prop_draw"], 1), (SH_DEBT, d["ddtl_draw"], 1)),
        "arch_principal": ((SH_DEBT, d["prop_repay"], 1), (SH_DEBT, d["ddtl_repay"], 1)),
        "arch_financing": cash_financing,
        "arch_net_inc": ((SH_FIN, f["net_inc_common"], 1),),
        "arch_eq_contrib": ((SH_FIN, f["eq_issued"], 1),),
        "arch_eq_dist": ((SH_FIN, f["eq_dist"], 1),),
    }
    deal_count = len(DEAL_PRESETS)
    campus_mw = split_sheet_ref(a["total_campus_mw"], SH_INPUTS)
    campus_mw = (campus_mw[0], norm_addr(campus_mw[1]))
    deal_selector = split_sheet_ref(a["active_deal_id"], SH_INPUTS)
    deal_selector = (deal_selector[0], norm_addr(deal_selector[1]))
    profile_columns = [fy_col(y) for y in range(1, 11)] + [q_col(q) for q in range(1, 41)]
    roots = (
        {
            (sheet, f"{column}{row}")
            for terms in profile_sources.values()
            for sheet, row, _ in terms
            for column in profile_columns
        }
        | {campus_mw}
        | {(SH_VAL, f"{fy_col(y)}{exit_row}") for y in range(1, 11)}
    )
    cash_bridge_header_row = r5 + len(metric_specs) * (deal_count + 1) + 1
    case_cells = ({cell: f"{qsheet(cell[0])}!{cell[1]}" for cell in roots},) + build_numbered_cases(
        wb,
        ws,
        roots,
        selector=deal_selector,
        start_row=cash_bridge_header_row + 2 + len(CASH_FLOW_BRIDGE) + 1,
        deal_count=deal_count,
    )

    def profile_formula(metric: str, deal: int, column: str) -> str:
        """Apply the same source reconciliation and scaling to each deal."""
        sources = case_cells[deal]
        if metric == "arch_exit_eq":
            size = sources[campus_mw]
            sale = sources[SH_VAL, f"{column}{exit_row}"]
            return f"=IF({size}>0,{sale}*100/{size},0)"
        subtotal = "".join(
            f"{'+' if sign > 0 else '-'}{sources[sheet, f'{column}{row}']}"
            for sheet, row, sign in profile_sources[metric]
        ).removeprefix("+")
        size = sources[campus_mw]
        return f"=IF({size}>0,({subtotal})*100/{size},0)"

    for metric, label, unit, fmt, aggregation in metric_specs:
        arch_blocks[metric] = r5
        for deal in range(deal_count + 1):
            r5 = write_corp_row(
                r5,
                f"{metric}_{deal}",
                f"  Deal {deal} Reference Profile" if deal else f"{label} — [0: Active Schedule]",
                unit,
                f"Live Deal {deal} × active stress" if deal else "Live single-campus schedules",
                lambda _year, column, _previous, key=metric, case=deal: profile_formula(key, case, column),
                fmt,
                aggregation,
            )
            if metric != "arch_exit_eq":
                for quarter in range(1, 41):
                    write_cell(
                        ws,
                        r5 - 1,
                        COL_Q_START + quarter - 1,
                        profile_formula(metric, deal, q_col(quarter)),
                        num_fmt=fmt,
                        border=BORDER_GRID,
                    )

    if reg is not None:
        reg.register_row_group(SH_CORP, sec5_group_start, r5 - 1)
    cr["sec5_end_row"] = r5 - 1

    slot_blocks = project_slots(wb, ws, ref, profile_sources, deal_selector, exit_row)

    def _portfolio_sum_expr(
        block_key: str,
        y_i: int,
        *,
        mode_filter: str = "all",  # Consolidation before or after the specified ownership share.
        quarterly: bool = False,
    ) -> str:
        """Shift each sized campus to its actual start and attribute ownership once."""
        b_start = slot_blocks[block_key]
        parts: list[str] = []
        for index, sr in enumerate(slot_rows):
            year = cr[f"slot_{sr}_year"]
            method = cr[f"slot_{sr}_method"]
            if quarterly:
                tau = f"({y_i}-({year}-1)*4)"
                start, end, periods = "O", "BB", 40
            else:
                tau = f"({y_i}-{year}+1)"
                start, end, periods = "E", "N", 10
            row = b_start + index
            val_lookup = f"IF(OR({tau}<1,{tau}>{periods}),0,INDEX(${start}${row}:${end}${row},1,{tau}))"
            if mode_filter == "all":
                cond = f"($B${sr}=1)"
                mult = "1"
            elif mode_filter == "cons":
                cond = f"AND($B${sr}=1,{method}<=2)"
                mult = "1"
            elif mode_filter == "jv":
                cond = f"AND($B${sr}=1,{method}=3)"
                mult = "1"
            elif mode_filter == "vie_nci":
                cond = f"AND($B${sr}=1,{method}=2)"
                mult = f"(1-$J${sr})"
            else:  # jv_stake
                cond = f"AND($B${sr}=1,{method}=3)"
                mult = f"$J${sr}"
            bad = cr[f"slot_{sr}_bad"]
            parts.append(f"IF(AND({bad}=0,{cond}),{val_lookup}*{mult},0)")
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
        lambda y_i, cl, pl: (
            "=" + "+".join(f"IF(AND($B${sr}=1,{y_i}<{cr[f'slot_{sr}_year']}),$G${sr},0)" for sr in slot_rows)
        ),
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
    for quarter in range(1, 41):
        write_cell(
            ws,
            s5_mgd_row_num,
            COL_Q_START + quarter - 1,
            "=" + _portfolio_sum_expr("arch_act_mw", quarter, quarterly=True),
            num_fmt=FMT_DEC_1,
        )
    write_corp_row(
        s4_row_num,
        "s4_cip_mw",
        "Stage 4: Unenergized IT MW after NTP",
        "MW",
        "In construction or retired",
        lambda y_i, cl, pl: (
            "=MAX(0,("
            + "+".join(f"IF(AND($B${sr}=1,{y_i}>={cr[f'slot_{sr}_year']}),$G${sr},0)" for sr in slot_rows)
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

    results_row = write_corp_10y_header(sec4_hdr_row, "4. Review financial results", quarters=True)
    bridge_row = write_corp_10y_header(cash_bridge_header_row, "6. Trace equity cash flow", quarters=True)
    write_corporate_financials(ws, results_row, bridge_row, cr, a["corp_tax_rate"], write_corp_row, _portfolio_sum_expr)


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
        ("H3", "Parent cash", f"{corp_sheet}!A{corp['corp_cash_available']}"),
    ):
        _set_internal_link(ws, address, label, target, label)
    ws.merge_cells("A2:B2")
    ws.merge_cells("C2:D2")
    ws.merge_cells("H2:K2")
    ws.merge_cells("E2:G2")
    set_row_height(ws, 2, 36.0)
    set_row_height(ws, 3, 20.0)
    invalid = f"{corp['profile_errors']}>0"
    for col, label, key in ((1, "managed IT", "s5_managed_mw"), (3, "consolidated IT", "s5_cons_mw")):
        write_cell(
            ws,
            2,
            col,
            f'=IF({invalid},"Check campus inputs",{year_label}&" {label}: "&TEXT({last_year}{corp[key]},"#,##0.0")&" MW")',
            align=ALIGN_WRAP_LEFT,
            font=FONT_SUBTITLE,
        )
    available = f"{last_year}{corp['corp_cash_available']}"
    write_cell(
        ws,
        2,
        8,
        f'=IF({invalid},"Check campus inputs",{year_label}&" Q4 parent cash before calls and payouts: "'
        f'&IF({available}<0,"-$","$")&TEXT(ABS({available}),"#,##0.0")&"M")',
        align=ALIGN_WRAP_LEFT,
        font=FONT_SUBTITLE,
    )
    total = corp["port_tot_row"]
    status = (
        f'IF({corp["profile_errors"]}>0,"Check slot inputs",IF(G{total}=0,"No campuses",'
        f'IF(N{corp["s5_managed_mw"]}>0,"Operating",IF(MAX(O{corp["s5_managed_mw"]}:BB{corp["s5_managed_mw"]})>0,"Run-off","Before operations"))))'
    )
    write_cell(
        ws,
        2,
        5,
        f'={status}&IF(D{corp["corp_cash_shortfall"]}>0.000001," · Unpaid claims"," · Portfolio: "&{check.abs_ref})',
        align=ALIGN_WRAP_LEFT,
        font=FONT_SUBTITLE,
    )
