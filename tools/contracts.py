"""Versioned model contracts (ModelContracts/v2) and symbolic WorkbookRegistry."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import json
from typing import Any

from openpyxl.utils.cell import column_index_from_string, get_column_letter, range_boundaries


CONTRACT_SCHEMA = "ModelContracts/v2"
CATALOG_VERSION = "2026.11.v2"

# Canonical 17-tab decision-first sequence:
# 1..8 = Reader, Executive, Corporate Platform & Appendix Divider | 9..17 = Prerequisite & Quarterly Schedules + Checks
TAB_ORDER: list[str] = [
    "Start Here",
    "Inputs",
    "Summary",
    "Unit Economics",
    "Chip & Cooling Specs",
    "Sensitivities",
    "Corporate Roll-Up",
    "Appendix",
    "Pre-NTP & Queue Security",
    "Capacity & Power",
    "CapEx & D&A",
    "Revenue & RPO",
    "OpEx & Leases",
    "Debt & Preferred",
    "Three Statements",
    "Valuation & Returns",
    "Checks",
]

TAB_COLORS: dict[str, str] = {
    "Start Here": "126761",
    "Inputs": "135A9C",
    "Summary": "182C42",
    "Unit Economics": "3E686A",
    "Chip & Cooling Specs": "3E686A",
    "Sensitivities": "3E686A",
    "Corporate Roll-Up": "1F4E78",
    "Appendix": "718090",
    "Pre-NTP & Queue Security": "2E5B73",
    "Capacity & Power": "48617A",
    "CapEx & D&A": "48617A",
    "Revenue & RPO": "48617A",
    "OpEx & Leases": "48617A",
    "Debt & Preferred": "48617A",
    "Three Statements": "48617A",
    "Valuation & Returns": "48617A",
    "Checks": "48617A",
}

# Canonical 20 Pre-NTP & Queue Security input keys hosted on Appendix Tab 9 ('Pre-NTP & Queue Security')
PRENTP_INPUT_KEYS: tuple[str, ...] = (
    "prentp_regime_id",
    "zoning_water_lead_qtrs",
    "queue_study_lead_qtrs",
    "mpt_lead_qtrs",
    "air_permit_pathway",
    "backup_gen_share_mw",
    "backup_gen_test_hrs_yr",
    "queue_study_crd_m_mw",
    "substation_upgrade_sec_m_mw",
    "utility_lease_sec_m_mw",
    "lc_surety_sub_share",
    "lc_annual_fee_bps",
    "collateral_release_qtrs",
    "mpt_slot_deposit_pct",
    "prentp_devex_m_mw",
    "prentp_pursuit_exp_share",
    "esa_dev_rights_m_mw",
    "esa_amort_yrs",
    "brownfield_aro_m_mw",
    "aro_discount_rate",
)


class ContractValidationError(ValueError):
    """Raised when a model parameter, coordinate, or schema boundary fails validation."""


def qsheet(sheet_name: str) -> str:
    """Return an Excel-safe single-quoted sheet prefix for cross-sheet references."""
    escaped = sheet_name.replace("'", "''")
    return f"'{escaped}'"


def demand_utilization_formula(base: str, adjustment: str, ceiling: float) -> str:
    """Apply the scenario range while preserving explicit zero demand."""
    return f"IF({base}=0,0,MIN({ceiling:g},MAX(0,{base}+{adjustment})))"


@dataclass(frozen=True, slots=True)
class PhysicsConstants:
    n_quarters: int = 40
    n_years: int = 10
    quarters_per_year: int = 4
    opening_fy: int = 2027
    hours_per_year: float = 8760.0
    hours_per_quarter: float = 2190.0
    seconds_per_hour: float = 3600.0
    days_per_quarter: float = 91.25
    months_per_quarter: float = 3.0
    standard_rack_width_mm: int = 600
    orw_rack_width_mm: int = 750  # 750 / 600 = 1.25x OCP Open Rack Wide pitch
    spine_rack_overhead_ratio: float = 0.14
    tier_b_sidecar_per_rack: float = 0.50
    inrow_cdu_rating_mw: float = 1.80
    unit_econ_utility_mw_norm: float = 100.0
    tier1_retrofit_pue_credit: float = 0.08
    retrofit_cdu_rating_kw: float = 1800.0
    w45_min_inlet_c: float = 43.0
    w45_trim_chiller_pue_penalty: float = 0.06
    retrofit_capex_tier1_m_mw: float = 0.75
    retrofit_capex_other_m_mw: float = 0.35
    slab_upgrade_capex_m_mw: float = 0.18
    repower_mep_m_per_100kw: float = 0.45
    baremetal_train_lf_weight: float = 0.65
    baremetal_infer_lf_weight: float = 0.35
    powered_idle_it_load_ratio: float = 0.25
    propco_default_thermal_lf: float = 0.80
    non_moe_domain_floor: float = 0.85
    non_moe_domain_slope: float = 0.15
    grams_per_short_ton: float = 907184.74
    nox_tier4_scr_g_kwh: float = 0.67
    nox_tier2_diesel_g_kwh: float = 6.40
    nox_grid_fuelcell_g_kwh: float = 0.05
    nox_default_screen_tpy: float = 100.0
    nox_tier2_screen_tpy: float = 250.0


@dataclass(frozen=True, slots=True)
class AccountingConstants:
    propco_sga_base_qtr_m: float = 1.50
    min_common_equity_cushion: float = 0.05
    vendor_deposit_lead_qtrs: int = 2
    mpt_slot_deposit_lead_qtrs: int = 1
    rpo_booking_lead_qtrs: int = 1
    sweep_stabilization_lag_qtrs: int = 2
    maint_capex_depr_qtrs: int = 20
    it_macrs_depr_qtrs: int = 20
    shell_tax_depr_qtrs: int = 156  # 39-yr MACRS nonresidential real property
    mep_tax_depr_qtrs: int = 60  # 15-yr MACRS land/MEP improvement
    irc172_nol_offset_cap: float = 0.80  # Post-TCJA 80% federal NOL taxable income limit
    dscr_min_debt_svc_m: float = 0.05
    debt_ratio_min_denom_m: float = 0.10
    fac_salvage_net_ppe_mult: float = 0.80


PHYSICS = PhysicsConstants()
ACCOUNTING = AccountingConstants()


@dataclass(frozen=True, slots=True)
class DealPreset:
    deal_id: int
    short_label: str
    title: str
    description: str
    overrides: dict[str, int | float]


DEAL_PRESETS: tuple[DealPreset, ...] = (
    DealPreset(
        deal_id=1,
        short_label="1: GB300 Self-Build",
        title="GB300 Self-Build Neocloud",
        description="Vertically integrated campus + GB300 NVL72 fleet on ASHRAE W45 warm-water DLC (5-yr GPU life).",
        overrides={},
    ),
    DealPreset(
        deal_id=2,
        short_label="2: GB300 Leased-Colo",
        title="GB300 Leased-Colo Neocloud",
        description="Turnkey NNN colocation lease under ASC 842 ($165/kW-mo) + owned GB300 fleet (6-yr GPU life).",
        overrides={
            "operating_mode": 2,
            "cooling_tier_id": 3,
            "gpu_useful_life_yrs": 6,
            "phase1_rfs_q": 2,
            "phase2_rfs_q": 4,
            "phase3_rfs_q": 7,
            "maint_capex_pct_rev": 0.005,
            "committed_share": 0.90,
            "dc_ops_staff_mw_yr": 0.045,
            "prop_tax_ins_mw_yr": 0.0,
            "enable_pref_equity": 0,
            "pref_share_of_fac": 0.0,
            "ddtl_spread_bps": 300.0,
            "wacc": 0.10,
            "cost_of_equity": 0.15,
            "exit_ebitda_mult": 4.25,
            "prentp_regime_id": 2,
            "zoning_water_lead_qtrs": 0,
            "queue_study_lead_qtrs": 0,
            "mpt_lead_qtrs": 0,
            "queue_study_crd_m_mw": 0.0,
            "substation_upgrade_sec_m_mw": 0.0,
            "utility_lease_sec_m_mw": 0.150,
            "lc_surety_sub_share": 0.80,
            "mpt_slot_deposit_pct": 0.0,
            "prentp_devex_m_mw": 0.0,
            "esa_dev_rights_m_mw": 0.0,
        },
    ),
    DealPreset(
        deal_id=3,
        short_label="3: Rubin Token Factory",
        title="Vera Rubin Token Factory",
        description="Self-built W45 liquid campus monetized directly via managed inference API tokens ($/1M).",
        overrides={
            "operating_mode": 3,
            "primary_chip_id": 5,
            "refresh_chip_id": 7,
            "cooling_tier_id": 4,
            "gpu_useful_life_yrs": 5,
            "committed_share": 0.0,
            "customer_prepay_pct": 0.0,
            "sre_infra_pct_rev": 0.075,
            "rd_base_qtr_m": 6.50,
            "rd_pct_rev": 0.095,
            "sga_base_qtr_m": 5.50,
            "sga_pct_rev": 0.070,
            "enable_pref_equity": 0,
            "pref_share_of_fac": 0.0,
            "ddtl_advance_rate": 0.40,
            "ddtl_spread_bps": 350.0,
            "ddtl_amort_qtrs": 12,
            "min_cash_buffer_m": 35.0,
            "cash_sweep_threshold_m": 85.0,
            "wacc": 0.115,
            "cost_of_equity": 0.165,
            "exit_ebitda_mult": 5.0,
            "prentp_regime_id": 5,
            "queue_study_lead_qtrs": 4,
            "mpt_lead_qtrs": 6,
            "substation_upgrade_sec_m_mw": 0.180,
            "utility_lease_sec_m_mw": 0.120,
            "esa_dev_rights_m_mw": 0.090,
        },
    ),
    DealPreset(
        deal_id=4,
        short_label="4: Turnkey PropCo",
        title="Turnkey PropCo Landlord",
        description="Pure-play liquid-cooled data center REIT/PropCo leasing critical IT kW triple-net ($152/kW-mo).",
        overrides={
            "operating_mode": 4,
            "cooling_tier_id": 3,
            "enable_yr6_refresh": 0,
            "maint_capex_pct_rev": 0.015,
            "committed_share": 0.0,
            "customer_prepay_pct": 0.0,
            "hw_vendor_deposit_pct": 0.0,
            "unpaid_capex_ap_pct": 0.0,
            "rma_maint_pct_it": 0.0,
            "sre_infra_pct_rev": 0.0,
            "rd_base_qtr_m": 0.0,
            "rd_pct_rev": 0.0,
            "sga_base_qtr_m": 1.50,
            "sga_pct_rev": 0.030,
            "ar_days": 30.0,
            "ap_days": 30.0,
            "propco_spread_bps": 225.0,
            "ddtl_advance_rate": 0.0,
            "min_cash_buffer_m": 15.0,
            "cash_sweep_threshold_m": 30.0,
            "common_dist_sweep_pct": 0.85,
            "wacc": 0.0775,
            "cost_of_equity": 0.12,
            "prentp_regime_id": 3,
            "queue_study_lead_qtrs": 6,
            "substation_upgrade_sec_m_mw": 0.320,
            "lc_surety_sub_share": 0.70,
            "esa_dev_rights_m_mw": 0.180,
        },
    ),
    DealPreset(
        deal_id=5,
        short_label="5: Air Retrofit / Custom",
        title="Brownfield Air Retrofit (Custom)",
        description="Deploys 138 kW GB300 racks into a Tier-1 Air Hall (4-yr GPU life), triggering auto-retrofit & slab upgrades.",
        overrides={
            "operating_mode": 1,
            "primary_chip_id": 4,
            "refresh_chip_id": 5,
            "cooling_tier_id": 1,
            "gpu_useful_life_yrs": 4,
            "prentp_regime_id": 4,
            "zoning_water_lead_qtrs": 1,
            "queue_study_lead_qtrs": 2,
            "mpt_lead_qtrs": 2,
            "air_permit_pathway": 3,
            "backup_gen_share_mw": 0.25,
            "queue_study_crd_m_mw": 0.010,
            "substation_upgrade_sec_m_mw": 0.040,
            "utility_lease_sec_m_mw": 0.060,
            "mpt_slot_deposit_pct": 0.05,
            "prentp_devex_m_mw": 0.050,
            "esa_dev_rights_m_mw": 0.350,
            "brownfield_aro_m_mw": 0.035,
        },
    ),
)

# Mode-specific active input filter for canonical ScenarioSnapshot digests
MODE_INACTIVE_KEYS: dict[int, frozenset[str]] = {
    1: frozenset(
        {
            "propco_lease_kw_mo",
            "propco_annual_escalator",
            "propco_nnn_passthrough",
            "cross_connect_rack_mo",
            "colo_rent_kw_mo",
            "colo_lease_term_qtrs",
            "asc842_discount_rate",
            "exit_cap_rate",
        }
    ),
    2: frozenset(
        {
            "land_interconnect_m_mw",
            "core_shell_m_mw",
            "base_mep_m_mw",
            "build_quarters",
            "shell_life_yrs",
            "mep_life_yrs",
            "propco_lease_kw_mo",
            "propco_nnn_passthrough",
            "cross_connect_rack_mo",
            "prop_tax_ins_mw_yr",
            "propco_max_ltc",
            "propco_spread_bps",
            "propco_amort_qtrs",
            "enable_pref_equity",
            "pref_share_of_fac",
            "pref_pik_div_rate",
            "pref_moic_floor",
            "exit_cap_rate",
            "zoning_water_lead_qtrs",
            "queue_study_lead_qtrs",
            "mpt_lead_qtrs",
            "air_permit_pathway",
            "backup_gen_share_mw",
            "backup_gen_test_hrs_yr",
            "queue_study_crd_m_mw",
            "substation_upgrade_sec_m_mw",
            "mpt_slot_deposit_pct",
            "prentp_devex_m_mw",
            "prentp_pursuit_exp_share",
            "esa_dev_rights_m_mw",
            "esa_amort_yrs",
            "brownfield_aro_m_mw",
            "aro_discount_rate",
        }
    ),
    3: frozenset(
        {
            "propco_lease_kw_mo",
            "propco_annual_escalator",
            "propco_nnn_passthrough",
            "cross_connect_rack_mo",
            "commit_rate_override_hr",
            "committed_share",
            "customer_prepay_pct",
            "spot_base_util",
            "secondary_rate_retain",
            "colo_rent_kw_mo",
            "colo_lease_term_qtrs",
            "asc842_discount_rate",
            "exit_cap_rate",
        }
    ),
    4: frozenset(
        {
            "refresh_chip_id",
            "gpu_useful_life_yrs",
            "workload_profile_id",
            "use_fp4_precision",
            "enable_yr6_refresh",
            "rma_spare_buffer",
            "commit_rate_override_hr",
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
            "rma_maint_pct_it",
            "sre_infra_pct_rev",
            "rd_base_qtr_m",
            "rd_pct_rev",
            "ddtl_advance_rate",
            "ddtl_spread_bps",
            "ddtl_amort_qtrs",
            "exit_ebitda_mult",
            "hw_salvage_pct",
        }
    ),
}


def compute_active_digest(
    inputs: dict[str, Any],
    *,
    chip1_code: str,
    chip2_code: str,
    cooling_code: str,
    scenario_id: int,
) -> str:
    """Compute canonical SHA-256 over active parameters only (ignoring inactive-mode inputs)."""
    mode = int(inputs["operating_mode"])
    if mode not in MODE_INACTIVE_KEYS:
        raise ContractValidationError(f"Unsupported operating_mode={mode!r}; expected 1..4")
    inactive = set(MODE_INACTIVE_KEYS[mode])
    if int(inputs.get("enable_yr6_refresh", 0)) == 0:
        inactive.add("refresh_chip_id")
    if int(inputs.get("enable_pref_equity", 0)) == 0:
        inactive.update({"pref_share_of_fac", "pref_pik_div_rate", "pref_moic_floor"})
    if float(inputs.get("brownfield_aro_m_mw", 0.0)) == 0.0:
        inactive.add("aro_discount_rate")

    active_inputs: dict[str, Any] = {}
    for k in sorted(inputs.keys()):
        if k in inactive or k in ("scenario_id", "active_deal_id"):
            continue
        val = inputs[k]
        active_inputs[k] = round(float(val), 12) if isinstance(val, (int, float)) else val

    payload = {
        "schema": CONTRACT_SCHEMA,
        "catalog_version": CATALOG_VERSION,
        "physics": asdict(PHYSICS),
        "accounting": asdict(ACCOUNTING),
        "scenario_id": int(scenario_id),
        "chip1_code": chip1_code,
        "chip2_code": chip2_code if int(inputs.get("enable_yr6_refresh", 0)) == 1 and mode != 4 else "NONE",
        "cooling_code": cooling_code,
        "active_inputs": active_inputs,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class ValidationRule:
    kind: str  # "whole", "decimal", "list", "custom"
    operator: str | None  # "between", "greaterThanOrEqual", "greaterThan", None
    formula1: str
    formula2: str | None
    error_msg: str
    prompt_title: str = "Input guideline"
    prompt_msg: str = ""
    allow_blank: bool = False
    evidence: bool = False


@dataclass(frozen=True, slots=True)
class DealField:
    """One definition controls source coordinates, validation and analyst intake."""

    key: str
    label: str
    unit: str
    row: int
    rule: ValidationRule
    defaults: tuple[float, ...]
    modes: tuple[int, ...]
    review_modes: tuple[int, ...]
    scope: str = "Deal"

    def source(self, deal: int) -> str:
        """Resolve a permanent source even when the operating model changes."""
        if type(deal) is not int or not 1 <= deal <= len(self.defaults):
            raise ContractValidationError("Unknown deal")
        return f"{get_column_letter(4 + deal)}{self.row}"


@dataclass(frozen=True, slots=True)
class CellRef:
    sheet: str
    col: str
    row: int

    @property
    def coord(self) -> str:
        return f"{self.col}{self.row}"

    @property
    def local_abs(self) -> str:
        return f"${self.col}${self.row}"

    @property
    def abs_ref(self) -> str:
        return f"{qsheet(self.sheet)}!${self.col}${self.row}"

    def col_at(self, col_letter: str, *, abs_col: bool = False, abs_row: bool = False) -> str:
        c = f"${col_letter}" if abs_col else col_letter
        r = f"${self.row}" if abs_row else str(self.row)
        return f"{qsheet(self.sheet)}!{c}{r}"


@dataclass(frozen=True, slots=True)
class ExportMetric:
    """A stable workbook source, with its reporting period and aggregation convention."""

    ref: CellRef
    unit: str
    period: str
    aggregation: str


@dataclass
class WorkbookRegistry:
    """Symbolic cell, time-series row, section, and editable-range registry."""

    cells: dict[tuple[str, str], CellRef] = field(default_factory=dict)
    rows: dict[tuple[str, str], tuple[str, int]] = field(default_factory=dict)
    ts_q_idx_row: dict[str, int] = field(default_factory=dict)
    sections: dict[str, list[tuple[str, int]]] = field(default_factory=dict)
    editable_ranges: list[tuple[str, str, ValidationRule | None]] = field(default_factory=list)
    row_groups: dict[str, list[tuple[int, int]]] = field(default_factory=dict)

    metrics: dict[str, ExportMetric] = field(default_factory=dict)

    def register_metric(self, namespace: str, key: str, ref: CellRef, unit: str, period: str, aggregation: str) -> None:
        """Associate a semantic export ID with an owning cell, independently of its caption."""
        identity = f"{namespace}.{key}"
        if not all(text.strip() for text in (namespace, key, unit, period, aggregation)):
            raise ContractValidationError(f"Incomplete export metric {identity}")
        if identity in self.metrics:
            raise ContractValidationError(f"Duplicate export metric {identity}")
        self.metrics[identity] = ExportMetric(ref, unit, period, aggregation)

    def register_cell(
        self,
        namespace: str,
        key: str,
        sheet: str,
        col: str,
        row: int,
        *,
        editable: bool = False,
        rule: ValidationRule | None = None,
    ) -> CellRef:
        if (namespace, key) in self.cells:
            raise ContractValidationError(f"Duplicate cell key ({namespace!r}, {key!r})")
        ref = CellRef(sheet=sheet, col=col.upper(), row=int(row))
        self.cells[(namespace, key)] = ref
        if editable:
            self.editable_ranges.append((sheet, ref.coord, rule))
        return ref

    def cell(self, namespace: str, key: str) -> CellRef:
        try:
            return self.cells[(namespace, key)]
        except KeyError as exc:
            raise ContractValidationError(f"Unregistered cell ({namespace!r}, {key!r})") from exc

    def register_ts_sheet(self, sheet: str, q_idx_row: int) -> None:
        self.ts_q_idx_row[sheet] = int(q_idx_row)

    def q_header_row(self, sheet: str) -> int:
        try:
            return self.ts_q_idx_row[sheet]
        except KeyError as exc:
            raise ContractValidationError(f"Sheet {sheet!r} missing registered q_idx_row") from exc

    def register_ts_row(self, namespace: str, key: str, sheet: str, row: int) -> int:
        if (namespace, key) in self.rows:
            raise ContractValidationError(f"Duplicate row key ({namespace!r}, {key!r})")
        self.rows[(namespace, key)] = (sheet, int(row))
        return int(row)

    def row(self, namespace: str, key: str) -> int:
        try:
            return self.rows[(namespace, key)][1]
        except KeyError as exc:
            raise ContractValidationError(f"Unregistered row ({namespace!r}, {key!r})") from exc

    def ts_ref(self, namespace: str, key: str, col: str) -> str:
        try:
            sheet, r = self.rows[(namespace, key)]
        except KeyError as exc:
            raise ContractValidationError(f"Unregistered ts_row ({namespace!r}, {key!r})") from exc
        return f"{qsheet(sheet)}!{col}{r}"

    def register_section(self, sheet: str, title: str, row: int) -> None:
        self.sections.setdefault(sheet, []).append((title, int(row)))

    def register_row_group(self, sheet: str, start_row: int, end_row: int) -> None:
        if end_row >= start_row:
            self.row_groups.setdefault(sheet, []).append((int(start_row), int(end_row)))

    def add_editable_range(self, sheet: str, sqref: str, rule: ValidationRule | None = None) -> None:
        self.editable_ranges.append((sheet, sqref, rule))

    def entry_cells(self, sheet: str) -> set[str]:
        """Return expanded set of individual coordinate strings unlocked on `sheet`."""
        out: set[str] = set()
        for sh, sqref, _ in self.editable_ranges:
            if sh != sheet:
                continue
            for part in sqref.split():
                c1, r1, c2, r2 = range_boundaries(part)
                for r in range(r1, r2 + 1):
                    for c in range(c1, c2 + 1):
                        out.add(f"{get_column_letter(c)}{r}")
        return out

    @staticmethod
    def col_idx(col_letter: str) -> int:
        return int(column_index_from_string(col_letter))
