# Data Center, Neocloud & AI Compute Financial Model — Market Survey & Requirements Specification

## 1. Executive Purpose

Modern digital infrastructure financial models no longer treat a data center as commercial real estate priced per square foot. Across SEC filings, investment banking coverage, institutional TCO models, and Strategic Finance / Infrastructure Finance job descriptions, underwriting has shifted to a **power-and-compute stack denominated in Megawatts (MW), $/GPU-hour, and $/Million Tokens**[6][7][8].

Because accelerator selection simultaneously dictates **token generation capacity** on the revenue side and **rack power density, liquid-cooling architecture, floor loading, and electrical CapEx** on the facility side, the model cannot treat "GPUs" or "Megawatts" as generic commodities[6][19][21]. To meet institutional underwriting and operator FP&A standards, our workbook models a **modular, three-layer value chain coupled to a physical Chip & Cooling Architecture Engine**—allowing the user to evaluate a standalone **Data Center Landlord (PropCo)**, a **Neocloud / GPU Fleet Operator (OpCo)**, an **Inference / Token Platform**, or a **Vertically Integrated Hyperscaler / AI Factory**[7][8].

### 1.1 Primary Analysis Lens: Internal Strategic Finance with External Lender Collaboration

- **Primary Spine — Internal Strategic Finance, Capacity Planning & Deal Desk:** Built from the operating company's perspective to own the cost base across campus builds and GPU clusters, maintain the all-in `$/GPU-hr` and `$/1M token` source-of-truth TCO by chip architecture, evaluate buy-vs-colocate-vs-rent decisions, reconcile PO-to-cash-to-RFS timing, and run integrated 3-statement liquidity and margin forecasts[12][13][14].
- **Secondary Overlay — Treasury & External Lender Underwriting:** Preserves institutional credit and project-finance transparency so the exact same model supports external debt and JV discussions—including Sources & Uses, 4-way PropCo loan sizing (`LTC`, `LTV`, `DSCR`, `Debt Yield`), RPO-gated GPU DDTL borrowing bases and rapid amortization, optional perpetual preferred equity (`PIK/cash` + `MOIC` floor), quarterly `CFADS` / `DSCR` / `RPO-to-Debt` covenant tracking, and Project vs. Sponsor `IRR`, `NPV`, and `MOIC`[1][4][10].

---

## 2. What Public Filings, Earnings & Wall Street Models Cover

### 2.1 The Three Economic Layers & Market Benchmarks (2025–2026)

Public disclosures and institutional research divide the stack into three distinct business models with sharply different capital intensity, contract duration, accounting lives, and financing structures[6][7]:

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

### 2.2 Key Disclosures & Mechanics from Public SEC Filings

1. **CoreWeave (Form S-1, FY2025 Form 10-K, FY2026 Forms 10-Q)**
   - **RPO & Revenue Visibility:** 98% of FY2025 revenue ($5.13B) came from multi-year committed take-or-pay contracts (~5-year weighted average duration)[1][9]. Remaining Performance Obligations (RPO) reached $60.7B at YE2025, disclosed as a maturity waterfall (43% months 1–24, 38% months 25–48, 19% months 49–84)[1][2].
   - **Customer Prepayments (Deferred Revenue):** $8.2B of current and non-current deferred revenue at YE2025 reduces net external financing needs during cluster buildout and amortizes ratably into revenue once capacity goes live[2].
   - **P&L Classification Divergence:** CoreWeave records colocation rent, power/utilities, facility staff, and power-installation depreciation in *Cost of Revenue*, while placing **server, GPU, switch, and networking depreciation** inside *Technology & Infrastructure* operating expense[1]. Consequently, reported GAAP Gross Margin (~68%–74%) excludes hardware depreciation and is non-comparable to operators that burden COGS with server D&A[1][16].
   - **Active vs. Contracted Power & Uncommenced Leases:** Tracks *Active Power* (850 MW across 43 sites at YE2025) vs. *Contracted Power* (3.1 GW at YE2025), alongside $38.5B+ of undiscounted *leases not yet commenced* (5–17 year terms) and $11.15B of CapEx incurred but unpaid at period-end[1][2]. Across Microsoft, Meta, Oracle, Amazon, and Alphabet, undiscounted leases not yet commenced reached $1.09 trillion by mid-2026[6].
   - **Delayed Draw Term Loans (DDTLs) & SPV Debt:** Hardware CapEx is financed via bankruptcy-remote SPVs (`CoreWeave Compute Acquisition Co.`) issuing DDTLs collateralized by GPUs and investment-grade customer contracts, with pricing compressing from SOFR + 962 bps on early facilities to SOFR + 225 bps on IG-rated DDTL 4.0, and principal amortization sculpted inside contract duration[1][6].

2. **Nebius Group (Form 6-K / Q3 2026 Shareholder Letter)**
   - **ACV per MW & Payback:** Reports *Annual Contract Value (ACV) per MW* (`>$25M/MW` on Q3 2026 deals vs. `$20M–$25M/MW` in Q2), *CapEx coverage from upfront customer prepayments* (`50%–60%` in Q2 rising above `100%` on 1yr+ Q3 deals), and *expected payback period* (`1 year 7 months` covering CapEx + OpEx)[3].
   - **Conservative Depreciation Benchmark:** Depreciates GPUs over **4 years** straight-line (creating a ~50% higher annual D&A charge per dollar of GPU CapEx than CoreWeave's 6-year schedule)[9][16].

3. **Applied Digital, AI Colocation Landlords & Data Center REITs (APLD, EQIX, DLR)**
   - **Campus Lease & Margin Disclosures (APLD Ex. 99.2):** Reports *Critical IT MW* (operating vs. under construction vs. utility pipeline), *aggregate base lease value excluding pass-through power* (e.g., ~$11B over 15 years for 400 MW at Polaris Forge 1 = ~$1.83M/MW/yr), *Site NOI Margin* (`85%–88%`), and *Development Cost per MW* (`$11M–$13M/MW`)[4].
   - **Structured Project + Preferred Waterfall (APLD / Macquarie):** Demonstrates modern PropCo capitalization: **70%–80% Loan-to-Cost (LTC)** project debt (80% for IG hyperscalers, 70% for sub-IG tenants), **~$2.25M/MW perpetual preferred equity** (12.75% PIK/cash dividend with rate step-ups after Year 5 and a 1.8x MOIC liquidation floor), and minimal net common equity from the developer post-refinancing/RFS[4].
   - **REIT Operating & Valuation Metrics (EQIX / DLR):** Focus on **FFO and AFFO** (distinguishing recurring maintenance CapEx from growth development CapEx), **Cash Yield on Cost** on stabilized vs. pre-stabilized developments, **MRR per cabinet / $/kW-month**, high-margin **interconnection / cross-connect revenue**, and **off-balance-sheet JV structures** (e.g., Equinix xScale, Meta/Blue Owl Hyperion)[5][6].

---

### 2.3 Institutional & Wall Street Excel Model Archetypes

Public and institutional models fall into two complementary designs that our workbook unifies:

1. **GPU Cloud & Cluster TCO Models (e.g., SemiAnalysis AI Cloud & TCO / Tokenomics Models)**
   - Builds bottoms-up **$/GPU-hr total cost of ownership** from server BOM, back-end/front-end networking (InfiniBand/Ethernet switches, transceivers, cabling), storage, rack TDP, PUE, power rate ($/kWh), colocation rent or self-build depreciation, RMA/spares/maintenance, and WACC[8][9].
   - Models **secondary-life residual value curves** (Year 1–4 contracted rate vs. Year 5–6+ re-leasing decay or salvage) and links into a **Tokenomics module** (`tokens/sec/chip` vs. `tok/s/user` interactivity, input/output ratios, prompt-cache hit rates) and a **Cluster 3-Statement + IRR/ROIC/DSCR summary**[7][8][19].

2. **Real Estate & Infrastructure Development Models (Houlihan Lokey / Project Finance Templates)**
   - Compares **Powered Land vs. Powered Shell vs. Turnkey Colocation** on the same campus footprint, modeling monthly construction S-curves, MEP vs. core-and-shell splits (electrical ~48%–54%, mechanical/liquid cooling ~22%–33%, shell ~9%–14%, GC fees ~10%), interconnection/transformer lead-time slips, behind-the-meter bridge generation, and capitalized construction interest (IDC)[6][10].
   - Sizes debt dynamically across **four lender constraints** simultaneously (**LTC, LTV, sculpted minimum DSCR, and Debt Yield**), modeling construction-to-term conversion, cash sweeps, and exit cap-rate valuation[10][11].

---

### 2.4 Pre-NTP Permitting, Utility Interconnection Collateral & Multi-Campus Corporate Filings (2025-2026)

Primary SEC EDGAR filings (`10-K`, `10-Q`) and federal/state utility dockets demonstrate that pre-construction permitting, utility collateral escrows, long-lead substation equipment slots, and multi-campus corporate consolidation materially shape cash requirements and equity returns:

1. **ISO/RTO Queue Readiness & Retail Large-Load ESA Collateral (`$300K-$550K/MW` Lockup):**
   - **FERC Order No. 2023 / 2023-A & PJM Manual 14H:** Generator and co-located BTM cluster queues require tiered study deposits (`$150K-$400K`), initial Commercial Readiness Deposits (`$4,000/MW` in PJM `RD1`; `2x` study deposit under FERC), escalating network-upgrade security (`10%` at `DP1` / Facilities Study, `20%` at `DP2` / `LGIA`, and `100%` at `PJM DP3`), `100%` exclusive site control, and `5%-20%` withdrawal forfeiture penalties[34][35].
   - **Retail Data Center Large-Load Tariffs (`ERCOT PGRR115 / TX SB 6`, `AEP Ohio DCT`, `PPL LP-6`):** ERCOT requires a `>=$100,000` large-load study fee (`>=75 MW`), a `180-day` post-study security/NTP clock, and `100%` transmission build security[37]. In PJM, **AEP Ohio `Schedule DCT`** (`12-yr` contract, `85%` min demand ratchet) requires collateral equal to `50%` of minimum charges unless investment-grade, while **PPL Electric `Schedule LP-6`** (`10-yr` term) requires security equal to `100%` of "but-for" interconnection upgrades[36].
   - **Public Balance Sheet Escrows vs. Revolving L/C Substitution:** Non-investment-grade operators carry large utility/lease deposits and restricted cash: **CoreWeave** reported `$963M` non-current security deposits, `$967M` restricted cash, and `$546M` lease Standby L/Cs at Q3 2026, while **TeraWulf** disclosed `$320.2M` of substation LOAs and `$435.9M` of utility ESA collateral (`~$504K/MW`) at its Muskie brownfield site alongside `$2.2M` of coal-plant environmental `ARO` (`ASC 410-20`)[28][30]. Similarly, **Applied Digital** carried `$507.6M` restricted cash, `$241.0M` utility/lease L/Cs, and `$64.6M` HV transformer/switchgear deposits, while **Core Scientific** replaced `$300M+` of cash utility escrows using a `$500M` HoldCo L/C facility and capitalized `$422.7M` (`$961K/MW`) of `ASC 805-50` power connection rights at Muskogee[29][31].
2. **Multi-Campus Corporate Consolidation, JVs, HoldCo Overhead & Federal NOLs:**
   - **Ring-Fenced SPVs, Consolidated VIEs & Unconsolidated REIT JVs:** **IREN** (`4.5 GW` secured power across BC Hydro and ERCOT) finances Microsoft Horizon clusters inside non-recourse SPVs (`SOFR+225 bps` / `5.96%` notes + `$1.01B` customer prepayment) while carrying `$469.7M` of `ASC 805-50` connection rights intangibles, `~$6.75B` of HoldCo convertible notes, and `$449.1M/yr` of unallocated corporate SG&A[32]. **Applied Digital** consolidates its `85%/15%` Macquarie campus VIE (`12.75%` PIK preferred, `1.80x` MOIC floor, `$495.5M` Noncontrolling Interest)[29], whereas **Equinix** (`xScale` `20%-34%` stakes) and **Digital Realty** (`$16.74B` gross unconsolidated JV assets, `$769.4M` pre-NTP land held for development under `ASC 970-360`, `$267.8M/yr` capitalized interest & development payroll) deconsolidate `65%-80%` of hyperscale campus equity under the Equity Method while earning HoldCo development and asset-management fees[5][33].
   - **Federal NOL Carryforwards (`IRC Sec. 172`):** Rapid Year-1 bonus/MACRS tax depreciation generates multi-billion corporate Federal NOL pools (**CoreWeave** `$4.5B` federal NOLs with a `$745M` Valuation Allowance; **IREN** `$1.73B` gross NOLs), subject to the post-TCJA `80%` taxable-income offset cap[1][28][32].

---

## 3. Chip Architecture Token Performance & Physical Deployment Benchmarks (Space, Cooling, Power)

Selecting a chip architecture simultaneously determines **(a) facility physical design and CapEx/MW**, **(b) how many accelerators fit inside a fixed megawatt envelope**, and **(c) token throughput, latency ceiling, and revenue per MW**[19][21][22].

### 3.1 Accelerator & Rack Architecture Reference Matrix (2024–2027)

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

### 3.2 Token Performance Mechanics: Translating Silicon into Tokens/MW and $/1M Tokens

Benchmark suites such as **SemiAnalysis InferenceX (formerly InferenceMAX)** demonstrate that raw peak TFLOPS cannot be multiplied directly by hours to forecast token revenue[19][20]. Our model must incorporate five technical-to-financial performance relationships:

1. **The Throughput (`tok/s/chip`) vs. Interactivity (`tok/s/user`) Pareto Frontier:**
   - Serving users at high interactivity (`80–150+ tok/s/user` for real-time coding and agent loops) restricts batch concurrency, lowering aggregate `tok/s/chip` and increasing `$/1M tokens`; batch/offline workloads (`15–25 tok/s/user`) maximize `tok/s/chip` and minimize unit cost[19].
   - **Benchmark Anchors:**
     - *Dense 70B (Llama 3.3 70B @ 50 tok/s/user):* Blackwell B200 achieves ~10,000 tok/s/GPU (>4× Hopper H200) using NVFP4[19].
     - *Medium Reasoning MoE (gpt-oss 120B, 1K in / 8K out, MX4 @ 90 tok/s/user):* **AMD MI355X processes ~2,550,000 tok/s per provisioned Utility MW** vs. **~750,000 tok/s per Utility MW on MI300X** (~3.4× output per facility MW)[19].
     - *Large MoE FP8 (Qwen3.5 397B, 8K in / 1K out):* At 20 tok/s/user, **TPUv7 Ironwood hits 9,364 tok/s/chip** vs. **8,903 (B200)** and **8,925 (B300)**; at 100 tok/s/user, lower ASIC BOM drives external TCO to **$0.181/1M tokens (TPUv7)** vs. **$0.222 (B200)** and **$0.276 (B300)**[20].
     - *Frontier 670B–2.8T MoE Reasoning (DeepSeek-R1 / V4-Pro, Kimi K3):* Rack-scale **GB200 NVL72 delivers up to 4.4× per-GPU throughput over 8-GPU B200** at 125 tok/s/user via wide Expert Parallelism (EP) + disaggregated prefill/decode, while **GB300 NVL72 delivers up to 2.83× over GB200** on 1.6T MoE models due to 50% larger HBM (20.7 TB/rack) and 2× attention speed[21].

2. **Prefill vs. Decode Asymmetry & Prompt Caching:**
   - *Prefill (input tokens)* is compute-bound (scales with FP8/FP4 PFLOPS and falls sharply in cost when **Prompt Cache Hit Rates** reach 60%–90% in multi-turn agentic workloads)[7][19].
   - *Decode (output tokens)* is HBM-bandwidth- and interconnect-bound (`Single-stream upper bound ≈ HBM_BW ÷ Active_Weights_Bytes`, e.g., ~114 tok/s on 70B FP8 at 8 TB/s vs. ~48 tok/s on H100's 3.35 TB/s), explaining why output tokens are priced **4×–25× higher** per million tokens than cached/uncached input tokens[7][23].

3. **Scale-Up Memory Domain Fit ("The 2 TB Cliff"):**
   - An 8-GPU HGX B300 or MI355X server holds ~2.3 TB of HBM[21][26]. Once `Model_Weights + Active_KV_Cache > Single_Node_HBM` (e.g., 1T–2.8T MoE models at FP8 or 128K–1M context windows), 8-GPU servers spill across slower scale-out networks, whereas 72-GPU NVLink/UALink racks (13.4–31 TB HBM) keep expert routing and KV cache inside a single sub-microsecond domain[21][27].

4. **Precision & Software Stack Multipliers:**
   - Moving from FP8 to native **FP4 / MXFP4** roughly doubles weight capacity and boosts throughput on Blackwell/Rubin/MI355X/Helios (with workload-dependent accuracy trade-offs; TPUv7 lacks native FP4)[20][21].
   - Enabling **Prefill/Decode Disaggregation (PD-disagg)** and **Multi-Token Prediction (MTP / speculative decoding)** shifts effective `tok/s/chip` by **1.5×–3×** on identical hardware[19][20].

5. **Nameplate Provisioned Power vs. Metered Workload Draw (`Thermal Load Factor`):**
   - Colocation leases ($/kW-mo), switchgear, UPS, and CDUs must be provisioned to **100% of rack nameplate kW** (plus breaker/busway peak headroom, e.g., 155–192 kW on GB300 NVL72)[19][21].
   - However, memory-bandwidth-bound inference decode draws less average power than dense pretraining (`~65%–80%` thermal load factor vs. `~85%–95%` in training), reducing **metered MWh electricity spend** while leaving **fixed per-kW facility CapEx and lease rent unchanged**[19].

---

### 3.3 Facility Deployment Requirements: Space, Cooling & Power Coupling Rules

To accurately underwrite greenfield builds, brownfield retrofits, and colocation leases, the model must enforce physical compatibility across **Space, Cooling, and Power**:

| Facility Tier / Cooling Mode | Supported Rack Density | PUE & Water / Flow Profile | Facility MEP Build / Retrofit Impact | Space & Structural Slab Constraints | Compatible Chip SKUs |
|---|---|---|---|---|---|
| **Tier A: Legacy / Standard Air-Cooled Hall** | **10–45 kW/rack** (hard ceiling ~50 kW w/ containment)[6][23] | **PUE 1.35–1.50**; minimal rack water loop | Base build **~$9.5M–$11.0M/MW** (electrical ~54%, mech ~22%, shell ~14%, GC ~10%)[6] | Raised floor OK (`<1,000 kg/rack`); high white-space sq ft/MW (~5,000–8,000 sq ft/MW) | H100/H200, DGX B200/B300 (air), MI350X (air), Trainium3 `NL32x2` (air)[21][25][26] |
| **Tier B: Air Hall + Liquid-to-Air (L2A) Sidecar Retrofit** | **80–140 kW/compute rack** (derated across hall)[21][22] | **PUE 1.30–1.40** (rejects 100% heat back into room CRAHs)[21] | Adds **~$35K–$50K per 200 kW sidecar CDU**; avoids chilled-water piping retrofit[21] | Consumes adjacent rack footprints (+25%–50% rack slots); requires slab check (`1.6 t/rack`) & CRAH headroom[21] | Stopgap deployment of GB200/GB300 NVL72 or MI355X in dry colocation halls[21][22] |
| **Tier C: Chiller-Backed Direct Liquid Cooling (DLC)** | **120–250 kW/rack**[6][21][22] | **PUE 1.18–1.25**; ~90% liquid / ~10% air (GB300) or 100% liquid (Rubin)[21][22] | **~$11.3M–$13.0M/MW** (+7%–10% DLC MEP premium; mech rises to ~33% of build) + 1.8 MW in-row CDUs (N+1)[6][21][22] | **Slab-on-grade required** (`1,590–1,800 kg/rack`, `21–24+ kN/m²`); 1 CDU slot per 6–8 racks; compact white space (~2,500–3,500 sq ft/MW)[6][21][22] | GB200/GB300 NVL72, Vera Rubin NVL72, MI355X DLC, AMD Helios (requires ORW wide aisles), TPUv7, Trn3 `NL72x2`[21][22][27] |
| **Tier D: Warm-Water Chillerless DLC (`ASHRAE W45`)** | **130–250+ kW/rack**[21][22] | **PUE 1.10–1.16**; 40°C–45°C inlet water via dry/adiabatic coolers (`120–180 L/min/rack`)[4][21][22] | Eliminates heavy chiller tonnage in cool/temperate climates; larger pipe/pump sizing for higher flow & ~18 psi drop[4][21] | Same heavy slab-on-grade + exterior dry-cooler yard acreage; supports future 800V DC busbars[6][22] | GB300 NVL72 (W45), Vera Rubin NVL72 (45°C), MI355X (43°C), AMD Helios[21][22][26] |

---

## 4. Synthesis of Job Description Requirements (Neoclouds, AI Labs & Infrastructure PE)

Reviewing active and recent Strategic Finance, Capacity Finance, and Data Center FP&A job postings at **CoreWeave, Lambda, and Andromeda** alongside compute finance roles at **OpenAI, Together AI, and Perplexity** reveals six core modeling capabilities expected in interviews and on the job[12][13][14]:

| Competency Area | Specific JD Modeling Requirements |
|---|---|
| **1. Chip Architecture Economics & $/GPU-Hr / $/Token TCO** | Maintain all-in **$/GPU-hour** and **$/1M token** unit costs across GPU/ASIC generations (Hopper, Blackwell, Rubin, AMD MI-series, TPU/Trainium), linking chip architecture optimization, quantization, and utilization to pricing and margin[12][15][19]. |
| **2. Physics-to-Finance Capacity, Space & Cooling Ramp** | Translate **Utility MW → Cooling Mode (PUE) → Critical IT MW → Rack kW & Slab/Space Limits → CDU/Network Overhead → Deployed vs. Billable Chips → Token Output**, capturing spare/RMA buffers (`~2%–5%`)[9][13][17]. |
| **3. Construction Timing & Cash vs. Accrual CapEx** | Separate **PO commitments, vendor prepayments/deposits, GAAP CapEx additions, contractor milestone cash outflows, and RFS (depreciation start)**; explicitly model **6–12 month energization or retrofit delays**, change orders, and contingency drawdowns[10][12][13]. |
| **4. Commercial & Accounting Mechanics** | Model **take-or-pay RPO waterfalls**, upfront customer prepayments (deferred revenue liability vs. cash funding), on-demand/spot utilization curves, **ASC 842 lease accounting** (operating vs. finance leases, uncommenced lease commitments), and PPA / utility pass-through tariffs[1][13][15]. |
| **5. Capital Markets, SPV Debt & Tax** | Underwrite **DDTL / GPU-backed debt facilities**, construction-to-term project finance, DSCR/LTV covenants, JV / preferred equity waterfalls, state data-center **sales-tax exemptions** on IT/MEP equipment, and **MACRS / bonus tax depreciation vs. GAAP straight-line (4/5/6-yr)** NOL shields[4][12][18]. |
| **6. IC Outputs, Variance & Scenario Controls** | Produce Investment Committee views (**Unlevered & Levered IRR, NPV, MOIC, Yield on Cost, Cash Payback, Breakeven $/GPU-hr, Utilization & $/1M Tokens**), Base/Upside/Downside scenario toggles, 2D sensitivity tables, and automated balance-sheet / physical-constraint checks[10][11][14]. |

---

## 5. Delivered 17-Tab Workbook Architecture & Functional Scope

The workbook (`workbook/datacenter-neocloud-model.xlsx`) integrates the **Pre-NTP Prerequisite & Chip/Cooling Physical Engine**, the **Three-Layer Campus Financial Engine**, and the **Modular Multi-Campus Corporate Roll-Up Engine** across **17 non-circular `.xlsx` tabs** (`contracts.TAB_ORDER`):

### Module A — Decision-First Reader, Inputs, Corporate Platform & Executive Views (`Tabs 1-8`)
1. **`Start Here`**: Selected on open (`tabSelected="1"`), documenting workbook scope, synthetic 100 MW campus conventions, macro-free `.xlsx` compatibility, and one-click navigation links to **Inputs**, **Summary**, and **Appendix**.
2. **`Inputs`**: Orthogonal 5-Deal (`C4`, `Cols E:I`) by 4-Stress (`C5`, `Cols E:H`) blue-font parameter ledger covering operating mode, chip/cooling/SLA selectors, phased RFS schedules, PropCo land/shell/MEP costs, RPO/prepayment and ASC 842 lease terms, token API pricing, power tariffs, debt covenants, and tax/valuation parameters.
3. **`Summary`**: Four-page portrait (`Letter` / `A4`) Investment Committee report (`Cols B:I`, non-printing navigation rail `Col K`) presenting Page 1 executive verdict (`Summary!B5`), returns and cash trajectory, Page 2 unit TCO and GAAP vs. Burdened Compute Gross Margin bridge, Page 3 balanced 10-year Sources & Uses and lender covenants, and Page 4 **Input & Financing Decisions Record** (`Summary!B148`: `ALL CHECKS PASS` audit sign-off).
4. **`Unit Economics`**: Side-by-side cohort benchmark matrix across all 9 accelerator SKUs normalized to **100 MW provisioned utility power**, **1 GPU-hour**, and **1 million blended tokens** (`Section 1`), paired with the active deal-desk bridge (`Section 2`, including campus-burdened `Joules / Token` in `Unit Economics!C28` and metered energy cost per 1M tokens in `C29`), the 4-regime Pareto SLA matrix (`Section 3`), and two stacked-below native charts.
5. **`Chip & Cooling Specs`**: Structured engineering-to-finance reference library and active resolver for all **9 accelerator platforms** (`600 mm` EIA `1.00x` vs. `750 mm` OCP Open Rack Wide `1.25x` pitch) and **4 facility cooling tiers** (`Tier A Air` `1.38` base PUE, `Tier B Air + L2A Sidecar` `1.33`, `Tier C Chiller DLC` `1.20`, and `Tier D Warm-Water Chillerless ASHRAE W45` `1.14` qualifying for `>=43C` liquid silicon, with a `+0.06` trim-chiller penalty to `1.20` on `<43C` liquid SKUs and `1.34`/`1.38` air-loop PUE guard on `0%`-liquid SKUs).
6. **`Sensitivities`**: Five dynamic formula-driven 2D underwriting matrices (plus a stacked-below margin curve chart):
   - `Chip Architecture (9 SKUs) x Interactivity SLA (4 Profiles)` -> `All-In Serving TCO ($ / 1M Blended Tokens)`
   - `Rental Pricing ($/Chip-hr) x Fleet Utilization (%)` -> `Burdened Unit Operating Margin (%)`
   - `GPU Useful Life (4y / 5y / 6y) x Debt Spread (bps)` -> `Burdened Pre-Tax Margin (%)`
   - `PropCo Build Cost ($M/MW) x Base NNN Lease Rate ($/kW-mo)` -> `Stabilized NOI Yield on Cost (%)`
   - `Cooling Tier (PUE & MEP/CDU D&A) x Power Price ($/MWh)` -> `Active Chip All-In TCO ($/hr)`
7. **`Corporate Roll-Up`**: Modular multi-campus corporate platform (`1..5` configurable regional clusters in Excel, `1..N` in `tools/corporate_engine.py`) tracking the 5-stage GW capacity funnel (`Prospective -> Queue -> Pre-Build -> CIP -> Active IT MW`), three GAAP consolidation regimes (`Wholly-Owned`, `Consolidated VIE w/ NCI`, `Unconsolidated Equity-Method JV + HoldCo Fees`), unallocated HoldCo R&D/G&A/SBC, HoldCo Revolving L/C escrow substitution, HoldCo Convertible Senior Notes, and the `IRC Sec. 172` `80%`-capped Federal NOL shield.
8. **`Appendix`**: Live `Checks` status readout (`Appendix!B5`) and question-indexed guide routing auditors to **Pre-NTP & Queue Security** and the eight quarterly financial schedules (`Tabs 9-17`).

### Module B — Pre-NTP Prerequisites, 40-Quarter Schedules & Master Reconciliation (`Tabs 9-17`)
9. **`Pre-NTP & Queue Security`**: 5-Deal pre-construction entitlement and collateral assumptions (`Section 1`, including EPA NSPS Subpart IIII / Title V `NOx` tpy calculator and critical-path pre-NTP lead time) above the 54-column quarterly roll-forward (`Section 2`) for ISO/RTO queue `CRD` + substation security + retail `ESA` collateral (`Standby L/C` vs. `Restricted Cash`), `1`-quarter pre-S-curve `HV MPT` slot deposits, `ASC 970-360` pursuit DevEx, `ASC 805-50` connection rights intangibles, and `ASC 410-20` brownfield `ARO` accretion.
10. **`Capacity & Power`**: 54-column (`10-Yr`, `FY2027E-FY2036E`, `Q1'27-Q4'36`) physical roll-forward tracking energized Critical IT MW, Gen-1/Gen-2 MW cohorts, `Effective PUE`, Provisioned Utility MW, compute racks, `1.80 MW` in-row CDUs / `L2A` sidecars, white-space and gross SqFt, billable chips, metered MWh, and quarterly token volume.
11. **`CapEx & D&A`**: Phased facility construction S-curves, `MPT` slot deposit cash timing, and beginning-balance capitalized construction IDC (`Section 1`), OEM hardware deposits (`2` quarters pre-RFS) and `1`-quarter CapEx AP settlement (`Section 2`), placed-in-service straight-line book D&A (`30-yr` shell + ARO asset, `15-yr` MEP, `5-yr` maintenance, `4/5/6-yr` GPU cohorts) vs. `60%` Year-1 bonus + IRS MACRS tax depreciation (`Section 3`), and Balance Sheet Net PP&E roll-forwards (`Section 4`).
12. **`Revenue & RPO`**: Mode 4 NNN base rent, pass-through recovery, and cross-connects (`Section 1`), Modes 1-3 committed/spot GPU-hr and prefix-cached Token API revenue (`Section 2`), and unsatisfied RPO (`Current 24m` vs. total) and Deferred Revenue prepayment waterfalls (`Section 3`).
13. **`OpEx & Leases`**: Direct site cash COGS (`Section 1`), below-gross-profit SRE, R&D, SG&A, Q1 pursuit DevEx, and Standby L/C fees (`Section 2`), and escalated **ASC 842** uncommenced lease disclosures, ROU Asset, and Lease Liability amortization (`Section 3`).
14. **`Debt & Preferred`**: Four-constraint non-circular PropCo senior construction-to-term debt with un-energized MW fraction IDC (`MAX(0, 1 - Active_IT_MW / Total_Campus_MW)`) (`Section 1`), RPO-gated GPU DDTL SPV debt amortizing over `MIN(ddtl_amort_qtrs, contract_term_qtrs)` (`Section 2`), perpetual preferred equity (`PIK` in build, cash post-RFS, `1.80x` MOIC floor) and debt fee amortization (`Section 3`), and quarterly `CFADS`, `DSCR`, `Debt Yield`, `LTC`, and `RPO / DDTL` ratios (`Section 4`).
15. **`Three Statements`**: Consolidated Income Statement reporting both unburdened **GAAP Gross Margin** and **True Burdened Compute Gross Margin** plus ESA intangible amortization and ARO accretion (`Section 1`), Working Capital and non-circular Cash Flow Statement (`Section 2`), Balance Sheet (`Assets = Liabilities + Equity`, including `Restricted Cash`, `MPT Slot Deposits`, `ESA Intangibles`, and `ARO Liability`, `Section 3`), and **REIT FFO / AFFO** (`Section 4`).
16. **`Valuation & Returns`**: Unlevered Project and Levered Sponsor Common Equity cash flow waterfalls (`Section 1`, settling terminal `Restricted Cash` release and `ARO` obligations at Q40) and `IRR`, `NPV`, `MOIC`, `Stabilized Site NOI Yield on Cost`, `Development Spread`, and `Payback` (`Section 2`).
17. **`Checks`**: Evaluates **11 core automated gates** (`CHK-01..CHK-11`: Balance Sheet, Cash conservation, Cash floor, RPO, Deferred Revenue, Net PP&E + ARO, PUE conservation, Cooling compatibility, Slab adequacy, Stabilized DSCR, and Full-Registry domain paste guard) plus `CHK-12` (Pre-NTP `NOx` cap & slot/ESA roll-forward), `CHK-13` (Corporate funnel, L/C cap & NOL conservation), `ADV-01` (Year-3 Debt Yield headroom), `MASTER` (`Checks!D18`), and the `CTX-SIG` `ModelContracts/v2` provenance digest.

---

## 6. Preloaded Synthetic Reference Deals & Baseline Conventions

`workbook/datacenter-neocloud-model.xlsx` ships with five synthetic 100 MW reference deals (`Inputs!C4 = 1..5`), four global stress overlays (`Inputs!C5 = 1..4`), all **9 chip architectures**, and all **4 cooling tiers** preloaded for immediate evaluation:

1. **Five Preloaded 100 MW Reference Deals (`Inputs!C4`, `Cols E:I`):**
   - **`1: GB300 Self-Build` (Active Default):** Vertically integrated `100 MW` Critical IT campus (`25 MW` Q3 -> `+35 MW` Q5 -> `+40 MW` Q8) running **NVIDIA GB300 NVL72** on **Tier 4 Warm-Water Chillerless DLC (`ASHRAE W45`, `PUE 1.14`)**, `5-year` GPU useful life, and Year-6 fleet refresh into **Vera Rubin VR200 NVL72**.
   - **`2: GB300 Leased-Colo`:** Mode 2 turnkey colocation lease under ASC 842 (`$165/kW-mo`) on Tier 3 Chiller DLC (`PUE 1.20`) with an owned **GB300 NVL72** fleet (`6-year` GPU useful life).
   - **`3: Rubin Token Factory`:** Mode 3 self-built Tier 4 W45 (`PUE 1.14`) campus running **Vera Rubin VR200 NVL72** (refreshing into **AMD Helios MI455X**) monetized via managed inference API tokens (`$/1M`).
   - **`4: Turnkey PropCo`:** Mode 4 pure-play triple-net REIT/landlord (`$152/kW-mo`, `100%` utility pass-through) on Tier 3 Chiller DLC (`PUE 1.20`) with tenant-supplied IT hardware.
   - **`5: Air Retrofit / Custom`:** Mode 1 brownfield deployment of `138 kW` **GB300 NVL72** racks into a Tier 1 Standard Air Hall (`4-year` GPU useful life), automatically triggering `AUTO-RETROFIT` (`PUE 1.30`) and `SLAB-UPGRADED` CapEx guardrails.
2. **Horizon & Granularity:** **40 Quarters (`Q1'27` to `Q4'36`, 10 Fiscal Years `FY2027E` to `FY2036E`)** with `10-Yr` and annual ratio-of-sums roll-ups capturing phased construction, initial 5-year RPO contract and GPU DDTL payoff, and Year-6 fleet refresh / busway repowering economics.
3. **100 MW Cross-Architecture Benchmark:** Live comparison on `Unit Economics` normalizing all 9 architectures (`H200`, `B200`, `GB200 NVL72`, `GB300 NVL72`, `Vera Rubin NVL72`, `MI355X`, `AMD Helios`, `TPUv7 Ironwood`, `Trainium3`) to **100 MW provisioned utility power** across `Compute Racks`, `White-Space SqFt`, `Billable Chips`, `IT + Fac CapEx`, `All-In $/Chip-hr TCO`, `M Tok/s / 100MW`, campus-burdened `Joules / Token`, and `$/1M Tokens`.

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
