"""Field keys and display options for the four operating models."""

from xl_styles import FMT_PCT_2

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


def review_modes(key: str) -> tuple[int, ...]:
    """Return the modes that put this key on the short evidence list."""
    return tuple(
        mode
        for mode in range(1, 5)
        if any(options[0 if len(options) == 1 else mode - 1][0] == key for _, *options in SLOTS)
    )
