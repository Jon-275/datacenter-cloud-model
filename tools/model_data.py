"""Core data catalogs and deterministic calculation engine for the Data Center & Neocloud Financial Model."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

import numpy as np

from campus_contracts import ADVANCE_WARNING, EXCESS_TOLERANCE_M, RentalCommitment, rental_commitment
from campus_valuation import ExitWindow, common_proceeds
from benchmark_finance import gpu_balance_factor, property_balance_factor
from irr_policy import annualized_irr
from contracts import ACCOUNTING, DEAL_PRESETS, PHYSICS, ContractValidationError
from model_input_rules import PHASE_CAPACITY_KEYS, validate_model_input


N_QUARTERS = PHYSICS.n_quarters
N_YEARS = PHYSICS.n_years
HOURS_PER_QTR = PHYSICS.hours_per_quarter  # 2,190.0 (8,760 / 4)


@dataclass(frozen=True)
class ChipSpec:
    sku_id: int
    code: str
    name: str
    vendor: str
    chips_per_rack: int
    rack_it_kw: float  # Steady-state nameplate IT kW per rack
    rack_peak_kw: float  # Peak busway sizing kW per rack
    hbm_gb_chip: float  # GB per chip
    hbm_bw_tbs_chip: float  # TB/s per chip
    fp8_pf_chip: float  # Dense FP8 PFLOPS per chip
    fp4_pf_chip: float  # Dense FP4/MXFP4 PFLOPS per chip (0 if unsupported natively)
    native_fp4: int  # 1 if native FP4/MXFP4, 0 if FP8 ceiling
    min_cooling_tier: int  # 1 = Standard Air OK, 3 = DLC Required
    liquid_heat_share: float  # % of rack heat rejected to liquid loop
    max_inlet_c: float  # Max coolant inlet temp (C)
    flow_lpm_rack: float  # Typical coolant flow L/min per rack
    rack_weight_kg: float  # Wet rack weight (kg)
    floor_load_knm2: float  # Structural slab load (kN/m2)
    width_mult: float  # 1.0 standard 600mm EIA, 1.25 OCP ORW 750mm
    racks_per_cdu: int  # Compute racks served per 1.8MW in-row CDU (0 if air)
    hw_bom_m_rack: float  # Hardware BOM ($M per rack)
    integ_bom_m_rack: float  # Networking, storage, optics, integration ($M per rack)
    committed_rate_hr: float  # Base 3-5yr take-or-pay $/chip-hr
    ondemand_rate_hr: float  # Market spot/on-demand $/chip-hr
    train_load_factor: float  # Average power draw / nameplate TDP in training
    infer_load_factor: float  # Average power draw / nameplate TDP in inference
    # Base tok/s/chip at 4 workload/interactivity profiles (before FP4/PD-disagg/domain multipliers):
    # [1: Chat 1K/1K @60tps, 2: Reasoning 1K/8K @75tps, 3: Agentic 8K/1K @100tps, 4: Batch @20tps]
    tps_chat: float
    tps_reasoning: float
    tps_agentic: float
    tps_batch: float
    moe_domain_factor: float  # Scale-up efficiency on 1T+ MoE models (8-GPU node penalty vs 72-GPU rack)


CHIP_CATALOG: tuple[ChipSpec, ...] = (
    ChipSpec(
        1,
        "H200_AIR",
        "NVIDIA HGX H200 (8-GPU Air)",
        "NVIDIA",
        chips_per_rack=24,
        rack_it_kw=32.0,
        rack_peak_kw=38.0,
        hbm_gb_chip=141.0,
        hbm_bw_tbs_chip=4.8,
        fp8_pf_chip=2.0,
        fp4_pf_chip=0.0,
        native_fp4=0,
        min_cooling_tier=1,
        liquid_heat_share=0.0,
        max_inlet_c=27.0,
        flow_lpm_rack=0.0,
        rack_weight_kg=880.0,
        floor_load_knm2=11.5,
        width_mult=1.0,
        racks_per_cdu=0,
        hw_bom_m_rack=0.96,
        integ_bom_m_rack=0.18,
        committed_rate_hr=2.65,
        ondemand_rate_hr=3.80,
        train_load_factor=0.88,
        infer_load_factor=0.72,
        tps_chat=1650.0,
        tps_reasoning=1150.0,
        tps_agentic=950.0,
        tps_batch=2900.0,
        moe_domain_factor=0.62,
    ),
    ChipSpec(
        2,
        "B200_MOD",
        "NVIDIA DGX/HGX B200 (8-GPU Air/DLC)",
        "NVIDIA",
        chips_per_rack=24,
        rack_it_kw=44.0,
        rack_peak_kw=52.0,
        hbm_gb_chip=180.0,
        hbm_bw_tbs_chip=8.0,
        fp8_pf_chip=4.5,
        fp4_pf_chip=9.0,
        native_fp4=1,
        min_cooling_tier=1,
        liquid_heat_share=0.0,
        max_inlet_c=30.0,
        flow_lpm_rack=0.0,
        rack_weight_kg=1050.0,
        floor_load_knm2=13.8,
        width_mult=1.0,
        racks_per_cdu=0,
        hw_bom_m_rack=1.35,
        integ_bom_m_rack=0.24,
        committed_rate_hr=3.95,
        ondemand_rate_hr=5.80,
        train_load_factor=0.90,
        infer_load_factor=0.74,
        tps_chat=3800.0,
        tps_reasoning=2700.0,
        tps_agentic=2200.0,
        tps_batch=6800.0,
        moe_domain_factor=0.68,
    ),
    ChipSpec(
        3,
        "GB200_NVL72",
        "NVIDIA GB200 NVL72 (72-GPU DLC)",
        "NVIDIA",
        chips_per_rack=72,
        rack_it_kw=126.0,
        rack_peak_kw=145.0,
        hbm_gb_chip=186.0,
        hbm_bw_tbs_chip=8.0,
        fp8_pf_chip=5.0,
        fp4_pf_chip=10.0,
        native_fp4=1,
        min_cooling_tier=3,
        liquid_heat_share=0.88,
        max_inlet_c=40.0,
        flow_lpm_rack=85.0,
        rack_weight_kg=1520.0,
        floor_load_knm2=20.5,
        width_mult=1.0,
        racks_per_cdu=8,
        hw_bom_m_rack=3.20,
        integ_bom_m_rack=0.65,
        committed_rate_hr=5.20,
        ondemand_rate_hr=10.50,
        train_load_factor=0.91,
        infer_load_factor=0.76,
        tps_chat=5800.0,
        tps_reasoning=4600.0,
        tps_agentic=3900.0,
        tps_batch=9800.0,
        moe_domain_factor=0.96,
    ),
    ChipSpec(
        4,
        "GB300_NVL72",
        "NVIDIA GB300 NVL72 (72-GPU Warm-Water DLC)",
        "NVIDIA",
        chips_per_rack=72,
        rack_it_kw=138.0,
        rack_peak_kw=155.0,
        hbm_gb_chip=288.0,
        hbm_bw_tbs_chip=8.0,
        fp8_pf_chip=5.0,
        fp4_pf_chip=15.0,
        native_fp4=1,
        min_cooling_tier=3,
        liquid_heat_share=0.90,
        max_inlet_c=45.0,
        flow_lpm_rack=115.0,
        rack_weight_kg=1590.0,
        floor_load_knm2=22.5,
        width_mult=1.0,
        racks_per_cdu=8,
        hw_bom_m_rack=4.75,
        integ_bom_m_rack=0.85,
        committed_rate_hr=5.45,
        ondemand_rate_hr=8.90,
        train_load_factor=0.89,
        infer_load_factor=0.75,
        tps_chat=5400.0,
        tps_reasoning=4600.0,
        tps_agentic=3900.0,
        tps_batch=9200.0,
        moe_domain_factor=1.00,
    ),
    ChipSpec(
        5,
        "RUBIN_NVL72",
        "NVIDIA Vera Rubin VR200 NVL72 (Fanless DLC)",
        "NVIDIA",
        chips_per_rack=72,
        rack_it_kw=210.0,
        rack_peak_kw=255.0,
        hbm_gb_chip=288.0,
        hbm_bw_tbs_chip=19.2,
        fp8_pf_chip=17.5,
        fp4_pf_chip=35.0,
        native_fp4=1,
        min_cooling_tier=3,
        liquid_heat_share=1.00,
        max_inlet_c=45.0,
        flow_lpm_rack=155.0,
        rack_weight_kg=1800.0,
        floor_load_knm2=25.0,
        width_mult=1.0,
        racks_per_cdu=6,
        hw_bom_m_rack=6.20,
        integ_bom_m_rack=1.05,
        committed_rate_hr=7.85,
        ondemand_rate_hr=12.80,
        train_load_factor=0.90,
        infer_load_factor=0.75,
        tps_chat=10500.0,
        tps_reasoning=9200.0,
        tps_agentic=7800.0,
        tps_batch=16800.0,
        moe_domain_factor=1.00,
    ),
    ChipSpec(
        6,
        "MI355X_DLC",
        "AMD Instinct MI355X (64-GPU DLC Rack)",
        "AMD",
        chips_per_rack=64,
        rack_it_kw=112.0,
        rack_peak_kw=128.0,
        hbm_gb_chip=288.0,
        hbm_bw_tbs_chip=8.0,
        fp8_pf_chip=5.0,
        fp4_pf_chip=10.1,
        native_fp4=1,
        min_cooling_tier=3,
        liquid_heat_share=0.88,
        max_inlet_c=43.0,
        flow_lpm_rack=134.0,
        rack_weight_kg=1420.0,
        floor_load_knm2=19.2,
        width_mult=1.0,
        racks_per_cdu=8,
        hw_bom_m_rack=2.65,
        integ_bom_m_rack=0.52,
        committed_rate_hr=3.90,
        ondemand_rate_hr=6.90,
        train_load_factor=0.89,
        infer_load_factor=0.74,
        tps_chat=4300.0,
        tps_reasoning=3400.0,
        tps_agentic=2750.0,
        tps_batch=7600.0,
        moe_domain_factor=0.76,
    ),
    ChipSpec(
        7,
        "HELIOS_MI455X",
        "AMD Helios MI455X (72-GPU ORW DLC)",
        "AMD",
        chips_per_rack=72,
        rack_it_kw=220.0,
        rack_peak_kw=265.0,
        hbm_gb_chip=432.0,
        hbm_bw_tbs_chip=23.3,  # Peak HBM bandwidth per MI455X, TB/s
        fp8_pf_chip=20.0,
        fp4_pf_chip=40.0,
        native_fp4=1,
        min_cooling_tier=3,
        liquid_heat_share=1.00,
        max_inlet_c=45.0,
        flow_lpm_rack=165.0,
        rack_weight_kg=1920.0,
        floor_load_knm2=24.0,
        width_mult=PHYSICS.orw_rack_width_mm / PHYSICS.standard_rack_width_mm,  # 750 / 600 = 1.25x
        racks_per_cdu=6,
        hw_bom_m_rack=5.40,
        integ_bom_m_rack=0.95,
        committed_rate_hr=7.90,
        ondemand_rate_hr=15.00,
        train_load_factor=0.90,
        infer_load_factor=0.75,
        tps_chat=14200.0,
        tps_reasoning=12800.0,
        tps_agentic=10900.0,
        tps_batch=22800.0,
        moe_domain_factor=1.00,
    ),
    ChipSpec(
        8,
        "TPU_V7_POD",
        "Google TPU v7 Ironwood (64-Chip DLC Rack Slice)",
        "Google",
        chips_per_rack=64,
        rack_it_kw=68.0,
        rack_peak_kw=78.0,
        hbm_gb_chip=192.0,
        hbm_bw_tbs_chip=7.37,
        fp8_pf_chip=4.61,
        fp4_pf_chip=0.0,
        native_fp4=0,
        min_cooling_tier=3,
        liquid_heat_share=0.92,
        max_inlet_c=40.0,
        flow_lpm_rack=65.0,
        rack_weight_kg=1280.0,
        floor_load_knm2=17.5,
        width_mult=1.0,
        racks_per_cdu=10,
        hw_bom_m_rack=1.55,
        integ_bom_m_rack=0.32,
        committed_rate_hr=2.45,
        ondemand_rate_hr=4.20,
        train_load_factor=0.88,
        infer_load_factor=0.72,
        tps_chat=4600.0,
        tps_reasoning=3750.0,
        tps_agentic=3300.0,
        tps_batch=8200.0,
        moe_domain_factor=0.95,
    ),
    ChipSpec(
        9,
        "TRN3_ULTRA",
        "AWS Trainium3 UltraServer (64-Chip Air/DLC)",
        "AWS",
        chips_per_rack=64,
        rack_it_kw=66.0,
        rack_peak_kw=75.0,
        hbm_gb_chip=144.0,
        hbm_bw_tbs_chip=4.9,
        fp8_pf_chip=2.52,
        fp4_pf_chip=0.0,
        native_fp4=0,
        min_cooling_tier=1,
        liquid_heat_share=0.0,
        max_inlet_c=32.0,
        flow_lpm_rack=0.0,
        rack_weight_kg=1150.0,
        floor_load_knm2=15.2,
        width_mult=1.0,
        racks_per_cdu=0,
        hw_bom_m_rack=1.28,
        integ_bom_m_rack=0.27,
        committed_rate_hr=2.05,
        ondemand_rate_hr=3.50,
        train_load_factor=0.87,
        infer_load_factor=0.71,
        tps_chat=3100.0,
        tps_reasoning=2350.0,
        tps_agentic=1950.0,
        tps_batch=5400.0,
        moe_domain_factor=0.88,
    ),
)


@dataclass(frozen=True)
class CoolingTierSpec:
    tier_id: int
    code: str
    name: str
    base_pue: float
    mep_capex_mult: float  # Multiplier on base electrical+mechanical $/MW
    cdu_piping_m_per_mw: float  # Incremental liquid loop & CDU CapEx ($M/MW IT)
    sidecar_slot_penalty: float  # Extra rack-space multiplier from L2A sidecars
    max_rack_kw_native: float  # Max rack kW supported without retrofit penalty
    slab_rating_kg: float  # Base floor structural rating (kg/rack)
    whitespace_sqft_rack: float  # White-space SqFt per rack equivalent incl. aisles
    mep_area_ratio: float  # Additional MEP/support SqFt per White-Space SqFt
    slab_rating_knm2: float  # Distributed structural slab rating (kN/m2)


COOLING_TIERS: tuple[CoolingTierSpec, ...] = (
    CoolingTierSpec(
        1,
        "TIER_A_AIR",
        "Tier A: Standard Air-Cooled Hall (<=50 kW/rack)",
        1.38,
        1.00,
        0.00,
        0.00,
        50.0,
        1100.0,
        38.0,
        1.15,
        12.0,
    ),
    CoolingTierSpec(
        2,
        "TIER_B_L2A",
        "Tier B: Air Hall + L2A Sidecar Retrofit (<=145 kW)",
        1.33,
        1.03,
        0.38,
        0.35,
        145.0,
        1600.0,
        42.0,
        1.25,
        18.0,
    ),
    CoolingTierSpec(
        3,
        "TIER_C_DLC",
        "Tier C: Chiller-Backed Direct Liquid Cooling",
        1.20,
        1.08,
        0.65,
        0.00,
        260.0,
        2000.0,
        34.0,
        1.40,
        24.0,
    ),
    CoolingTierSpec(
        4,
        "TIER_D_W45",
        "Tier D: Warm-Water Chillerless DLC (ASHRAE W45)",
        1.14,
        1.09,
        0.72,
        0.00,
        300.0,
        2100.0,
        34.0,
        1.45,
        26.0,
    ),
)


@dataclass(frozen=True)
class ScenarioSpec:
    scen_id: int
    name: str
    price_mult: float  # Multiplier on $/GPU-hr, $/kW-mo, and $/1M tokens
    spot_util_delta: float  # Additive delta on spot/inference utilization
    capex_mult: float  # Multiplier on facility & hardware CapEx
    delay_quarters: int  # RFS schedule slip in quarters (0, 1, 2...)
    power_price_mult: float  # Multiplier on $/MWh electricity tariff
    debt_spread_delta_bps: float  # Additive bps on debt spreads
    post_contract_retain_delta: float  # Additive delta on Year 6+ secondary rate retention


SCENARIOS: tuple[ScenarioSpec, ...] = (
    ScenarioSpec(1, "Base Case", 1.00, 0.00, 1.00, 0, 1.00, 0.0, 0.00),
    ScenarioSpec(2, "Upside Case", 1.10, 0.06, 0.95, 0, 0.95, -50.0, 0.08),
    ScenarioSpec(3, "Downside Case", 0.85, -0.10, 1.05, 0, 1.10, 150.0, -0.12),
    ScenarioSpec(4, "6-Mo Energization Delay", 1.00, -0.03, 1.08, 2, 1.05, 75.0, 0.00),
)


DEFAULT_INPUTS: dict[str, Any] = {
    # Active Selectors
    "active_deal_id": 1,  # 1..5 Reference Deal Preset
    "operating_mode": 1,  # 1=Self-Build Neocloud, 2=Leased-Colo Neocloud, 3=Full-Stack Token Factory, 4=Pure PropCo Landlord
    "primary_chip_id": 4,  # 4=NVIDIA GB300 NVL72
    "refresh_chip_id": 5,  # 5=NVIDIA Vera Rubin NVL72 (Year 6 refresh)
    "cooling_tier_id": 4,  # 4=Warm-Water Chillerless DLC (ASHRAE W45)
    "scenario_id": 1,  # 1=Base Case
    "gpu_useful_life_yrs": 5,  # 4, 5, or 6 years (Nebius=4, Lambda=5, CoreWeave=6)
    "workload_profile_id": 2,  # 1=Chat 60tps, 2=Reasoning 75tps, 3=Agentic 100tps, 4=Batch 20tps
    "use_fp4_precision": 1,  # 1=Enable native FP4/MXFP4 where supported, 0=FP8 only
    "enable_yr6_refresh": 1,  # 1=Refresh Gen-1 fleet after 20 quarters, 0=Run-off/secondary only
    # Modular Data Center Count & Variable Critical IT Capacity per Data Center (1-indexed out of 40)
    "campus_dc_count": 1,  # 1..N identical/modular data centers scaled across the campus
    "phase1_mw": 25.0,
    "phase1_rfs_q": 3,  # Q3 Year 1
    "phase2_mw": 35.0,
    "phase2_rfs_q": 5,  # Q1 Year 2
    "phase3_mw": 40.0,
    "phase3_rfs_q": 8,  # Q4 Year 2
    # Facility Development (PropCo) Assumptions ($M per Critical IT MW)
    "land_interconnect_m_mw": 0.85,
    "core_shell_m_mw": 1.65,
    "base_mep_m_mw": 8.40,  # Scaled by cooling tier mep_capex_mult + cdu_piping_m_per_mw
    "build_quarters": 4,  # 4 quarters of even spend through RFS
    "sales_tax_rate": 0.065,
    "dc_tax_exemption_pct": 0.85,  # 85% sales tax exemption on qualified DC/IT equipment
    "shell_life_yrs": 30,
    "mep_life_yrs": 15,
    "maint_capex_pct_rev": 0.012,
    # PropCo Commercial Lease Terms (Mode 4, and Market Benchmark)
    "propco_lease_kw_mo": 152.0,  # $/kW-month base NNN rent (~$1.82M/MW/yr, APLD/CRWV benchmark)
    "propco_annual_escalator": 0.03,
    "propco_nnn_passthrough": 1.00,
    "cross_connect_rack_mo": 300.0,
    # Compute Fleet & Neocloud Commercial Assumptions
    "compute_it_share": 0.88,  # 88% Critical IT to compute racks, 12% spine/storage/mgmt
    "rma_spare_buffer": 0.03,  # 3% installed chips held as hot spares/RMA buffer
    "commit_rate_override_hr": 0.0,  # 0.0 = auto-pull from Chip Catalog; >0 = deal-desk $/chip-hr override
    "committed_share": 0.85,  # 85% capacity on take-or-pay RPO, 15% spot/on-demand
    "contract_term_qtrs": 20,  # 5-year (20-quarter) committed contract duration
    "customer_prepay_pct": 0.20,  # 20% upfront customer prepayment of committed IT CapEx
    "spot_base_util": 0.68,  # Utilization on the 15% on-demand/spot pool
    "secondary_rate_retain": 0.50,  # Rate retention if running unrefreshed post-contract
    "hw_vendor_deposit_pct": 0.20,  # 20% deposit 2 quarters before RFS
    "unpaid_capex_ap_pct": 0.20,  # 20% of IT CapEx settled 1 quarter after RFS
    "colo_rent_kw_mo": 165.0,  # Paid by OpCo in Mode 2 (Leased Turnkey Colo)
    "colo_lease_term_qtrs": 40,  # 10-year lease term for ASC 842 ROU valuation
    "asc842_discount_rate": 0.072,
    # Token Factory / Managed Inference Layer (Mode 3 & Unit Economics)
    "input_price_m_tok": 0.45,  # $/1M uncached input tokens
    "cached_input_disc": 0.20,  # Cached input billed at 20% of uncached input price
    "output_price_m_tok": 4.20,  # $/1M output tokens
    "output_token_share": 0.08,  # 8% output decode tokens, 92% input tokens (agentic/coding mix)
    "prompt_cache_hit_rate": 0.78,  # 78% of input tokens hit KV prefix cache
    "fp4_throughput_mult": 1.35,  # Throughput boost when native FP4 is enabled
    "pd_disagg_mult": 1.15,  # Prefill/decode disaggregation + MTP software multiplier
    "inference_fleet_util": 0.48,  # 24/7 blended diurnal serving utilization (latency-capped)
    # Power & Operating Expense Assumptions
    "grid_power_mwh": 62.0,  # $/MWh utility tariff ($0.062/kWh)
    "btm_gas_share": 0.20,  # 20% Behind-the-Meter gas generation bridge
    "btm_power_mwh": 78.0,  # $/MWh BTM gas power cost
    "power_annual_esc": 0.025,
    "water_chem_mwh": 1.80,  # $/MWh water & dielectric/glycol loop treatment
    "dc_ops_staff_mw_yr": 0.095,  # $M/MW/yr site technicians & physical security
    "rma_maint_pct_it": 0.022,  # Annual hardware maintenance % of active gross IT BOM
    "prop_tax_ins_mw_yr": 0.075,  # $M/MW/yr property tax & insurance (PropCo / Self-build)
    "sre_infra_pct_rev": 0.055,  # Platform SRE & orchestration opex % of revenue
    "rd_base_qtr_m": 4.50,  # $M/qtr R&D base (0 in Pure PropCo Mode 4)
    "rd_pct_rev": 0.055,
    "sga_base_qtr_m": 4.50,  # $M/qtr SG&A base ($1.5M in Deal 4 Pure PropCo preset)
    "sga_pct_rev": 0.050,
    "ar_days": 35.0,
    "ap_days": 35.0,
    # Financing, Lender Covenants & Valuation Assumptions
    "base_sofr": 0.041,  # 4.10% base SOFR
    "propco_max_ltc": 0.65,  # 65% Loan-to-Cost on Facility build
    "propco_spread_bps": 250.0,  # SOFR + 250 bps
    "propco_amort_qtrs": 80,  # 20-year straight-line principal amortization post-RFS
    "propco_min_dscr_cov": 1.25,
    "propco_min_debt_yield": 0.095,
    "propco_underwriting_basis": 1,
    "propco_underwriting_rent_kw_mo": 0.0,
    "propco_underwriting_owner_cost_m_mw_yr": 0.0,
    "propco_underwriting_reserve_m_mw_yr": 0.0,
    "enable_pref_equity": 1,  # 1=Include Macquarie-style Preferred tranche on PropCo build
    "pref_share_of_fac": 0.10,  # 10% of Facility CapEx funded by Perpetual Preferred
    "pref_pik_div_rate": 0.1275,  # 12.75% annual dividend, cash after the last active phase is ready
    "pref_moic_floor": 1.80,  # 1.80x liquidation floor at exit
    "ddtl_advance_rate": 0.65,  # 65% advance on net unprepaid IT CapEx (backed by RPO)
    "ddtl_spread_bps": 275.0,  # SOFR + 275 bps (IG-backed DDTL 4.0 benchmark)
    "ddtl_amort_qtrs": 16,  # 4-year amortization inside 5-year customer contract
    "debt_upfront_fee_pct": 0.015,  # 1.50% capitalized debt issuance fee
    "fee_amort_qtrs": 20,
    "corp_tax_rate": 0.21,
    "year1_bonus_depr_pct": 0.60,  # Planning rate for eligible original equipment
    "original_gpu_bonus_eligible_share": 1.0,
    "refresh_bonus_depr_pct": 0.60,
    "refresh_gpu_bonus_eligible_share": 1.0,
    "min_cash_buffer_m": 25.0,  # $25M minimum cash floor
    "cash_sweep_threshold_m": 75.0,  # $75M excess cash sweep threshold
    "common_dist_sweep_pct": 0.75,  # Distribute 75% of excess cash above threshold post-ramp
    "wacc": 0.095,  # 9.5% WACC for Unlevered NPV
    "cost_of_equity": 0.145,  # 14.5% Cost of Equity for Levered NPV
    "exit_cap_rate": 0.065,  # 6.50% Exit Cap Rate (PropCo Mode 4)
    "exit_ebitda_mult": 4.5,  # 4.5x Terminal Hardware-Cycle EBITDA (Modes 1-3)
    "terminal_method": 1,  # 1=Multiple/CapRate by Mode, 2=Asset Salvage/Run-off
    "hw_salvage_pct": 0.10,  # 10% hardware residual salvage value
    "exit_renew_expiring_host_lease": 0,
    "exit_host_renewal_cost_m": 0.0,
    "exit_gpu_replacement_cost_m": 0.0,
    "exit_closure_cost_m": 0.0,
    # Pre-NTP Permitting, Utility Interconnection Queue Security & Slot Prerequisites (Appendix Tab 9)
    "prentp_regime_id": 1,  # 1=FERC 2023 Cluster, 2=PJM M14H/GS-5, 3=ERCOT Batch Zero/SB6, 4=Industrial Brownfield, 5=Hydro Basin
    "zoning_water_lead_qtrs": 2,  # Pre-NTP site control, stormwater & closed-loop entitlement quarters
    "queue_study_lead_qtrs": 5,  # ISO/RTO cluster/batch + facilities study quarters prior to NTP
    "mpt_lead_qtrs": 8,  # HV Main Power Transformer (115-500 kV) lead time quarters (104 wks)
    "air_permit_pathway": 1,  # Generator planning case: 1=Tier 4 SCR, 2=Tier 2 diesel, 3=grid/fuel cell
    "backup_gen_share_mw": 1.00,  # Standby diesel / BTM engine sizing as multiple of Critical IT MW
    "backup_gen_test_hrs_yr": 50.0,  # Annual testing, maintenance & outage runtime hours (NSPS Subpart IIII)
    "queue_study_crd_m_mw": 0.045,  # ISO/RTO study + initial Commercial Readiness Deposit ($M/MW)
    "substation_upgrade_sec_m_mw": 0.260,  # Assigned "but-for" substation & network upgrade security ($M/MW)
    "utility_lease_sec_m_mw": 0.175,  # Retail large-load ESA minimum-demand / colo lease collateral ($M/MW)
    "lc_surety_sub_share": 0.65,  # Share of utility/lease security posted via Standby L/C or Surety Bond vs Cash Escrow
    "lc_annual_fee_bps": 175.0,  # Annual commitment / fronting fee on Standby L/Cs & Surety Bonds (bps)
    "collateral_release_qtrs": 16,  # Quarters after the last active phase is ready until collateral releases
    "mpt_slot_deposit_pct": 0.15,  # HV transformer & switchgear slot reservation deposit (% of phase MEP CapEx)
    "prentp_devex_m_mw": 0.080,  # Pre-NTP site pursuit, engineering & permitting DevEx ($M/MW, ASC 970-360)
    "prentp_pursuit_exp_share": 0.25,  # Share of Pre-NTP DevEx expensed at Q1 (early pursuit) vs capitalized
    "esa_dev_rights_m_mw": 0.120,  # Acquired ESA / electricity connection development rights intangible ($M/MW, ASC 805-50)
    "esa_amort_yrs": 20,  # Straight-line amortization life (years) for ESA & capitalized Pre-NTP rights from RFS
    "brownfield_aro_m_mw": 0.00,  # Brownfield environmental / asbestos remediation ARO ($M/MW, ASC 410-20)
    "aro_discount_rate": 0.068,  # Credit-adjusted risk-free rate for ASC 410-20 ARO accretion
}


def get_chip(sku_id: int | float) -> ChipSpec:
    """Look up a chip after checking the workbook SKU selector domain."""
    selector = int(validate_model_input("primary_chip_id", sku_id, label="primary/refresh_chip_id"))
    return CHIP_CATALOG[selector - 1]


def get_cooling(tier_id: int | float) -> CoolingTierSpec:
    """Look up a cooling tier after checking its workbook selector domain."""
    selector = int(validate_model_input("cooling_tier_id", tier_id))
    return COOLING_TIERS[selector - 1]


def get_scenario(scen_id: int | float) -> ScenarioSpec:
    """Look up a scenario after checking its workbook selector domain."""
    selector = int(validate_model_input("scenario_id", scen_id))
    return SCENARIOS[selector - 1]


def resolve_inputs(
    overrides: dict[str, Any] | None = None, deal_id: int | float | None = None
) -> dict[str, int | float]:
    """Merge defaults, an optional reference deal, and validated model overrides."""
    supplied = overrides or {}
    selected_in_overrides = (
        int(validate_model_input("active_deal_id", supplied["active_deal_id"]))
        if "active_deal_id" in supplied
        else None
    )
    selected = (
        int(validate_model_input("active_deal_id", deal_id, label="deal_id"))
        if deal_id is not None
        else selected_in_overrides
    )
    inp = dict(DEFAULT_INPUTS)
    if selected is not None:
        inp.update(DEAL_PRESETS[selected - 1].overrides)
    inp.update(supplied)
    if selected is not None:
        inp["active_deal_id"] = selected
    validated = {key: validate_model_input(key, value) for key, value in inp.items()}
    if not any(validated[key] > 0 for key in PHASE_CAPACITY_KEYS):
        raise ContractValidationError(
            "Set positive capacity on at least one phase (phase1_mw, phase2_mw, or phase3_mw)."
        )
    return validated


def effective_tps(chip: ChipSpec, workload_id: int, use_fp4: int, pd_mult: float, fp4_mult: float) -> float:
    base = (chip.tps_chat, chip.tps_reasoning, chip.tps_agentic, chip.tps_batch)[workload_id - 1]
    prec_boost = fp4_mult if (use_fp4 == 1 and chip.native_fp4 == 1) else 1.0
    domain = (
        chip.moe_domain_factor
        if workload_id in (2, 3)
        else (PHYSICS.non_moe_domain_floor + PHYSICS.non_moe_domain_slope * chip.moe_domain_factor)
    )
    return base * prec_boost * pd_mult * domain


def resolve_pue(chip: ChipSpec, cool: CoolingTierSpec) -> tuple[float, int, int]:
    """Return (eff_pue, needs_retrofit, w45_trim_flag) matching exact workbook thermodynamics."""
    needs_ret = 1 if chip.rack_it_kw > cool.max_rack_kw_native else 0
    w45_trim = (
        1 if (cool.tier_id == 4 and chip.liquid_heat_share > 0.0 and chip.max_inlet_c < PHYSICS.w45_min_inlet_c) else 0
    )
    if chip.liquid_heat_share == 0.0:
        if cool.tier_id <= 2:
            pue = 1.38 - (PHYSICS.tier1_retrofit_pue_credit if (needs_ret and cool.tier_id == 1) else 0.0)
        else:
            pue = 1.34
    else:
        pue = (
            cool.base_pue
            - (PHYSICS.tier1_retrofit_pue_credit if (needs_ret and cool.tier_id == 1) else 0.0)
            + (PHYSICS.w45_trim_chiller_pue_penalty if w45_trim else 0.0)
        )
    return pue, needs_ret, w45_trim


def cdu_count_for_racks(racks: float | np.ndarray, chip: ChipSpec, cool: CoolingTierSpec) -> float | np.ndarray:
    """Size catalog or sidecar CDUs and floor the Tier 1 fallback rack allowance."""
    needs_ret = chip.rack_it_kw > cool.max_rack_kw_native
    if cool.tier_id >= 3 or (cool.tier_id == 1 and needs_ret):
        if chip.racks_per_cdu > 0:
            return np.ceil(racks / chip.racks_per_cdu - 1e-12)
        if cool.tier_id == 1 and needs_ret:
            racks_per_unit = math.floor(PHYSICS.retrofit_cdu_rating_kw / chip.rack_it_kw)
            if racks_per_unit > 0:
                return np.ceil(racks / racks_per_unit)
        return np.zeros_like(racks) if isinstance(racks, np.ndarray) else 0.0
    if cool.tier_id == 2 and chip.racks_per_cdu > 0:
        return np.ceil(racks * PHYSICS.tier_b_sidecar_per_rack - 1e-12)
    return np.zeros_like(racks) if isinstance(racks, np.ndarray) else 0.0


def annual_cash_tax_schedule(taxable_earnings: np.ndarray, tax_rate: float) -> tuple[np.ndarray, np.ndarray]:
    """Roll post-2017 losses at year-end and true up provisional cash payments in Q4."""
    if len(taxable_earnings) % 4:
        raise ValueError("The tax schedule requires complete four-quarter fiscal years")
    loss_carryforward = np.zeros(len(taxable_earnings))
    cash_taxes = np.zeros(len(taxable_earnings))
    opening_nol = 0.0
    for first in range(0, len(taxable_earnings), 4):
        year_to_date = 0.0
        installments = 0.0
        for q in range(first, first + 4):
            year_to_date += float(taxable_earnings[q])
            taxable_profit = max(0.0, year_to_date)
            used_nol = min(opening_nol, ACCOUNTING.irc172_nol_offset_cap * taxable_profit)
            payment = (taxable_profit - used_nol) * tax_rate - installments
            if q == first + 3:
                opening_nol += max(0.0, -year_to_date) - used_nol
            else:
                payment = max(0.0, payment)
            cash_taxes[q] = payment
            installments += payment
            loss_carryforward[q] = opening_nol
    return loss_carryforward, cash_taxes


def run_model(
    overrides: dict[str, Any] | None = None,
    deal_id: int | float | None = None,
    *,
    exit_quarter: int = 40,
    exit_multiple: float | None = None,
    jv_fee_pct: float = 0.0,
) -> dict[str, Any]:
    """Run full 40-quarter deterministic simulation matching the exact Excel formulas."""
    inp = resolve_inputs(overrides, deal_id=deal_id)

    window = ExitWindow(exit_quarter, inp["exit_ebitda_mult"] if exit_multiple is None else exit_multiple)
    if not 0 <= jv_fee_pct <= 1:
        raise ValueError("JV fee must be a share of revenue between zero and one.")
    mode = int(inp["operating_mode"])

    has_propco = 1 if mode in (1, 3, 4) else 0
    has_opco = 1 if mode in (1, 2, 3) else 0
    is_leased_colo = 1 if mode == 2 else 0
    is_token_mode = 1 if mode == 3 else 0
    is_pure_propco = 1 if mode == 4 else 0

    chip1 = get_chip(inp["primary_chip_id"])
    chip2 = get_chip(inp["refresh_chip_id"])
    cool = get_cooling(inp["cooling_tier_id"])
    scen = get_scenario(inp["scenario_id"])

    gpu_life_q = max(1, int(inp["gpu_useful_life_yrs"]) * 4)
    shell_life_q = max(1, int(inp["shell_life_yrs"]) * 4)
    mep_life_q = max(1, int(inp["mep_life_yrs"]) * 4)
    contract_q = max(1, int(inp["contract_term_qtrs"]))
    build_q = max(1, int(inp["build_quarters"]))
    refresh_on = 1 if (has_opco and int(inp["enable_yr6_refresh"]) == 1) else 0

    # Thermodynamic PUE, auto-retrofit, and dual kg + kN/m2 slab checks
    eff_pue, needs_retrofit_g1, w45_trim_flag = resolve_pue(chip1, cool)
    eff_pue_g2, needs_retrofit_g2, w45_trim_flag_g2 = resolve_pue(chip2, cool)
    retrofit_capex_mw = (
        PHYSICS.retrofit_capex_tier1_m_mw
        if (needs_retrofit_g1 and cool.tier_id == 1)
        else (PHYSICS.retrofit_capex_other_m_mw if needs_retrofit_g1 else 0.0)
    )
    g1_slab_over = (chip1.rack_weight_kg > cool.slab_rating_kg) or (chip1.floor_load_knm2 > cool.slab_rating_knm2)
    g2_slab_over = bool(
        refresh_on and ((chip2.rack_weight_kg > cool.slab_rating_kg) or (chip2.floor_load_knm2 > cool.slab_rating_knm2))
    )
    slab_upgrade_mw = PHYSICS.slab_upgrade_capex_m_mw if (has_propco and (g1_slab_over or g2_slab_over)) else 0.0
    g1_slab_mw = PHYSICS.slab_upgrade_capex_m_mw if (has_propco and g1_slab_over) else 0.0
    g2_only_slab_mw = (
        PHYSICS.slab_upgrade_capex_m_mw if (has_propco and refresh_on and g2_slab_over and not g1_slab_over) else 0.0
    )

    eff_sales_tax_mult = 1.0 + inp["sales_tax_rate"] * (1.0 - inp["dc_tax_exemption_pct"])
    g2_only_retrofit_mw = (
        (
            (PHYSICS.retrofit_capex_tier1_m_mw if cool.tier_id == 1 else PHYSICS.retrofit_capex_other_m_mw)
            * scen.capex_mult
            * eff_sales_tax_mult
        )
        if (has_propco and refresh_on and needs_retrofit_g2 and not needs_retrofit_g1)
        else 0.0
    )

    # Initial Facility $/MW build cost (before IDC; strictly causal to Gen-1)
    land_mw = inp["land_interconnect_m_mw"] * scen.capex_mult
    shell_mw = inp["core_shell_m_mw"] * scen.capex_mult + g1_slab_mw
    mep_mw = (
        (inp["base_mep_m_mw"] * cool.mep_capex_mult + cool.cdu_piping_m_per_mw + retrofit_capex_mw)
        * scen.capex_mult
        * eff_sales_tax_mult
    )
    total_fac_mw = land_mw + shell_mw + mep_mw

    # Phase RFS quarters shifted by scenario delay, scaled across 1..N modular data centers
    dc_count = float(inp["campus_dc_count"])
    rfs_qs = [
        int(inp["phase1_rfs_q"]) + scen.delay_quarters,
        int(inp["phase2_rfs_q"]) + scen.delay_quarters,
        int(inp["phase3_rfs_q"]) + scen.delay_quarters,
    ]
    phase_mws = [
        dc_count * float(inp["phase1_mw"]),
        dc_count * float(inp["phase2_mw"]),
        dc_count * float(inp["phase3_mw"]),
    ]
    last_rfs_q = max((quarter for mw, quarter in zip(phase_mws, rfs_qs, strict=True) if mw > 0), default=0)
    total_campus_mw = sum(phase_mws)
    refresh_rfs_qs = [rq + contract_q for rq in rfs_qs]

    # Compute racks & BOM per Critical IT MW for Gen 1 and Gen 2
    compute_kw_per_mw = 1000.0 * inp["compute_it_share"]
    racks_per_mw_g1 = compute_kw_per_mw / chip1.rack_it_kw
    racks_per_mw_g2 = compute_kw_per_mw / chip2.rack_it_kw
    it_capex_per_mw_g1 = (
        racks_per_mw_g1 * (chip1.hw_bom_m_rack + chip1.integ_bom_m_rack) * scen.capex_mult * eff_sales_tax_mult
    )
    repower_mep_mw = (
        (
            max(0.0, (chip2.rack_it_kw - chip1.rack_it_kw) / 100.0) * PHYSICS.repower_mep_m_per_100kw * scen.capex_mult
            + g2_only_slab_mw
            + g2_only_retrofit_mw
        )
        if refresh_on
        else 0.0
    )
    it_capex_per_mw_g2 = (
        racks_per_mw_g2 * (chip2.hw_bom_m_rack + chip2.integ_bom_m_rack) * scen.capex_mult * eff_sales_tax_mult
    )

    # Effective committed rates ($/chip-hr, including scenario price multiplier and deal-desk override)
    override_rate = float(inp.get("commit_rate_override_hr", 0.0))
    eff_g1_commit_rate_hr = (override_rate if override_rate > 0.0 else chip1.committed_rate_hr) * scen.price_mult
    eff_g2_commit_rate_hr = (override_rate if override_rate > 0.0 else chip2.committed_rate_hr) * scen.price_mult

    tps_g1 = effective_tps(
        chip1,
        int(inp["workload_profile_id"]),
        int(inp["use_fp4_precision"]),
        inp["pd_disagg_mult"],
        inp["fp4_throughput_mult"],
    )
    tps_g2 = effective_tps(
        chip2,
        int(inp["workload_profile_id"]),
        int(inp["use_fp4_precision"]),
        inp["pd_disagg_mult"],
        inp["fp4_throughput_mult"],
    )

    # Blended $/1M token price
    eff_in_price = inp["input_price_m_tok"] * (
        (1.0 - inp["prompt_cache_hit_rate"]) + inp["prompt_cache_hit_rate"] * inp["cached_input_disc"]
    )
    blended_tok_price = (
        (1.0 - inp["output_token_share"]) * eff_in_price + inp["output_token_share"] * inp["output_price_m_tok"]
    ) * scen.price_mult

    blended_base_mwh = (
        (1.0 - inp["btm_gas_share"]) * inp["grid_power_mwh"] + inp["btm_gas_share"] * inp["btm_power_mwh"]
    ) * scen.power_price_mult

    spot_util_scalar = (
        float(np.clip(inp["spot_base_util"] + scen.spot_util_delta, 0, 0.98)) if inp["spot_base_util"] else 0.0
    )
    infer_util_scalar = (
        float(np.clip(inp["inference_fleet_util"] + scen.spot_util_delta, 0, 0.90))
        if inp["inference_fleet_util"]
        else 0.0
    )
    lf_g1 = (
        chip1.infer_load_factor
        if is_token_mode
        else (
            PHYSICS.baremetal_train_lf_weight * chip1.train_load_factor
            + PHYSICS.baremetal_infer_lf_weight * chip1.infer_load_factor
        )
    )
    lf_g2 = (
        chip2.infer_load_factor
        if is_token_mode
        else (
            PHYSICS.baremetal_train_lf_weight * chip2.train_load_factor
            + PHYSICS.baremetal_infer_lf_weight * chip2.infer_load_factor
        )
    )

    # Debt rates & Non-Circular 4-Constraint PropCo Facility LTC Sizing (EC-05)
    propco_rate_q = (inp["base_sofr"] + (inp["propco_spread_bps"] + scen.debt_spread_delta_bps) / 10000.0) / 4.0
    ddtl_rate_q = (inp["base_sofr"] + (inp["ddtl_spread_bps"] + scen.debt_spread_delta_bps) / 10000.0) / 4.0
    pref_rate_q = inp["pref_pik_div_rate"] / 4.0

    # Contract-backed principal starts one quarter after draw. Token-factory
    # hardware financing retains its separately modeled term.
    ddtl_pay_qtrs = contract_q if is_token_mode else contract_q - 1
    eff_ddtl_amort_q = min(max(1, int(inp["ddtl_amort_qtrs"])), ddtl_pay_qtrs) if has_opco else 0
    eff_ddtl_advance_rate = inp["ddtl_advance_rate"] if eff_ddtl_amort_q > 0 else 0.0

    eff_pref_share = inp["pref_share_of_fac"] if (has_propco and int(inp["enable_pref_equity"]) == 1) else 0.0
    if has_propco:
        eff_campus_mw = max(1.0, total_campus_mw)
        if is_pure_propco:
            base_rent_mw_yr = (
                1000.0 * inp["propco_lease_kw_mo"] * scen.price_mult * 12.0
                + racks_per_mw_g1 * inp["cross_connect_rack_mo"] * 12.0
            ) / 1e6
            pwr_mw_yr = (
                0.95
                * PHYSICS.propco_default_thermal_lf
                * eff_pue
                * PHYSICS.hours_per_year
                * (blended_base_mwh + inp["water_chem_mwh"])
                / 1e6
            )
            net_util_leak_mw = pwr_mw_yr * (inp["propco_nnn_passthrough"] - 1.0)
            stab_ebitda_mw = (
                base_rent_mw_yr * (1.0 - inp["sga_pct_rev"])
                + net_util_leak_mw
                - inp["dc_ops_staff_mw_yr"]
                - inp["prop_tax_ins_mw_yr"]
                - (4.0 * inp["sga_base_qtr_m"] / eff_campus_mw)
            )
            stab_cfads_mw = stab_ebitda_mw - base_rent_mw_yr * inp["maint_capex_pct_rev"]
            ddtl_init_mw = 0.0
            ddtl_ann_ds_mw = 0.0
        else:
            chips_mw_g1 = racks_per_mw_g1 * chip1.chips_per_rack * (1.0 - inp["rma_spare_buffer"])
            if is_token_mode:
                rev_mw_yr = (
                    chips_mw_g1
                    * tps_g1
                    * infer_util_scalar
                    * PHYSICS.hours_per_year
                    * 3600.0
                    / 1e6
                    * blended_tok_price
                    / 1e6
                )
                u_mw = infer_util_scalar
            else:
                rev_mw_yr = (
                    chips_mw_g1
                    * PHYSICS.hours_per_year
                    * (
                        inp["committed_share"] * eff_g1_commit_rate_hr
                        + (1.0 - inp["committed_share"]) * spot_util_scalar * chip1.ondemand_rate_hr * scen.price_mult
                    )
                    / 1e6
                )
                u_mw = min(0.98, inp["committed_share"] + (1.0 - inp["committed_share"]) * spot_util_scalar)
            metered_load = max(u_mw * lf_g1, PHYSICS.powered_idle_it_load_ratio)
            pwr_mw_yr = (
                metered_load * eff_pue * PHYSICS.hours_per_year * (blended_base_mwh + inp["water_chem_mwh"]) / 1e6
            )
            site_opex_mw = (
                pwr_mw_yr
                + inp["dc_ops_staff_mw_yr"]
                + it_capex_per_mw_g1 * inp["rma_maint_pct_it"]
                + inp["prop_tax_ins_mw_yr"]
            )
            corp_opex_mw = rev_mw_yr * (inp["sre_infra_pct_rev"] + inp["rd_pct_rev"] + inp["sga_pct_rev"]) + (
                4.0 * (inp["rd_base_qtr_m"] + inp["sga_base_qtr_m"]) / eff_campus_mw
            )
            stab_ebitda_mw = rev_mw_yr - site_opex_mw - corp_opex_mw
            stab_cfads_mw = stab_ebitda_mw - rev_mw_yr * inp["maint_capex_pct_rev"]
            unprep_frac = 1.0 - (0.0 if is_token_mode else inp["committed_share"] * inp["customer_prepay_pct"])
            ddtl_init_mw = it_capex_per_mw_g1 * unprep_frac * eff_ddtl_advance_rate
            ddtl_ann_ds_mw = (
                ddtl_init_mw * (4.0 * ddtl_rate_q + 4.0 / eff_ddtl_amort_q) if eff_ddtl_amort_q > 0 else 0.0
            )

        if inp["propco_underwriting_basis"] == 2:
            stab_ebitda_mw = (
                inp["propco_underwriting_rent_kw_mo"] * 0.012 - inp["propco_underwriting_owner_cost_m_mw_yr"]
            )
            stab_cfads_mw = stab_ebitda_mw - inp["propco_underwriting_reserve_m_mw_yr"]
            ddtl_init_mw = 0.0
            ddtl_ann_ds_mw = 0.0

        dy_ltc_cap = max(
            0.0,
            (stab_ebitda_mw / max(0.001, inp["propco_min_debt_yield"]) - ddtl_init_mw) / max(0.001, total_fac_mw),
        )
        prop_ann_const = 4.0 * propco_rate_q + 4.0 / max(1, int(inp["propco_amort_qtrs"]))
        dscr_ltc_cap = max(
            0.0,
            ((stab_cfads_mw / max(0.1, inp["propco_min_dscr_cov"])) - ddtl_ann_ds_mw)
            / max(0.001, prop_ann_const * total_fac_mw),
        )
        eff_propco_ltc = max(
            0.0,
            min(
                float(inp["propco_max_ltc"]),
                1.0 - eff_pref_share - ACCOUNTING.min_common_equity_cushion,
                dy_ltc_cap,
                dscr_ltc_cap,
            ),
        )
    else:
        eff_propco_ltc = 0.0

    # Arrays (length 40, index 0..39 for Q1..Q40)
    def z() -> np.ndarray:
        return np.zeros(N_QUARTERS, dtype=float)

    active_it_mw = z()
    g1_active_mw = z()
    g2_active_mw = z()
    g1_in_contract_mw = z()
    g1_post_contract_mw = z()
    g2_in_contract_mw = z()

    fac_land_shell_add = z()
    fac_mep_add = z()
    mpt_dep_paid = z()
    mpt_dep_applied = z()
    it_g1_gaap_add = z()
    it_g2_gaap_add = z()
    hw_deposit_paid = z()
    hw_deposit_applied = z()
    contracts: list[RentalCommitment] = []
    new_rpo_bookings = z()
    prepay_cash_in = z()
    prepay_rev_amort = z()
    new_rou_add = z()
    colo_rent_exp = z()
    colo_cash_rent = z()
    uncomm_leases = z()

    # Pre-NTP emissions screen and critical-path planning assumptions
    air_pathway = int(inp["air_permit_pathway"])

    nox_g_kwh = (
        0.0
        if not has_propco
        else (
            PHYSICS.nox_tier4_scr_g_kwh
            if air_pathway == 1
            else (PHYSICS.nox_tier2_diesel_g_kwh if air_pathway == 2 else PHYSICS.nox_grid_fuelcell_g_kwh)
        )
    )
    nox_tons_yr = (
        total_campus_mw
        * 1000.0
        * float(inp["backup_gen_share_mw"])
        * float(inp["backup_gen_test_hrs_yr"])
        * nox_g_kwh
        / PHYSICS.grams_per_short_ton
    )
    nox_screen_tpy = PHYSICS.nox_tier2_screen_tpy if air_pathway == 2 else PHYSICS.nox_default_screen_tpy
    nox_screen_result = "Below screen" if nox_tons_yr < nox_screen_tpy else "At or over"
    if not has_propco:
        nox_screen_result = "Host review"
    air_lead_qtrs = 0 if not has_propco else (2 if air_pathway == 1 else (6 if air_pathway == 2 else 1))
    prentp_crit_lead_qtrs = (
        0
        if not has_propco
        else max(
            int(inp["zoning_water_lead_qtrs"]) + int(inp["queue_study_lead_qtrs"]),
            air_lead_qtrs,
            int(inp["mpt_lead_qtrs"]),
        )
    )

    # Escalated ASC 842 Operating Lease Parameters (EC-08)
    q_disc = inp["asc842_discount_rate"] / 4.0
    lease_term_q = max(1, int(inp["colo_lease_term_qtrs"]))
    g_q_lease = (1.0 + inp["propco_annual_escalator"]) ** 0.25 - 1.0
    if abs(g_q_lease) < 1e-6:
        tot_esc_fac = float(lease_term_q)
    else:
        tot_esc_fac = ((1.0 + g_q_lease) ** lease_term_q - 1.0) / g_q_lease
    sl_lease_mult = tot_esc_fac / lease_term_q
    if abs(q_disc - g_q_lease) < 1e-6:
        pv_factor_1kw = lease_term_q / (1.0 + q_disc)
    else:
        pv_factor_1kw = (1.0 - ((1.0 + g_q_lease) / (1.0 + q_disc)) ** lease_term_q) / (q_disc - g_q_lease)

    for p_idx in range(3):
        mw = phase_mws[p_idx]
        rq = rfs_qs[p_idx]  # 1-indexed quarter
        ref_q = refresh_rfs_qs[p_idx]

        # Even facility spend over build_q quarters ending at rq (if has_propco)
        if has_propco:
            start_bq = max(1, rq - build_q + 1)
            n_bq = rq - start_bq + 1
            for q1 in range(start_bq, rq + 1):
                if 1 <= q1 <= N_QUARTERS:
                    fac_land_shell_add[q1 - 1] += mw * (land_mw + shell_mw) / n_bq
                    fac_mep_add[q1 - 1] += mw * mep_mw / n_bq
            if 1 <= rq <= N_QUARTERS:
                mpt_dep_p = mw * mep_mw * float(inp["mpt_slot_deposit_pct"])
                mpt_slot_q = max(1, start_bq - ACCOUNTING.mpt_slot_deposit_lead_qtrs)
                mpt_dep_paid[mpt_slot_q - 1] += mpt_dep_p
                for q1 in range(start_bq, rq + 1):
                    mpt_dep_applied[q1 - 1] += mpt_dep_p / n_bq

        # End covered service at the first quarter outside the host lease.
        service_end = min(N_QUARTERS + 1, rq + lease_term_q) if is_leased_colo else N_QUARTERS + 1
        for q1 in range(max(1, rq), service_end):
            active_it_mw[q1 - 1] += mw
            if has_opco:
                if refresh_on and q1 >= ref_q:
                    g2_active_mw[q1 - 1] += mw
                    if q1 < ref_q + contract_q:
                        g2_in_contract_mw[q1 - 1] += mw
                else:
                    g1_active_mw[q1 - 1] += mw
                    if q1 < rq + contract_q:
                        g1_in_contract_mw[q1 - 1] += mw
                    else:
                        g1_post_contract_mw[q1 - 1] += mw

        # Leased Colo ASC 842 ROU & straight-line vs cash rent (Mode 2)
        if is_leased_colo:
            base_qtr_rent_m = mw * 1000.0 * inp["colo_rent_kw_mo"] * 3.0 / 1e6
            for q1 in range(1, min(N_QUARTERS + 1, rq)):
                uncomm_leases[q1 - 1] += base_qtr_rent_m * tot_esc_fac
            if 1 <= rq <= N_QUARTERS:
                new_rou_add[rq - 1] += base_qtr_rent_m * pv_factor_1kw
            for q1 in range(max(1, rq), min(N_QUARTERS + 1, rq + lease_term_q)):
                colo_rent_exp[q1 - 1] += base_qtr_rent_m * sl_lease_mult
                colo_cash_rent[q1 - 1] += base_qtr_rent_m * ((1.0 + g_q_lease) ** (q1 - rq))

        # Gen 1 IT procurement & RPO/Prepay (supports rq == 1 immediate Q1 RFS!)
        if has_opco and 1 <= rq <= N_QUARTERS:
            g1_cap = mw * it_capex_per_mw_g1
            it_g1_gaap_add[rq - 1] += g1_cap
            dep_q = max(1, rq - 2)
            dep_amt = g1_cap * inp["hw_vendor_deposit_pct"]
            hw_deposit_paid[dep_q - 1] += dep_amt
            hw_deposit_applied[rq - 1] += dep_amt

            if not is_token_mode:
                chips_tranche = mw * racks_per_mw_g1 * chip1.chips_per_rack * (1.0 - inp["rma_spare_buffer"])
                contracts.append(
                    rental_commitment(
                        rq,
                        contract_q,
                        service_end,
                        chips_tranche,
                        eff_g1_commit_rate_hr,
                        g1_cap,
                        inp["committed_share"],
                        inp["customer_prepay_pct"],
                    )
                )

        # Gen 2 Refresh IT procurement & RPO/Prepay at ref_q
        if refresh_on and 1 <= ref_q <= N_QUARTERS:
            g2_cap = mw * it_capex_per_mw_g2
            it_g2_gaap_add[ref_q - 1] += g2_cap
            if has_propco:
                fac_mep_add[ref_q - 1] += mw * repower_mep_mw
            dep_q2 = max(1, ref_q - 2)
            dep_amt2 = g2_cap * inp["hw_vendor_deposit_pct"]
            hw_deposit_paid[dep_q2 - 1] += dep_amt2
            hw_deposit_applied[ref_q - 1] += dep_amt2

            if not is_token_mode:
                chips_tranche2 = mw * racks_per_mw_g2 * chip2.chips_per_rack * (1.0 - inp["rma_spare_buffer"])
                contracts.append(
                    rental_commitment(
                        ref_q,
                        contract_q,
                        service_end,
                        chips_tranche2,
                        eff_g2_commit_rate_hr,
                        g2_cap,
                        inp["committed_share"],
                        inp["customer_prepay_pct"],
                    )
                )

    for contract in contracts:
        contract.post(new_rpo_bookings, prepay_cash_in, prepay_rev_amort)
    advance_excess_m = sum(contract.excess for contract in contracts)
    invalid_advance = advance_excess_m > EXCESS_TOLERANCE_M

    # Physical arrays across Q1..Q40
    utility_mw = (g1_active_mw * eff_pue + g2_active_mw * eff_pue_g2) if has_opco else (active_it_mw * eff_pue)
    eff_pue_vec = np.divide(utility_mw, active_it_mw, out=np.zeros_like(utility_mw), where=active_it_mw > 0.0)
    g1_racks = (g1_active_mw if has_opco else active_it_mw) * racks_per_mw_g1
    g2_racks = (g2_active_mw * racks_per_mw_g2) if has_opco else z()
    compute_racks = g1_racks + g2_racks

    inrow_cdus = cdu_count_for_racks(g1_racks, chip1, cool) + (
        cdu_count_for_racks(g2_racks, chip2, cool) if has_opco else 0.0
    )
    spine_storage_racks = compute_racks * PHYSICS.spine_rack_overhead_ratio
    eff_sidecar_pen = cool.sidecar_slot_penalty if chip1.liquid_heat_share > 0.0 else 0.0
    eff_sidecar_pen_g2 = cool.sidecar_slot_penalty if chip2.liquid_heat_share > 0.0 else 0.0
    eff_width_racks = (
        g1_racks * chip1.width_mult * (1.0 + eff_sidecar_pen)
        + g2_racks * chip2.width_mult * (1.0 + eff_sidecar_pen_g2)
        + inrow_cdus
        + spine_storage_racks
    )
    whitespace_sqft = eff_width_racks * cool.whitespace_sqft_rack
    gross_sqft = whitespace_sqft * (1.0 + cool.mep_area_ratio)

    installed_chips = (
        g1_active_mw * racks_per_mw_g1 * chip1.chips_per_rack + g2_active_mw * racks_per_mw_g2 * chip2.chips_per_rack
        if has_opco
        else z()
    )
    billable_chips_g1 = (
        g1_active_mw * racks_per_mw_g1 * chip1.chips_per_rack * (1.0 - inp["rma_spare_buffer"]) if has_opco else z()
    )
    billable_chips_g2 = (
        g2_active_mw * racks_per_mw_g2 * chip2.chips_per_rack * (1.0 - inp["rma_spare_buffer"]) if has_opco else z()
    )
    billable_chips = billable_chips_g1 + billable_chips_g2

    spot_util = np.full(N_QUARTERS, spot_util_scalar, dtype=float)
    infer_util = np.full(N_QUARTERS, infer_util_scalar, dtype=float)
    blended_util = np.where(
        active_it_mw > 0,
        infer_util
        if is_token_mode
        else (inp["committed_share"] * 1.0 + (1.0 - inp["committed_share"]) * spot_util if has_opco else 0.95),
        0.0,
    )
    blended_util = np.clip(blended_util, 0.0, 0.98)

    weighted_util_lf_mw = (
        (g1_active_mw * lf_g1 * eff_pue + g2_active_mw * lf_g2 * eff_pue_g2)
        if has_opco
        else (active_it_mw * PHYSICS.propco_default_thermal_lf * eff_pue)
    )
    metered_load_mw = weighted_util_lf_mw * blended_util
    if has_opco:
        idle_mw = (g1_active_mw * eff_pue + g2_active_mw * eff_pue_g2) * PHYSICS.powered_idle_it_load_ratio
        metered_load_mw = np.maximum(metered_load_mw, idle_mw)
    metered_mwh = metered_load_mw * HOURS_PER_QTR

    tokens_bn_qtr = (
        ((billable_chips_g1 * tps_g1 + billable_chips_g2 * tps_g2) * infer_util * (HOURS_PER_QTR * 3600.0) / 1e9)
        if has_opco
        else z()
    )

    # Power price $/MWh with annual escalator
    power_rate_mwh = np.array(
        [blended_base_mwh * ((1.0 + inp["power_annual_esc"]) ** (q // 4)) for q in range(N_QUARTERS)]
    )
    power_cost_m = metered_mwh * power_rate_mwh / 1e6
    water_cost_m = metered_mwh * inp["water_chem_mwh"] / 1e6

    # Revenue streams ($M)
    propco_esc = np.array([(1.0 + inp["propco_annual_escalator"]) ** (q // 4) for q in range(N_QUARTERS)])
    propco_base_rent_m = (
        (active_it_mw * 1000.0 * inp["propco_lease_kw_mo"] * scen.price_mult * propco_esc * 3.0 / 1e6)
        if is_pure_propco
        else z()
    )
    propco_power_pass_m = ((power_cost_m + water_cost_m) * inp["propco_nnn_passthrough"]) if is_pure_propco else z()
    propco_xconn_m = (compute_racks * inp["cross_connect_rack_mo"] * 3.0 / 1e6) if is_pure_propco else z()

    sec_retain = float(np.clip(inp["secondary_rate_retain"] + scen.post_contract_retain_delta, 0.20, 0.95))
    comm_compute_rev_m = z()
    spot_compute_rev_m = z()
    token_api_rev_m = z()

    def rental_revenue(
        g1_in: float | np.ndarray,
        g1_post: float | np.ndarray,
        g2_in: float | np.ndarray,
        g2_post: float | np.ndarray,
        utilization: float | np.ndarray,
    ) -> tuple[float | np.ndarray, float | np.ndarray]:
        """Calculate the additive rental revenue for the four generation and contract buckets."""
        spare = 1.0 - inp["rma_spare_buffer"]
        g1_in_chips = g1_in * racks_per_mw_g1 * chip1.chips_per_rack * spare
        g1_post_chips = g1_post * racks_per_mw_g1 * chip1.chips_per_rack * spare
        g2_in_chips = g2_in * racks_per_mw_g2 * chip2.chips_per_rack * spare
        g2_post_chips = g2_post * racks_per_mw_g2 * chip2.chips_per_rack * spare
        committed = (
            g1_in_chips * inp["committed_share"] * HOURS_PER_QTR * eff_g1_commit_rate_hr
            + g2_in_chips * inp["committed_share"] * HOURS_PER_QTR * eff_g2_commit_rate_hr
        ) / 1e6
        spot = (
            g1_in_chips
            * (1.0 - inp["committed_share"])
            * HOURS_PER_QTR
            * utilization
            * chip1.ondemand_rate_hr
            * scen.price_mult
            + g2_in_chips
            * (1.0 - inp["committed_share"])
            * HOURS_PER_QTR
            * utilization
            * chip2.ondemand_rate_hr
            * scen.price_mult
            + g1_post_chips * HOURS_PER_QTR * utilization * eff_g1_commit_rate_hr * sec_retain
            + g2_post_chips * HOURS_PER_QTR * utilization * eff_g2_commit_rate_hr * sec_retain
        ) / 1e6
        return committed, spot

    if has_opco and not is_token_mode:
        comm_compute_rev_m, spot_compute_rev_m = rental_revenue(
            g1_in_contract_mw,
            g1_post_contract_mw,
            g2_in_contract_mw,
            np.maximum(0.0, g2_active_mw - g2_in_contract_mw),
            spot_util,
        )

    if is_token_mode:
        token_api_rev_m = tokens_bn_qtr * 1000.0 * blended_tok_price / 1e6

    total_rev_m = (
        propco_base_rent_m
        + propco_power_pass_m
        + propco_xconn_m
        + comm_compute_rev_m
        + spot_compute_rev_m
        + token_api_rev_m
    )
    ex_pwr_rev_m = total_rev_m - propco_power_pass_m
    cash_billed_rev_m = np.maximum(0.0, total_rev_m - prepay_rev_amort)

    # RPO & Deferred Revenue Roll-Forwards
    rpo_beg, rpo_end, def_rev_beg, def_rev_end = z(), z(), z(), z()
    for q in range(N_QUARTERS):
        rpo_beg[q] = rpo_end[q - 1] if q > 0 else 0.0
        rpo_end[q] = max(0.0, rpo_beg[q] + new_rpo_bookings[q] - comm_compute_rev_m[q])
        def_rev_beg[q] = def_rev_end[q - 1] if q > 0 else 0.0
        def_rev_end[q] = max(0.0, def_rev_beg[q] + prepay_cash_in[q] - prepay_rev_amort[q])

    # Maintenance CapEx driven by revenue ex-pass-through power (EC-10)
    maint_capex_m = ex_pwr_rev_m * inp["maint_capex_pct_rev"]

    # Debt & IDC Setup (PropCo Loan, GPU DDTL, Preferred Equity)
    propco_debt_beg, propco_debt_draw, propco_debt_repay, propco_debt_end = z(), z(), z(), z()
    cap_idc_m, propco_cash_int_m = z(), z()
    pref_beg, pref_draw, pref_pik, pref_cash_div, pref_end = z(), z(), z(), z(), z()

    ddtl_beg, ddtl_draw, ddtl_repay, ddtl_end, ddtl_cash_int_m = z(), z(), z(), z(), z()
    debt_fees_paid, unamort_fees_beg, fee_amort_m, unamort_fees_end = z(), z(), z(), z()

    eff_tot_campus_mw = max(0.001, total_campus_mw)

    for q in range(N_QUARTERS):
        q1 = q + 1
        propco_debt_beg[q] = propco_debt_end[q - 1] if q > 0 else 0.0
        raw_fac_spend = fac_land_shell_add[q] + fac_mep_add[q]
        # Exact un-energized MW fraction for IDC capitalization (EC-07)
        in_build_share = max(0.0, 1.0 - active_it_mw[q] / eff_tot_campus_mw)
        cap_idc_m[q] = propco_debt_beg[q] * propco_rate_q * in_build_share
        propco_cash_int_m[q] = propco_debt_beg[q] * propco_rate_q * (1.0 - in_build_share)

        tot_fac_cap_q = raw_fac_spend + cap_idc_m[q]
        propco_debt_draw[q] = tot_fac_cap_q * eff_propco_ltc
        if q1 > last_rfs_q and propco_debt_beg[q] > 0:
            rem_q = max(1, int(inp["propco_amort_qtrs"]) - (q1 - last_rfs_q - 1))
            propco_debt_repay[q] = min(propco_debt_beg[q], propco_debt_beg[q] / rem_q)
        propco_debt_end[q] = propco_debt_beg[q] + propco_debt_draw[q] - propco_debt_repay[q]

        # Preferred Equity
        pref_beg[q] = pref_end[q - 1] if q > 0 else 0.0
        pref_draw[q] = tot_fac_cap_q * eff_pref_share
        if q1 <= last_rfs_q:
            pref_pik[q] = pref_beg[q] * pref_rate_q
        else:
            pref_cash_div[q] = pref_beg[q] * pref_rate_q
        pref_end[q] = pref_beg[q] + pref_draw[q] + pref_pik[q]

        # GPU DDTL SPV Debt
        ddtl_beg[q] = ddtl_end[q - 1] if q > 0 else 0.0
        it_add_q = it_g1_gaap_add[q] + it_g2_gaap_add[q]
        net_unprepaid_it = it_add_q * (
            1.0 - (inp["committed_share"] * inp["customer_prepay_pct"] if not is_token_mode else 0.0)
        )
        ddtl_draw[q] = net_unprepaid_it * eff_ddtl_advance_rate
        ddtl_cash_int_m[q] = ddtl_beg[q] * ddtl_rate_q

        sched_ddtl_rep = 0.0
        for past_q in range(max(0, q - eff_ddtl_amort_q), q):
            sched_ddtl_rep += ddtl_draw[past_q] / eff_ddtl_amort_q
        ddtl_repay[q] = min(ddtl_beg[q], sched_ddtl_rep)
        ddtl_end[q] = ddtl_beg[q] + ddtl_draw[q] - ddtl_repay[q]

        # Debt Issuance Fees
        unamort_fees_beg[q] = unamort_fees_end[q - 1] if q > 0 else 0.0
        debt_fees_paid[q] = (propco_debt_draw[q] + ddtl_draw[q]) * inp["debt_upfront_fee_pct"]
        fee_amort_n = max(1, int(inp["fee_amort_qtrs"]))
        sched_fee_am = 0.0
        for past_q in range(max(0, q - fee_amort_n + 1), q + 1):
            sched_fee_am += debt_fees_paid[past_q] / fee_amort_n
        fee_amort_m[q] = min(unamort_fees_beg[q] + debt_fees_paid[q], sched_fee_am)
        unamort_fees_end[q] = unamort_fees_beg[q] + debt_fees_paid[q] - fee_amort_m[q]

    # Pre-NTP DevEx (ASC 970-360), ESA Connection Rights Intangible (ASC 805-50), ARO (ASC 410-20) & Queue Security
    init_energized_mw = sum(mw for mw, rq in zip(phase_mws, rfs_qs) if 1 <= rq <= N_QUARTERS)
    prentp_exp_m = z()
    esa_intang_add = z()
    esa_intang_amort = z()
    esa_intang_beg, esa_intang_end = z(), z()
    aro_init_add = z()
    aro_asset_da = z()
    aro_liab_beg, aro_accretion, aro_liab_end = z(), z(), z()
    gross_utility_sec_m, lc_posted_m = z(), z()
    restr_cash_beg, restr_cash_end = z(), z()
    lc_fee_m = z()

    cap_esa_per_mw = (
        (
            float(inp["prentp_devex_m_mw"]) * (1.0 - float(inp["prentp_pursuit_exp_share"]))
            + float(inp["esa_dev_rights_m_mw"])
        )
        * scen.capex_mult
        if has_propco
        else 0.0
    )
    aro_per_mw = (float(inp["brownfield_aro_m_mw"]) * scen.capex_mult) if has_propco else 0.0
    if has_propco and init_energized_mw > 0.0:
        prentp_exp_m[0] = (
            init_energized_mw
            * float(inp["prentp_devex_m_mw"])
            * scen.capex_mult
            * float(inp["prentp_pursuit_exp_share"])
        )
        esa_intang_add[0] = init_energized_mw * cap_esa_per_mw
        aro_init_add[0] = init_energized_mw * aro_per_mw

    esa_amort_q = max(1, int(inp["esa_amort_yrs"]) * 4)
    q_aro_rate = float(inp["aro_discount_rate"]) / 4.0
    rel_cutoff_q = last_rfs_q + max(1, int(inp["collateral_release_qtrs"]))
    pre_sec_per_mw = (
        (float(inp["queue_study_crd_m_mw"]) + float(inp["substation_upgrade_sec_m_mw"])) * has_propco
        + float(inp["utility_lease_sec_m_mw"])
    ) * scen.capex_mult
    post_sec_per_mw = float(inp["utility_lease_sec_m_mw"]) * scen.capex_mult
    lc_share = float(inp["lc_surety_sub_share"])
    lc_q_fee_rate = (float(inp["lc_annual_fee_bps"]) / 10000.0) / 4.0

    for q in range(N_QUARTERS):
        q1 = q + 1
        # RFS does not reverse at host expiry. Utility security has its own release terms.
        ready_mw = sum(mw for mw, rq in zip(phase_mws, rfs_qs) if 1 <= rq <= q1)
        in_build_mw_q = max(0.0, init_energized_mw - ready_mw)
        pre_sec_q = in_build_mw_q * pre_sec_per_mw
        post_sec_q = (ready_mw * post_sec_per_mw) if q1 < rel_cutoff_q else 0.0
        gross_utility_sec_m[q] = pre_sec_q + post_sec_q
        lc_posted_m[q] = gross_utility_sec_m[q] * lc_share
        restr_cash_end[q] = gross_utility_sec_m[q] * (1.0 - lc_share)
        restr_cash_beg[q] = restr_cash_end[q - 1] if q > 0 else 0.0
        lc_fee_m[q] = lc_posted_m[q] * lc_q_fee_rate

        aro_liab_beg[q] = aro_liab_end[q - 1] if q > 0 else 0.0
        aro_accretion[q] = aro_liab_beg[q] * q_aro_rate
        aro_liab_end[q] = aro_liab_beg[q] + aro_init_add[q] + aro_accretion[q]

    # Causal Initial-Build IDC Markup & Book/Tax Depreciation (EC-06 & EC-07)
    idc_da = z()
    fac_shell_da = z()
    fac_mep_da = z()
    it_book_da = z()
    tax_depr_m = z()

    init_raw_fac = (init_energized_mw * total_fac_mw) if has_propco else 0.0
    tot_idc = float(np.sum(cap_idc_m))
    idc_markup = (init_raw_fac + tot_idc) / init_raw_fac if init_raw_fac > 0.0 else 1.0

    for p_idx in range(3):
        mw = phase_mws[p_idx]
        rq = rfs_qs[p_idx]
        ref_q = refresh_rfs_qs[p_idx]
        if has_propco and 1 <= rq <= N_QUARTERS:
            shell_pis = mw * shell_mw * idc_markup
            mep_pis = mw * mep_mw * idc_markup
            aro_pis = mw * aro_per_mw
            esa_pis = mw * cap_esa_per_mw
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + shell_life_q)):
                idc_da[k] += (shell_pis - mw * shell_mw) / shell_life_q
                fac_shell_da[k] += (shell_pis + aro_pis) / shell_life_q
                aro_asset_da[k] += aro_pis / shell_life_q
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + mep_life_q)):
                idc_da[k] += (mep_pis - mw * mep_mw) / mep_life_q
                fac_mep_da[k] += mep_pis / mep_life_q
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + esa_amort_q)):
                esa_intang_amort[k] += esa_pis / esa_amort_q
            # Planning lives: 39-year shell, 15-year MEP and straight-line ESA amortization.
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + ACCOUNTING.shell_tax_depr_qtrs)):
                tax_depr_m[k] += shell_pis / ACCOUNTING.shell_tax_depr_qtrs
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + ACCOUNTING.mep_tax_depr_qtrs)):
                tax_depr_m[k] += mep_pis / ACCOUNTING.mep_tax_depr_qtrs
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + esa_amort_q)):
                tax_depr_m[k] += esa_pis / esa_amort_q

        if refresh_on and has_propco and 1 <= ref_q <= N_QUARTERS:
            rep_pis = mw * repower_mep_mw
            for k in range(ref_q - 1, min(N_QUARTERS, ref_q - 1 + mep_life_q)):
                fac_mep_da[k] += rep_pis / mep_life_q
            for k in range(ref_q - 1, min(N_QUARTERS, ref_q - 1 + ACCOUNTING.mep_tax_depr_qtrs)):
                tax_depr_m[k] += rep_pis / ACCOUNTING.mep_tax_depr_qtrs

    original_bonus_share = inp["year1_bonus_depr_pct"] * inp["original_gpu_bonus_eligible_share"]
    refresh_bonus_share = inp["refresh_bonus_depr_pct"] * inp["refresh_gpu_bonus_eligible_share"]
    for q in range(N_QUARTERS):
        it_pis = it_g1_gaap_add[q] + it_g2_gaap_add[q]
        if it_pis > 0.0:
            for k in range(q, min(N_QUARTERS, q + gpu_life_q)):
                it_book_da[k] += it_pis / gpu_life_q
            bonus_it = it_g1_gaap_add[q] * original_bonus_share + it_g2_gaap_add[q] * refresh_bonus_share
            tax_depr_m[q] += bonus_it
            for k in range(q, min(N_QUARTERS, q + ACCOUNTING.it_macrs_depr_qtrs)):
                tax_depr_m[k] += (it_pis - bonus_it) / ACCOUNTING.it_macrs_depr_qtrs

    # Maintenance CapEx uses a twenty-quarter straight-line life for book and planning tax.
    maint_da = z()
    for q in range(N_QUARTERS):
        for k in range(q, min(N_QUARTERS, q + ACCOUNTING.maint_capex_depr_qtrs)):
            maint_da[k] += maint_capex_m[q] / ACCOUNTING.maint_capex_depr_qtrs
    fac_mep_da_tot = fac_mep_da + maint_da
    fac_book_da = fac_shell_da + fac_mep_da_tot
    tax_depr_m = tax_depr_m + maint_da

    # PP&E, MPT Slot Deposit & Vendor Deposit Roll-Forwards
    fac_ppe_net_beg, fac_ppe_net_end = z(), z()
    it_ppe_net_beg, it_ppe_net_end = z(), z()
    mpt_dep_beg, mpt_dep_end = z(), z()
    vend_dep_beg, vend_dep_end = z(), z()
    capex_ap_beg, capex_ap_end = z(), z()

    tot_fac_cash_capex = fac_land_shell_add + fac_mep_add + cap_idc_m + maint_capex_m
    cash_fac_capex = tot_fac_cash_capex + mpt_dep_paid - mpt_dep_applied
    tot_it_gaap_add = it_g1_gaap_add + it_g2_gaap_add

    for q in range(N_QUARTERS):
        fac_ppe_net_beg[q] = fac_ppe_net_end[q - 1] if q > 0 else 0.0
        fac_ppe_net_end[q] = fac_ppe_net_beg[q] + tot_fac_cash_capex[q] + aro_init_add[q] - fac_book_da[q]

        it_ppe_net_beg[q] = it_ppe_net_end[q - 1] if q > 0 else 0.0
        it_ppe_net_end[q] = it_ppe_net_beg[q] + tot_it_gaap_add[q] - it_book_da[q]

        esa_intang_beg[q] = esa_intang_end[q - 1] if q > 0 else 0.0
        esa_intang_end[q] = esa_intang_beg[q] + esa_intang_add[q] - esa_intang_amort[q]

        mpt_dep_beg[q] = mpt_dep_end[q - 1] if q > 0 else 0.0
        mpt_dep_end[q] = mpt_dep_beg[q] + mpt_dep_paid[q] - mpt_dep_applied[q]

        vend_dep_beg[q] = vend_dep_end[q - 1] if q > 0 else 0.0
        vend_dep_end[q] = vend_dep_beg[q] + hw_deposit_paid[q] - hw_deposit_applied[q]

        capex_ap_beg[q] = capex_ap_end[q - 1] if q > 0 else 0.0
        capex_ap_end[q] = tot_it_gaap_add[q] * inp["unpaid_capex_ap_pct"]

    cash_it_capex = hw_deposit_paid + (tot_it_gaap_add - hw_deposit_applied) - (capex_ap_end - capex_ap_beg)

    # ASC 842 Operating Lease Roll-Forward (Mode 2 Leased Colo, EC-08)
    rou_beg, rou_amort, rou_end = z(), z(), z()
    lease_liab_beg, lease_imp_int, lease_liab_repay, lease_liab_end = z(), z(), z(), z()

    for q in range(N_QUARTERS):
        rou_beg[q] = rou_end[q - 1] if q > 0 else 0.0
        lease_liab_beg[q] = lease_liab_end[q - 1] if q > 0 else 0.0
        if is_leased_colo:
            lease_imp_int[q] = (lease_liab_beg[q] + new_rou_add[q]) * q_disc
            lease_liab_repay[q] = min(lease_liab_beg[q] + new_rou_add[q], colo_cash_rent[q] - lease_imp_int[q])
            rou_amort[q] = min(rou_beg[q] + new_rou_add[q], colo_rent_exp[q] - lease_imp_int[q])
        lease_liab_end[q] = max(0.0, lease_liab_beg[q] + new_rou_add[q] - lease_liab_repay[q])
        rou_end[q] = max(0.0, rou_beg[q] + new_rou_add[q] - rou_amort[q])

    cfo_lease_adj = rou_amort - lease_liab_repay

    # Operating Costs ($M)
    dc_staff_m = active_it_mw * inp["dc_ops_staff_mw_yr"] / 4.0
    active_it_bom_m = (g1_active_mw * it_capex_per_mw_g1 + g2_active_mw * it_capex_per_mw_g2) if has_opco else z()
    rma_maint_m = active_it_bom_m * inp["rma_maint_pct_it"] / 4.0
    prop_tax_ins_m = (active_it_mw * inp["prop_tax_ins_mw_yr"] / 4.0) if has_propco else z()

    direct_cash_cogs = power_cost_m + water_cost_m + colo_rent_exp + dc_staff_m + rma_maint_m + prop_tax_ins_m
    gaap_cogs = direct_cash_cogs + fac_book_da
    gaap_gross_profit = total_rev_m - gaap_cogs
    burdened_compute_gp = gaap_gross_profit - it_book_da

    sre_staff_m = (ex_pwr_rev_m * inp["sre_infra_pct_rev"]) if has_opco else z()
    tech_and_infra_m = it_book_da + sre_staff_m
    rd_m = (inp["rd_base_qtr_m"] + ex_pwr_rev_m * inp["rd_pct_rev"]) if has_opco else z()
    jv_fee_m = total_rev_m * jv_fee_pct
    sga_m = inp["sga_base_qtr_m"] + ex_pwr_rev_m * inp["sga_pct_rev"]

    cash_opex_below_gp = sre_staff_m + rd_m + sga_m + lc_fee_m + prentp_exp_m
    tot_cash_costs = direct_cash_cogs + cash_opex_below_gp

    site_noi = total_rev_m - direct_cash_cogs
    adj_ebitda = total_rev_m - tot_cash_costs - jv_fee_m
    ebit = (
        gaap_gross_profit
        - tech_and_infra_m
        - rd_m
        - sga_m
        - lc_fee_m
        - prentp_exp_m
        - esa_intang_amort
        - aro_accretion
        - jv_fee_m
    )

    tot_cash_interest = propco_cash_int_m + ddtl_cash_int_m
    ebt = ebit - tot_cash_interest - fee_amort_m

    # Book vs. Cash Taxes with NOL Carryforward & Deferred Tax Liability
    book_nol_beg, book_nol_end = z(), z()
    book_tax_prov, def_tax_exp = z(), z()
    dtl_beg, dtl_end = z(), z()

    tax_ebt = adj_ebitda - tax_depr_m - tot_cash_interest - fee_amort_m
    tax_nol_end, cash_tax_paid = annual_cash_tax_schedule(tax_ebt, inp["corp_tax_rate"])
    for q in range(N_QUARTERS):
        book_nol_beg[q] = book_nol_end[q - 1] if q > 0 else 0.0
        dtl_beg[q] = dtl_end[q - 1] if q > 0 else 0.0

        if ebt[q] < 0:
            book_nol_end[q] = book_nol_beg[q] - ebt[q]
            book_taxable = 0.0
        else:
            used_b = min(book_nol_beg[q], ebt[q])
            book_nol_end[q] = book_nol_beg[q] - used_b
            book_taxable = ebt[q] - used_b
        book_tax_prov[q] = book_taxable * inp["corp_tax_rate"]

        raw_dtl_delta = book_tax_prov[q] - cash_tax_paid[q]
        if dtl_beg[q] + raw_dtl_delta < 0:
            def_tax_exp[q] = -dtl_beg[q]
            book_tax_prov[q] = cash_tax_paid[q] + def_tax_exp[q]
        else:
            def_tax_exp[q] = raw_dtl_delta
        dtl_end[q] = dtl_beg[q] + def_tax_exp[q]

    net_income = ebt - book_tax_prov
    net_income_common = net_income - pref_pik - pref_cash_div

    # Working Capital (AR & OpEx AP)
    ar_beg, ar_end, ap_beg, ap_end = z(), z(), z(), z()
    for q in range(N_QUARTERS):
        ar_beg[q] = ar_end[q - 1] if q > 0 else 0.0
        ar_end[q] = cash_billed_rev_m[q] * (inp["ar_days"] / PHYSICS.days_per_quarter)
        ap_beg[q] = ap_end[q - 1] if q > 0 else 0.0
        ap_end[q] = tot_cash_costs[q] * (inp["ap_days"] / PHYSICS.days_per_quarter)

    # Cash Flow Statement & Zero-Circularity Common Equity Funding / Sweep
    cfo_ar = -(ar_end - ar_beg)
    cfo_ap = ap_end - ap_beg
    cfo_def_rev = def_rev_end - def_rev_beg

    cfo = (
        net_income
        + fac_book_da
        + it_book_da
        + esa_intang_amort
        + aro_accretion
        + fee_amort_m
        + cfo_lease_adj
        + def_tax_exp
        + cfo_ar
        + cfo_ap
        + cfo_def_rev
    )
    cfi_restr_cash = -(restr_cash_end - restr_cash_beg)
    cfi = -(cash_fac_capex + cash_it_capex + esa_intang_add) + cfi_restr_cash
    debt_pref_cff = (
        propco_debt_draw - propco_debt_repay + ddtl_draw - ddtl_repay - debt_fees_paid + pref_draw - pref_cash_div
    )

    cash_beg, cash_end = z(), z()
    common_eq_issued, common_cash_dist = z(), z()
    common_pic_beg, common_pic_end = z(), z()
    ret_earn_beg, ret_earn_end = z(), z()

    for q in range(N_QUARTERS):
        q1 = q + 1
        cash_beg[q] = cash_end[q - 1] if q > 0 else 0.0
        common_pic_beg[q] = common_pic_end[q - 1] if q > 0 else 0.0
        ret_earn_beg[q] = ret_earn_end[q - 1] if q > 0 else 0.0

        pre_common_cash = cash_beg[q] + cfo[q] + cfi[q] + debt_pref_cff[q]
        if pre_common_cash < inp["min_cash_buffer_m"]:
            common_eq_issued[q] = inp["min_cash_buffer_m"] - pre_common_cash
        elif (
            q1 > last_rfs_q + ACCOUNTING.sweep_stabilization_lag_qtrs
            and pre_common_cash > inp["cash_sweep_threshold_m"]
        ):
            common_cash_dist[q] = (pre_common_cash - inp["cash_sweep_threshold_m"]) * inp["common_dist_sweep_pct"]

        cash_end[q] = pre_common_cash + common_eq_issued[q] - common_cash_dist[q]
        common_pic_end[q] = common_pic_beg[q] + common_eq_issued[q]
        ret_earn_end[q] = ret_earn_beg[q] + net_income_common[q] - common_cash_dist[q]

    cff = debt_pref_cff + common_eq_issued - common_cash_dist
    net_change_cash = cfo + cfi + cff

    # Balance Sheet Totals
    tot_assets = (
        cash_end
        + restr_cash_end
        + ar_end
        + mpt_dep_end
        + vend_dep_end
        + fac_ppe_net_end
        + it_ppe_net_end
        + esa_intang_end
        + rou_end
        + unamort_fees_end
    )
    tot_liab = (
        ap_end + capex_ap_end + def_rev_end + lease_liab_end + propco_debt_end + ddtl_end + aro_liab_end + dtl_end
    )
    tot_equity = pref_end + common_pic_end + ret_earn_end
    tot_liab_eq = tot_liab + tot_equity
    bs_diff = tot_assets - tot_liab_eq

    # Credit, Covenant & REIT FFO/AFFO Metrics
    cfads = adj_ebitda - cash_tax_paid - maint_capex_m
    tot_debt_service = tot_cash_interest + propco_debt_repay + ddtl_repay
    dscr = np.divide(
        cfads, tot_debt_service, out=np.zeros_like(cfads), where=tot_debt_service > ACCOUNTING.dscr_min_debt_svc_m
    )
    tot_debt_end = propco_debt_end + ddtl_end
    debt_yield = np.divide(
        adj_ebitda * 4.0,
        tot_debt_end,
        out=np.zeros_like(adj_ebitda),
        where=tot_debt_end > ACCOUNTING.debt_ratio_min_denom_m,
    )
    rpo_to_ddtl = np.divide(
        rpo_end, ddtl_end, out=np.zeros_like(rpo_end), where=ddtl_end > ACCOUNTING.debt_ratio_min_denom_m
    )

    ffo = net_income + fac_book_da + esa_intang_amort + aro_accretion
    affo = ffo - maint_capex_m

    # Valuation & Returns (Unlevered Project & Levered Common Equity)
    project_ebit = ebit + idc_da
    unlev_tax = np.maximum(0.0, project_ebit) * inp["corp_tax_rate"]
    unlev_op_cf = (
        ebit
        - unlev_tax
        + fac_book_da
        + it_book_da
        + esa_intang_amort
        + aro_accretion
        + cfo_lease_adj
        + cfo_ar
        + cfo_ap
        + cfo_def_rev
    )
    project_cfi = cfi + cap_idc_m
    project_fac_ppe = fac_ppe_net_end - np.cumsum(cap_idc_m - idc_da)
    unlev_fcf = unlev_op_cf + project_cfi

    # Terminal Value at local exit (including release of any utility restricted cash net of environmental ARO settlement)
    trailing_noi = window.trailing(site_noi)
    trailing_ebitda = window.trailing(adj_ebitda)
    earliest_rfs = min((rq for mw, rq in zip(phase_mws, rfs_qs) if mw > 0), default=exit_quarter + 1)
    host_lease_gap = 0
    if is_leased_colo and inp["committed_share"] > 0 and earliest_rfs <= exit_quarter:
        modeled_refresh = refresh_on and earliest_rfs + contract_q <= exit_quarter
        host_lease_gap = max(0, contract_q * (2 if modeled_refresh else 1) - lease_term_q)
    renew_at_exit = bool(is_leased_colo and inp["exit_renew_expiring_host_lease"])
    renewed_host_mw = 0.0
    if is_leased_colo:
        exit_mw = float(active_it_mw[window.last])
        expiring_mw = sum(mw for mw, start in zip(phase_mws, rfs_qs) if start + lease_term_q == exit_quarter + 1)
        if renew_at_exit and expiring_mw > 0:
            renewed_host_mw = expiring_mw
            trailing_ebitda = 4.0 * float(adj_ebitda[window.last])
        elif exit_mw - expiring_mw <= 0:
            trailing_ebitda = 0.0
        elif expiring_mw > 0:
            # All Q40-ending halls have the same age because the workbook uses a common host term.
            age = lease_term_q - 1
            gen2 = refresh_on and age >= contract_q
            in_contract = age < contract_q * (2 if gen2 else 1)
            committed, spot = rental_revenue(
                expiring_mw if not gen2 and in_contract else 0.0,
                expiring_mw if not gen2 and not in_contract else 0.0,
                expiring_mw if gen2 and in_contract else 0.0,
                expiring_mw if gen2 and not in_contract else 0.0,
                spot_util[window.last],
            )
            lost_revenue = committed + spot
            remaining_g1_mw = g1_active_mw[window.last] - (0.0 if gen2 else expiring_mw)
            remaining_g2_mw = g2_active_mw[window.last] - (expiring_mw if gen2 else 0.0)
            remaining_g1_power = remaining_g1_mw * eff_pue
            remaining_g2_power = remaining_g2_mw * eff_pue_g2
            remaining_mwh = (
                max(
                    (remaining_g1_power * lf_g1 + remaining_g2_power * lf_g2) * blended_util[window.last],
                    (remaining_g1_power + remaining_g2_power) * PHYSICS.powered_idle_it_load_ratio,
                )
                * HOURS_PER_QTR
            )
            lost_mwh = metered_mwh[window.last] - remaining_mwh
            lost_utility_cost = lost_mwh * (power_rate_mwh[window.last] + inp["water_chem_mwh"]) / 1e6
            lost_bom = expiring_mw * (it_capex_per_mw_g2 if gen2 else it_capex_per_mw_g1)
            lost_rma_cost = lost_bom * inp["rma_maint_pct_it"] / 4
            lost_hall_cost = expiring_mw / exit_mw * (colo_rent_exp[window.last] + dc_staff_m[window.last])
            revenue_cost_share = inp["sre_infra_pct_rev"] + inp["rd_pct_rev"] + inp["sga_pct_rev"] + jv_fee_pct
            lost_contribution = (
                lost_revenue * (1 - revenue_cost_share) - lost_utility_cost - lost_rma_cost - lost_hall_cost
            )
            trailing_ebitda = 4.0 * (float(adj_ebitda[window.last]) - lost_contribution)
        elif any(
            mw > 0 and max(rq, exit_quarter - 3) < rq + lease_term_q <= exit_quarter
            for mw, rq in zip(phase_mws, rfs_qs)
        ):
            trailing_ebitda = 4.0 * float(adj_ebitda[window.last])
    salvage_val = float(
        project_fac_ppe[window.last] * ACCOUNTING.fac_salvage_net_ppe_mult
        + active_it_bom_m[window.last] * inp["hw_salvage_pct"]
    )
    if int(inp["terminal_method"]) == 2:
        term_ev = salvage_val
    elif is_pure_propco:
        term_ev = trailing_noi / inp["exit_cap_rate"]
    else:
        term_ev = trailing_ebitda * window.multiple
    term_ev = max(0.0, term_ev)

    going_concern = int(inp["terminal_method"]) == 1 and term_ev > 0
    exit_host_renewal_m = inp["exit_host_renewal_cost_m"] if going_concern and renewed_host_mw > 0 else 0.0
    exit_gpu_replacement_m = inp["exit_gpu_replacement_cost_m"] if going_concern and has_opco else 0.0
    exit_closure_m = inp["exit_closure_cost_m"]
    exit_cost_m = exit_host_renewal_m + exit_gpu_replacement_m + exit_closure_m

    exit_restr_net_aro = float(restr_cash_end[window.last]) - float(aro_liab_end[window.last])
    # The buyer assumes unearned advances or the seller refunds them at liquidation.
    project_proceeds = term_ev + exit_restr_net_aro - exit_cost_m - float(def_rev_end[window.last])
    unlev_cf_vec = window.settle(unlev_fcf, project_proceeds)
    net_exit_eq = common_proceeds(
        project_proceeds,
        float(cash_end[window.last]),
        float(tot_debt_end[window.last]),
        float(pref_end[window.last]),
        float(np.sum(pref_draw[:exit_quarter])),
        inp["pref_moic_floor"],
    )
    lev_cf_vec = window.settle(-common_eq_issued + common_cash_dist, net_exit_eq)
    cum_lev_cf = np.cumsum(lev_cf_vec)

    q_wacc = (1.0 + inp["wacc"]) ** 0.25 - 1.0
    q_ke = (1.0 + inp["cost_of_equity"]) ** 0.25 - 1.0

    unlev_irr = annualized_irr(unlev_cf_vec)
    unlev_npv = float(np.sum(unlev_cf_vec / ((1.0 + q_wacc) ** np.arange(1, N_QUARTERS + 1))))
    u_capex_out = float(-np.sum(project_cfi[:exit_quarter]))
    unlev_moic = (
        (float(np.sum(unlev_op_cf[:exit_quarter])) + project_proceeds) / u_capex_out if u_capex_out > 0.0 else 0.0
    )

    lev_irr = annualized_irr(lev_cf_vec)
    lev_npv = float(np.sum(lev_cf_vec / ((1.0 + q_ke) ** np.arange(1, N_QUARTERS + 1))))
    l_neg = float(np.sum(common_eq_issued[:exit_quarter]))
    l_pos = float(np.sum(common_cash_dist[:exit_quarter]) + net_exit_eq)
    lev_moic = l_pos / l_neg if l_neg > 0.0 else 0.0
    deficit_indices = np.flatnonzero(cum_lev_cf < 0.0)
    lev_payback_yrs = 0.0
    if deficit_indices.size:
        lev_payback_yrs = 99.9 if cum_lev_cf[-1] < 0 else float(deficit_indices[-1] + 2) / 4.0

    # Stabilized Year 3 (Q9..Q12) Yield on Cost
    y3_noi = float(np.sum(site_noi[8:12]))
    init_dev_capex = float(np.sum(tot_fac_cash_capex[:12]) + np.sum(it_g1_gaap_add[:12]))
    yield_on_cost = y3_noi / init_dev_capex if init_dev_capex > 0.0 else 0.0

    # Active Unit Economics (Scaled to Facility Utility Power Envelope = total_campus_mw * cool.base_pue, EC-09)
    ue_util_mw = max(0.0, total_campus_mw * cool.base_pue)
    ue_crit_mw = ue_util_mw / eff_pue
    ue_racks = (ue_crit_mw * 1000.0 * inp["compute_it_share"]) / chip1.rack_it_kw
    ue_bill_chips = ue_racks * chip1.chips_per_rack * (1.0 - inp["rma_spare_buffer"])
    ue_fac_capex = (ue_crit_mw * total_fac_mw) if has_propco else 0.0
    ue_it_capex = (
        ue_racks * (chip1.hw_bom_m_rack + chip1.integ_bom_m_rack) * scen.capex_mult * eff_sales_tax_mult
        if has_opco
        else 0.0
    )
    ue_util = (
        infer_util_scalar
        if is_token_mode
        else (
            min(0.98, inp["committed_share"] + (1.0 - inp["committed_share"]) * spot_util_scalar) if has_opco else 0.95
        )
    )
    available_hours = PHYSICS.hours_per_year * ue_bill_chips
    billed_hours = available_hours * ue_util
    ue_hw_da_hr = (ue_it_capex * 1e6) / max(1.0, inp["gpu_useful_life_yrs"] * billed_hours)
    if is_leased_colo:
        ue_fac_fixed_yr = (ue_crit_mw * 1000.0 * inp["colo_rent_kw_mo"] * 12.0 / 1e6) * sl_lease_mult
    else:
        ue_fac_fixed_yr = ue_crit_mw * (
            shell_mw / inp["shell_life_yrs"] + mep_mw / inp["mep_life_yrs"] + inp["prop_tax_ins_mw_yr"]
        )
    ue_ops_fixed_yr = ue_crit_mw * inp["dc_ops_staff_mw_yr"] + ue_it_capex * inp["rma_maint_pct_it"]
    ue_fac_ops_hr = ((ue_fac_fixed_yr + ue_ops_fixed_yr) * 1e6) / max(1.0, billed_hours)

    prop_ann_rate = inp["base_sofr"] + (inp["propco_spread_bps"] + scen.debt_spread_delta_bps) / 10000.0
    ddtl_ann_rate = inp["base_sofr"] + (inp["ddtl_spread_bps"] + scen.debt_spread_delta_bps) / 10000.0
    unprep_frac_ue = 1.0 - (0.0 if is_token_mode else inp["committed_share"] * inp["customer_prepay_pct"])
    property_balance = property_balance_factor(
        list(zip(phase_mws, rfs_qs, strict=True)), int(inp["build_quarters"]), int(inp["propco_amort_qtrs"])
    )
    gpu_balance = gpu_balance_factor(contract_q, eff_ddtl_amort_q)
    ue_propco_interest = ue_fac_capex * eff_propco_ltc * property_balance * prop_ann_rate if has_propco else 0.0
    ue_gpu_interest = ue_it_capex * unprep_frac_ue * eff_ddtl_advance_rate * gpu_balance * ddtl_ann_rate
    ue_int_yr = ue_propco_interest + ue_gpu_interest
    ue_int_hr = (ue_int_yr * 1e6) / max(1.0, billed_hours)
    ue_fixed_cost_hr = ue_hw_da_hr + ue_fac_ops_hr + ue_int_hr
    ue_fixed_slot_hr = 0.0
    if billed_hours > 0.0:
        ue_fixed_slot_hr = ue_fixed_cost_hr * ue_util
    elif available_hours > 0.0:
        fixed_annual_cost = (
            ue_it_capex / max(1.0, inp["gpu_useful_life_yrs"]) + ue_fac_fixed_yr + ue_ops_fixed_yr + ue_int_yr
        )
        ue_fixed_slot_hr = fixed_annual_cost * 1e6 / available_hours

    ue_lf_mode = lf_g1 if has_opco else PHYSICS.propco_default_thermal_lf
    benchmark_chips = max(1.0, ue_bill_chips)
    ue_pwr_mode_hr = ue_util_mw * ue_lf_mode * (blended_base_mwh + inp["water_chem_mwh"]) / benchmark_chips
    ue_pwr_inf_hr = ue_util_mw * chip1.infer_load_factor * (blended_base_mwh + inp["water_chem_mwh"]) / benchmark_chips
    active_tco_hr = ue_fixed_cost_hr + ue_pwr_mode_hr if billed_hours > 0.0 else None
    joules_per_tok = ue_util_mw * 1e6 * chip1.infer_load_factor / (benchmark_chips * tps_g1)
    active_tco_mtok = None
    if ue_bill_chips * infer_util_scalar * tps_g1 > 0.0:
        active_tco_mtok = (ue_fixed_slot_hr / max(0.001, infer_util_scalar) + ue_pwr_inf_hr) / max(
            0.0001, tps_g1 * 3600.0 / 1e6
        )

    return {
        "inp": inp,
        "chip1": chip1,
        "chip2": chip2,
        "cool": cool,
        "scen": scen,
        "eff_pue": eff_pue,
        "eff_pue_g2": eff_pue_g2,
        "eff_pue_vec": eff_pue_vec,
        "eff_sidecar_pen": eff_sidecar_pen,
        "eff_sidecar_pen_g2": eff_sidecar_pen_g2,
        "needs_retrofit_g1": needs_retrofit_g1,
        "needs_retrofit_g2": needs_retrofit_g2,
        "w45_trim_flag": w45_trim_flag,
        "w45_trim_flag_g2": w45_trim_flag_g2,
        "slab_upgrade_mw": slab_upgrade_mw,
        "eff_propco_ltc": eff_propco_ltc,
        "eff_g1_commit_rate_hr": eff_g1_commit_rate_hr,
        "eff_g2_commit_rate_hr": eff_g2_commit_rate_hr,
        "total_fac_mw": total_fac_mw,
        "repower_mep_mw": repower_mep_mw,
        "racks_per_mw_g1": racks_per_mw_g1,
        "it_capex_per_mw_g1": it_capex_per_mw_g1,
        "tps_g1": tps_g1,
        "blended_tok_price": blended_tok_price,
        "active_tco_hr": active_tco_hr,
        "active_tco_mtok": active_tco_mtok,
        "joules_per_tok": joules_per_tok,
        "active_fixed_slot_hr": ue_fixed_slot_hr,
        "active_pwr_inf_hr": ue_pwr_inf_hr,
        "active_it_mw": active_it_mw,
        "g1_active_mw": g1_active_mw,
        "g2_active_mw": g2_active_mw,
        "utility_mw": utility_mw,
        "compute_racks": compute_racks,
        "inrow_cdus": inrow_cdus,
        "whitespace_sqft": whitespace_sqft,
        "gross_sqft": gross_sqft,
        "installed_chips": installed_chips,
        "billable_chips": billable_chips,
        "blended_util": blended_util,
        "metered_mwh": metered_mwh,
        "tokens_bn_qtr": tokens_bn_qtr,
        "fac_land_shell_add": fac_land_shell_add,
        "fac_mep_add": fac_mep_add,
        "cap_idc_m": cap_idc_m,
        "maint_capex_m": maint_capex_m,
        "tot_fac_cash_capex": tot_fac_cash_capex,
        "it_g1_gaap_add": it_g1_gaap_add,
        "it_g2_gaap_add": it_g2_gaap_add,
        "tot_it_gaap_add": tot_it_gaap_add,
        "cash_it_capex": cash_it_capex,
        "hw_deposit_paid": hw_deposit_paid,
        "hw_deposit_applied": hw_deposit_applied,
        "fac_shell_da": fac_shell_da,
        "fac_mep_da_tot": fac_mep_da_tot,
        "fac_book_da": fac_book_da,
        "it_book_da": it_book_da,
        "tax_depr_m": tax_depr_m,
        "propco_base_rent_m": propco_base_rent_m,
        "propco_power_pass_m": propco_power_pass_m,
        "propco_xconn_m": propco_xconn_m,
        "comm_compute_rev_m": comm_compute_rev_m,
        "spot_compute_rev_m": spot_compute_rev_m,
        "token_api_rev_m": token_api_rev_m,
        "total_rev_m": total_rev_m,
        "ex_pwr_rev_m": ex_pwr_rev_m,
        "prepay_cash_in": prepay_cash_in,
        "rental_contracts": contracts,
        "advance_excess_m": advance_excess_m,
        "return_status": ADVANCE_WARNING if invalid_advance else "Valid terms",
        "customer_collections_m": cash_billed_rev_m + cfo_ar,
        "cash_billed_rev_m": cash_billed_rev_m,
        "project_ebit": project_ebit,
        "project_fac_ppe": project_fac_ppe,
        "idc_da": idc_da,
        "project_tax": unlev_tax,
        "prepay_rev_amort": prepay_rev_amort,
        "new_rpo_bookings": new_rpo_bookings,
        "rpo_beg": rpo_beg,
        "rpo_end": rpo_end,
        "def_rev_beg": def_rev_beg,
        "def_rev_end": def_rev_end,
        "power_cost_m": power_cost_m,
        "water_cost_m": water_cost_m,
        "colo_rent_exp": colo_rent_exp,
        "colo_cash_rent": colo_cash_rent,
        "uncomm_leases": uncomm_leases,
        "new_rou_add": new_rou_add,
        "rou_amort": rou_amort,
        "lease_liab_repay": lease_liab_repay,
        "cfo_lease_adj": cfo_lease_adj,
        "dc_staff_m": dc_staff_m,
        "rma_maint_m": rma_maint_m,
        "prop_tax_ins_m": prop_tax_ins_m,
        "direct_cash_cogs": direct_cash_cogs,
        "gaap_cogs": gaap_cogs,
        "gaap_gross_profit": gaap_gross_profit,
        "burdened_compute_gp": burdened_compute_gp,
        "sre_staff_m": sre_staff_m,
        "tech_and_infra_m": tech_and_infra_m,
        "rd_m": rd_m,
        "sga_m": sga_m,
        "site_noi": site_noi,
        "adj_ebitda": adj_ebitda,
        "ebit": ebit,
        "tot_cash_interest": tot_cash_interest,
        "fee_amort_m": fee_amort_m,
        "ebt": ebt,
        "book_tax_prov": book_tax_prov,
        "cash_tax_paid": cash_tax_paid,
        "tax_nol_end": tax_nol_end,
        "def_tax_exp": def_tax_exp,
        "net_income": net_income,
        "net_income_common": net_income_common,
        "propco_debt_beg": propco_debt_beg,
        "propco_debt_draw": propco_debt_draw,
        "propco_debt_repay": propco_debt_repay,
        "propco_debt_end": propco_debt_end,
        "propco_cash_int_m": propco_cash_int_m,
        "ddtl_beg": ddtl_beg,
        "ddtl_draw": ddtl_draw,
        "ddtl_repay": ddtl_repay,
        "ddtl_end": ddtl_end,
        "ddtl_cash_int_m": ddtl_cash_int_m,
        "pref_beg": pref_beg,
        "pref_draw": pref_draw,
        "pref_pik": pref_pik,
        "pref_cash_div": pref_cash_div,
        "pref_end": pref_end,
        "cfo": cfo,
        "cfi": cfi,
        "cff": cff,
        "net_change_cash": net_change_cash,
        "common_eq_issued": common_eq_issued,
        "common_cash_dist": common_cash_dist,
        "cash_end": cash_end,
        "ar_end": ar_end,
        "vend_dep_end": vend_dep_end,
        "fac_ppe_net_end": fac_ppe_net_end,
        "it_ppe_net_end": it_ppe_net_end,
        "rou_end": rou_end,
        "unamort_fees_end": unamort_fees_end,
        "tot_assets": tot_assets,
        "ap_end": ap_end,
        "capex_ap_end": capex_ap_end,
        "lease_liab_end": lease_liab_end,
        "dtl_end": dtl_end,
        "tot_liab": tot_liab,
        "common_pic_end": common_pic_end,
        "ret_earn_end": ret_earn_end,
        "tot_equity": tot_equity,
        "tot_liab_eq": tot_liab_eq,
        "bs_diff": bs_diff,
        "cfads": cfads,
        "tot_debt_service": tot_debt_service,
        "dscr": dscr,
        "debt_yield": debt_yield,
        "rpo_to_ddtl": rpo_to_ddtl,
        "ffo": ffo,
        "affo": affo,
        "unlev_op_cf": unlev_op_cf,
        "unlev_cf_vec": unlev_cf_vec,
        "lev_cf_vec": lev_cf_vec,
        "cum_lev_cf": cum_lev_cf,
        "term_ev": term_ev,
        "exit_cost_m": exit_cost_m,
        "host_lease_gap": host_lease_gap,
        "project_cfi": project_cfi,
        "jv_fee_m": jv_fee_m,
        "exit_host_renewal_m": exit_host_renewal_m,
        "exit_gpu_replacement_m": exit_gpu_replacement_m,
        "exit_closure_m": exit_closure_m,
        "net_exit_eq": net_exit_eq,
        "unlev_irr": None if invalid_advance else unlev_irr,
        "unlev_npv": None if invalid_advance else unlev_npv,
        "unlev_moic": None if invalid_advance else unlev_moic,
        "lev_irr": None if invalid_advance else lev_irr,
        "lev_npv": None if invalid_advance else lev_npv,
        "lev_moic": None if invalid_advance else lev_moic,
        "lev_payback_yrs": None if invalid_advance else lev_payback_yrs,
        "yield_on_cost": yield_on_cost,
        # Pre-NTP Permitting, Queue Security, MPT Slot Deposit, ESA Intangible & ARO outputs
        "nox_tons_yr": nox_tons_yr,
        "nox_screen_tpy": nox_screen_tpy,
        "nox_screen_result": nox_screen_result,
        "air_lead_qtrs": air_lead_qtrs,
        "prentp_crit_lead_qtrs": prentp_crit_lead_qtrs,
        "gross_utility_sec_m": gross_utility_sec_m,
        "lc_posted_m": lc_posted_m,
        "restr_cash_beg": restr_cash_beg,
        "restr_cash_end": restr_cash_end,
        "cfi_restr_cash": cfi_restr_cash,
        "lc_fee_m": lc_fee_m,
        "mpt_dep_paid": mpt_dep_paid,
        "mpt_dep_applied": mpt_dep_applied,
        "mpt_dep_end": mpt_dep_end,
        "cash_fac_capex": cash_fac_capex,
        "prentp_exp_m": prentp_exp_m,
        "esa_intang_add": esa_intang_add,
        "esa_intang_amort": esa_intang_amort,
        "esa_intang_end": esa_intang_end,
        "aro_init_add": aro_init_add,
        "aro_asset_da": aro_asset_da,
        "aro_accretion": aro_accretion,
        "aro_liab_end": aro_liab_end,
    }
