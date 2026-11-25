"""Core data catalogs and deterministic calculation engine for the Data Center & Neocloud Financial Model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
import numpy as np
import numpy_financial as npf


N_QUARTERS = 40
N_YEARS = 10
HOURS_PER_QTR = 2190.0  # 8,760 / 4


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
    width_mult: float  # 1.0 standard 600-750mm, 1.35 ORW double-wide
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
        hbm_bw_tbs_chip=19.6,
        fp8_pf_chip=20.0,
        fp4_pf_chip=40.0,
        native_fp4=1,
        min_cooling_tier=3,
        liquid_heat_share=1.00,
        max_inlet_c=45.0,
        flow_lpm_rack=165.0,
        rack_weight_kg=1920.0,
        floor_load_knm2=24.0,
        width_mult=1.35,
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
    "operating_mode": 1,  # 1=Self-Build Neocloud, 2=Leased-Colo Neocloud, 3=Full-Stack Token Factory, 4=Pure PropCo Landlord
    "primary_chip_id": 4,  # 4=NVIDIA GB300 NVL72
    "refresh_chip_id": 5,  # 5=NVIDIA Vera Rubin NVL72 (Year 6 refresh)
    "cooling_tier_id": 4,  # 4=Warm-Water Chillerless DLC (ASHRAE W45)
    "scenario_id": 1,  # 1=Base Case
    "gpu_useful_life_yrs": 5,  # 4, 5, or 6 years (Nebius=4, Lambda=5, CoreWeave=6)
    "workload_profile_id": 2,  # 1=Chat 60tps, 2=Reasoning 75tps, 3=Agentic 100tps, 4=Batch 20tps
    "use_fp4_precision": 1,  # 1=Enable native FP4/MXFP4 where supported, 0=FP8 only
    "enable_yr6_refresh": 1,  # 1=Refresh Gen-1 fleet after 20 quarters, 0=Run-off/secondary only
    # Phased Campus Critical IT Capacity & Base RFS Quarters (1-indexed out of 40)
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
    "build_quarters": 4,  # 4-quarter construction S-curve prior to RFS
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
    "sga_base_qtr_m": 4.50,  # $M/qtr SG&A base ($1.5M in Pure PropCo Mode 4)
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
    "enable_pref_equity": 1,  # 1=Include Macquarie-style Preferred tranche on PropCo build
    "pref_share_of_fac": 0.10,  # 10% of Facility CapEx funded by Perpetual Preferred
    "pref_pik_div_rate": 0.1275,  # 12.75% annual dividend (PIK pre-Q8, cash post-Q8)
    "pref_moic_floor": 1.80,  # 1.80x liquidation floor at exit
    "ddtl_advance_rate": 0.65,  # 65% advance on net unprepaid IT CapEx (backed by RPO)
    "ddtl_spread_bps": 275.0,  # SOFR + 275 bps (IG-backed DDTL 4.0 benchmark)
    "ddtl_amort_qtrs": 16,  # 4-year amortization inside 5-year customer contract
    "debt_upfront_fee_pct": 0.015,  # 1.50% capitalized debt issuance fee
    "fee_amort_qtrs": 20,
    "corp_tax_rate": 0.21,
    "year1_bonus_depr_pct": 0.60,  # 60% Year-1 accelerated tax bonus depreciation on IT gear
    "min_cash_buffer_m": 25.0,  # $25M minimum cash floor
    "cash_sweep_threshold_m": 75.0,
    "common_dist_sweep_pct": 0.75,  # Distribute 75% of excess cash above $75M post-ramp
    "wacc": 0.095,  # 9.5% WACC for Unlevered NPV
    "cost_of_equity": 0.145,  # 14.5% Cost of Equity for Levered NPV
    "exit_cap_rate": 0.065,  # 6.50% Exit Cap Rate (PropCo Mode 4)
    "exit_ebitda_mult": 4.5,  # 4.5x Terminal Hardware-Cycle EBITDA (Modes 1-3)
    "terminal_method": 1,  # 1=Multiple/CapRate by Mode, 2=Asset Salvage/Run-off
    "hw_salvage_pct": 0.10,  # 10% hardware residual salvage value
}


def get_chip(sku_id: int) -> ChipSpec:
    return CHIP_CATALOG[sku_id - 1]


def get_cooling(tier_id: int) -> CoolingTierSpec:
    return COOLING_TIERS[tier_id - 1]


def get_scenario(scen_id: int) -> ScenarioSpec:
    return SCENARIOS[scen_id - 1]


def effective_tps(chip: ChipSpec, workload_id: int, use_fp4: int, pd_mult: float, fp4_mult: float) -> float:
    base = (chip.tps_chat, chip.tps_reasoning, chip.tps_agentic, chip.tps_batch)[workload_id - 1]
    prec_boost = fp4_mult if (use_fp4 == 1 and chip.native_fp4 == 1) else 1.0
    # Apply MoE domain factor on Reasoning (2) and Agentic (3) frontier workloads
    domain = chip.moe_domain_factor if workload_id in (2, 3) else (0.85 + 0.15 * chip.moe_domain_factor)
    return base * prec_boost * pd_mult * domain


def run_model(overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run full 40-quarter deterministic simulation matching the exact Excel formulas."""
    inp = dict(DEFAULT_INPUTS)
    if overrides:
        inp.update(overrides)

    mode = int(inp["operating_mode"])
    has_propco = 1 if mode in (1, 3, 4) else 0
    has_opco = 1 if mode in (1, 2, 3) else 0
    is_leased_colo = 1 if mode == 2 else 0
    is_token_mode = 1 if mode == 3 else 0
    is_pure_propco = 1 if mode == 4 else 0

    chip1 = get_chip(int(inp["primary_chip_id"]))
    chip2 = get_chip(int(inp["refresh_chip_id"]))
    cool = get_cooling(int(inp["cooling_tier_id"]))
    scen = get_scenario(int(inp["scenario_id"]))

    gpu_life_q = int(inp["gpu_useful_life_yrs"]) * 4
    shell_life_q = int(inp["shell_life_yrs"]) * 4
    mep_life_q = int(inp["mep_life_yrs"]) * 4
    contract_q = int(inp["contract_term_qtrs"])
    build_q = int(inp["build_quarters"])

    # Cooling compatibility auto-retrofit logic
    needs_retrofit_g1 = 1 if (has_opco and chip1.rack_it_kw > cool.max_rack_kw_native) else 0
    eff_pue = cool.base_pue - (0.08 if (needs_retrofit_g1 and cool.tier_id == 1) else 0.0)
    retrofit_capex_mw = 0.75 if (needs_retrofit_g1 and cool.tier_id == 1) else (0.35 if needs_retrofit_g1 else 0.0)
    slab_upgrade_mw = (
        0.18 if (has_opco and max(chip1.rack_weight_kg, chip2.rack_weight_kg) > cool.slab_rating_kg) else 0.0
    )

    # Tax multiplier on non-exempt equipment share
    eff_sales_tax_mult = 1.0 + inp["sales_tax_rate"] * (1.0 - inp["dc_tax_exemption_pct"])

    # Facility $/MW build cost (before IDC)
    land_mw = inp["land_interconnect_m_mw"] * scen.capex_mult
    shell_mw = inp["core_shell_m_mw"] * scen.capex_mult + slab_upgrade_mw
    mep_mw = (
        (inp["base_mep_m_mw"] * cool.mep_capex_mult + cool.cdu_piping_m_per_mw + retrofit_capex_mw)
        * scen.capex_mult
        * eff_sales_tax_mult
    )
    total_fac_mw = land_mw + shell_mw + mep_mw

    # Phase RFS quarters shifted by scenario delay
    rfs_qs = [
        int(inp["phase1_rfs_q"]) + scen.delay_quarters,
        int(inp["phase2_rfs_q"]) + scen.delay_quarters,
        int(inp["phase3_rfs_q"]) + scen.delay_quarters,
    ]
    phase_mws = [float(inp["phase1_mw"]), float(inp["phase2_mw"]), float(inp["phase3_mw"])]
    refresh_rfs_qs = [rq + contract_q for rq in rfs_qs]  # Year 6 refresh per tranche

    # Compute racks & BOM per Critical IT MW for Gen 1 and Gen 2
    compute_kw_per_mw = 1000.0 * inp["compute_it_share"]
    racks_per_mw_g1 = compute_kw_per_mw / chip1.rack_it_kw
    racks_per_mw_g2 = compute_kw_per_mw / chip2.rack_it_kw
    it_capex_per_mw_g1 = (
        racks_per_mw_g1 * (chip1.hw_bom_m_rack + chip1.integ_bom_m_rack) * scen.capex_mult * eff_sales_tax_mult
    )
    # Repowering busway/CDU delta if Gen-2 rack kW exceeds Gen-1 rack kW
    repower_mep_mw = max(0.0, (chip2.rack_it_kw - chip1.rack_it_kw) / 100.0) * 0.45 * scen.capex_mult
    it_capex_per_mw_g2 = (
        racks_per_mw_g2 * (chip2.hw_bom_m_rack + chip2.integ_bom_m_rack) * scen.capex_mult * eff_sales_tax_mult
    )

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

    # Arrays (length 40, index 0..39 for Q1..Q40)
    def z():
        return np.zeros(N_QUARTERS, dtype=float)

    active_it_mw = z()
    g1_active_mw = z()
    g2_active_mw = z()
    g1_in_contract_mw = z()
    g1_post_contract_mw = z()
    g2_in_contract_mw = z()

    fac_land_shell_add = z()
    fac_mep_add = z()
    it_g1_gaap_add = z()
    it_g2_gaap_add = z()
    hw_deposit_paid = z()
    hw_deposit_applied = z()
    new_rpo_bookings = z()
    prepay_cash_in = z()
    prepay_rev_amort = z()
    new_rou_add = z()

    # Populate tranche schedules
    q_disc = inp["asc842_discount_rate"] / 4.0
    lease_term_q = int(inp["colo_lease_term_qtrs"])
    pv_factor_1kw = (1.0 - (1.0 + q_disc) ** (-lease_term_q)) / q_disc if q_disc > 0 else float(lease_term_q)

    for p_idx in range(3):
        mw = phase_mws[p_idx]
        rq = rfs_qs[p_idx]  # 1-indexed quarter
        ref_q = refresh_rfs_qs[p_idx]

        # Facility construction S-curve over build_q quarters ending at rq (if has_propco)
        if has_propco:
            start_bq = max(1, rq - build_q + 1)
            n_bq = rq - start_bq + 1
            for q1 in range(start_bq, rq + 1):
                if 1 <= q1 <= N_QUARTERS:
                    fac_land_shell_add[q1 - 1] += mw * (land_mw + shell_mw) / n_bq
                    fac_mep_add[q1 - 1] += mw * mep_mw / n_bq

        # Active IT MW from rq onward
        for q1 in range(rq, N_QUARTERS + 1):
            active_it_mw[q1 - 1] += mw
            if has_opco:
                if int(inp["enable_yr6_refresh"]) == 1 and q1 >= ref_q:
                    g2_active_mw[q1 - 1] += mw
                    if q1 < ref_q + contract_q:
                        g2_in_contract_mw[q1 - 1] += mw
                else:
                    g1_active_mw[q1 - 1] += mw
                    if q1 < rq + contract_q:
                        g1_in_contract_mw[q1 - 1] += mw
                    else:
                        g1_post_contract_mw[q1 - 1] += mw

        # Leased Colo ASC 842 ROU addition at rq (Mode 2)
        if is_leased_colo and 1 <= rq <= N_QUARTERS:
            qtr_rent_m = mw * 1000.0 * inp["colo_rent_kw_mo"] * 3.0 / 1e6
            new_rou_add[rq - 1] += qtr_rent_m * pv_factor_1kw

        # Gen 1 IT procurement & RPO/Prepay
        if has_opco and 1 <= rq <= N_QUARTERS:
            g1_cap = mw * it_capex_per_mw_g1
            it_g1_gaap_add[rq - 1] += g1_cap
            dep_q = max(1, rq - 2)
            dep_amt = g1_cap * inp["hw_vendor_deposit_pct"]
            hw_deposit_paid[dep_q - 1] += dep_amt
            hw_deposit_applied[rq - 1] += dep_amt

            if not is_token_mode:
                # Committed 5-yr contract TCV & upfront prepay
                chips_tranche = mw * racks_per_mw_g1 * chip1.chips_per_rack * (1.0 - inp["rma_spare_buffer"])
                qtr_comm_rev = (
                    chips_tranche
                    * inp["committed_share"]
                    * HOURS_PER_QTR
                    * chip1.committed_rate_hr
                    * scen.price_mult
                    / 1e6
                )
                tcv = qtr_comm_rev * contract_q
                sign_q = max(1, rq - 1)
                new_rpo_bookings[sign_q - 1] += tcv
                prepay = g1_cap * inp["committed_share"] * inp["customer_prepay_pct"]
                prepay_cash_in[sign_q - 1] += prepay
                for k in range(rq, min(N_QUARTERS + 1, rq + contract_q)):
                    prepay_rev_amort[k - 1] += prepay / contract_q

        # Gen 2 Refresh IT procurement & RPO/Prepay at ref_q
        if has_opco and int(inp["enable_yr6_refresh"]) == 1 and 1 <= ref_q <= N_QUARTERS:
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
                qtr_comm_rev2 = (
                    chips_tranche2
                    * inp["committed_share"]
                    * HOURS_PER_QTR
                    * chip2.committed_rate_hr
                    * scen.price_mult
                    / 1e6
                )
                tcv2 = qtr_comm_rev2 * contract_q
                sign_q2 = max(1, ref_q - 1)
                new_rpo_bookings[sign_q2 - 1] += tcv2
                prepay2 = g2_cap * inp["committed_share"] * inp["customer_prepay_pct"]
                prepay_cash_in[sign_q2 - 1] += prepay2
                for k in range(ref_q, min(N_QUARTERS + 1, ref_q + contract_q)):
                    prepay_rev_amort[k - 1] += prepay2 / contract_q

    # Physical arrays across Q1..Q40
    utility_mw = active_it_mw * eff_pue
    compute_racks = np.where(
        has_opco,
        g1_active_mw * racks_per_mw_g1 + g2_active_mw * racks_per_mw_g2,
        active_it_mw * (1000.0 * inp["compute_it_share"] / 138.0),
    )
    inrow_cdus = np.where(
        cool.tier_id >= 3,
        np.ceil(g1_active_mw * racks_per_mw_g1 / max(1, chip1.racks_per_cdu))
        + np.ceil(g2_active_mw * racks_per_mw_g2 / max(1, chip2.racks_per_cdu)),
        np.where(cool.tier_id == 2, compute_racks * 0.5, 0.0),
    )
    spine_storage_racks = compute_racks * 0.14
    eff_width_racks = (
        (
            (g1_active_mw * racks_per_mw_g1 * chip1.width_mult + g2_active_mw * racks_per_mw_g2 * chip2.width_mult)
            if has_opco
            else compute_racks
        )
        * (1.0 + cool.sidecar_slot_penalty)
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

    spot_util = np.clip(inp["spot_base_util"] + scen.spot_util_delta, 0.25, 0.98)
    infer_util = np.clip(inp["inference_fleet_util"] + scen.spot_util_delta, 0.25, 0.90)
    blended_util = np.where(
        active_it_mw > 0,
        (inp["inference_fleet_util"] + scen.spot_util_delta)
        if is_token_mode
        else (inp["committed_share"] * 1.0 + (1.0 - inp["committed_share"]) * spot_util if has_opco else 0.95),
        0.0,
    )
    blended_util = np.clip(blended_util, 0.0, 0.98)

    thermal_lf = (
        (
            chip1.infer_load_factor
            if is_token_mode
            else (0.65 * chip1.train_load_factor + 0.35 * chip1.infer_load_factor)
        )
        if has_opco
        else 0.80
    )
    metered_mwh = active_it_mw * np.where(active_it_mw > 0, blended_util, 0.0) * thermal_lf * eff_pue * HOURS_PER_QTR

    # Token output (Billions of tokens per quarter)
    tokens_bn_qtr = (
        ((billable_chips_g1 * tps_g1 + billable_chips_g2 * tps_g2) * infer_util * (HOURS_PER_QTR * 3600.0) / 1e9)
        if has_opco
        else z()
    )

    # Power price $/MWh with annual escalator
    blended_base_mwh = (
        (1.0 - inp["btm_gas_share"]) * inp["grid_power_mwh"] + inp["btm_gas_share"] * inp["btm_power_mwh"]
    ) * scen.power_price_mult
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
    propco_power_pass_m = (power_cost_m * inp["propco_nnn_passthrough"]) if is_pure_propco else z()
    propco_xconn_m = (compute_racks * inp["cross_connect_rack_mo"] * 3.0 / 1e6) if is_pure_propco else z()

    sec_retain = np.clip(inp["secondary_rate_retain"] + scen.post_contract_retain_delta, 0.20, 0.95)
    comm_compute_rev_m = z()
    spot_compute_rev_m = z()
    token_api_rev_m = z()

    if has_opco and not is_token_mode:
        g1_in_chips = g1_in_contract_mw * racks_per_mw_g1 * chip1.chips_per_rack * (1.0 - inp["rma_spare_buffer"])
        g1_post_chips = g1_post_contract_mw * racks_per_mw_g1 * chip1.chips_per_rack * (1.0 - inp["rma_spare_buffer"])
        g2_in_chips = g2_in_contract_mw * racks_per_mw_g2 * chip2.chips_per_rack * (1.0 - inp["rma_spare_buffer"])
        g2_post_mw = np.maximum(0.0, g2_active_mw - g2_in_contract_mw)
        g2_post_chips = g2_post_mw * racks_per_mw_g2 * chip2.chips_per_rack * (1.0 - inp["rma_spare_buffer"])

        comm_compute_rev_m = (
            g1_in_chips * inp["committed_share"] * HOURS_PER_QTR * chip1.committed_rate_hr * scen.price_mult
            + g2_in_chips * inp["committed_share"] * HOURS_PER_QTR * chip2.committed_rate_hr * scen.price_mult
        ) / 1e6

        spot_compute_rev_m = (
            g1_in_chips
            * (1.0 - inp["committed_share"])
            * HOURS_PER_QTR
            * spot_util
            * chip1.ondemand_rate_hr
            * scen.price_mult
            + g2_in_chips
            * (1.0 - inp["committed_share"])
            * HOURS_PER_QTR
            * spot_util
            * chip2.ondemand_rate_hr
            * scen.price_mult
            + g1_post_chips * HOURS_PER_QTR * spot_util * chip1.committed_rate_hr * sec_retain * scen.price_mult
            + g2_post_chips * HOURS_PER_QTR * spot_util * chip2.committed_rate_hr * sec_retain * scen.price_mult
        ) / 1e6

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
    cash_billed_rev_m = np.maximum(0.0, total_rev_m - prepay_rev_amort)

    # RPO & Deferred Revenue Roll-Forwards
    rpo_beg, rpo_end, def_rev_beg, def_rev_end = z(), z(), z(), z()
    for q in range(N_QUARTERS):
        rpo_beg[q] = rpo_end[q - 1] if q > 0 else 0.0
        rpo_end[q] = max(0.0, rpo_beg[q] + new_rpo_bookings[q] - comm_compute_rev_m[q])
        def_rev_beg[q] = def_rev_end[q - 1] if q > 0 else 0.0
        def_rev_end[q] = max(0.0, def_rev_beg[q] + prepay_cash_in[q] - prepay_rev_amort[q])

    # Maintenance CapEx
    maint_capex_m = total_rev_m * inp["maint_capex_pct_rev"]

    # Debt & IDC Setup (PropCo Loan, GPU DDTL, Preferred Equity)
    propco_rate_q = (inp["base_sofr"] + (inp["propco_spread_bps"] + scen.debt_spread_delta_bps) / 10000.0) / 4.0
    ddtl_rate_q = (inp["base_sofr"] + (inp["ddtl_spread_bps"] + scen.debt_spread_delta_bps) / 10000.0) / 4.0
    pref_rate_q = inp["pref_pik_div_rate"] / 4.0

    eff_pref_share = inp["pref_share_of_fac"] if (has_propco and int(inp["enable_pref_equity"]) == 1) else 0.0
    eff_propco_ltc = min(inp["propco_max_ltc"], 1.0 - eff_pref_share - 0.05) if has_propco else 0.0

    propco_debt_beg, propco_debt_draw, propco_debt_repay, propco_debt_end = z(), z(), z(), z()
    cap_idc_m, propco_cash_int_m = z(), z()
    pref_beg, pref_draw, pref_pik, pref_cash_div, pref_end = z(), z(), z(), z(), z()

    ddtl_beg, ddtl_draw, ddtl_repay, ddtl_end, ddtl_cash_int_m = z(), z(), z(), z(), z()
    debt_fees_paid, unamort_fees_beg, fee_amort_m, unamort_fees_end = z(), z(), z(), z()

    first_rfs_q = rfs_qs[0]
    last_rfs_q = rfs_qs[2]

    for q in range(N_QUARTERS):
        q1 = q + 1
        # PropCo Debt & IDC (IDC capitalizes while construction tranches are pre-RFS, based on beg debt)
        propco_debt_beg[q] = propco_debt_end[q - 1] if q > 0 else 0.0
        raw_fac_spend = fac_land_shell_add[q] + fac_mep_add[q]
        in_build_share = 1.0 if q1 < first_rfs_q else (0.5 if q1 < last_rfs_q else 0.0)
        cap_idc_m[q] = propco_debt_beg[q] * propco_rate_q * in_build_share
        propco_cash_int_m[q] = propco_debt_beg[q] * propco_rate_q * (1.0 - in_build_share)

        tot_fac_cap_q = raw_fac_spend + cap_idc_m[q]
        propco_debt_draw[q] = tot_fac_cap_q * eff_propco_ltc
        # Scheduled amortization starts once all 3 phases reach RFS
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

        # GPU DDTL SPV Debt (drawn against net unprepaid IT CapEx at RFS; amortized over ddtl_amort_qtrs)
        ddtl_beg[q] = ddtl_end[q - 1] if q > 0 else 0.0
        it_add_q = it_g1_gaap_add[q] + it_g2_gaap_add[q]
        net_unprepaid_it = it_add_q * (
            1.0 - (inp["committed_share"] * inp["customer_prepay_pct"] if not is_token_mode else 0.0)
        )
        ddtl_draw[q] = net_unprepaid_it * inp["ddtl_advance_rate"] if has_opco else 0.0
        ddtl_cash_int_m[q] = ddtl_beg[q] * ddtl_rate_q

        # Cohort-exact straight-line DDTL repayment over ddtl_amort_qtrs starting 1 qtr after draw
        sched_ddtl_rep = 0.0
        amort_n = int(inp["ddtl_amort_qtrs"])
        for past_q in range(max(0, q - amort_n), q):
            sched_ddtl_rep += ddtl_draw[past_q] / amort_n
        ddtl_repay[q] = min(ddtl_beg[q] + ddtl_draw[q], sched_ddtl_rep)
        ddtl_end[q] = ddtl_beg[q] + ddtl_draw[q] - ddtl_repay[q]

        # Debt Issuance Fees
        unamort_fees_beg[q] = unamort_fees_end[q - 1] if q > 0 else 0.0
        debt_fees_paid[q] = (propco_debt_draw[q] + ddtl_draw[q]) * inp["debt_upfront_fee_pct"]
        fee_amort_n = int(inp["fee_amort_qtrs"])
        sched_fee_am = 0.0
        for past_q in range(max(0, q - fee_amort_n + 1), q + 1):
            sched_fee_am += debt_fees_paid[past_q] / fee_amort_n
        fee_amort_m[q] = min(unamort_fees_beg[q] + debt_fees_paid[q], sched_fee_am)
        unamort_fees_end[q] = unamort_fees_beg[q] + debt_fees_paid[q] - fee_amort_m[q]

    # Book Straight-Line Depreciation (starts strictly at Phase RFS, never during CIP!)
    fac_shell_da = z()
    fac_mep_da = z()
    it_book_da = z()
    tax_depr_m = z()

    # Track total per-phase shell & MEP cost (including allocated IDC) placed in service at each phase RFS
    tot_raw_fac = float(np.sum(fac_land_shell_add + fac_mep_add))
    tot_idc = float(np.sum(cap_idc_m))
    idc_markup = (tot_raw_fac + tot_idc) / tot_raw_fac if tot_raw_fac > 0 else 1.0

    for p_idx in range(3):
        mw = phase_mws[p_idx]
        rq = rfs_qs[p_idx]
        ref_q = refresh_rfs_qs[p_idx]
        if has_propco and 1 <= rq <= N_QUARTERS:
            # Land (~34% of land+shell) is non-depreciable; depreciate shell over shell_life_q, MEP over mep_life_q
            shell_pis = mw * shell_mw * idc_markup
            mep_pis = mw * mep_mw * idc_markup
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + shell_life_q)):
                fac_shell_da[k] += shell_pis / shell_life_q
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + mep_life_q)):
                fac_mep_da[k] += mep_pis / mep_life_q
                tax_depr_m[k] += (shell_pis / 156.0) + (mep_pis / 60.0)

        if has_opco and 1 <= rq <= N_QUARTERS:
            g1_pis = it_g1_gaap_add[rq - 1]
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + gpu_life_q)):
                it_book_da[k] += g1_pis / gpu_life_q
            # Tax: Year-1 bonus + 20-qtr remainder
            bonus1 = g1_pis * inp["year1_bonus_depr_pct"]
            tax_depr_m[rq - 1] += bonus1
            for k in range(rq - 1, min(N_QUARTERS, rq - 1 + 20)):
                tax_depr_m[k] += (g1_pis - bonus1) / 20.0

        if has_opco and int(inp["enable_yr6_refresh"]) == 1 and 1 <= ref_q <= N_QUARTERS:
            g2_pis = it_g2_gaap_add[ref_q - 1]
            for k in range(ref_q - 1, min(N_QUARTERS, ref_q - 1 + gpu_life_q)):
                it_book_da[k] += g2_pis / gpu_life_q
            if has_propco:
                rep_pis = mw * repower_mep_mw
                for k in range(ref_q - 1, min(N_QUARTERS, ref_q - 1 + mep_life_q)):
                    fac_mep_da[k] += rep_pis / mep_life_q
            bonus2 = g2_pis * inp["year1_bonus_depr_pct"]
            tax_depr_m[ref_q - 1] += bonus2
            for k in range(ref_q - 1, min(N_QUARTERS, ref_q - 1 + 20)):
                tax_depr_m[k] += (g2_pis - bonus2) / 20.0

    # Maintenance CapEx depreciated over 20 qtrs
    maint_da = z()
    for q in range(N_QUARTERS):
        for k in range(q, min(N_QUARTERS, q + 20)):
            maint_da[k] += maint_capex_m[q] / 20.0
    fac_mep_da_tot = fac_mep_da + maint_da
    fac_book_da = fac_shell_da + fac_mep_da_tot

    # PP&E & Vendor Deposit Roll-Forwards
    fac_ppe_net_beg, fac_ppe_net_end = z(), z()
    it_ppe_net_beg, it_ppe_net_end = z(), z()
    vend_dep_beg, vend_dep_end = z(), z()
    capex_ap_beg, capex_ap_end = z(), z()

    tot_fac_cash_capex = fac_land_shell_add + fac_mep_add + cap_idc_m + maint_capex_m
    tot_it_gaap_add = it_g1_gaap_add + it_g2_gaap_add

    for q in range(N_QUARTERS):
        fac_ppe_net_beg[q] = fac_ppe_net_end[q - 1] if q > 0 else 0.0
        fac_ppe_net_end[q] = fac_ppe_net_beg[q] + tot_fac_cash_capex[q] - fac_book_da[q]

        it_ppe_net_beg[q] = it_ppe_net_end[q - 1] if q > 0 else 0.0
        it_ppe_net_end[q] = it_ppe_net_beg[q] + tot_it_gaap_add[q] - it_book_da[q]

        vend_dep_beg[q] = vend_dep_end[q - 1] if q > 0 else 0.0
        vend_dep_end[q] = vend_dep_beg[q] + hw_deposit_paid[q] - hw_deposit_applied[q]

        capex_ap_beg[q] = capex_ap_end[q - 1] if q > 0 else 0.0
        capex_ap_end[q] = tot_it_gaap_add[q] * inp["unpaid_capex_ap_pct"]

    cash_it_capex = hw_deposit_paid + (tot_it_gaap_add - hw_deposit_applied) - (capex_ap_end - capex_ap_beg)

    # ASC 842 Operating Lease Roll-Forward (Mode 2 Leased Colo)
    colo_rent_exp = (active_it_mw * 1000.0 * inp["colo_rent_kw_mo"] * propco_esc * 3.0 / 1e6) if is_leased_colo else z()
    colo_cash_rent = colo_rent_exp.copy()
    rou_beg, rou_amort, rou_end = z(), z(), z()
    lease_liab_beg, lease_liab_repay, lease_liab_end = z(), z(), z()

    for q in range(N_QUARTERS):
        rou_beg[q] = rou_end[q - 1] if q > 0 else 0.0
        lease_liab_beg[q] = lease_liab_end[q - 1] if q > 0 else 0.0
        imp_int = (lease_liab_beg[q] + new_rou_add[q]) * q_disc if is_leased_colo else 0.0
        lease_liab_repay[q] = min(lease_liab_beg[q] + new_rou_add[q], max(0.0, colo_cash_rent[q] - imp_int))
        rou_amort[q] = min(rou_beg[q] + new_rou_add[q], max(0.0, colo_rent_exp[q] - imp_int))
        lease_liab_end[q] = lease_liab_beg[q] + new_rou_add[q] - lease_liab_repay[q]
        rou_end[q] = rou_beg[q] + new_rou_add[q] - rou_amort[q]

    # Operating Costs ($M)
    dc_staff_m = active_it_mw * inp["dc_ops_staff_mw_yr"] / 4.0
    active_it_bom_m = (g1_active_mw * it_capex_per_mw_g1 + g2_active_mw * it_capex_per_mw_g2) if has_opco else z()
    rma_maint_m = active_it_bom_m * inp["rma_maint_pct_it"] / 4.0
    prop_tax_ins_m = (active_it_mw * inp["prop_tax_ins_mw_yr"] / 4.0) if has_propco else z()

    direct_cash_cogs = power_cost_m + water_cost_m + colo_rent_exp + dc_staff_m + rma_maint_m + prop_tax_ins_m
    gaap_cogs = direct_cash_cogs + fac_book_da
    gaap_gross_profit = total_rev_m - gaap_cogs
    burdened_compute_gp = gaap_gross_profit - it_book_da

    sre_staff_m = (total_rev_m * inp["sre_infra_pct_rev"]) if has_opco else z()
    tech_and_infra_m = it_book_da + sre_staff_m
    rd_m = (inp["rd_base_qtr_m"] + total_rev_m * inp["rd_pct_rev"]) if has_opco else z()
    sga_m = (1.50 if is_pure_propco else inp["sga_base_qtr_m"]) + total_rev_m * inp["sga_pct_rev"]

    cash_opex_below_gp = sre_staff_m + rd_m + sga_m
    tot_cash_costs = direct_cash_cogs + cash_opex_below_gp

    site_noi = total_rev_m - direct_cash_cogs
    adj_ebitda = total_rev_m - tot_cash_costs
    ebit = gaap_gross_profit - tech_and_infra_m - rd_m - sga_m  # Identical to adj_ebitda - fac_book_da - it_book_da

    tot_cash_interest = propco_cash_int_m + ddtl_cash_int_m
    ebt = ebit - tot_cash_interest - fee_amort_m

    # Book vs. Cash Taxes with NOL Carryforward & Deferred Tax Liability
    book_nol_beg, book_nol_end = z(), z()
    tax_nol_beg, tax_nol_end = z(), z()
    book_tax_prov, cash_tax_paid, def_tax_exp = z(), z(), z()
    dtl_beg, dtl_end = z(), z()

    tax_ebt = adj_ebitda - tax_depr_m - tot_cash_interest - fee_amort_m
    for q in range(N_QUARTERS):
        book_nol_beg[q] = book_nol_end[q - 1] if q > 0 else 0.0
        tax_nol_beg[q] = tax_nol_end[q - 1] if q > 0 else 0.0
        dtl_beg[q] = dtl_end[q - 1] if q > 0 else 0.0

        if ebt[q] < 0:
            book_nol_end[q] = book_nol_beg[q] - ebt[q]
            book_taxable = 0.0
        else:
            used_b = min(book_nol_beg[q], ebt[q])
            book_nol_end[q] = book_nol_beg[q] - used_b
            book_taxable = ebt[q] - used_b
        book_tax_prov[q] = book_taxable * inp["corp_tax_rate"]

        if tax_ebt[q] < 0:
            tax_nol_end[q] = tax_nol_beg[q] - tax_ebt[q]
            cash_taxable = 0.0
        else:
            used_t = min(tax_nol_beg[q], tax_ebt[q])
            tax_nol_end[q] = tax_nol_beg[q] - used_t
            cash_taxable = tax_ebt[q] - used_t
        cash_tax_paid[q] = cash_taxable * inp["corp_tax_rate"]

        raw_dtl_delta = book_tax_prov[q] - cash_tax_paid[q]
        # Floor DTL at 0 so net deferred tax assets aren't booked without valuation allowance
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
        ar_end[q] = cash_billed_rev_m[q] * (inp["ar_days"] / 91.25)
        ap_beg[q] = ap_end[q - 1] if q > 0 else 0.0
        ap_end[q] = tot_cash_costs[q] * (inp["ap_days"] / 91.25)

    # Cash Flow Statement & Zero-Circularity Common Equity Funding / Sweep
    cfo_ar = -(ar_end - ar_beg)
    cfo_ap = ap_end - ap_beg
    cfo_def_rev = def_rev_end - def_rev_beg
    cfo_lease_adj = rou_amort - lease_liab_repay

    cfo = (
        net_income
        + fac_book_da
        + it_book_da
        + fee_amort_m
        + cfo_lease_adj
        + def_tax_exp
        + cfo_ar
        + cfo_ap
        + cfo_def_rev
    )
    cfi = -(tot_fac_cash_capex + cash_it_capex)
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
        elif q1 > last_rfs_q + 2 and pre_common_cash > inp["cash_sweep_threshold_m"]:
            common_cash_dist[q] = (pre_common_cash - inp["cash_sweep_threshold_m"]) * inp["common_dist_sweep_pct"]

        cash_end[q] = pre_common_cash + common_eq_issued[q] - common_cash_dist[q]
        common_pic_end[q] = common_pic_beg[q] + common_eq_issued[q]
        ret_earn_end[q] = ret_earn_beg[q] + net_income_common[q] - common_cash_dist[q]

    cff = debt_pref_cff + common_eq_issued - common_cash_dist
    net_change_cash = cfo + cfi + cff

    # Balance Sheet Totals
    tot_assets = cash_end + ar_end + vend_dep_end + fac_ppe_net_end + it_ppe_net_end + rou_end + unamort_fees_end
    tot_liab = ap_end + capex_ap_end + def_rev_end + lease_liab_end + propco_debt_end + ddtl_end + dtl_end
    tot_equity = pref_end + common_pic_end + ret_earn_end
    tot_liab_eq = tot_liab + tot_equity
    bs_diff = tot_assets - tot_liab_eq

    # Credit, Covenant & REIT FFO/AFFO Metrics
    cfads = adj_ebitda - cash_tax_paid - maint_capex_m
    tot_debt_service = tot_cash_interest + propco_debt_repay + ddtl_repay
    dscr = np.divide(cfads, tot_debt_service, out=np.zeros_like(cfads), where=tot_debt_service > 0.01)
    tot_debt_end = propco_debt_end + ddtl_end
    debt_yield = np.divide(adj_ebitda * 4.0, tot_debt_end, out=np.zeros_like(adj_ebitda), where=tot_debt_end > 0.1)
    rpo_to_ddtl = np.divide(rpo_end, ddtl_end, out=np.zeros_like(rpo_end), where=ddtl_end > 0.1)

    ffo = net_income + fac_book_da
    affo = ffo - maint_capex_m

    # Valuation & Returns (Unlevered Project & Levered Common Equity)
    unlev_tax = np.maximum(0.0, ebit) * inp["corp_tax_rate"]
    unlev_fcf = ebit - unlev_tax + fac_book_da + it_book_da + cfo_ar + cfo_ap + cfo_def_rev + cfi

    # Terminal Value at Q40
    y10_noi = float(np.sum(site_noi[36:40]))
    y10_ebitda = float(np.sum(adj_ebitda[36:40]))
    salvage_val = float(fac_ppe_net_end[39] * 0.80 + active_it_bom_m[39] * inp["hw_salvage_pct"])
    if int(inp["terminal_method"]) == 2:
        term_ev = salvage_val
    elif is_pure_propco:
        term_ev = y10_noi / inp["exit_cap_rate"]
    else:
        term_ev = y10_ebitda * inp["exit_ebitda_mult"]

    unlev_cf_vec = unlev_fcf.copy()
    unlev_cf_vec[39] += term_ev

    # Levered Common Equity CF: -Contributions + Cash Distributions + Net Exit Equity
    tot_pref_invested = float(np.sum(pref_draw))
    pref_payoff = max(float(pref_end[39]), tot_pref_invested * inp["pref_moic_floor"]) if tot_pref_invested > 0 else 0.0
    net_exit_eq = max(0.0, term_ev + float(cash_end[39]) - float(tot_debt_end[39]) - pref_payoff)

    lev_cf_vec = -common_eq_issued + common_cash_dist
    lev_cf_vec[39] += net_exit_eq

    q_wacc = (1.0 + inp["wacc"]) ** 0.25 - 1.0
    q_ke = (1.0 + inp["cost_of_equity"]) ** 0.25 - 1.0

    q_u_irr = float(npf.irr(np.insert(unlev_cf_vec, 0, 0.0)))
    unlev_irr = (1.0 + q_u_irr) ** 4 - 1.0 if np.isfinite(q_u_irr) else 0.0
    unlev_npv = float(np.sum(unlev_cf_vec / ((1.0 + q_wacc) ** np.arange(1, N_QUARTERS + 1))))
    u_neg = float(-np.sum(np.minimum(0.0, unlev_cf_vec)))
    u_pos = float(np.sum(np.maximum(0.0, unlev_cf_vec)))
    unlev_moic = u_pos / u_neg if u_neg > 0 else 0.0

    q_l_irr = float(npf.irr(np.insert(lev_cf_vec, 0, 0.0)))
    lev_irr = (1.0 + q_l_irr) ** 4 - 1.0 if np.isfinite(q_l_irr) else 0.0
    lev_npv = float(np.sum(lev_cf_vec / ((1.0 + q_ke) ** np.arange(1, N_QUARTERS + 1))))
    l_neg = float(np.sum(common_eq_issued))
    l_pos = float(np.sum(common_cash_dist) + net_exit_eq)
    lev_moic = l_pos / l_neg if l_neg > 0 else 0.0

    # Stabilized Year 3 (Q9..Q12) Yield on Cost
    y3_noi = float(np.sum(site_noi[8:12]))
    init_dev_capex = float(np.sum(tot_fac_cash_capex[:12]) + np.sum(it_g1_gaap_add[:12]))
    yield_on_cost = y3_noi / init_dev_capex if init_dev_capex > 0 else 0.0

    return {
        "inp": inp,
        "chip1": chip1,
        "chip2": chip2,
        "cool": cool,
        "scen": scen,
        "eff_pue": eff_pue,
        "total_fac_mw": total_fac_mw,
        "racks_per_mw_g1": racks_per_mw_g1,
        "it_capex_per_mw_g1": it_capex_per_mw_g1,
        "tps_g1": tps_g1,
        "blended_tok_price": blended_tok_price,
        "active_it_mw": active_it_mw,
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
        "prepay_cash_in": prepay_cash_in,
        "prepay_rev_amort": prepay_rev_amort,
        "new_rpo_bookings": new_rpo_bookings,
        "rpo_beg": rpo_beg,
        "rpo_end": rpo_end,
        "def_rev_beg": def_rev_beg,
        "def_rev_end": def_rev_end,
        "power_cost_m": power_cost_m,
        "water_cost_m": water_cost_m,
        "colo_rent_exp": colo_rent_exp,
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
        "unlev_cf_vec": unlev_cf_vec,
        "lev_cf_vec": lev_cf_vec,
        "term_ev": term_ev,
        "net_exit_eq": net_exit_eq,
        "unlev_irr": unlev_irr,
        "unlev_npv": unlev_npv,
        "unlev_moic": unlev_moic,
        "lev_irr": lev_irr,
        "lev_npv": lev_npv,
        "lev_moic": lev_moic,
        "yield_on_cost": yield_on_cost,
    }
