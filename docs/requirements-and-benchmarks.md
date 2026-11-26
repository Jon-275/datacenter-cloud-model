# Market benchmark survey and requirements

[Documentation hub](README.md) · [Workbook guide](model-guide.md) · [Glossary](glossary.md) · [Calculation rules](model-methods.md)

## 1. Executive purpose

**Core thesis:** Institutional digital-infrastructure underwriting no longer prices square feet; it prices **megawatts (`MW`)**, **`$/GPU-hour`**, and **`$/1M tokens`** across one coupled physical-and-financial stack[6][7][8].

Because chip selection sets **token revenue capacity** and **rack `kW`, liquid cooling, slab load, and electrical CapEx** at the same time, GPUs and megawatts cannot be modeled independently[6][19][21]. This specification grounds the workbook's three commercial layers (**[PropCo](glossary.md#propco) Landlord**, **[OpCo](glossary.md#opco) GPU Cloud**, and **[Token Factory](glossary.md#token-factory)**) plus its pre-NTP permitting and corporate consolidation modules in primary SEC filings, grid tariffs, and silicon benchmarks[7][8].

### 1.1 Primary analysis lenses

- **Internal Strategic Finance and Deal Desk:** Tracks all-in `$/GPU-hr` and `$/1M token` [TCO](glossary.md#tco) by chip, compares self-build vs. colocation vs. rental options, reconciles deposit-to-[RFS](glossary.md#rfs) cash timing, and forecasts 3-statement liquidity[12][13][14].
- **Project Finance and External Lenders:** Sizes 4-constraint PropCo senior debt (`LTC`, `LTV`, `DSCR`, `Debt Yield`), [RPO](glossary.md#rpo)-gated GPU [DDTLs](glossary.md#ddtl), and [Perpetual Preferred](glossary.md#perpetual-preferred) equity, while tracking quarterly covenants and project vs. sponsor returns[1][4][10].

---

## 2. Public filings, grid tariffs and Wall Street benchmarks

### 2.1 Three economic layers (2025-2026)

Public filings and institutional research split the stack into three layers with distinct capital intensity, contract length, useful lives, and leverage[6][7]:

| Metric / Dimension | Layer 1: Data Center Facility ("PropCo" — Turnkey / Shell) | Layer 2: Neocloud / Compute Owner ("GPU Fleet Co") | Layer 3: Token Factory / Managed Inference | Vertically Integrated (Layers 1 + 2 + 3) |
|---|---|---|---|---|
| **Public & Private Comps** | Equinix (EQIX), Digital Realty (DLR), Applied Digital (APLD), Core Scientific (CORZ), TeraWulf (WULF), Hut 8 (HUT)[4][5][16] | CoreWeave (CRWV), Nebius (NBIS), IREN, Lambda, Crusoe[1][3][16] | OpenAI, Anthropic, Together AI, Fireworks, Baseten, Nebius Token Factory[3][7][16] | AWS, Microsoft, Alphabet, Meta, Oracle[6][7] |
| **Unit Sold** | Energized Critical IT kW / MW (triple-net lease; power passed through)[4][7] | Bare-metal GPU clusters or $/GPU-hr (take-or-pay or on-demand)[1][9] | API $/1M input & output tokens, fine-tuning, reserved endpoints[7][15] | Cloud services, tokens, and internal AI workloads[7] |
| **CapEx per Critical IT MW** | **$10M–$13M/MW** turnkey AI (70%+ MEP; +7–10% liquid-cooled); **~$5M/MW** powered shell; **~$584K/MW** powered land[4][6][10] | **$27M–$30M/MW** IT gear (GPUs, switches, optics, storage; ~300–550+ chips/MW by SKU)[7][9][22] | Minimal CapEx if renting GPUs (compute is COGS)[7] | **~$39M–$41M/MW** combined facility + GPU cluster[7] |
| **Annual Revenue per MW** | **$1.5M–$2.8M/MW/yr** (~$125–$230/kW-mo turnkey; ~$45/kW-mo shell)[4][7][10] | **$20M–$25M+/MW/yr** on 1–5 yr deals ($40M–$50M/MW annualized on short bursts)[3][7] | **~$40M–$44M/MW/yr** at ~60% utilization & ~$1.10/M blended tokens[7] | **~$44M/MW/yr** external equivalent[7] |
| **Project EBITDA / NOI Margin** | **85%–88%** Site NOI margin (triple-net)[4][7] | **80%–86%** project EBITDA; **~60%** corporate Adj. EBITDA (CRWV FY25)[7][9] | **~38%–40%** standalone EBITDA (~65%–70% compute gross margin)[7] | **~90%** project EBITDA (~77% EBIT)[7] |
| **Accounting Useful Life** | **25–40 yrs** shell; **10–15 yrs** MEP; **3–6 yrs** leasehold fit-out[1][7] | **4 yrs** (Nebius), **5 yrs** (Lambda), **6 yrs** (CoreWeave)[2][9][16] | N/A (if leased) | Blended facility (30 yr) + silicon (4–6 yr)[6][7] |
| **Contract Structure** | **10–20 yr** triple-net w/ 2–3% annual escalators (shortening to 4–6 yrs without IG credit)[4][6][10] | **1–6 yr** take-or-pay RPO (~5 yr wtd avg at CRWV) or spot; **20%–100%** CapEx prepays[1][3][16] | Usage-based consumption + committed-use discounts (CUDs)[15][16] | Internal captive demand + enterprise cloud commitments[6] |
| **Debt & Capital Stack** | **70%–80% LTC** project debt (SOFR + 200–300 bps w/ IG tenant) + preferred/JV equity[4][6][7] | **50%–80% LTV/LTC** GPU-backed DDTLs / ABS (SOFR + 225–500 bps) + customer prepays[1][6][9] | Venture/growth equity, revolver / cloud credits[16] | Corporate balance sheet + off-B/S SPV JVs (e.g., Meta/Blue Owl 80/20 JV)[6] |
| **Typical Payback / Returns** | **~9.0%–10.0%** turnkey Yield on Cost; **~6.5%–7.25%** shell YoC; ~8 yr unlevered / ~2.2 yr levered payback[6][7] | **1.6–2.2 yr** unlevered payback; **<1–1.2 yr** net of prepays/leverage; ~20%+ project IRR[3][7][16] | Driven by GPU utilization & token throughput efficiency[7] | **~1.5 yr** unlevered payback[7] |

---

### 2.2 Key disclosures from SEC filings

1. **CoreWeave (`Form S-1`, `FY2025 10-K`, `FY2026 10-Q`)**
   - **RPO backlog:** `98%` of FY2025 revenue (`$5.13B`) came from multi-year take-or-pay contracts (`~5`-year average duration)[1][9]. Year-end 2025 `RPO` reached `$60.7B` (`43%` months 1-24, `38%` months 25-48, `19%` months 49-84)[1][2].
   - **Customer prepayments:** `$8.2B` of deferred revenue at YE2025 funded cluster CapEx upfront and amortizes into revenue after `RFS`[2].
   - **Gross margin reporting split:** CoreWeave puts colocation rent, power, and site staff in *Cost of Revenue*, but puts **server, GPU, and switch depreciation** inside *Technology & Infrastructure* OpEx[1]. Reported GAAP Gross Margin (`~68%-74%`) therefore excludes hardware D&A[1][16].
   - **Power pipeline and uncommenced leases:** Discloses `850 MW` active power vs. `3.1 GW` contracted power at YE2025, `$38.5B+` of undiscounted uncommenced leases, and `$11.15B` of unpaid CapEx payables[1][2]. Across Microsoft, Meta, Oracle, Amazon, and Alphabet, uncommenced leases hit `$1.09 trillion` by mid-2026[6].
   - **GPU SPV DDTLs:** Bankruptcy-remote SPVs issue GPU-backed `DDTLs` that amortize inside contract life, with spreads tightening from `SOFR + 962 bps` to `SOFR + 225 bps` on investment-grade contracts[1][6].

2. **Nebius Group (`Form 6-K` / Q3 2026 Letter)**
   - **ACV and prepayment coverage:** Reports `>$25M/MW` annual contract value on Q3 2026 deals, `50%-100%+` upfront prepayment coverage of CapEx, and a `19`-month expected payback[3].
   - **4-year GPU life:** Depreciates GPUs straight-line over **4 years**, creating a `50%` higher annual D&A charge per dollar of hardware than a 6-year schedule[9][16].

3. **Applied Digital and Data Center REITs (`APLD`, `EQIX`, `DLR`)**
   - **Turnkey lease economics:** `APLD` reports `~$11B` of 15-year base lease value across `400 MW` at Polaris Forge 1 (`~$1.83M/MW/yr`), `85%-88%` Site NOI margin, and `$11M-$13M/MW` build cost[4].
   - **Project debt + preferred equity:** Combines `70%-80% LTC` project debt with `~$2.25M/MW` perpetual preferred equity (`12.75%` PIK/cash dividend and `1.80x` `MOIC` floor)[4].
   - **REIT cash-flow and JV metrics:** `EQIX` and `DLR` report `FFO`/`AFFO`, stabilized Yield on Cost, cross-connect fees, and unconsolidated hyperscale JVs (`xScale`, Meta/Blue Owl)[5][6].

---

### 2.3 Institutional Excel model archetypes

Institutional underwriting templates fall into two families that this workbook combines:

1. **Cluster TCO & Tokenomics Models (`SemiAnalysis` style):** Build `$/GPU-hr` cost from server/network [BOM](glossary.md#bom), rack `TDP`, `PUE`, power rates, colo rent or facility D&A, `RMA` spares, and `WACC`[8][9]. They link post-contract rate decay into token speed vs. interactivity curves and cluster IRR summaries[7][8][19].
2. **Infrastructure Project Finance Models (`Houlihan Lokey` style):** Compare powered land, shell, and turnkey builds using construction S-curves, electrical/cooling CapEx splits, transformer delays, and capitalized `IDC`[6][10]. Debt sizes dynamically across **LTC, LTV, sculpted DSCR, and Debt Yield** with cash sweeps and exit cap rates[10][11].

---

### 2.4 Pre-NTP permitting, utility collateral and corporate filings (2025-2026)

Recent `10-K`/`10-Q` filings and grid tariffs show how pre-construction collateral and corporate structure drive equity cash needs:

1. **Grid queue readiness and retail ESA collateral (`$300K-$550K/MW`):**
   - **FERC Order 2023-A and PJM Manual 14H:** Cluster queues require `$150K-$400K` study fees, Commercial Readiness Deposits (`$4,000/MW` at PJM `RD1`; `2x` study fee under FERC), rising upgrade security (`10%` at `DP1`, `20%` at `DP2`, `100%` at `PJM DP3`), `100%` site control, and `5%-20%` withdrawal penalties[34][35].
   - **Retail large-load tariffs:** ERCOT requires a `>=$100,000` study fee (`>=75 MW`), a `180-day` security clock, and `100%` transmission build collateral[37]. AEP Ohio `Schedule DCT` (`12-yr` term, `85%` demand ratchet) requires `50%` minimum-charge collateral for non-IG loads, while PPL `Schedule LP-6` requires `100%` upgrade security[36].
   - **Public operator escrows vs. L/Cs:** At Q3 2026, **CoreWeave** held `$963M` of security deposits, `$967M` restricted cash, and `$546M` lease L/Cs, while **TeraWulf** reported `$320.2M` of substation LOAs, `$435.9M` (`~$504K/MW`) of ESA collateral, and `$2.2M` of coal-plant cleanup `AROs` (`ASC 410-20`)[28][30]. **Applied Digital** carried `$507.6M` restricted cash, `$241.0M` L/Cs, and `$64.6M` transformer deposits, while **Core Scientific** replaced `$300M+` of cash escrows via a `$500M` HoldCo L/C line and booked `$422.7M` (`$961K/MW`) of `ASC 805-50` connection rights[29][31].
2. **Multi-campus SPVs, VIEs, JVs and Federal NOLs:**
   - **SPVs, consolidated VIEs and equity JVs:** **IREN** (`4.5 GW` secured power) funds GPU clusters in non-recourse SPVs (`SOFR+225 bps` + `$1.01B` prepay) alongside `$469.7M` of `ASC 805-50` connection intangibles, `~$6.75B` of HoldCo converts, and `$449.1M/yr` of corporate SG&A[32]. **Applied Digital** consolidates its `85%/15%` Macquarie campus VIE (`$495.5M` NCI)[29], while **Equinix** (`xScale`) and **Digital Realty** (`$16.74B` JV assets, `$769.4M` `ASC 970-360` pre-NTP land, `$267.8M/yr` capitalized interest/payroll) deconsolidate `65%-80%` JVs under the Equity Method and earn HoldCo fees[5][33].
   - **Federal NOL shields (`IRC Sec. 172`):** Bonus/MACRS tax depreciation builds large corporate NOL pools (**CoreWeave** `$4.5B` federal NOLs with a `$745M` Valuation Allowance; **IREN** `$1.73B` gross NOLs), capped at `80%` of annual taxable income[1][28][32].

---

## 3. Chip token performance and facility deployment benchmarks

Chip selection sets facility CapEx/MW, chips per megawatt, and token revenue per megawatt simultaneously[19][21][22].

### 3.1 Accelerator and rack reference matrix (2024-2027)

| Architecture / System | Chips per Unit / Scale-Up Domain | HBM Capacity & Bandwidth (per Chip / Rack) | Dense Compute per Chip (FP8 / FP4) | Power Envelope (Chip TDP / Rack IT kW) | Cooling Requirement & Heat Split | Physical Space, Rack Form Factor & Weight | Est. Deployed Cost & Chips per Critical IT MW |
|---|---|---|---|---|---|---|---|
| **NVIDIA HGX H100 / H200** (8-GPU Air Server) | 8 GPUs / node (NVLink 4: 900 GB/s/GPU)[23] | **H100:** 80 GB @ 3.35 TB/s; **H200:** 141 GB HBM3e @ 4.8 TB/s (1.1 TB/node)[23] | ~2.0 PF FP8; no native FP4[23] | 700 W/GPU; ~10.2 kW/node; **30–42 kW/rack** (3–4 nodes)[16][23] | **100% Air-cooled** (CRAH/hot-aisle); PUE **1.30–1.45**[6][23] | 42U–48U 19" EIA rack (`600×1,200 mm`); ~750–950 kg; raised-floor compatible | ~$250K–$400K/node; **~24–28 racks (~650–780 GPUs)/MW**[9][23] |
| **NVIDIA DGX / HGX B200 & B300** (8-GPU Modular) | 8 GPUs / 10U node (NVLink 5: 1.8 TB/s/GPU)[21][23] | **B200:** 180–192 GB @ 8 TB/s; **B300:** ~262–288 GB HBM3e @ 8 TB/s (2.1–2.3 TB/node)[23] | **B200:** 4.5 PF FP8 / 9 PF FP4; **B300:** 5 PF FP8 / 13.5–15 PF FP4[21][23] | 1,000–1,200 W/GPU; **~14.0–14.3 kW/node**; **42–60 kW/rack**[7][22][23] | **Air-cooled** (up to ~50 kW/rack) or **DLC** option; PUE **1.20–1.35**[7][22] | 10U air (or 4U DLC) in 48U rack; fits retrofitted high-density air halls | ~$450K–$550K/node + ~10% gear; **~58 nodes (~464 GPUs)/MW**[7][23] |
| **NVIDIA GB200 NVL72** (Rack-Scale) | **72 GPUs + 36 Grace CPUs** in 1 NVLink 5 domain (130 TB/s rack)[21] | 186 GB/GPU (**13.4 TB HBM3e/rack**) @ 8 TB/s + 17 TB LPDDR5X[21][23] | 5 PF FP8 / **10 PF dense FP4** per GPU (720 PF dense FP4/rack)[21] | ~1,200 W/GPU; **120–132 kW/rack** (6–8 × 33 kW 50V DC shelves)[21] | **Mandatory DLC** (~85–90% liquid / 10–15% room air); PUE **1.15–1.22**[21][23] | 48U MGX Oberon (`600–750×1,200 mm`); **~1,500+ kg wet**; slab-on-grade + CDU slots[21] | ~$3.1M bare / **~$3.9M deployed/rack**; **~7.5 racks (~540 GPUs)/MW**[21] |
| **NVIDIA GB300 NVL72** (Blackwell Ultra Rack) | **72 B300 GPUs + 36 Grace CPUs** in 1 NVLink 5 domain (130 TB/s; 72×800G NICs)[21] | **288 GB/GPU (20.7 TB HBM3e/rack)** @ 8 TB/s + 17 TB LPDDR5X (**37 TB fast mem**)[21] | 5 PF FP8 / **15 PF dense FP4** per GPU (1,080 PF/rack); **2× attention speed**[21] | Up to 1,400 W/GPU; **132–142 kW nominal, ~155 kW peak** (192 kW busway; supercap smoothing)[21] | **Mandatory DLC** (~90% to ASHRAE W45 water ≤45°C, 59–177 L/min; ~14 kW to air)[21] | 48U MGX Oberon; **~1,590 kg (3,505 lb) wet** (~21–24 kN/m² slab); 1.8 MW in-row CDU per 8 racks[21] | ~$4–5M bare / **~$5.7M deployed/rack**; **~7 racks (~504 GPUs)/MW**[21] |
| **NVIDIA Vera Rubin VR200 NVL72** (2026–27 Rack) | **72 Rubin GPUs + 36 Vera CPUs** in 1 NVLink 6 domain (216–260 TB/s)[22] | **288 GB HBM4/GPU (20.7 TB/rack)** @ **19.2–22 TB/s/GPU** + 54 TB LPDDR5X[22][23] | **17.5 PF dense FP8 / 35 PF dense NVFP4** per GPU (2,520 PF dense FP4/rack)[22] | 1.8–2.3 kW/GPU; **180–230 kW IT/rack** (plan **250–310 kW facility**; 4×110 kW or 800V DC)[22] | **100% fanless DLC** (compute + switches); ≤45°C inlet / 65°C outlet (**chiller-free capable**)[22] | 48U/52U MGX Oberon; **~1,800 kg (4,000 lb) wet**; 1.8 MW N+1 in-row CDUs mandatory[22] | Est. **$5M–$8M/rack**; **~4–5 racks (~288–360 GPUs)/MW**[22] |
| **AMD Instinct MI350X / MI355X** (CDNA 4 OAM) | 8 OAM / node; up to **64 GPUs/rack (air)** or **128 GPUs/rack (DLC)**[26] | **288 GB HBM3e @ 8.0 TB/s** per GPU (2.3 TB per 8-GPU node)[23][26] | 5.0 PF FP8 / **10.1 PF MXFP4** per MI355X GPU[26] | **MI355X:** 1,400 W TBP (DLC); **MI350X:** lower-TDP air SKU; **~50–180+ kW/rack**[23][26] | **Dual SKU:** Air-cooled (≤64 GPUs/rack) or **DLC** (PG-25 ≤43°C inlet, 2.1 L/min/OAM)[26] | Standard 19"/OCP UBB 2.0 servers (air) or high-density DLC racks[26] | Competitive $/TB HBM vs. HGX; **~450–550 GPUs/MW**[19][26] |
| **AMD Helios (MI455X)** (CDNA 5 Rack-Scale) | **72 MI455X GPUs + 18 Venice CPUs** in 1 UALink domain (260 TB/s)[26][27] | **432 GB HBM4/GPU (31 TB/rack)** @ **19.6 TB/s/GPU** (1.67 PB/s rack)[26][27] | ~20 PF FP8 / **~40 PF MXFP4** per GPU (2.9 EF MXFP4 / 1.4 EF FP8 per rack)[26][27] | Up to **2,500 W TBP/GPU**; **~200–240+ kW/rack** over 50V DC blind-mate bus[27] | **100% Liquid-cooled** blind-mate quick-disconnect trays[27] | **OCP Open Rack Wide (ORW) double-wide** rack — requires wider aisles & heavy slab rating[27] | Next-gen frontier rack; **~4–5 racks (~288–360 GPUs)/MW**[27] |
| **Google TPU v6e Trillium & TPU v7 Ironwood** | **v6e:** 256-chip 2D torus; **v7:** **9,216-chip 3D torus pod** (1.2 TB/s ICI + OCS)[20][24] | **v6e:** 32 GiB @ 1.64 TB/s; **v7:** **192 GiB HBM3e @ 7.37 TB/s** per chip[24] | **v6e:** 0.92 PF BF16; **v7:** **4.61 PF native FP8** (no native FP4 until TPUv8i)[20][24] | **v7:** **~1,000 W/chip** (**~10 MW per 9,216-chip pod**)[23][25] | **Liquid-cooled** custom Google pods (closed-loop DLC since TPUv3/v4)[23][25] | Custom hyperscale pod racks + optical circuit switch frames (~10 MW block sizing)[20][24] | Internal TCO ~$1.03/chip-hr; **~800–920 chips/MW**[20][23] |
| **AWS Trainium2 & Trainium3 UltraServers** | **Trn2:** 64-chip NeuronLink; **Trn3:** **64-chip (`NL32x2`) or 144-chip (`NL72x2`)**[23][25] | **Trn2:** 96 GiB @ 2.9 TB/s; **Trn3:** **144 GiB HBM3e @ 4.9 TB/s**[23][25] | **Trn2:** 1.3 PF FP8; **Trn3:** **2.52 PF dense FP8** per chip[23][25] | **Trn3:** **~1,000 W/chip** (~65–75 kW air SKU vs. ~150+ kW liquid SKU)[25] | **Flexible:** `NL32x2` **Air-cooled** (drop-in to existing halls) or `NL72x2` **Liquid-cooled**[25] | Air SKU avoids liquid-retrofit CapEx/delays; Liquid SKU maximizes pod density[25] | In-house ASIC BOM avoids merchant ~75% GPU margin (~$0.31–$0.38/hr per FP8 PF)[19][25] |

---

### 3.2 Five silicon-to-token performance rules

Open inference benchmarks (**SemiAnalysis InferenceX**) show why peak PFLOPS cannot be multiplied directly by hours to forecast token revenue[19][20]:

1. **Throughput (`tok/s/chip`) vs. interactivity (`tok/s/user`):** Fast streaming (`80-150+ tok/s/user`) shrinks batch size, lowering chip throughput and raising `$/1M tokens`, whereas offline batch (`15-25 tok/s/user`) maximizes chip output[19]:
   - *Dense 70B (`50 tok/s/user`):* Blackwell B200 reaches `~10,000 tok/s/GPU` (`>4x` Hopper H200) using NVFP4[19].
   - *Medium MoE (`120B @ 90 tok/s/user`):* `MI355X` delivers `~2.55M tok/s` per Utility MW (`~3.4x` `MI300X`)[19].
   - *Large MoE FP8 (`397B`):* `TPUv7` reaches `9,364 tok/s/chip` at `20 tok/s/user` and `$0.181/1M tokens` at `100 tok/s/user` vs. `$0.222` (`B200`) and `$0.276` (`B300`)[20].
   - *Frontier `670B-2.8T` MoE:* Rack-scale `GB200 NVL72` delivers up to `4.4x` per-GPU speed over 8-GPU `B200` at `125 tok/s/user`, and `GB300 NVL72` adds up to `2.83x` over `GB200` on `1.6T` models[21].
2. **Prefill vs. decode pricing:** Input prefill is compute-bound and gets cheaper at `60%-90%` prompt-cache hit rates[7][19]. Output decode is HBM-bandwidth-bound (`HBM_BW / Active_Weights`), which is why output tokens carry `4x-25x` higher API prices[7][23].
3. **The 2 TB node memory cliff:** An 8-GPU server holds `~2.3 TB` of HBM[21][26]. Frontier `1T+` MoE weights plus KV cache spill across slower network links on 8-GPU nodes, whereas 72-GPU racks (`13.4-31 TB` HBM) keep routing inside one fast domain[21][27].
4. **FP4 and serving-stack gains:** Native `FP4`/`MXFP4` roughly doubles weight capacity on Blackwell, Rubin, MI355X, and Helios (`TPUv7` is FP8-native)[20][21]. Prefill/decode disaggregation and multi-token prediction boost `tok/s/chip` by `1.5x-3x` on the same silicon[19][20].
5. **Nameplate `kW` vs. metered `MWh`:** Leases and switchgear scale with `100%` of rack nameplate `kW`[19][21]. Inference draws lower average power (`~65%-80%` thermal load factor vs. `~85%-95%` in training), cutting metered electricity bills without lowering fixed facility cost[19].

---

### 3.3 Facility cooling, space and slab tiers

| Facility Tier / Cooling Mode | Supported Rack Density | PUE & Water / Flow Profile | Facility MEP Build / Retrofit Impact | Space & Structural Slab Constraints | Compatible Chip SKUs |
|---|---|---|---|---|---|
| **Tier A: Legacy / Standard Air-Cooled Hall** | **10–45 kW/rack** (hard ceiling ~50 kW w/ containment)[6][23] | **PUE 1.35–1.50**; minimal rack water loop | Base build **~$9.5M–$11.0M/MW** (electrical ~54%, mech ~22%, shell ~14%, GC ~10%)[6] | Raised floor OK (`<1,000 kg/rack`); high white-space sq ft/MW (~5,000–8,000 sq ft/MW) | H100/H200, DGX B200/B300 (air), MI350X (air), Trainium3 `NL32x2` (air)[21][25][26] |
| **Tier B: Air Hall + Liquid-to-Air (L2A) Sidecar Retrofit** | **80–140 kW/compute rack** (derated across hall)[21][22] | **PUE 1.30–1.40** (rejects 100% heat back into room CRAHs)[21] | Adds **~$35K–$50K per 200 kW sidecar CDU**; avoids chilled-water piping retrofit[21] | Consumes adjacent rack footprints (+25%–50% rack slots); requires slab check (`1.6 t/rack`) & CRAH headroom[21] | Stopgap deployment of GB200/GB300 NVL72 or MI355X in dry colocation halls[21][22] |
| **Tier C: Chiller-Backed Direct Liquid Cooling (DLC)** | **120–250 kW/rack**[6][21][22] | **PUE 1.18–1.25**; ~90% liquid / ~10% air (GB300) or 100% liquid (Rubin)[21][22] | **~$11.3M–$13.0M/MW** (+7%–10% DLC MEP premium; mech rises to ~33% of build) + 1.8 MW in-row CDUs (N+1)[6][21][22] | **Slab-on-grade required** (`1,590–1,800 kg/rack`, `21–24+ kN/m²`); 1 CDU slot per 6–8 racks; compact white space (~2,500–3,500 sq ft/MW)[6][21][22] | GB200/GB300 NVL72, Vera Rubin NVL72, MI355X DLC, AMD Helios (requires ORW wide aisles), TPUv7, Trn3 `NL72x2`[21][22][27] |
| **Tier D: Warm-Water Chillerless DLC (`ASHRAE W45`)** | **130–250+ kW/rack**[21][22] | **PUE 1.10–1.16**; 40°C–45°C inlet water via dry/adiabatic coolers (`120–180 L/min/rack`)[4][21][22] | Eliminates heavy chiller tonnage in cool/temperate climates; larger pipe/pump sizing for higher flow & ~18 psi drop[4][21] | Same heavy slab-on-grade + exterior dry-cooler yard acreage; supports future 800V DC busbars[6][22] | GB300 NVL72 (W45), Vera Rubin NVL72 (45°C), MI355X (43°C), AMD Helios[21][22][26] |

---

## 4. Operator Strategic Finance and FP&A competency requirements

Strategic Finance, Capacity Finance, and Data Center FP&A roles at **CoreWeave, Lambda, Andromeda, OpenAI, Together AI, and Perplexity** test six core modeling skills[12][13][14]:

| Competency Area | Required Underwriting Capability |
|---|---|
| **1. Chip & Token Unit TCO** | Maintain all-in `$/GPU-hr` and `$/1M token` cost across Hopper, Blackwell, Rubin, Instinct, TPU, and Trainium generations[12][15][19]. |
| **2. Physics-to-Finance Ramp** | Map `Utility MW -> PUE -> Critical IT MW -> Rack kW & Slab -> CDUs -> RMA Spares -> Billable Chips -> Tokens`[9][13][17]. |
| **3. Cash vs. Accrual CapEx** | Separate vendor deposits, construction S-curves, CapEx payables, energization slips, and placed-in-service depreciation[10][12][13]. |
| **4. Backlog & Lease Accounting** | Model take-or-pay `RPO` waterfalls, upfront customer prepayments, `ASC 842` leases, and utility pass-through tariffs[1][13][15]. |
| **5. SPV Credit, JVs & Tax** | Size PropCo loans, `RPO`-gated GPU `DDTLs`, preferred equity, sales-tax exemptions, and bonus/`MACRS` `NOL` shields[4][12][18]. |
| **6. IC Packages & Audit Gates** | Deliver 4-page IC summaries (`IRR`, `NPV`, `MOIC`, `YoC`, breakevens), 2D sensitivities, and automated check gates[10][11][14]. |

---

## 5. How benchmarks map into the 17-tab workbook

Rather than repeating tab-by-tab instructions here, use the dedicated guides below to work with each modeled layer:

| Benchmark domain | Workbook tabs | Guide |
| --- | --- | --- |
| Five synthetic 100 MW deals & 4 stress cases | `Start Here`, `Inputs`, `Summary` | [Quick start](getting-started.md) · [Input reference](input-reference.md) |
| 9-chip 100 MW TCO, Pareto SLAs & cooling physics | `Unit Economics`, `Chip & Cooling Specs`, `Sensitivities` | [Workbook guide](model-guide.md) · [Calculation rules](model-methods.md) |
| Multi-campus SPVs, VIEs, JVs, L/Cs & Federal NOLs | `Corporate Roll-Up` (`Tab 7`) | [Corporate guide](model-guide.md#corporate-roll-up) |
| Queue deposits, Title V `NOx`, MPT slots & AROs | `Pre-NTP & Queue Security` (`Tab 9`) | [Schedule guide](workbook-schedules.md#pre-ntp-and-queue-security) |
| 40-quarter financial schedules & `CHK-01..13` | `Tabs 10-17`, `Checks` | [Calculation schedules](workbook-schedules.md) · [Glossary](glossary.md) |

## Sources

[1] https://www.sec.gov/Archives/edgar/data/1769628/000176962826000104/crwv-20251231.htm — CoreWeave, Inc. — FY2025 Form 10-K (SEC EDGAR)
[2] https://drops.mts.now/ai-capex/wiki/documents/coreweave-filings — CoreWeave SEC Filings, Annotated — AI Capex
[3] https://www.sec.gov/Archives/edgar/data/1513845/000110465926126008/tm2629571d1_ex99-2.htm — Nebius Group N.V. — Q3 2026 Shareholder Letter, Form 6-K Ex. 99.2 (SEC EDGAR)
[4] https://www.sec.gov/Archives/edgar/data/1144879/000114487926000036/apld_invxinvestorpresent.htm — Applied Digital Corp. — April 2026 Investor Presentation, Ex. 99.2 (SEC EDGAR)
[5] https://investor.equinix.com/sec-filings/annual-reports/content/0001101239-26-000075/0001101239-26-000075.pdf — Equinix, Inc. — FY2025 Annual Report & Form 10-K
[6] https://cdn.hl.com/pdf/2026/real-estate-data-center-update-october-2026.pdf — Houlihan Lokey — Data Center Update: Power, Politics, and Capital (Oct 2026)
[7] https://panteracapital.com/megawatts-to-margins — Pantera Capital — From Megawatts to Margins: AI Compute Supply Chain Unit Economics (Oct 2026)
[8] https://semianalysis.com/ai-cloud-tco-model — SemiAnalysis — AI Cloud & TCO Model: GPU Rental Economics & Cost of Ownership
[9] https://www.amcompute.com/blog/neocloud-business-model — American Compute — Neocloud Business Model and Unit Economics (Mar 2026)
[10] https://julianrsterling.com/templates/data-center-financial-model — Julian R. Sterling — Data Center Development Underwriting Model (Turnkey, Powered Shell, Powered Land)
[11] https://allfinancialmodels.com/data-centre-financial-model — AllFinancialModels — 15-Year Data Centre Project Finance Model Template
[12] https://job-boards.greenhouse.io/togetherai/jobs/5212018007?gh_src=033xxyju7us — Together AI — Strategic Finance Senior Associate, Compute (Job Description)
[13] https://jobs.ashbyhq.com/lambda/c9b27265-ffb4-482a-b778-2c572796b325 — Lambda — Senior FP&A Analyst, Data Center Finance (Job Description)
[14] https://builtin.com/job/finance-analyst-capacity-finance/9973713 — CoreWeave — Finance Analyst, Capacity Finance & Strategic Finance (Job Descriptions)
[15] https://jobs.ashbyhq.com/perplexity/39250c5d-1670-4a63-8a66-bfd495c85e6f — Perplexity — Strategic Finance Lead, Compute (Job Description)
[16] https://drops.mts.now/ai-capex/wiki/operators/neoclouds — Neoclouds Operator Comparison — AI Capex Wiki
[17] https://jobs.khoslaventures.com/companies/openai-3-3b1ed8d5-5b3a-45b4-af49-e30a27910b3b/jobs/59886848-strategic-finance-compute — OpenAI — Strategic Finance, Compute (Job Description)
[18] https://www.builtinsf.com/job/strategic-compute-finance-lead/9162568 — Andromeda — Strategic Compute Finance Lead (Job Description)
[19] https://inferencex.semianalysis.com/blog/inferencemax-open-source-inference-benchmarking — SemiAnalysis — InferenceMAX / InferenceX: Open Source Inference Benchmarking & Tokens per MW
[20] https://inferencex.semianalysis.com/blog/tpu-inferencex-full-steam — SemiAnalysis — TPUv7 Ironwood vs. Blackwell B200/B300 InferenceX Benchmarks (Sep 2026)
[21] https://enzu.com/nvidia-gb300-nvl72.php — NVIDIA GB300 NVL72 Price, Power, Cooling & Facility Specs (Sep 2026)
[22] https://enzu.com/nvidia-vera-rubin.php — NVIDIA Vera Rubin NVL72 Cost, Power, Liquid Cooling & Rack Specs (2026)
[23] https://safeguard.sh/resources/blog/ai-chips-compared-2026-nvidia-b200-h200-amd-mi355x-intel-gaudi-3-google-tpu-aws-trainium-every-metric — 2026 AI Accelerators Compared: H200, B200, GB300, MI355X, TPUv7, Trainium2/3 Specs
[24] https://docs.cloud.google.com/tpu/docs/tpu7x — Google Cloud Documentation — TPU7x (Ironwood) & Trillium Architecture Specs
[25] https://fsm.global/sg/article/rcms388860 — AWS Trainium3 vs. Nvidia GB300 vs. Google TPUv7 Power, Cooling & TCO Comparison
[26] https://www.amd.com/en/blogs/2025/amd-instinct-mi350-series-and-beyond-accelerating-the-future-of-ai-and-hpc.html — AMD Instinct MI350 Series (MI350X/MI355X) & MI400 Helios Rack-Scale Specifications
[27] https://www.amd.com/content/dam/amd/en/documents/solutions/ai/amd-helios-bro.pdf — AMD Helios AI Rack-Scale Solution (72x MI455X, HBM4, ORW Liquid Cooling) Datasheet
[28] https://www.sec.gov/Archives/edgar/data/1769628/000176962826000465/crwv-20260930.htm — CoreWeave, Inc. - Q3 2026 Form 10-Q (SEC EDGAR)
[29] https://www.sec.gov/Archives/edgar/data/1144879/000114487926000048/apld-20260531.htm — Applied Digital Corp. - FY2026 Form 10-K (SEC EDGAR)
[30] https://www.sec.gov/Archives/edgar/data/1083301/000162828026071671/wulf-20260930.htm — TeraWulf Inc. - Q3 2026 Form 10-Q (SEC EDGAR)
[31] https://www.sec.gov/Archives/edgar/data/1839341/000183934126000030/core-20260930.htm — Core Scientific, Inc. - Q3 2026 Form 10-Q (SEC EDGAR)
[32] https://www.sec.gov/Archives/edgar/data/1878848/000187884826000052/iren-20260630.htm — IREN Limited - FY2026 Form 10-K (SEC EDGAR)
[33] https://www.sec.gov/Archives/edgar/data/1297996/000110465926015365/dlr-20251231x10k.htm — Digital Realty Trust, Inc. - FY2025 Form 10-K (SEC EDGAR)
[34] https://www.federalregister.gov/documents/2024/04/16/2024-06563/improvements-to-generator-interconnection-procedures-and-agreements — FERC Order No. 2023-A - Improvements to Generator Interconnection Procedures and Agreements (89 FR 27006)
[35] https://www.pjm.com/-/media/DotCom/documents/manuals/archive/m14h/m14hv06-new-service-requests-cycle-process-08-19-2026.pdf — PJM Manual 14H: New Service Requests Cycle Process (Rev. 06, Aug 2026)
[36] https://www.pjm.com/-/media/DotCom/documents/ferc/filings/2026/20260910-er26-3380-000.pdf — PJM Large Load & Retail ESA Credit Support Filing (Docket ER26-3380-000, Sep 2026)
[37] https://www.ercot.com/files/docs/2025/12/24/Large-Load-Interconnection-Process-Q-A.pdf — ERCOT Large Load Interconnection Process (Planning Guide Sec. 9 / PGRR115 & Texas SB 6)
