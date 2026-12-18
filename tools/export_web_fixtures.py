"""Extract reconciled model fixtures from `.xlsx` (or Python fallback) to render `site/` and sync docs."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import math
import os
from pathlib import Path
import sys
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils.cell import column_index_from_string, get_column_letter, range_boundaries

TOOLS_DIR = Path(__file__).resolve().parent
ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from contracts import (  # noqa: E402
    ACCOUNTING,
    DEAL_PRESETS,
    PHYSICS,
    TAB_ORDER,
)
from excel_eval import CompiledWorkbook, compile_workbook, load_workbook_cells  # noqa: E402
from export_metrics import LEGACY_SHA256, load_metrics, verify_metric_caches  # noqa: E402
from model_input_rules import applicable_modes  # noqa: E402
from model_data import (  # noqa: E402
    CHIP_CATALOG,
    COOLING_TIERS,
    DEFAULT_INPUTS,
    SCENARIOS,
    cdu_count_for_racks,
    effective_tps,
    get_chip,
    get_cooling,
    get_scenario,
    resolve_pue,
    run_model,
)

MODE_LABELS: dict[int, str] = {
    1: "1: Self-Build Neocloud",
    2: "2: Leased-Colo Neocloud",
    3: "3: Full-Stack Token Factory",
    4: "4: Turnkey PropCo Landlord",
}


@dataclass(frozen=True)
class SourcesUsesFixture:
    """Reconciled 10-year capital sources and uses ($M) for a reference deal."""

    propco_debt_m: float
    ddtl_debt_m: float
    prepay_inflows_m: float
    pref_equity_m: float
    sponsor_equity_m: float
    reinvested_ocf_m: float
    fac_capex_m: float
    it_g1_capex_m: float
    it_g2_capex_m: float
    debt_fees_m: float
    cash_reserve_m: float
    surplus_buffer_m: float
    total_m: float


@dataclass(frozen=True)
class DealFixture:
    """Reconciled metrics for one of the 5 synthetic 100 MW reference deals."""

    deal_id: int
    short_label: str
    title: str
    description: str
    mode_id: int
    mode_label: str
    chip1_name: str
    chip1_short: str
    chip2_name: str
    cooling_name: str
    cooling_short: str
    gpu_life_yrs: int
    rfs_schedule: str
    eff_pue: float
    stabilized_it_mw: float
    stabilized_utility_mw: float
    compute_racks: int
    billable_chips: int
    tco_chip_hr: float | None
    committed_rate_hr: float | None
    propco_lease_kw_mo: float
    colo_rent_kw_mo: float
    tco_per_mtok: float | None
    api_rev_per_mtok: float
    y3_rev_m: float
    y3_rev_per_mw_m: float
    y3_gaap_gm_pct: float
    y3_burdened_gm_pct: float
    y3_ebitda_margin_pct: float
    y3_site_noi_m: float
    y3_affo_m: float
    peak_debt_m: float
    sponsor_equity_m: float
    peak_rpo_m: float
    avg_dscr: float
    y3_debt_yield_pct: float
    yield_on_cost_pct: float
    unlev_irr_pct: float
    unlev_npv_m: float
    unlev_moic_x: float
    lev_irr_pct: float
    lev_npv_m: float
    lev_moic_x: float
    payback_yrs: float
    master_status: str
    cooling_flag: str
    slab_flag: str
    dscr_flag: str
    min_dscr: float
    debt_yield_flag: str
    debt_yield_target_pct: float
    sources_uses: SourcesUsesFixture
    dscr_start_year: int = 3
    dscr_end_year: int = 6
    lowest_dscr: float | None = None
    lowest_dscr_q: int | None = None
    dscr_excluded: int | None = None


@dataclass(frozen=True)
class ChipFixture:
    """Reconciled 100 MW utility-normalized metrics for an accelerator SKU."""

    sku_id: int
    code: str
    name: str
    vendor: str
    chips_per_rack: int
    rack_it_kw: float
    rack_weight_kg: float
    min_cooling_tier: int
    eff_pue: float
    crit_it_mw: float
    compute_racks: float
    whitespace_sqft: int
    billable_chips: int
    total_capex_m: float
    tco_chip_hr: float
    committed_rate_hr: float
    mtoks_per_100mw: float
    joules_per_tok: float
    tco_per_mtok: float


@dataclass(frozen=True)
class CoolingFixture:
    """Reconciled facility cooling tier physical and financial specification."""

    tier_id: int
    code: str
    name: str
    base_pue: float
    max_rack_kw_native: float
    slab_rating_kg: float
    mep_capex_mult: float
    cdu_piping_m_per_mw: float
    sidecar_slot_penalty: float
    whitespace_sqft_rack: float
    mep_area_ratio: float


@dataclass(frozen=True)
class InputRowFixture:
    """Row-level metadata for `docs/input-reference.md` synchronized with `Inputs`."""

    row_num: int
    section_title: str
    row_kind: str  # "INPUT" or "CALC"
    param_key: str
    label: str
    unit: str
    default_val: Any
    default_display: str
    bounds_display: str
    modes_display: str
    note: str


@dataclass(frozen=True)
class ProbeFixtures:
    """Sensitivity probes cited in `docs/getting-started.md`."""

    life_4yr_tco_hr: float
    life_4yr_burd_gm_pct: float
    life_6yr_tco_hr: float
    life_6yr_burd_gm_pct: float
    life_gaap_gm_pct: float
    life_lev_irr_pct: float
    delay_stress_u_irr_pct: float
    delay_stress_l_irr_pct: float
    delay_stress_eq_m: float
    delay_stress_dscr_x: float
    delay_stress_dscr_flag: str


@dataclass(frozen=True)
class ModelFixtures:
    """Complete deterministic snapshot driving `site/` and `--sync-docs`."""

    source_mode: str
    workbook_sha256: str
    formula_count: int
    tab_count: int
    deals: tuple[DealFixture, ...]
    chips: tuple[ChipFixture, ...]
    cooling_tiers: tuple[CoolingFixture, ...]
    inputs_rows: tuple[InputRowFixture, ...]
    probes: ProbeFixtures


# Curated plain-English metadata per parameter key for `docs/input-reference.md`
INPUT_METADATA: dict[str, tuple[str, str]] = {
    "active_deal_id": ("Name or 1..5", "Choose a deal by name or number to set the active column."),
    "scenario_id": ("Name or 1..4", "Choose Base, Upside, Downside or Delay."),
    "operating_mode": ("1..4", "1=Self-Build Neocloud, 2=Leased-Colo, 3=Token Factory, 4=Turnkey PropCo."),
    "primary_chip_id": ("1..9", "Chip installed when each phase opens."),
    "refresh_chip_id": ("1..9", "If row 15 is on, each phase switches to this chip after the contract term in row 55."),
    "cooling_tier_id": ("1..4", "1=Air Hall, 2=Air+L2A Sidecar, 3=Chiller DLC, 4=Warm-Water ASHRAE W45."),
    "gpu_useful_life_yrs": ("4..6", "Years over which the model depreciates equipment in equal amounts."),
    "workload_profile_id": ("1..4", "1=Chat 60 tok/s, 2=Reasoning 75 tok/s, 3=Agentic 100 tok/s, 4=Batch 20 tok/s."),
    "use_fp4_precision": ("0, 1", "Apply the FP4 performance gain only to chips that support it."),
    "enable_yr6_refresh": ("0, 1", "Replace each phase's racks when its first contract ends."),
    "campus_dc_count": ("1..200", "Number of buildings that share this construction plan."),
    "phase1_mw": (">= 0", "IT capacity added per building in phase 1."),
    "phase1_rfs_q": ("1..32", "Quarter phase 1 opens before any delay."),
    "phase2_mw": (">= 0", "IT capacity added per building in phase 2."),
    "phase2_rfs_q": ("1..32", "Quarter phase 2 opens before any delay."),
    "phase3_mw": (">= 0", "IT capacity added per building in phase 3."),
    "phase3_rfs_q": ("1..32", "Quarter phase 3 opens before any delay."),
    "land_interconnect_m_mw": (
        ">= 0",
        "Land and utility connection costs per IT MW. The model does not depreciate them.",
    ),
    "core_shell_m_mw": (">= 0", "Civil works and building structure per IT MW."),
    "base_mep_m_mw": (">= 0", "Electrical and mechanical equipment per IT MW before cooling upgrades."),
    "build_quarters": ("1..12", "Spread costs evenly through the service quarter."),
    "sales_tax_rate": ("0%..100%", "Statutory state and local sales tax rate before data center exemptions."),
    "dc_tax_exemption_pct": ("0%..100%", "Share of qualifying equipment exempt from sales tax."),
    "shell_life_yrs": ("10..50", "GAAP straight-line depreciation life for core and shell."),
    "mep_life_yrs": ("5..30", "GAAP straight-line depreciation life for electrical, cooling, and CDUs."),
    "maint_capex_pct_rev": ("0%..100%", "Recurring facility CapEx deducted in REIT AFFO and lender CFADS."),
    "propco_lease_kw_mo": (">= 0", "Monthly rent the tenant pays per kW of IT capacity."),
    "propco_annual_escalator": ("0%..100%", "Annual increase in property and colocation rents."),
    "propco_nnn_passthrough": ("0%..100%", "Share of metered utility power passed through to PropCo tenants."),
    "cross_connect_rack_mo": (">= 0", "Monthly recurring fiber cross-connect fee per active rack."),
    "compute_it_share": ("0%..100%", "Share of IT power for compute racks. The rest goes to networking and storage."),
    "rma_spare_buffer": ("0%..100%", "Share of chips held as spares and excluded from billing."),
    "commit_rate_override_hr": (">= 0", "Price per chip-hour. Enter 0 to use the catalog rate."),
    "eff_g1_commit_rate_hr": (
        "Calculated",
        "Initial fleet price after the scenario adjustment.",
    ),
    "eff_g2_commit_rate_hr": (
        "Calculated",
        "Replacement fleet price after the scenario adjustment.",
    ),
    "committed_share": ("0%..100%", "Share of billable chips customers agree to pay for regardless of usage."),
    "contract_term_qtrs": ("1..40", "Duration of committed take-or-pay compute contracts in quarters."),
    "customer_prepay_pct": ("0%..100%", "Customer advance as a share of contracted equipment cost."),
    "spot_base_util": ("0%..100%", "Expected use of chips outside committed contracts."),
    "secondary_rate_retain": (
        "0%..100%",
        "Share of the committed rate earned after the contract ends for either generation. The effective share after stress ranges from 20% to 95%.",
    ),
    "hw_vendor_deposit_pct": ("0%..100%", "Equipment deposit due two quarters before each phase opens."),
    "unpaid_capex_ap_pct": (
        "0%..100%",
        "Share of equipment cost paid one quarter after delivery. Any unpaid balance at sale is due at closing.",
    ),
    "colo_rent_kw_mo": (">= 0", "Monthly rent paid to the host per kW of IT capacity."),
    "colo_lease_term_qtrs": (
        "1..80",
        "Contiguous host coverage from each hall's RFS. A longer term models an agreed extension.",
    ),
    "asc842_discount_rate": (
        "0%..100%",
        "Incremental borrowing rate used to value ASC 842 ROU assets and liabilities.",
    ),
    "input_price_m_tok": (">= 0", "Price per million uncached input tokens."),
    "cached_input_disc": ("0%..100%", "Price for cached inputs as a share of the full price."),
    "output_price_m_tok": (">= 0", "Price per million output tokens."),
    "output_token_share": ("0%..100%", "Share of all tokens that are outputs."),
    "prompt_cache_hit_rate": ("0%..100%", "Share of input tokens served from cache."),
    "fp4_throughput_mult": (">= 0", "Throughput uplift when native FP4/MXFP4 serving is active."),
    "pd_disagg_mult": (">= 0", "Throughput uplift from prefill/decode disaggregation and speculative decode."),
    "inference_fleet_util": ("0%..100%", "Maximum average utilization that still meets response time targets."),
    "grid_power_mwh": (">= 0", "Price per MWh from the grid."),
    "btm_gas_share": ("0%..100%", "Share of site electricity supplied by behind-the-meter generation."),
    "btm_power_mwh": (">= 0", "Fuel, operations and maintenance per MWh generated on site."),
    "power_annual_esc": ("0%..100%", "Annual increase in the combined cost of electricity."),
    "water_chem_mwh": (">= 0", "Cooling tower makeup water and closed-loop glycol/PG-25 treatment per MWh."),
    "dc_ops_staff_mw_yr": (">= 0", "Annual cost of round-the-clock site staff and security."),
    "rma_maint_pct_it": ("0%..100%", "Annualized out-of-warranty optics, NIC, and server maintenance % of IT BOM."),
    "prop_tax_ins_mw_yr": (">= 0", "Annual real-property tax and facility insurance per Critical IT MW."),
    "sre_infra_pct_rev": ("0%..100%", "Cloud orchestration and SRE payroll reported in Tech & Infrastructure."),
    "rd_base_qtr_m": (">= 0", "Fixed quarterly platform and kernel R&D payroll ($0 in Mode 4)."),
    "rd_pct_rev": ("0%..100%", "Variable R&D scaling with revenue in operating modes 1-3."),
    "sga_base_qtr_m": (">= 0", "Fixed quarterly corporate G&A base ($1.50M/qtr override in Mode 4)."),
    "sga_pct_rev": ("0%..100%", "Variable sales, general, and administrative expense % of revenue."),
    "ar_days": (">= 0", "Collection period for customer balances after prepayments."),
    "ap_days": (">= 0", "Payment period for direct costs and operating expenses paid in cash."),
    "base_sofr": ("0%..50%", "Base rate on property and equipment loans."),
    "propco_underwriting_basis": (
        "1..2",
        "1 uses operating cash flow. 2 uses property income alone and excludes equipment debt.",
    ),
    "propco_underwriting_rent_kw_mo": (
        ">= 0",
        "Enter monthly rent per kW at stabilization. Divide annual rent per kW by 12. Zero gives no rental income.",
    ),
    "scen_price_mult": ("> 0", "Multiply the starting rate by this factor."),
    "scen_util_delta": ("-50%..50%", "Add this change to spot and inference utilization."),
    "scen_capex_mult": ("> 0", "Multiply capital costs by this factor."),
    "scen_delay_qtrs": ("0..8", "Shift each opening by this many quarters."),
    "scen_power_mult": ("> 0", "Multiply the blended electricity rate by this factor."),
    "scen_spread_bps": ("-500..1000", "Add this many basis points to the loan spreads."),
    "scen_retain_delta": ("-50%..50%", "Adjust the share of the original price retained after the contract ends."),
    "propco_max_ltc": ("0%..100%", "Maximum share of construction costs the property lender will fund."),
    "propco_spread_bps": (">= 0", "Senior PropCo credit spread in basis points over SOFR."),
    "propco_amort_qtrs": ("1..120", "Quarters to repay property debt in equal amounts after stabilization."),
    "propco_min_dscr_cov": ("> 0", "Loan sizing and DSCR floor. The test defaults to Years 3–6."),
    "propco_min_debt_yield": ("1%..50%", "Loan sizing and the Year 3 Q4 advisory target."),
    "enable_pref_equity": ("0, 1", "Use preferred equity to fund construction."),
    "pref_share_of_fac": ("0%..100%", "Share of facility CapEx funded by perpetual preferred equity."),
    "pref_pik_div_rate": (
        "0%..50%",
        "Annual preferred dividend rate. Cash starts after the last active phase is ready.",
    ),
    "pref_moic_floor": (">= 1.00x", "Minimum multiple on invested preferred capital at Q40 exit waterfall."),
    "ddtl_advance_rate": ("0%..100%", "Share of equipment cost the lender funds after customer advances."),
    "ddtl_spread_bps": (">= 0", "GPU DDTL credit spread in basis points over SOFR."),
    "ddtl_amort_qtrs": (
        "1..40",
        "Requested GPU principal installments after the draw. In Modes 1 and 2 they end by the last contract quarter.",
    ),
    "debt_upfront_fee_pct": ("0%..100%", "Capitalized arrangement and structuring fee paid on debt draws."),
    "fee_amort_qtrs": ("1..80", "Straight-line non-cash amortization window for debt issuance fees."),
    "corp_tax_rate": ("0%..100%", "Blended federal and state statutory corporate income tax rate."),
    "year1_bonus_depr_pct": ("0%..100%", "First-year accelerated tax bonus depreciation on qualified IT hardware."),
    "min_cash_buffer_m": (">= 0", "The sponsor adds equity if cash falls below this amount."),
    "cash_sweep_threshold_m": (">= 0", "Keep this much cash before distributing any surplus."),
    "common_dist_sweep_pct": ("0%..100%", "Share of surplus cash distributed each quarter after ramp-up."),
    "wacc": ("1.0%..50.0%", "Discount rate for project cash flows before financing."),
    "cost_of_equity": ("1.0%..50.0%", "Discount rate for the sponsor's equity cash flows."),
    "exit_cap_rate": ("1.0%..50.0%", "Exit capitalization rate applied to Year-10 Site NOI in Mode 4."),
    "exit_ebitda_mult": (">= 0", "Terminal EV / Year-10 Adjusted EBITDA multiple in Modes 1-3."),
    "terminal_method": (
        "1..2",
        "1 uses the property cap rate or the operating business EBITDA multiple. 2 uses asset sale proceeds.",
    ),
    "hw_salvage_pct": ("0%..100%", "Terminal hardware residual value % of active gross IT BOM under Method 2."),
}


def _short_chip_name(full_name: str) -> str:
    """Shorten catalog SKU title for compact Deal comparison headers."""
    return full_name.split("(")[0].replace("NVIDIA ", "").replace("AMD ", "").replace("Google ", "").strip()


def _short_cooling_name(tier_id: int, full_name: str) -> str:
    """Return concise Cooling Tier label."""
    short_map = {
        1: "Tier 1: Air Hall",
        2: "Tier 2: Air + L2A Sidecar",
        3: "Tier 3: Chiller DLC",
        4: "Tier 4: ASHRAE W45 DLC",
    }
    return short_map.get(tier_id, full_name)


def _mode_scope_str(param_key: str) -> str:
    """Compute human-readable active mode scope (`All` or `M1, M3`, etc.) from `MODE_INACTIVE_KEYS`."""
    if param_key in ("active_deal_id", "scenario_id") or param_key.startswith("scen_"):
        return "All"
    if param_key in ("eff_g1_commit_rate_hr", "eff_g2_commit_rate_hr"):
        return "M1, M2, M3"
    active = [f"M{m}" for m in applicable_modes(param_key)]
    return "All" if len(active) == 4 else ", ".join(active)


def format_input_value(val: Any, unit: str, num_fmt: str | None = None) -> str:
    """Format an `Inputs` default value cleanly with zero precision loss on editable inputs."""
    if val is None:
        return "-"
    if isinstance(val, str):
        return val
    fval = float(val)
    fmt = (num_fmt or "").lower()
    unit_l = unit.lower()
    if "%" in fmt or unit_l.startswith("%"):
        pct = fval * 100.0
        if abs(pct - round(pct, 2)) > 1e-9:
            return f"{pct:.3f}%"
        if abs(pct - round(pct, 1)) < 1e-9 and ".00%" not in fmt:
            return f"{pct:.1f}%"
        return f"{pct:.2f}%"
    if "$" in fmt or "$" in unit:
        if abs(fval - round(fval, 2)) > 1e-9:
            return f"${fval:,.3f}"
        if abs(fval - round(fval, 1)) < 1e-9 and "0.00" not in fmt and unit == "$M":
            return f"${fval:,.1f}"
        return f"${fval:,.2f}"
    if "x" in fmt or unit_l == "x":
        return f"{fval:.2f}x"
    if abs(fval - round(fval)) < 1e-9 and (
        "0" in fmt
        and "." not in fmt
        or unit_l
        in {
            "deal 1-5",
            "deal id",
            "scen 1-4",
            "scenario id",
            "code 1-4",
            "sku 1-9",
            "tier 1-4",
            "years",
            "prof 1-4",
            "binary",
            "flag",
            "quarters",
            "qtr #",
            "code 1-2",
        }
    ):
        return f"{int(round(fval))}"
    if abs(fval - round(fval, 1)) < 1e-9 and "0.00" not in fmt:
        return f"{fval:.1f}"
    return f"{fval:.2f}"


def _compute_unit_econ_chips_python(inp: dict[str, Any]) -> tuple[ChipFixture, ...]:
    """Compute the 9-SKU 100 MW benchmark matrix matching `Unit Economics` formulas."""
    rm_base = run_model(inp)
    inp_r = rm_base["inp"]
    scen = get_scenario(int(inp_r["scenario_id"]))
    ct = get_cooling(int(inp_r["cooling_tier_id"]))
    eff_sales_tax_mult = 1.0 + inp_r["sales_tax_rate"] * (1.0 - inp_r["dc_tax_exemption_pct"])
    mode = int(inp_r["operating_mode"])
    has_propco = mode in (1, 3, 4)
    has_opco = mode in (1, 2, 3)
    is_leased_colo = mode == 2
    is_token_mode = mode == 3
    spot_u = min(0.98, max(0.25, inp_r["spot_base_util"] + scen.spot_util_delta))
    inf_u = min(0.90, max(0.25, inp_r["inference_fleet_util"] + scen.spot_util_delta))
    bl_u = (
        inf_u
        if is_token_mode
        else (min(0.98, inp_r["committed_share"] + (1.0 - inp_r["committed_share"]) * spot_u) if has_opco else 0.95)
    )
    blended_base_mwh = (
        (1.0 - inp_r["btm_gas_share"]) * inp_r["grid_power_mwh"] + inp_r["btm_gas_share"] * inp_r["btm_power_mwh"]
    ) * scen.power_price_mult
    prop_ann_rate = inp_r["base_sofr"] + (inp_r["propco_spread_bps"] + scen.debt_spread_delta_bps) / 10000.0
    ddtl_ann_rate = inp_r["base_sofr"] + (inp_r["ddtl_spread_bps"] + scen.debt_spread_delta_bps) / 10000.0
    unprep_frac = 1.0 - (0.0 if is_token_mode else inp_r["committed_share"] * inp_r["customer_prepay_pct"])
    g_q_lease = (1.0 + inp_r["propco_annual_escalator"]) ** 0.25 - 1.0
    lease_term_q = int(inp_r["colo_lease_term_qtrs"])
    sl_lease_mult = (
        1.0 if abs(g_q_lease) < 1e-6 else (((1.0 + g_q_lease) ** lease_term_q - 1.0) / g_q_lease) / lease_term_q
    )
    override_rate = float(inp_r.get("commit_rate_override_hr", 0.0))
    tot_c_mw = float(inp_r.get("campus_dc_count", 1)) * float(
        inp_r["phase1_mw"] + inp_r["phase2_mw"] + inp_r["phase3_mw"]
    )
    ue_util_mw = max(1.0, tot_c_mw * ct.base_pue)

    out: list[ChipFixture] = []
    for ch in CHIP_CATALOG:
        eff_pue, needs_ret, _ = resolve_pue(ch, ct)
        crit_it_mw = ue_util_mw / eff_pue
        racks = (crit_it_mw * 1000.0 * inp_r["compute_it_share"]) / ch.rack_it_kw
        eff_sidecar = ct.sidecar_slot_penalty if ch.liquid_heat_share > 0.0 else 0.0
        cdus = float(cdu_count_for_racks(racks, ch, ct))
        ws_sqft = int(
            round(
                (racks * ch.width_mult * (1.0 + eff_sidecar) + cdus + racks * PHYSICS.spine_rack_overhead_ratio)
                * ct.whitespace_sqft_rack
            )
        )
        billable_f = racks * ch.chips_per_rack * (1.0 - inp_r["rma_spare_buffer"])
        billable = int(round(billable_f))

        slab_over = (ch.rack_weight_kg > ct.slab_rating_kg) or (ch.floor_load_knm2 > ct.slab_rating_knm2)
        slab_mw = PHYSICS.slab_upgrade_capex_m_mw if slab_over else 0.0
        ret_mw = (
            PHYSICS.retrofit_capex_tier1_m_mw
            if (needs_ret and ct.tier_id == 1)
            else (PHYSICS.retrofit_capex_other_m_mw if needs_ret else 0.0)
        )
        land_mw = inp_r["land_interconnect_m_mw"] * scen.capex_mult
        shell_mw = inp_r["core_shell_m_mw"] * scen.capex_mult + slab_mw
        mep_mw = (
            (inp_r["base_mep_m_mw"] * ct.mep_capex_mult + ct.cdu_piping_m_per_mw + ret_mw)
            * scen.capex_mult
            * eff_sales_tax_mult
        )
        fac_capex = (crit_it_mw * (land_mw + shell_mw + mep_mw)) if has_propco else 0.0
        it_tot = (
            racks * (ch.hw_bom_m_rack + ch.integ_bom_m_rack) * scen.capex_mult * eff_sales_tax_mult if has_opco else 0.0
        )
        tot_capex = fac_capex + it_tot

        hw_da_hr = (it_tot * 1e6) / (inp_r["gpu_useful_life_yrs"] * 8760.0 * billable_f * bl_u)
        if is_leased_colo:
            fac_ann = (crit_it_mw * 1000.0 * inp_r["colo_rent_kw_mo"] * 12.0 / 1e6) * sl_lease_mult
        else:
            fac_ann = crit_it_mw * (
                shell_mw / inp_r["shell_life_yrs"] + mep_mw / inp_r["mep_life_yrs"] + inp_r["prop_tax_ins_mw_yr"]
            )
        ops_ann = crit_it_mw * inp_r["dc_ops_staff_mw_yr"] + it_tot * inp_r["rma_maint_pct_it"]
        lf_mode = (
            (
                ch.infer_load_factor
                if is_token_mode
                else (
                    PHYSICS.baremetal_train_lf_weight * ch.train_load_factor
                    + PHYSICS.baremetal_infer_lf_weight * ch.infer_load_factor
                )
            )
            if has_opco
            else PHYSICS.propco_default_thermal_lf
        )
        pwr_mode_hr = ue_util_mw * lf_mode * (blended_base_mwh + inp_r["water_chem_mwh"]) / billable_f
        fac_pwr_ops_hr = ((fac_ann + ops_ann) * 1e6) / (billable_f * 8760.0 * bl_u) + pwr_mode_hr
        int_yr = (fac_capex * float(rm_base["eff_propco_ltc"]) * 0.5 * prop_ann_rate if has_propco else 0.0) + (
            it_tot * unprep_frac * inp_r["ddtl_advance_rate"] * 0.5 * ddtl_ann_rate if has_opco else 0.0
        )
        debt_int_hr = (int_yr * 1e6) / (billable_f * 8760.0 * bl_u)
        tco_hr = hw_da_hr + fac_pwr_ops_hr + debt_int_hr

        commit_hr = (override_rate if override_rate > 0.0 else ch.committed_rate_hr) * scen.price_mult
        tps_chip = effective_tps(
            ch,
            int(inp_r["workload_profile_id"]),
            int(inp_r["use_fp4_precision"]),
            inp_r["pd_disagg_mult"],
            inp_r["fp4_throughput_mult"],
        )
        mtoks_100mw = (billable_f * tps_chip * inf_u) / 1e6
        fixed_slot_hr = (tco_hr - pwr_mode_hr) * bl_u
        pwr_inf_hr = ue_util_mw * ch.infer_load_factor * (blended_base_mwh + inp_r["water_chem_mwh"]) / billable_f
        tco_mtok = (fixed_slot_hr / inf_u + pwr_inf_hr) / (tps_chip * 3600.0 / 1e6)
        chip_watts = (ch.rack_it_kw * 1000.0 / ch.chips_per_rack) * ch.infer_load_factor * eff_pue
        joules_tok = chip_watts / (inp_r["compute_it_share"] * (1.0 - inp_r["rma_spare_buffer"]) * tps_chip)

        out.append(
            ChipFixture(
                sku_id=ch.sku_id,
                code=ch.code,
                name=ch.name,
                vendor=ch.vendor,
                chips_per_rack=ch.chips_per_rack,
                rack_it_kw=ch.rack_it_kw,
                rack_weight_kg=ch.rack_weight_kg,
                min_cooling_tier=ch.min_cooling_tier,
                eff_pue=eff_pue,
                crit_it_mw=crit_it_mw,
                compute_racks=racks,
                whitespace_sqft=ws_sqft,
                billable_chips=billable,
                total_capex_m=tot_capex,
                tco_chip_hr=tco_hr,
                committed_rate_hr=commit_hr,
                mtoks_per_100mw=mtoks_100mw,
                joules_per_tok=joules_tok,
                tco_per_mtok=tco_mtok,
            )
        )
    return tuple(out)


def _build_deal_from_python(
    deal_id: int,
    short_label: str,
    title: str,
    description: str,
    overrides: dict[str, Any],
) -> DealFixture:
    """Evaluate a `DealFixture` using `model_data.run_model`."""
    rm = run_model(overrides)
    inp = rm["inp"]
    mode_id = int(inp["operating_mode"])
    has_opco = mode_id in (1, 2, 3)
    chip1 = rm["chip1"]
    chip2 = rm["chip2"]
    cool = rm["cool"]
    scen = rm["scen"]

    chips_ue = _compute_unit_econ_chips_python(inp)
    active_chip_ue = chips_ue[chip1.sku_id - 1]

    rfs_qs = [
        int(inp["phase1_rfs_q"]) + scen.delay_quarters,
        int(inp["phase2_rfs_q"]) + scen.delay_quarters,
        int(inp["phase3_rfs_q"]) + scen.delay_quarters,
    ]
    rfs_str = f"Q{rfs_qs[0]} / Q{rfs_qs[1]} / Q{rfs_qs[2]}"

    q12_idx = 11
    stab_it = float(rm["active_it_mw"][q12_idx])
    stab_util = float(rm["utility_mw"][q12_idx])
    racks = int(round(float(rm["compute_racks"][q12_idx])))
    billable = int(round(float(rm["billable_chips"][q12_idx]))) if has_opco else 0

    y3_rev = float(rm["total_rev_m"][8:12].sum())
    y3_gaap_gp = float(rm["gaap_gross_profit"][8:12].sum())
    y3_burd_gp = float(rm["burdened_compute_gp"][8:12].sum())
    y3_ebitda = float(rm["adj_ebitda"][8:12].sum())
    y3_noi = float(rm["site_noi"][8:12].sum())
    y3_affo = float(rm["affo"][8:12].sum())

    y3_gaap_gm = y3_gaap_gp / y3_rev if y3_rev > 0 else 0.0
    y3_burd_gm = y3_burd_gp / y3_rev if y3_rev > 0 else 0.0
    y3_ebitda_m = y3_ebitda / y3_rev if y3_rev > 0 else 0.0
    y3_rev_mw = y3_rev / max(1.0, stab_it)

    tot_debt_vec = rm["propco_debt_end"] + rm["ddtl_end"]
    peak_debt = float(tot_debt_vec.max())
    sponsor_eq = abs(float(rm["common_eq_issued"].sum()))
    peak_rpo = float(rm["rpo_end"].max())
    eligible = [
        (float(rm["dscr"][i]), i + 1)
        for i in range(8, 24)
        if rm["tot_debt_service"][i] > ACCOUNTING.dscr_min_debt_svc_m
    ]
    lowest, quarter = min(eligible) if eligible else (None, None)
    tot_ds_sum = float(rm["tot_debt_service"][8:24].sum())
    avg_dscr = float(rm["cfads"][8:24].sum()) / tot_ds_sum if tot_ds_sum > ACCOUNTING.dscr_min_debt_svc_m else 99.9
    y3_dy = float(rm["debt_yield"][q12_idx])

    payback_yrs = min(10.0, float(rm["lev_payback_yrs"]))

    gen1_mw = rm["g1_active_mw"] if has_opco else rm["active_it_mw"]
    gen1_deployed, gen2_deployed = gen1_mw.max() > 0, rm["g2_active_mw"].max() > 0
    cooling_flag = "PASS"
    if (gen1_deployed and rm["needs_retrofit_g1"]) or (gen2_deployed and rm["needs_retrofit_g2"]):
        cooling_flag = "REVIEW TENANT COOLING" if mode_id == 4 else "AUTO-RETROFIT"
    slab_breach = any(
        deployed and (chip.rack_weight_kg > cool.slab_rating_kg or chip.floor_load_knm2 > cool.slab_rating_knm2)
        for chip, deployed in ((chip1, gen1_deployed), (chip2, gen2_deployed))
    )
    slab_flag = "PASS"
    if slab_breach:
        slab_flag = "REVIEW HOST SLAB" if mode_id == 2 else "SLAB-UPGRADED"
    dscr_flag = "PASS" if avg_dscr >= inp["propco_min_dscr_cov"] else "REVIEW"
    if tot_ds_sum <= ACCOUNTING.dscr_min_debt_svc_m:
        dscr_flag = "N/A"
    debt_yield_flag = "PASS" if y3_dy >= inp["propco_min_debt_yield"] else "REVIEW"
    if tot_debt_vec[q12_idx] <= ACCOUNTING.debt_ratio_min_denom_m:
        debt_yield_flag = "N/A"
    master_status = "REVIEW — COVENANT WARNING" if dscr_flag == "REVIEW" else "PASS"

    # Sources & Uses 10-Yr
    s_propco = float(rm["propco_debt_draw"].sum())
    s_ddtl = float(rm["ddtl_draw"].sum())
    s_prepay = float(rm["prepay_cash_in"].sum())
    s_pref = float(rm["pref_draw"].sum())
    s_eq = sponsor_eq
    u_fac = float(rm["tot_fac_cash_capex"].sum())
    u_g1 = float(rm["it_g1_gaap_add"].sum())
    u_g2 = float(rm["it_g2_gaap_add"].sum())
    u_fees = float((rm["propco_debt_draw"] + rm["ddtl_draw"]).sum() * inp["debt_upfront_fee_pct"])
    u_cash = float(inp["min_cash_buffer_m"]) + float(rm["esa_intang_add"].sum())

    ext_sources = s_propco + s_ddtl + s_prepay + s_pref + s_eq
    raw_uses = u_fac + u_g1 + u_g2 + u_fees + u_cash
    reinv_ocf = max(0.0, raw_uses - ext_sources)
    surplus_buf = max(0.0, ext_sources - raw_uses)
    tot_su = ext_sources + reinv_ocf

    su = SourcesUsesFixture(
        propco_debt_m=s_propco,
        ddtl_debt_m=s_ddtl,
        prepay_inflows_m=s_prepay,
        pref_equity_m=s_pref,
        sponsor_equity_m=s_eq,
        reinvested_ocf_m=reinv_ocf,
        fac_capex_m=u_fac,
        it_g1_capex_m=u_g1,
        it_g2_capex_m=u_g2,
        debt_fees_m=u_fees,
        cash_reserve_m=u_cash,
        surplus_buffer_m=surplus_buf,
        total_m=tot_su,
    )

    return DealFixture(
        deal_id=deal_id,
        short_label=short_label,
        title=title,
        description=description,
        mode_id=mode_id,
        mode_label=MODE_LABELS[mode_id],
        chip1_name=chip1.name if has_opco else "Tenant-Supplied Fleet",
        chip1_short=_short_chip_name(chip1.name) if has_opco else "Tenant Fleet",
        chip2_name=(
            chip2.name
            if (has_opco and int(inp["enable_yr6_refresh"]) == 1)
            else ("Disabled (Run-Off)" if has_opco else "N/A")
        ),
        cooling_name=cool.name,
        cooling_short=_short_cooling_name(cool.tier_id, cool.name),
        gpu_life_yrs=int(inp["gpu_useful_life_yrs"]) if has_opco else 0,
        rfs_schedule=rfs_str,
        eff_pue=float(rm["eff_pue"]),
        stabilized_it_mw=stab_it,
        stabilized_utility_mw=stab_util,
        compute_racks=racks,
        billable_chips=billable,
        tco_chip_hr=active_chip_ue.tco_chip_hr if has_opco else None,
        committed_rate_hr=active_chip_ue.committed_rate_hr if has_opco else None,
        propco_lease_kw_mo=float(inp["propco_lease_kw_mo"]) * scen.price_mult,
        colo_rent_kw_mo=float(inp["colo_rent_kw_mo"]),
        tco_per_mtok=active_chip_ue.tco_per_mtok if has_opco else None,
        api_rev_per_mtok=float(rm["blended_tok_price"]),
        y3_rev_m=y3_rev,
        y3_rev_per_mw_m=y3_rev_mw,
        y3_gaap_gm_pct=y3_gaap_gm,
        y3_burdened_gm_pct=y3_burd_gm,
        y3_ebitda_margin_pct=y3_ebitda_m,
        y3_site_noi_m=y3_noi,
        y3_affo_m=y3_affo,
        peak_debt_m=peak_debt,
        sponsor_equity_m=sponsor_eq,
        peak_rpo_m=peak_rpo,
        avg_dscr=avg_dscr,
        y3_debt_yield_pct=y3_dy,
        yield_on_cost_pct=float(rm["yield_on_cost"]),
        unlev_irr_pct=float(rm["unlev_irr"]),
        unlev_npv_m=float(rm["unlev_npv"]),
        unlev_moic_x=float(rm["unlev_moic"]),
        lev_irr_pct=float(rm["lev_irr"]),
        lev_npv_m=float(rm["lev_npv"]),
        lev_moic_x=float(rm["lev_moic"]),
        payback_yrs=payback_yrs,
        master_status=master_status,
        cooling_flag=cooling_flag,
        slab_flag=slab_flag,
        dscr_flag=dscr_flag,
        min_dscr=float(inp["propco_min_dscr_cov"]),
        debt_yield_flag=debt_yield_flag,
        debt_yield_target_pct=float(inp["propco_min_debt_yield"]),
        lowest_dscr=lowest,
        lowest_dscr_q=quarter,
        dscr_excluded=16 - len(eligible),
        sources_uses=su,
    )


def _synthesize_inputs_rows_fallback() -> tuple[InputRowFixture, ...]:
    """Build predicted `Inputs` row catalog matching `wave2_interface_contract.md`."""
    inp = DEFAULT_INPUTS
    rows: list[InputRowFixture] = []
    r = 4

    def add_item(
        sec: str,
        kind: str,
        key: str,
        label: str,
        unit: str,
        val: Any,
        fmt_hint: str = "",
        calc_bounds: str = "Calculated",
    ) -> None:
        nonlocal r
        bounds, note = INPUT_METADATA.get(key, (calc_bounds, "Derived from active deal and stress controls."))
        if kind == "CALC":
            bounds = "Calculated"
        disp = format_input_value(val, unit, fmt_hint)
        rows.append(
            InputRowFixture(
                row_num=r,
                section_title=sec,
                row_kind=kind,
                param_key=key,
                label=label,
                unit=unit,
                default_val=val,
                default_display=disp,
                bounds_display=bounds,
                modes_display=_mode_scope_str(key),
                note=note,
            )
        )
        r += 1

    s0 = "Deal and stress controls"
    add_item(s0, "INPUT", "active_deal_id", "Choose a deal", "Deal 1-5", 1)
    add_item(s0, "INPUT", "scenario_id", "Choose a scenario", "Scen 1-4", 1)
    r += 1  # Row 6 = Table column header row

    s1 = "1. Global operating mode, hardware, cooling and workload selectors"
    r += 1  # Section banner row
    add_item(s1, "INPUT", "operating_mode", "Operating Mode Selector (1-4)", "Code 1-4", inp["operating_mode"])
    add_item(s1, "INPUT", "primary_chip_id", "Gen-1 Primary Chip Architecture (1-9)", "SKU 1-9", inp["primary_chip_id"])
    add_item(
        s1,
        "INPUT",
        "refresh_chip_id",
        "Gen-2 Fleet Refresh Chip Architecture (1-9)",
        "SKU 1-9",
        inp["refresh_chip_id"],
    )
    add_item(
        s1,
        "INPUT",
        "cooling_tier_id",
        "Facility Cooling Architecture Tier (1-4)",
        "Tier 1-4",
        inp["cooling_tier_id"],
    )
    add_item(
        s1,
        "INPUT",
        "gpu_useful_life_yrs",
        "GPU & Networking GAAP Useful Life",
        "Years",
        inp["gpu_useful_life_yrs"],
    )
    add_item(
        s1,
        "INPUT",
        "workload_profile_id",
        "Target Inference Workload / SLA Profile (1-4)",
        "Prof 1-4",
        inp["workload_profile_id"],
    )
    add_item(
        s1,
        "INPUT",
        "use_fp4_precision",
        "Enable Native FP4 / MXFP4 Serving (0/1)",
        "Binary",
        inp["use_fp4_precision"],
    )
    add_item(
        s1,
        "INPUT",
        "enable_yr6_refresh",
        "Enable Mid-Life Fleet Refresh After Contract 1 (0/1)",
        "Binary",
        inp["enable_yr6_refresh"],
    )
    add_item(s1, "CALC", "has_propco", "Active Flag: Owns / Builds Facility (PropCo)", "Flag", 1)
    add_item(s1, "CALC", "has_opco", "Active Flag: Owns / Operates GPU Fleet (OpCo)", "Flag", 1)
    add_item(s1, "CALC", "is_leased_colo", "Active Flag: Leases Turnkey Colocation (ASC 842)", "Flag", 0)
    add_item(s1, "CALC", "is_token_mode", "Active Flag: Monetizes via Token API (Layer 3)", "Flag", 0)
    add_item(s1, "CALC", "is_pure_propco", "Active Flag: Pure Turnkey Landlord (Layer 1)", "Flag", 0)

    s2 = "2. Modular Data Center Count, Variable IT Capacity & Energization (RFS) Schedule"
    r += 1
    add_item(s2, "INPUT", "campus_dc_count", "Data Centers in Campus (1..N)", "Count", inp.get("campus_dc_count", 1))
    add_item(s2, "INPUT", "phase1_mw", "Phase 1 Critical IT Load (per Data Center)", "MW", inp["phase1_mw"], "0.0")
    add_item(s2, "INPUT", "phase1_rfs_q", "Phase 1 Base RFS Quarter (1-40)", "Qtr #", inp["phase1_rfs_q"])
    add_item(s2, "INPUT", "phase2_mw", "Phase 2 Critical IT Load (per Data Center)", "MW", inp["phase2_mw"], "0.0")
    add_item(s2, "INPUT", "phase2_rfs_q", "Phase 2 Base RFS Quarter (1-40)", "Qtr #", inp["phase2_rfs_q"])
    add_item(s2, "INPUT", "phase3_mw", "Phase 3 Critical IT Load (per Data Center)", "MW", inp["phase3_mw"], "0.0")
    add_item(s2, "INPUT", "phase3_rfs_q", "Phase 3 Base RFS Quarter (1-40)", "Qtr #", inp["phase3_rfs_q"])
    tot_c_mw = float(inp.get("campus_dc_count", 1)) * float(inp["phase1_mw"] + inp["phase2_mw"] + inp["phase3_mw"])
    add_item(s2, "CALC", "total_campus_mw", "Total Planned Critical IT Capacity", "MW", tot_c_mw, "0.0")
    add_item(s2, "CALC", "eff_p1_rfs_q", "Effective Phase 1 RFS Quarter (incl. Delay)", "Qtr #", 3)
    add_item(s2, "CALC", "eff_p2_rfs_q", "Effective Phase 2 RFS Quarter (incl. Delay)", "Qtr #", 5)
    add_item(s2, "CALC", "eff_p3_rfs_q", "Effective Phase 3 RFS Quarter (incl. Delay)", "Qtr #", 8)

    s3 = "3. Facility development, tax exemptions and PropCo lease terms"
    r += 1
    add_item(
        s3,
        "INPUT",
        "land_interconnect_m_mw",
        "Powered Land & Substation Interconnect Cost",
        "$M / MW",
        inp["land_interconnect_m_mw"],
        "$0.00",
    )
    add_item(
        s3,
        "INPUT",
        "core_shell_m_mw",
        "Core & Shell Civil / Structural Cost",
        "$M / MW",
        inp["core_shell_m_mw"],
        "$0.00",
    )
    add_item(
        s3,
        "INPUT",
        "base_mep_m_mw",
        "Base Electrical & Mechanical (Air Baseline)",
        "$M / MW",
        inp["base_mep_m_mw"],
        "$0.00",
    )
    add_item(
        s3,
        "INPUT",
        "build_quarters",
        "Construction quarters per phase",
        "Quarters",
        inp["build_quarters"],
    )
    add_item(
        s3,
        "INPUT",
        "sales_tax_rate",
        "State & Local Statutory Sales Tax Rate",
        "%",
        inp["sales_tax_rate"],
        "0.00%",
    )
    add_item(
        s3,
        "INPUT",
        "dc_tax_exemption_pct",
        "Data Center Tax Incentive Exemption Share",
        "%",
        inp["dc_tax_exemption_pct"],
        "0.0%",
    )
    add_item(
        s3,
        "CALC",
        "eff_sales_tax_mult",
        "Effective After-Exemption Equipment Tax Multiplier",
        "x",
        1.0 + inp["sales_tax_rate"] * (1.0 - inp["dc_tax_exemption_pct"]),
        "0.00",
    )
    add_item(s3, "INPUT", "shell_life_yrs", "Core & Shell GAAP Useful Life", "Years", inp["shell_life_yrs"])
    add_item(
        s3,
        "INPUT",
        "mep_life_yrs",
        "Electrical, Mechanical & Cooling Useful Life",
        "Years",
        inp["mep_life_yrs"],
    )
    add_item(
        s3,
        "INPUT",
        "maint_capex_pct_rev",
        "Recurring Facility Maintenance CapEx (% Rev)",
        "%",
        inp["maint_capex_pct_rev"],
        "0.00%",
    )
    add_item(
        s3,
        "INPUT",
        "propco_lease_kw_mo",
        "PropCo Base Triple-Net Lease Rate",
        "$/kW-mo",
        inp["propco_lease_kw_mo"],
        "$0.00",
    )
    add_item(
        s3,
        "INPUT",
        "propco_annual_escalator",
        "Annual Lease Escalator",
        "%",
        inp["propco_annual_escalator"],
        "0.00%",
    )
    add_item(
        s3,
        "INPUT",
        "propco_nnn_passthrough",
        "Electricity Pass-Through Recovery (NNN)",
        "%",
        inp["propco_nnn_passthrough"],
        "0.0%",
    )
    add_item(
        s3,
        "INPUT",
        "cross_connect_rack_mo",
        "Interconnection / Cross-Connect Fee",
        "$/rack-mo",
        inp["cross_connect_rack_mo"],
        "$0.00",
    )

    s4 = "4. Compute fleet, RPO backlog, prepayments and ASC 842 colocation"
    r += 1
    add_item(
        s4,
        "INPUT",
        "compute_it_share",
        "Compute Racks Share of Critical IT Power",
        "%",
        inp["compute_it_share"],
        "0.0%",
    )
    add_item(
        s4,
        "INPUT",
        "rma_spare_buffer",
        "Hot-Spare / RMA Non-Billable GPU Buffer",
        "%",
        inp["rma_spare_buffer"],
        "0.00%",
    )
    add_item(
        s4,
        "INPUT",
        "commit_rate_override_hr",
        "Committed Rate Override (0 = Use Chip Catalog)",
        "$/Chip-hr",
        0.0,
        "$0.00",
    )
    add_item(
        s4,
        "CALC",
        "eff_g1_commit_rate_hr",
        "Effective Gen-1 Committed Rate (incl. Stress)",
        "$/Chip-hr",
        get_chip(int(inp["primary_chip_id"])).committed_rate_hr,
        "$0.00",
    )
    add_item(
        s4,
        "CALC",
        "eff_g2_commit_rate_hr",
        "Effective Gen-2 Committed Rate (incl. Stress)",
        "$/Chip-hr",
        get_chip(int(inp["refresh_chip_id"])).committed_rate_hr,
        "$0.00",
    )
    add_item(
        s4,
        "INPUT",
        "committed_share",
        "Committed Take-or-Pay Capacity Share",
        "%",
        inp["committed_share"],
        "0.0%",
    )
    add_item(
        s4,
        "INPUT",
        "contract_term_qtrs",
        "Committed Compute Contract Duration",
        "Quarters",
        inp["contract_term_qtrs"],
    )
    add_item(
        s4,
        "INPUT",
        "customer_prepay_pct",
        "Upfront Customer Prepayment (% Committed CapEx)",
        "%",
        inp["customer_prepay_pct"],
        "0.0%",
    )
    add_item(
        s4,
        "INPUT",
        "spot_base_util",
        "On-Demand / Spot Pool Base Utilization",
        "%",
        inp["spot_base_util"],
        "0.0%",
    )
    add_item(
        s4,
        "INPUT",
        "secondary_rate_retain",
        "Post-Contract Secondary Rental Rate Retention",
        "%",
        inp["secondary_rate_retain"],
        "0.0%",
    )
    add_item(
        s4,
        "INPUT",
        "hw_vendor_deposit_pct",
        "OEM / GPU Vendor Prepayment Deposit",
        "%",
        inp["hw_vendor_deposit_pct"],
        "0.0%",
    )
    add_item(
        s4,
        "INPUT",
        "unpaid_capex_ap_pct",
        "CapEx Incurred-but-Unpaid Quarter-End AP",
        "%",
        inp["unpaid_capex_ap_pct"],
        "0.0%",
    )
    add_item(
        s4,
        "INPUT",
        "colo_rent_kw_mo",
        "Leased Turnkey Colocation Rate (Mode 2)",
        "$/kW-mo",
        inp["colo_rent_kw_mo"],
        "$0.00",
    )
    add_item(
        s4,
        "INPUT",
        "colo_lease_term_qtrs",
        "Colocation Lease Term (ASC 842)",
        "Quarters",
        inp["colo_lease_term_qtrs"],
    )
    add_item(
        s4,
        "INPUT",
        "asc842_discount_rate",
        "ASC 842 Incremental Borrowing Rate",
        "%",
        inp["asc842_discount_rate"],
        "0.00%",
    )

    s5 = "5. Token factory pricing and serving multipliers"
    r += 1
    add_item(
        s5,
        "INPUT",
        "input_price_m_tok",
        "API Uncached Input Token Price",
        "$ / 1M Tok",
        inp["input_price_m_tok"],
        "$0.00",
    )
    add_item(
        s5,
        "INPUT",
        "cached_input_disc",
        "Prompt-Cached Input Price Ratio",
        "% of Input",
        inp["cached_input_disc"],
        "0.0%",
    )
    add_item(
        s5,
        "INPUT",
        "output_price_m_tok",
        "API Output Decode Token Price",
        "$ / 1M Tok",
        inp["output_price_m_tok"],
        "$0.00",
    )
    add_item(
        s5,
        "INPUT",
        "output_token_share",
        "Output Tokens Share of Total Token Volume",
        "%",
        inp["output_token_share"],
        "0.00%",
    )
    add_item(
        s5,
        "INPUT",
        "prompt_cache_hit_rate",
        "Prompt Prefix Cache Hit Rate",
        "%",
        inp["prompt_cache_hit_rate"],
        "0.0%",
    )
    add_item(
        s5,
        "INPUT",
        "fp4_throughput_mult",
        "Native FP4 / MXFP4 Serving Throughput Uplift",
        "x",
        inp["fp4_throughput_mult"],
        "0.00",
    )
    add_item(
        s5,
        "INPUT",
        "pd_disagg_mult",
        "Prefill/Decode Disagg + Speculative Decoding Mult",
        "x",
        inp["pd_disagg_mult"],
        "0.00",
    )
    add_item(
        s5,
        "INPUT",
        "inference_fleet_util",
        "24/7 Latency-Bounded Serving Utilization",
        "%",
        inp["inference_fleet_util"],
        "0.0%",
    )
    eff_in = inp["input_price_m_tok"] * (
        (1.0 - inp["prompt_cache_hit_rate"]) + inp["prompt_cache_hit_rate"] * inp["cached_input_disc"]
    )
    blended_tok = (1.0 - inp["output_token_share"]) * eff_in + inp["output_token_share"] * inp["output_price_m_tok"]
    add_item(
        s5,
        "CALC",
        "blended_tok_price",
        "Effective Realized Revenue per 1M Total Tokens",
        "$ / 1M Tok",
        blended_tok,
        "$0.00",
    )

    s6 = "6. Power procurement, site COGS, OpEx and working capital"
    r += 1
    add_item(
        s6,
        "INPUT",
        "grid_power_mwh",
        "Utility Grid Firm Electricity Tariff",
        "$ / MWh",
        inp["grid_power_mwh"],
        "$0.00",
    )
    add_item(
        s6,
        "INPUT",
        "btm_gas_share",
        "Behind-the-Meter (BTM) Gas Generation Share",
        "%",
        inp["btm_gas_share"],
        "0.0%",
    )
    add_item(
        s6,
        "INPUT",
        "btm_power_mwh",
        "Behind-the-Meter All-In Generation Cost",
        "$ / MWh",
        inp["btm_power_mwh"],
        "$0.00",
    )
    add_item(
        s6,
        "INPUT",
        "power_annual_esc",
        "Annual Electricity Tariff Escalation",
        "%",
        inp["power_annual_esc"],
        "0.00%",
    )
    blended_mwh = (1.0 - inp["btm_gas_share"]) * inp["grid_power_mwh"] + inp["btm_gas_share"] * inp["btm_power_mwh"]
    add_item(s6, "CALC", "blended_base_mwh", "Year-1 Blended Electricity Cost", "$ / MWh", blended_mwh, "$0.00")
    add_item(
        s6,
        "INPUT",
        "water_chem_mwh",
        "Cooling Water, Glycol & Loop Treatment",
        "$ / MWh",
        inp["water_chem_mwh"],
        "$0.00",
    )
    add_item(
        s6,
        "INPUT",
        "dc_ops_staff_mw_yr",
        "Site Technicians, Critical Ops & Security",
        "$M/MW-yr",
        inp["dc_ops_staff_mw_yr"],
        "$0.00",
    )
    add_item(
        s6,
        "INPUT",
        "rma_maint_pct_it",
        "Hardware Maintenance, Optics & Spare Parts",
        "% IT BOM/yr",
        inp["rma_maint_pct_it"],
        "0.00%",
    )
    add_item(
        s6,
        "INPUT",
        "prop_tax_ins_mw_yr",
        "Property Tax & Facility Insurance",
        "$M/MW-yr",
        inp["prop_tax_ins_mw_yr"],
        "$0.00",
    )
    add_item(
        s6,
        "INPUT",
        "sre_infra_pct_rev",
        "Cloud Orchestration & SRE Personnel (% Rev)",
        "%",
        inp["sre_infra_pct_rev"],
        "0.00%",
    )
    add_item(
        s6,
        "INPUT",
        "rd_base_qtr_m",
        "Platform R&D Fixed Base",
        "$M / Qtr",
        inp["rd_base_qtr_m"],
        "$0.00",
    )
    add_item(
        s6,
        "INPUT",
        "rd_pct_rev",
        "Platform R&D Variable (% Rev)",
        "%",
        inp["rd_pct_rev"],
        "0.00%",
    )
    add_item(
        s6,
        "INPUT",
        "sga_base_qtr_m",
        "Corporate SG&A Fixed Base",
        "$M / Qtr",
        inp["sga_base_qtr_m"],
        "$0.00",
    )
    add_item(
        s6,
        "INPUT",
        "sga_pct_rev",
        "Sales & G&A Variable (% Rev)",
        "%",
        inp["sga_pct_rev"],
        "0.00%",
    )
    add_item(
        s6,
        "INPUT",
        "ar_days",
        "Accounts Receivable Days (DSO on Cash Billed)",
        "Days",
        inp["ar_days"],
        "0.0",
    )
    add_item(
        s6,
        "INPUT",
        "ap_days",
        "Operating Accounts Payable Days (DPO)",
        "Days",
        inp["ap_days"],
        "0.0",
    )

    s7 = "7. Capital Markets, Loan Sizing, Tax & Valuation Parameters"
    r += 1
    add_item(s7, "INPUT", "base_sofr", "Benchmark Reference Rate (SOFR)", "%", inp["base_sofr"], "0.00%")
    add_item(
        s7,
        "INPUT",
        "propco_max_ltc",
        "PropCo Construction / Term Loan Max LTC",
        "%",
        inp["propco_max_ltc"],
        "0.0%",
    )
    add_item(
        s7,
        "INPUT",
        "propco_spread_bps",
        "PropCo Debt Credit Spread over SOFR",
        "bps",
        inp["propco_spread_bps"],
        "0.0",
    )
    add_item(
        s7,
        "INPUT",
        "propco_amort_qtrs",
        "PropCo Term Loan Amortization Schedule",
        "Quarters",
        inp["propco_amort_qtrs"],
    )
    add_item(
        s7,
        "INPUT",
        "propco_min_dscr_cov",
        "Lender Minimum DSCR Covenant Target",
        "x",
        inp["propco_min_dscr_cov"],
        "0.00x",
    )
    add_item(
        s7,
        "INPUT",
        "propco_min_debt_yield",
        "Debt Yield Sizing and Advisory Target",
        "%",
        inp["propco_min_debt_yield"],
        "0.00%",
    )
    add_item(
        s7,
        "INPUT",
        "enable_pref_equity",
        "Enable PropCo Perpetual Preferred Tranche (0/1)",
        "Binary",
        inp["enable_pref_equity"],
    )
    add_item(
        s7,
        "INPUT",
        "pref_share_of_fac",
        "Preferred Equity Share of Facility Build",
        "%",
        inp["pref_share_of_fac"],
        "0.0%",
    )
    add_item(
        s7,
        "INPUT",
        "pref_pik_div_rate",
        "Preferred Dividend Rate (PIK in Build, Cash Post)",
        "%",
        inp["pref_pik_div_rate"],
        "0.00%",
    )
    add_item(
        s7,
        "INPUT",
        "pref_moic_floor",
        "Preferred Equity Liquidation MOIC Floor",
        "x",
        inp["pref_moic_floor"],
        "0.00x",
    )
    add_item(
        s7,
        "INPUT",
        "ddtl_advance_rate",
        "GPU DDTL Advance Rate (% Unprepaid IT CapEx)",
        "%",
        inp["ddtl_advance_rate"],
        "0.0%",
    )
    add_item(
        s7,
        "INPUT",
        "ddtl_spread_bps",
        "GPU DDTL Credit Spread over SOFR",
        "bps",
        inp["ddtl_spread_bps"],
        "0.0",
    )
    add_item(s7, "INPUT", "ddtl_amort_qtrs", "GPU DDTL Amortization Tenor", "Quarters", inp["ddtl_amort_qtrs"])
    add_item(
        s7,
        "INPUT",
        "debt_upfront_fee_pct",
        "Upfront Debt Arrangement / Structuring Fee",
        "%",
        inp["debt_upfront_fee_pct"],
        "0.00%",
    )
    add_item(
        s7,
        "INPUT",
        "fee_amort_qtrs",
        "Debt Issuance Cost Amortization Period",
        "Quarters",
        inp["fee_amort_qtrs"],
    )
    add_item(
        s7,
        "INPUT",
        "corp_tax_rate",
        "Effective Corporate Income Tax Rate",
        "%",
        inp["corp_tax_rate"],
        "0.0%",
    )
    add_item(
        s7,
        "INPUT",
        "year1_bonus_depr_pct",
        "Year-1 Accelerated Tax Bonus Depreciation",
        "%",
        inp["year1_bonus_depr_pct"],
        "0.0%",
    )
    add_item(
        s7,
        "INPUT",
        "min_cash_buffer_m",
        "Minimum Operating Cash Balance Floor",
        "$M",
        inp["min_cash_buffer_m"],
        "$0.0",
    )
    add_item(
        s7,
        "INPUT",
        "cash_sweep_threshold_m",
        "Excess Cash Distribution Threshold",
        "$M",
        inp["cash_sweep_threshold_m"],
        "$0.0",
    )
    add_item(
        s7,
        "INPUT",
        "common_dist_sweep_pct",
        "Quarterly Distributable Surplus Sweep Share",
        "%",
        inp["common_dist_sweep_pct"],
        "0.0%",
    )
    add_item(
        s7,
        "INPUT",
        "wacc",
        "Weighted Average Cost of Capital (WACC)",
        "%",
        inp["wacc"],
        "0.00%",
    )
    add_item(
        s7,
        "INPUT",
        "cost_of_equity",
        "Levered Cost of Equity (Ke)",
        "%",
        inp["cost_of_equity"],
        "0.00%",
    )
    add_item(
        s7,
        "INPUT",
        "exit_cap_rate",
        "PropCo Exit Capitalization Rate",
        "%",
        inp["exit_cap_rate"],
        "0.00%",
    )
    add_item(
        s7,
        "INPUT",
        "exit_ebitda_mult",
        "Neocloud / Token Terminal EV/EBITDA Multiple",
        "x",
        inp["exit_ebitda_mult"],
        "0.00x",
    )
    add_item(
        s7,
        "INPUT",
        "terminal_method",
        "Terminal Valuation Method (1=Mult/Cap, 2=Salvage)",
        "Code 1-2",
        inp["terminal_method"],
    )
    add_item(
        s7,
        "INPUT",
        "hw_salvage_pct",
        "End-of-Horizon Hardware Salvage (% Active BOM)",
        "%",
        inp["hw_salvage_pct"],
        "0.0%",
    )

    s8 = "8. Scenario drivers shared across all deals"
    r += 2  # Section banner + scenario header row
    s_base = SCENARIOS[0]
    scen_defs = [
        ("scen_price_mult", "Commercial Pricing Multiplier", "x", s_base.price_mult, "0.00", ">= 0"),
        ("scen_util_delta", "Spot / Inference Utilization Delta", "%", s_base.spot_util_delta, "0.0%", "-50%..+50%"),
        ("scen_capex_mult", "Facility & Hardware CapEx Multiplier", "x", s_base.capex_mult, "0.00", ">= 0"),
        ("scen_delay_qtrs", "Energization / RFS Schedule Slip", "Quarters", s_base.delay_quarters, "0", "0..8"),
        ("scen_power_mult", "Electricity Tariff Multiplier", "x", s_base.power_price_mult, "0.00", ">= 0"),
        ("scen_spread_bps", "Debt Credit Spread Delta", "bps", s_base.debt_spread_delta_bps, "0.0", "-500..+1000"),
        (
            "scen_retain_delta",
            "Post-Contract Secondary Rate Delta",
            "%",
            s_base.post_contract_retain_delta,
            "0.0%",
            "-50%..+50%",
        ),
    ]
    for skey, slbl, sunit, sval, sfmt, sbnd in scen_defs:
        rows.append(
            InputRowFixture(
                row_num=r,
                section_title=s8,
                row_kind="INPUT",
                param_key=skey,
                label=slbl,
                unit=sunit,
                default_val=sval,
                default_display=format_input_value(sval, sunit, sfmt),
                bounds_display=sbnd,
                modes_display="All",
                note="Uses the scenario selected in C5.",
            )
        )
        r += 1

    return tuple(rows)


def _format_dv_rule(dv: Any, unit: str) -> str:
    """Format an openpyxl DataValidation object into a compact bounds label."""
    dtype = (dv.type or "").lower()
    op = (dv.operator or "between").lower()
    f1 = str(dv.formula1 or "").strip('"')
    f2 = str(dv.formula2 or "").strip('"') if dv.formula2 is not None else ""
    if dtype == "list":
        items = [x.strip() for x in f1.split(",") if x.strip()]
        if len(items) >= 4 and all(x.isdigit() for x in items):
            nums = [int(x) for x in items]
            if nums == list(range(nums[0], nums[-1] + 1)):
                return f"{nums[0]}..{nums[-1]}"
        return ", ".join(items)
    if dtype in ("whole", "decimal"):
        is_pct = unit.strip().startswith("%")
        if op == "between":
            if is_pct:
                return f"{float(f1) * 100:g}%..{float(f2) * 100:g}%"
            return f"{f1}..{f2}"
        if op == "greaterthanorequal":
            return f">= {f1}"
        if op == "greaterthan":
            return f"> {f1}"
    return f1 or "Validated"


def extract_inputs_rows_from_xlsx(wb_f: Any, wb_v: Any, *, workbook_sha256: str = "") -> tuple[InputRowFixture, ...]:
    """Extract monotonic row-ordered dictionary from `wb['Inputs']` in a workbook."""
    bindings = load_metrics(wb_f, workbook_sha256)
    identifiers = {m.ref.row: key.removeprefix("inputs.") for key, m in bindings.items() if key.startswith("inputs.")}
    ws_f = wb_f["Inputs"]
    ws_v = wb_v["Inputs"]

    dv_by_row: dict[int, Any] = {}
    for dv in ws_f.data_validations.dataValidation:
        for rng_str in str(dv.sqref).split():
            c1, r1, c2, r2 = range_boundaries(rng_str)
            if c1 is None or r1 is None or c2 is None or r2 is None:
                continue
            for rr in range(r1, r2 + 1):
                if c1 <= 5 <= c2 or c1 <= 3 <= c2:
                    dv_by_row[rr] = dv

    current_sec = "Deal and stress controls"
    out: list[InputRowFixture] = []
    for r in range(min(identifiers), ws_f.max_row + 1):
        lbl_raw = ws_f.cell(r, 1).value
        if lbl_raw is None:
            continue
        lbl = str(lbl_raw).strip()
        if not lbl:
            continue
        unit_raw = ws_f.cell(r, 2).value
        c_f = ws_f.cell(r, 3).value
        c_v = ws_v.cell(r, 3).value
        e_f = ws_f.cell(r, 5).value

        if r not in identifiers:
            if not unit_raw:
                current_sec = lbl
            continue
        pkey = identifiers[r]
        unit = bindings[f"inputs.{pkey}"].unit
        is_c_formula = isinstance(c_f, str) and c_f.startswith("=")
        has_e_literal = e_f is not None and not (isinstance(e_f, str) and e_f.startswith("="))
        if not is_c_formula or has_e_literal:
            row_kind = "INPUT"
        else:
            row_kind = "CALC"

        meta_bounds, meta_note = INPUT_METADATA.get(pkey, ("Validated", ""))
        note = meta_note
        if not note and pkey.startswith("scen_"):
            note = "Uses the scenario selected in C5."
        if not note:
            sheet_note = ws_f.cell(r, 10).value or ws_f.cell(r, 4).value
            note = str(sheet_note or "").strip()
            if not note or note.startswith("="):
                note = "Model parameter."

        if row_kind == "CALC":
            bounds_str = "Calculated"
        elif r in dv_by_row:
            bounds_str = _format_dv_rule(dv_by_row[r], unit)
        else:
            bounds_str = meta_bounds

        num_fmt = ws_f.cell(r, 3).number_format
        disp = format_input_value(c_v, unit, num_fmt)
        out.append(
            InputRowFixture(
                row_num=r,
                section_title=current_sec,
                row_kind=row_kind,
                param_key=pkey,
                label=lbl,
                unit=unit,
                default_val=c_v,
                default_display=disp,
                bounds_display=bounds_str,
                modes_display=_mode_scope_str(pkey),
                note=note,
            )
        )

    return tuple(out)


def _load_registered_workbook(
    xlsx_path: Path,
    wb_f: Any,
    wb_v: Any,
    literals: dict[tuple[str, str], Any],
    formulas: dict[tuple[str, str], str],
    valid_sheets: set[str],
    wb_sha256: str,
) -> ModelFixtures:
    """Extract 100% of fixtures directly from compiled `.xlsx` cells via `CompiledWorkbook`."""
    compiled: CompiledWorkbook = compile_workbook(formulas, valid_sheets)
    inputs_rows = extract_inputs_rows_from_xlsx(wb_f, wb_v, workbook_sha256=wb_sha256)
    metrics = load_metrics(wb_f, wb_sha256)
    legacy = wb_sha256 == LEGACY_SHA256
    ws_specs = wb_f["Chip & Cooling Specs"]

    def address(key: str, *, offset: int = 0) -> tuple[str, str]:
        """Resolve the actual source in the compiled file, including a row within the SKU table."""
        ref = metrics[key].ref
        return ref.sheet, f"{ref.col}{ref.row + offset}"

    def peak(ev: dict[tuple[str, str], Any], key: str) -> float:
        """Maximize over quarterly balances only, excluding rollup columns."""
        metric = metrics[key]
        if (metric.period, metric.aggregation) != ("Q1:Q40", "max"):
            raise ValueError(f"Invalid peak binding for {key}")
        first = column_index_from_string(metric.ref.col)
        return max(
            float(ev[metric.ref.sheet, f"{get_column_letter(c)}{metric.ref.row}"]) for c in range(first, first + 40)
        )

    deal_selector = address("inputs.active_deal_id")
    scenario_selector = address("inputs.scenario_id")

    def first_deal_input(key: str) -> tuple[str, str]:
        """Change the first reference deal without overriding its active formula."""
        ref = metrics[f"inputs.{key}"].ref
        return ref.sheet, f"E{ref.row}"

    def eval_deal(muts: dict[tuple[str, str], Any]) -> dict[tuple[str, str], Any]:
        """Recalculate the live model after changing only registered selectors or deal inputs."""
        lit_copy = dict(literals)
        lit_copy.update(muts)
        ev_res = compiled.evaluate(lit_copy)
        for (sh_n, coord_s), v_cell in ev_res.items():
            if isinstance(v_cell, float) and not math.isfinite(v_cell):
                raise ValueError(f"Non-finite evaluated value in {sh_n}!{coord_s}: {v_cell!r}")
            if isinstance(v_cell, str) and any(
                tok in v_cell for tok in ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "Err:")
            ):
                raise ValueError(f"Error token in evaluated {sh_n}!{coord_s}: {v_cell!r}")
        return ev_res

    for sname_chk in wb_v.sheetnames:
        for row_v in wb_v[sname_chk].iter_rows():
            for cv in row_v:
                if isinstance(cv.value, str) and any(
                    tok in cv.value for tok in ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "Err:")
                ):
                    raise ValueError(f"Error token in cached {sname_chk}!{cv.coordinate}: {cv.value!r}")
                if isinstance(cv.value, float) and not math.isfinite(cv.value):
                    raise ValueError(f"Non-finite cached value in {sname_chk}!{cv.coordinate}: {cv.value!r}")

    # Verify the cached selection before evaluating the fixed Base Case.
    saved_eval = eval_deal({})
    verify_metric_caches(wb_v, metrics, saved_eval)
    base_eval = eval_deal({deal_selector: 1, scenario_selector: 1})

    def build_deal_from_eval(deal_preset: Any, ev: dict[tuple[str, str], Any]) -> DealFixture:
        """Read a complete benchmark from the same active scenario."""

        def value(key: str) -> Any:
            """Resolve a registered schedule or case value."""
            return ev[address(key)]

        mode_id = int(value("inputs.operating_mode"))
        has_opco = mode_id in (1, 2, 3)
        c1_id = int(value("inputs.primary_chip_id"))
        c2_id = int(value("inputs.refresh_chip_id"))
        ct_id = int(value("inputs.cooling_tier_id"))
        ref_on = int(value("inputs.enable_yr6_refresh"))
        gpu_life = int(value("inputs.gpu_useful_life_yrs"))
        p1q, p2q, p3q = (int(value(f"inputs.eff_p{phase}_rfs_q")) for phase in range(1, 4))

        ch1 = get_chip(c1_id)
        ch2 = get_chip(c2_id)
        cool = get_cooling(ct_id)

        y3_rev = float(value("fin.rev"))
        y3_gaap_gp = float(value("fin.gaap_gp"))
        y3_burd_gp = float(value("fin.burd_gp"))
        y3_ebitda = float(value("fin.adj_ebitda"))
        y3_noi = float(value("fin.site_noi"))
        y3_affo = float(value("fin.affo"))
        stab_it = float(value("cap.active_it_mw"))

        peak_debt = peak(ev, "debt.tot_debt_end")
        peak_rpo = peak(ev, "rev.rpo_end")
        sponsor_eq = abs(float(value("fin.eq_issued")))

        avg_dscr = float(value("checks.chk_10_val"))
        c_flag = str(value("checks.chk_08_status"))
        s_flag = str(value("checks.chk_09_status"))
        d_flag = str(value("checks.chk_10_status"))
        dy_flag = str(value("checks.debt_yield_status"))
        if value("summary.required_dscr") == "N/A":
            d_flag = "N/A"
        if value("summary.advisory_yield") == "N/A":
            dy_flag = "N/A"
        m_stat = str(value("checks.master_status"))
        first = 3 if legacy else value("debt.dscr_start_year")
        last = 6 if legacy else value("debt.dscr_end_year")
        if not all(isinstance(y, (float, int)) and int(y) == y for y in (first, last)) or not 1 <= first <= last <= 10:
            raise ValueError("Check the first and last covenant years")
        low = "N/A" if legacy else value("debt.dscr_low")
        low_q = "N/A" if legacy else value("debt.dscr_low_q")
        s_prop = float(value("debt.prop_draw"))
        s_ddtl = float(value("debt.ddtl_draw"))
        s_prep = float(value("rev.prepay_in"))
        s_pref = float(value("debt.pref_draw"))
        u_fac = float(value("capex.tot_fac_capex"))
        u_g1 = float(value("capex.it_g1_add"))
        u_g2 = float(value("capex.it_g2_add"))
        u_fees = float(value("debt.fees_paid"))
        u_cash = float(value("summary.cash_reserve"))

        ext_s = s_prop + s_ddtl + s_prep + s_pref + sponsor_eq
        raw_u = u_fac + u_g1 + u_g2 + u_fees + u_cash
        reinv = max(0.0, raw_u - ext_s)
        surp = max(0.0, ext_s - raw_u)

        pb_raw = value("val.lev_payback_yrs")
        pb_yrs = float(pb_raw) if isinstance(pb_raw, (int, float)) else 10.0

        return DealFixture(
            deal_id=deal_preset.deal_id,
            short_label=deal_preset.short_label,
            title=deal_preset.title,
            description=deal_preset.description,
            mode_id=mode_id,
            mode_label=MODE_LABELS[mode_id],
            chip1_name=ch1.name if has_opco else "Tenant-Supplied Fleet",
            chip1_short=_short_chip_name(ch1.name) if has_opco else "Tenant Fleet",
            chip2_name=(ch2.name if (has_opco and ref_on == 1) else ("Disabled (Run-Off)" if has_opco else "N/A")),
            cooling_name=cool.name,
            cooling_short=_short_cooling_name(cool.tier_id, cool.name),
            gpu_life_yrs=gpu_life if has_opco else 0,
            rfs_schedule=f"Q{p1q} / Q{p2q} / Q{p3q}",
            eff_pue=float(value("specs.eff_pue")),
            stabilized_it_mw=stab_it,
            stabilized_utility_mw=float(value("cap.utility_mw")),
            compute_racks=int(round(float(value("cap.compute_racks")))),
            billable_chips=int(round(float(value("cap.billable_chips")))) if has_opco else 0,
            tco_chip_hr=float(value("unit.active_tco_hr")) if has_opco else None,
            committed_rate_hr=float(value("unit.active_price_hr")) if has_opco else None,
            propco_lease_kw_mo=float(value("inputs.propco_lease_kw_mo")),
            colo_rent_kw_mo=float(value("inputs.colo_rent_kw_mo")),
            tco_per_mtok=float(value("unit.active_tco_mtok")) if has_opco else None,
            api_rev_per_mtok=float(value("inputs.blended_tok_price")),
            y3_rev_m=y3_rev,
            y3_rev_per_mw_m=y3_rev / max(1.0, stab_it),
            y3_gaap_gm_pct=y3_gaap_gp / y3_rev if y3_rev > 0 else 0.0,
            y3_burdened_gm_pct=y3_burd_gp / y3_rev if y3_rev > 0 else 0.0,
            y3_ebitda_margin_pct=y3_ebitda / y3_rev if y3_rev > 0 else 0.0,
            y3_site_noi_m=y3_noi,
            y3_affo_m=y3_affo,
            peak_debt_m=peak_debt,
            sponsor_equity_m=sponsor_eq,
            peak_rpo_m=peak_rpo,
            avg_dscr=avg_dscr,
            dscr_start_year=int(first),
            dscr_end_year=int(last),
            lowest_dscr=None if low == "N/A" else float(low),
            lowest_dscr_q=None if low_q == "N/A" else int(low_q),
            dscr_excluded=None if legacy else int(value("debt.dscr_excluded")),
            y3_debt_yield_pct=float(value("checks.debt_yield_val")),
            yield_on_cost_pct=float(value("val.yield_on_cost")),
            unlev_irr_pct=float(value("val.unlev_irr")),
            unlev_npv_m=float(value("val.unlev_npv")),
            unlev_moic_x=float(value("val.unlev_moic")),
            lev_irr_pct=float(value("val.lev_irr")),
            lev_npv_m=float(value("val.lev_npv")),
            lev_moic_x=float(value("val.lev_moic")),
            payback_yrs=pb_yrs,
            master_status=m_stat,
            cooling_flag=c_flag,
            slab_flag=s_flag,
            dscr_flag=d_flag,
            min_dscr=float(value("inputs.propco_min_dscr_cov")),
            debt_yield_flag=dy_flag,
            debt_yield_target_pct=float(value("inputs.propco_min_debt_yield")),
            sources_uses=SourcesUsesFixture(
                propco_debt_m=s_prop,
                ddtl_debt_m=s_ddtl,
                prepay_inflows_m=s_prep,
                pref_equity_m=s_pref,
                sponsor_equity_m=sponsor_eq,
                reinvested_ocf_m=reinv,
                fac_capex_m=u_fac,
                it_g1_capex_m=u_g1,
                it_g2_capex_m=u_g2,
                debt_fees_m=u_fees,
                cash_reserve_m=u_cash,
                surplus_buffer_m=surp,
                total_m=ext_s + reinv,
            ),
        )

    deals_list: list[DealFixture] = []
    for dp in DEAL_PRESETS:
        ev_d = base_eval if dp.deal_id == 1 else eval_deal({deal_selector: dp.deal_id, scenario_selector: 1})
        deals_list.append(build_deal_from_eval(dp, ev_d))

    base_chip_id = int(base_eval[address("inputs.primary_chip_id")])
    chips_list: list[ChipFixture] = []

    def sku_value(key: str, index: int) -> float:
        """Select the registered SKU series using zero-based catalog position."""
        return float(base_eval[address(f"sku.{key}", offset=index)])

    for index, ch in enumerate(CHIP_CATALOG):
        if sku_value("id", index) != ch.sku_id:
            raise ValueError(f"Unexpected SKU at comparison index {index}")
        eff_pue_c = sku_value("pue", index)
        ev_sku = (
            base_eval
            if ch.sku_id == base_chip_id
            else eval_deal({deal_selector: 1, scenario_selector: 1, first_deal_input("primary_chip_id"): ch.sku_id})
        )
        jt_val = float(ev_sku[address("unit.joules_per_tok")])
        chips_list.append(
            ChipFixture(
                sku_id=ch.sku_id,
                code=ch.code,
                name=ch.name,
                vendor=ch.vendor,
                chips_per_rack=ch.chips_per_rack,
                rack_it_kw=ch.rack_it_kw,
                rack_weight_kg=ch.rack_weight_kg,
                min_cooling_tier=ch.min_cooling_tier,
                eff_pue=eff_pue_c,
                crit_it_mw=sku_value("it", index),
                compute_racks=sku_value("racks", index),
                whitespace_sqft=int(round(sku_value("space", index))),
                billable_chips=int(round(sku_value("chips", index))),
                total_capex_m=sku_value("cost", index),
                tco_chip_hr=sku_value("tco", index),
                committed_rate_hr=sku_value("rate", index),
                mtoks_per_100mw=sku_value("throughput", index),
                joules_per_tok=jt_val,
                tco_per_mtok=sku_value("token_cost", index),
            )
        )

    # Extract 4 Cooling Tiers from Chip & Cooling Specs
    cool_rows: dict[str, int] = {}
    for rr in range(1, ws_specs.max_row + 1):
        code_s = str(wb_v["Chip & Cooling Specs"].cell(rr, 2).value or "").strip()
        if code_s in {ct.code for ct in COOLING_TIERS}:
            cool_rows[code_s] = rr
    cooling_list: list[CoolingFixture] = []
    for ct in COOLING_TIERS:
        cr = cool_rows[ct.code]
        cooling_list.append(
            CoolingFixture(
                tier_id=ct.tier_id,
                code=ct.code,
                name=str(wb_v["Chip & Cooling Specs"].cell(cr, 3).value),
                base_pue=float(wb_v["Chip & Cooling Specs"].cell(cr, 4).value),
                mep_capex_mult=float(wb_v["Chip & Cooling Specs"].cell(cr, 5).value),
                cdu_piping_m_per_mw=float(wb_v["Chip & Cooling Specs"].cell(cr, 6).value),
                sidecar_slot_penalty=float(wb_v["Chip & Cooling Specs"].cell(cr, 7).value),
                max_rack_kw_native=float(wb_v["Chip & Cooling Specs"].cell(cr, 8).value),
                slab_rating_kg=float(wb_v["Chip & Cooling Specs"].cell(cr, 9).value),
                whitespace_sqft_rack=float(wb_v["Chip & Cooling Specs"].cell(cr, 10).value),
                mep_area_ratio=float(wb_v["Chip & Cooling Specs"].cell(cr, 11).value),
            )
        )

    # Probes: 4-yr vs 6-yr GPU useful life on Deal 1, plus Stress 4 (6-Mo Delay) on Deal 1
    life = first_deal_input("gpu_useful_life_yrs")
    ev_4y = eval_deal({deal_selector: 1, scenario_selector: 1, life: 4})
    ev_6y = eval_deal({deal_selector: 1, scenario_selector: 1, life: 6})
    ev_s4 = eval_deal({deal_selector: 1, scenario_selector: 4})

    d1_s4 = build_deal_from_eval(DEAL_PRESETS[0], ev_s4)
    rev_4y = float(ev_4y[address("fin.rev")])
    rev_6y = float(ev_6y[address("fin.rev")])

    probes = ProbeFixtures(
        life_4yr_tco_hr=float(ev_4y[address("unit.active_tco_hr")]),
        life_4yr_burd_gm_pct=float(ev_4y[address("fin.burd_gp")]) / rev_4y,
        life_6yr_tco_hr=float(ev_6y[address("unit.active_tco_hr")]),
        life_6yr_burd_gm_pct=float(ev_6y[address("fin.burd_gp")]) / rev_6y,
        life_gaap_gm_pct=deals_list[0].y3_gaap_gm_pct,
        life_lev_irr_pct=deals_list[0].lev_irr_pct,
        delay_stress_u_irr_pct=d1_s4.unlev_irr_pct,
        delay_stress_l_irr_pct=d1_s4.lev_irr_pct,
        delay_stress_eq_m=d1_s4.sponsor_equity_m,
        delay_stress_dscr_x=d1_s4.avg_dscr,
        delay_stress_dscr_flag=d1_s4.dscr_flag,
    )

    return ModelFixtures(
        source_mode="xlsx_17tab",
        workbook_sha256=wb_sha256,
        formula_count=len(formulas),
        tab_count=len(TAB_ORDER),
        deals=tuple(deals_list),
        chips=tuple(chips_list),
        cooling_tiers=tuple(cooling_list),
        inputs_rows=inputs_rows,
        probes=probes,
    )


def load_canonical_fixtures(
    xlsx_path: Path | None = None,
    *,
    allow_python_fallback: bool = False,
) -> ModelFixtures:
    """Load canonical model fixtures from the `.xlsx` (failing closed unless `allow_python_fallback=True`)."""
    target_xlsx = xlsx_path or (ROOT / "workbook" / "datacenter-neocloud-model.xlsx")
    wb_sha256 = "0" * 64
    formula_count = 0

    if not target_xlsx.is_file():
        if not allow_python_fallback:
            raise FileNotFoundError(f"Canonical workbook not found: {target_xlsx}")
    else:
        wb_sha256 = hashlib.sha256(target_xlsx.read_bytes()).hexdigest()
        wb_f = load_workbook(target_xlsx, data_only=False)
        wb_v = None
        try:
            if wb_f.sheetnames != TAB_ORDER:
                if not allow_python_fallback:
                    raise ValueError(
                        f"Workbook {target_xlsx} sheetnames {wb_f.sheetnames!r} do not match canonical TAB_ORDER"
                    )
                _, formulas_tmp, _ = load_workbook_cells(target_xlsx)
                formula_count = len(formulas_tmp)
            else:
                wb_v = load_workbook(target_xlsx, data_only=True)
                literals, formulas, valid_sheets = load_workbook_cells(target_xlsx)
                formula_count = len(formulas)
                return _load_registered_workbook(target_xlsx, wb_f, wb_v, literals, formulas, valid_sheets, wb_sha256)
        finally:
            wb_f.close()
            if wb_v is not None:
                wb_v.close()

    # Explicit `--allow-python-fallback` engine mode
    deals = tuple(
        _build_deal_from_python(dp.deal_id, dp.short_label, dp.title, dp.description, dp.overrides)
        for dp in DEAL_PRESETS
    )
    chips = _compute_unit_econ_chips_python(DEFAULT_INPUTS)
    cooling_tiers = tuple(
        CoolingFixture(
            tier_id=ct.tier_id,
            code=ct.code,
            name=ct.name,
            base_pue=ct.base_pue,
            max_rack_kw_native=ct.max_rack_kw_native,
            slab_rating_kg=ct.slab_rating_kg,
            mep_capex_mult=ct.mep_capex_mult,
            cdu_piping_m_per_mw=ct.cdu_piping_m_per_mw,
            sidecar_slot_penalty=ct.sidecar_slot_penalty,
            whitespace_sqft_rack=ct.whitespace_sqft_rack,
            mep_area_ratio=ct.mep_area_ratio,
        )
        for ct in COOLING_TIERS
    )
    d1_base = dict(DEAL_PRESETS[0].overrides)
    d_4y = _build_deal_from_python(1, "4y", "4y", "", {**d1_base, "gpu_useful_life_yrs": 4})
    d_6y = _build_deal_from_python(1, "6y", "6y", "", {**d1_base, "gpu_useful_life_yrs": 6})
    d_s4 = _build_deal_from_python(1, "s4", "s4", "", {**d1_base, "scenario_id": 4})
    probes = ProbeFixtures(
        life_4yr_tco_hr=float(d_4y.tco_chip_hr or 0.0),
        life_4yr_burd_gm_pct=d_4y.y3_burdened_gm_pct,
        life_6yr_tco_hr=float(d_6y.tco_chip_hr or 0.0),
        life_6yr_burd_gm_pct=d_6y.y3_burdened_gm_pct,
        life_gaap_gm_pct=deals[0].y3_gaap_gm_pct,
        life_lev_irr_pct=deals[0].lev_irr_pct,
        delay_stress_u_irr_pct=d_s4.unlev_irr_pct,
        delay_stress_l_irr_pct=d_s4.lev_irr_pct,
        delay_stress_eq_m=d_s4.sponsor_equity_m,
        delay_stress_dscr_x=d_s4.avg_dscr,
        delay_stress_dscr_flag=d_s4.dscr_flag,
    )
    return ModelFixtures(
        source_mode="python_engine",
        workbook_sha256=wb_sha256,
        formula_count=formula_count,
        tab_count=len(TAB_ORDER),
        deals=deals,
        chips=chips,
        cooling_tiers=cooling_tiers,
        inputs_rows=_synthesize_inputs_rows_fallback(),
        probes=probes,
    )


from web_templates import (  # noqa: E402, F401
    _badge_html,
    _esc,
    render_deal_answer_key_markdown,
    render_explorer_html,
    render_index_html,
    render_inputs_dictionary_markdown,
)


def _replace_sync_block(doc_text: str, marker_name: str, new_body: str) -> str:
    """Replace content between `<!-- BEGIN SYNC:NAME -->` and `<!-- END SYNC:NAME -->`."""
    begin_tag = f"<!-- BEGIN SYNC:{marker_name} -->"
    end_tag = f"<!-- END SYNC:{marker_name} -->"
    if begin_tag not in doc_text or end_tag not in doc_text:
        raise ValueError(f"Missing sync markers {begin_tag} ... {end_tag}")
    pre, rest = doc_text.split(begin_tag, 1)
    _, post = rest.split(end_tag, 1)
    return f"{pre}{begin_tag}\n{new_body}\n{end_tag}{post}"


def _atomic_write_text(path: Path, content: str) -> None:
    """Write UTF-8 text atomically via a sibling `.tmp` file and `os.replace`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def export_all(
    *,
    xlsx_path: Path | None = None,
    sync_docs: bool = False,
    check_only: bool = False,
    allow_python_fallback: bool = False,
) -> ModelFixtures:
    """Render `site/index.html` and `site/explorer.html` (and optionally sync Markdown docs)."""
    fixtures = load_canonical_fixtures(xlsx_path, allow_python_fallback=allow_python_fallback)
    targets: list[tuple[Path, str]] = [
        (ROOT / "site" / "index.html", render_index_html(fixtures)),
        (ROOT / "site" / "explorer.html", render_explorer_html(fixtures)),
    ]

    if sync_docs:
        methods_path = ROOT / "docs" / "model-methods.md"
        if methods_path.is_file():
            methods_updated = _replace_sync_block(
                methods_path.read_text(encoding="utf-8"),
                "DEAL_ANSWER_KEY",
                render_deal_answer_key_markdown(fixtures),
            )
            targets.append((methods_path, methods_updated))

        ir_path = ROOT / "docs" / "input-reference.md"
        if ir_path.is_file():
            ir_updated = _replace_sync_block(
                ir_path.read_text(encoding="utf-8"),
                "INPUTS_DICTIONARY",
                render_inputs_dictionary_markdown(fixtures),
            )
            targets.append((ir_path, ir_updated))

    drifted: list[str] = []
    for path, content in targets:
        if check_only:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                drifted.append(str(path.relative_to(ROOT)))
        else:
            _atomic_write_text(path, content)

    if check_only and drifted:
        raise ValueError(f"Out-of-sync generated web/doc targets: {drifted}")

    return fixtures


def main() -> None:
    """CLI entry point for deterministic web fixture export and doc synchronization."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xlsx", type=Path, default=ROOT / "workbook" / "datacenter-neocloud-model.xlsx")
    parser.add_argument(
        "--sync-docs",
        action="store_true",
        help="Synchronize answer-key and input-reference tables in docs/ from live workbook/engine values.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify generated files match live model values without modifying files on disk.",
    )
    parser.add_argument(
        "--allow-python-fallback",
        action="store_true",
        help="Allow Python engine fallback when --xlsx is missing or does not match the TAB_ORDER.",
    )
    args = parser.parse_args()
    fx = export_all(
        xlsx_path=args.xlsx,
        sync_docs=args.sync_docs,
        check_only=args.check,
        allow_python_fallback=args.allow_python_fallback,
    )
    action = "Verified" if args.check else "Exported"
    print(
        f"{action} web fixtures ({fx.source_mode}: {len(fx.deals)} deals, "
        f"{len(fx.chips)} chips, {len(fx.cooling_tiers)} cooling tiers, {len(fx.inputs_rows)} input rows)."
    )


if __name__ == "__main__":
    main()
