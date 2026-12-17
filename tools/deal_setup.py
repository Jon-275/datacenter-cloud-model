"""Read-only deal setup. Every edit returns to one original, selected source."""

from typing import Any

from openpyxl import Workbook

from model_data import CHIP_CATALOG
from start_here import _set_internal_link
from xl_styles import (
    ALIGN_CENTER,
    ALIGN_WRAP_CENTER,
    ALIGN_WRAP_LEFT,
    FILL_BAND,
    FILL_COL_HDR,
    FILL_ZEBRA,
    FMT_MULT,
    FMT_PCT_2,
    FONT_DETAIL_TITLE,
    FONT_REPORT_CAPTION,
    FONT_REPORT_KICKER,
    FONT_REPORT_LINK,
    set_row_height,
    write_cell,
)

# Slots with alternatives follow the operating mode, independently of the deal preset.
# Each group shares a display format. The source key determines value, edit address and status together.
RATE = ("commit_rate_override_hr", "Committed price override", "$/chip-hr", "Enter zero to use the chip catalog.")
SHARE = ("committed_share", "Committed capacity", "%", "Share under take-or-pay contracts.")
SPOT = ("spot_base_util", "Spot utilization", "%", "Use of uncommitted capacity before stress.")
PREPAY = ("customer_prepay_pct", "Customer prepayment", "%", "Share of committed capital costs paid upfront.")
TERM = ("contract_term_qtrs", "Compute contract term", "quarters", "Length of the first commitment.")
LTC = ("propco_max_ltc", "Maximum loan to cost", "%", "Ceiling on debt as a share of property cost.")
MONEY = "$#,##0.00"

SLOTS = (
    ("0", ("operating_mode", "Operating mode", "ID", "")),
    (
        MONEY,
        RATE,
        RATE,
        ("input_price_m_tok", "Uncached input price", "$/1M tokens", "Price per million uncached input tokens."),
        ("propco_lease_kw_mo", "Base rent", "$/kW-mo", "Triple-net rent before escalation."),
    ),
    (
        FMT_PCT_2,
        SHARE,
        SHARE,
        ("output_token_share", "Output share", "%", "Share of total tokens generated as output."),
        ("propco_annual_escalator", "Rent escalation", "%", "Annual increase in base rent."),
    ),
    (
        FMT_PCT_2,
        SPOT,
        SPOT,
        ("prompt_cache_hit_rate", "Prompt cache hit rate", "%", "Share of input tokens served from cache."),
        ("propco_nnn_passthrough", "Utility recovery", "%", "Electricity and water billed back to the tenant."),
    ),
    (
        FMT_PCT_2,
        PREPAY,
        PREPAY,
        ("cached_input_disc", "Cached price ratio", "%", "Cached price as a share of the uncached price."),
        ("exit_cap_rate", "Exit capitalization rate", "%", "Applies to final-year net operating income."),
    ),
    (
        MONEY,
        ("core_shell_m_mw", "Core and shell cost", "$M/MW", "Civil and structural cost per critical IT MW."),
        ("colo_rent_kw_mo", "Colocation rent paid", "$/kW-mo", "Monthly cost of leased capacity."),
        ("output_price_m_tok", "Output price", "$/1M tokens", "Price per million generated tokens."),
        ("cross_connect_rack_mo", "Cross-connect fee", "$/rack-mo", "Monthly interconnection fee per rack."),
    ),
    (
        "0",
        TERM,
        TERM,
        ("workload_profile_id", "Workload profile", "ID", "1 Chat · 2 Reasoning · 3 Agent · 4 Batch"),
        ("build_quarters", "Construction per phase", "quarters", "Time to build each phase."),
    ),
    ("0", ("primary_chip_id", "Initial chip", "ID", "")),
    ("0", ("cooling_tier_id", "Cooling tier", "ID", "1 Air · 2 Sidecar · 3 Chiller · 4 Warm water")),
    ("0", ("campus_dc_count", "Data centers", "count", "Each center follows the phase plan below.")),
    *(
        slot
        for phase in range(1, 4)
        for slot in (
            ("0.0", (f"phase{phase}_mw", f"Phase {phase} capacity", "MW", "Critical IT load per data center.")),
            (
                "0",
                (
                    f"phase{phase}_rfs_q",
                    f"Phase {phase} ready for service",
                    "quarter",
                    "Base quarter before any schedule delay.",
                ),
            ),
        )
    ),
    (MONEY, ("grid_power_mwh", "Grid power", "$/MWh", "Electricity tariff before blending and stress.")),
    (
        FMT_PCT_2,
        LTC,
        ("ddtl_advance_rate", "Hardware advance rate", "%", "Debt share of equipment spending net of prepayments."),
        ("inference_fleet_util", "Serving utilization", "%", "Use of inference capacity before stress."),
        LTC,
    ),
    (FMT_PCT_2, ("wacc", "Cost of capital", "%", "Annual discount rate for project cash flows.")),
)


def _choose(mode: str, items: list[str]) -> str:
    """Choose one of four expressions or use the same expression for all modes."""
    return items[0] if len(items) == 1 else f"CHOOSE({mode},{','.join(items)})"


def _edit(address: str, guard: str) -> str:
    """Display the exact cell the internal link will open."""
    return f"""=IF({guard},HYPERLINK("#'Inputs'!"&{address},"Edit "&{address}),"")"""


def build_deal_setup(wb: Workbook, ref: dict[str, Any]) -> None:
    """Show an opening rate and a short, mode-specific list of existing assumptions."""
    ws = wb["Inputs"]
    a = ref["assump"]
    flags = ref["preset_flags"]
    mode = f"C{a['operating_mode_row']}"
    stress_row = a["scen_price_mult_row"]
    stress = f"C{stress_row}"
    # Reject pasted invalid terms before displaying a catalog fallback or a blended quote.
    ws["K150"] = "=AND(K152,K5)"
    ws["K152"] = f"=IFERROR(AND(K4,ISNUMBER({mode}),INT({mode})={mode},{mode}>=1,{mode}<=4),FALSE)"
    ws["K153"] = f"=AND(K5,ISNUMBER({stress}),{stress}>0)"
    ws["K151"] = (
        "=IFERROR(AND(K150,K153,K163,ISNUMBER(C158),C158>=0,"
        f"IF({mode}=3,AND(COUNT(C159:C162)=4,MIN(C159:C162)>=0,MAX(C159:C161)<=1),"
        f"IF(AND({mode}<=2,C158=0),AND(ISNUMBER(C164),C164=INT(C164),C164>=1,C164<={len(CHIP_CATALOG)}),TRUE))),FALSE)"
    )
    for r in range(150, 176):
        set_row_height(ws, r, 30 if r <= 156 else 26)
    write_cell(ws, 150, 1, "Deal Setup", font=FONT_DETAIL_TITLE)
    for start, end, label, target in (
        ("B", "C", "Advanced terms", "'Inputs'!A7"),
        ("D", "E", "Compare cases", "'Sensitivities'!A90"),
        ("F", "G", "Review Summary", "'Summary'!B1"),
        ("H", "I", "Check results", "'Checks'!A20"),
    ):
        ws.merge_cells(f"{start}150:{end}150")
        _set_internal_link(ws, f"{start}150", label, target, label)

    for row, title, hint in (
        (
            151,
            "1. Choose a deal and stress in C4 and C5.",
            "Follow an Edit link below. Select Deal Setup in A1 to return.",
        ),
        (
            152,
            "Opening price before and after stress",
            f'=IF(K151,IF({mode}=4,"Base rent excludes fees and utility recovery.",IF({mode}=3,"Blended price includes cache hits and output mix.",IF(C158=0,"Gen 1 uses the chip catalog.","Gen 1 uses the committed price override."))),"Check the selection, price terms and stress multiplier.")',
        ),
        (
            155,
            "2. Review the selected assumptions.",
            "Sample and Changed compare each cell to its preset. No supporting evidence is attached.",
        ),
    ):
        ws.merge_cells(f"A{row}:C{row}")
        ws.merge_cells(f"D{row}:I{row}")
        write_cell(ws, row, 1, title, font=FONT_REPORT_KICKER, align=ALIGN_WRAP_LEFT)
        write_cell(ws, row, 4, hint, font=FONT_REPORT_CAPTION, align=ALIGN_WRAP_LEFT)

    for row, labels in (
        (153, ("Opening rate", "Quote", "× stress", "Effective", "Edit stress", "vs. preset", "Scope")),
        (156, ("Deal term", "Unit", "Selected", "vs. preset", "Edit deal", "How to read the term")),
    ):
        ws.merge_cells(f"{'G' if row == 153 else 'F'}{row}:I{row}")
        for col, label in enumerate(labels, 1):
            write_cell(
                ws,
                row,
                col,
                label,
                bold=True,
                align=ALIGN_WRAP_LEFT if col in (1, len(labels)) else ALIGN_CENTER,
                fill=FILL_COL_HDR,
            )
    ws.merge_cells("G154:I154")
    # Undo only the price multiplier to preserve the model’s catalog and token-mix calculations.
    rate = f"IF({mode}=4,C158*C154,IF({mode}=3,{a['blended_tok_price']},{a['eff_g1_commit_rate_hr']}))"
    write_cell(
        ws,
        154,
        1,
        f'=IF(K150,IF({mode}=4,"Base rent · $/kW-month",IF({mode}=3,"Blended · $/1M tokens","Committed · $/chip-hour")),"Check selection")',
        align=ALIGN_WRAP_LEFT,
        bold=True,
    )
    write_cell(ws, 154, 2, '=IF(K151,D154/C154,"Check")', num_fmt="$0.000")
    write_cell(ws, 154, 3, f'=IF(K153,{stress},"Check")', num_fmt=FMT_MULT)
    write_cell(ws, 154, 4, f'=IF(K151,{rate},"Check")', num_fmt="$0.000", bold=True, fill=FILL_BAND)
    write_cell(
        ws, 154, 5, _edit(f'CHOOSE(K7,"E","F","G","H")&"{stress_row}"', "K5"), font=FONT_REPORT_LINK, align=ALIGN_CENTER
    )
    write_cell(ws, 154, 6, f'=IF(K5,IF({flags["Inputs", stress_row]},"Changed","Sample"),"Check")', align=ALIGN_CENTER)
    write_cell(ws, 154, 7, "Stress edits affect every deal.", align=ALIGN_WRAP_LEFT, font=FONT_REPORT_CAPTION)

    for row, (fmt, *terms) in enumerate(SLOTS, 157):
        guard = "K4" if row == 157 else "K150"
        sources = [a[f"{term[0]}_row"] for term in terms]
        address = 'CHOOSE(K6,"E","F","G","H","I")&' + _choose(mode, [f'"{r}"' for r in sources])
        status = _choose(mode, [flags["Inputs", r] for r in sources])
        # INDEX on the original Inputs table converts an empty source to zero.
        # Inspect the selected source directly before presenting the read-only value.
        missing = _choose(
            mode, ["CHOOSE(K6," + ",".join(f"NOT(ISNUMBER({col}{r}))" for col in "EFGHI") + ")" for r in sources]
        )
        value = _choose(mode, [f"C{r}" for r in sources])
        fill = FILL_ZEBRA if row % 2 else None
        ws.merge_cells(f"F{row}:I{row}")
        for col, idx in ((1, 1), (2, 2), (6, 3)):
            expr = _choose(mode, [f'"{term[idx]}"' for term in terms])
            if col == 6 and row == 157:
                expr = 'IF(K152,CHOOSE(C157,"Self-build","Leased colocation","Token sales","Landlord"),"Check operating mode.")'
            if col == 6 and row == 164:
                expr = (
                    "IFERROR(CHOOSE(C164," + ",".join(f'"{chip.name}"' for chip in CHIP_CATALOG) + '),"Check chip ID.")'
                )
            write_cell(
                ws,
                row,
                col,
                f'=IF({guard},{expr},"")',
                align=ALIGN_WRAP_CENTER if col == 2 else ALIGN_WRAP_LEFT,
                fill=fill,
                font=FONT_REPORT_CAPTION if col == 6 else None,
            )
        write_cell(ws, row, 3, f'=IF({guard},IF({missing},"Check",{value}),"")', num_fmt=fmt, bold=True, fill=FILL_BAND)
        write_cell(ws, row, 4, f'=IF({guard},IF({status},"Changed","Sample"),"")', align=ALIGN_CENTER, fill=fill)
        write_cell(ws, row, 5, _edit(address, guard), font=FONT_REPORT_LINK, align=ALIGN_CENTER, fill=fill)
