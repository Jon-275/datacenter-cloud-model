# Market benchmarks

[All guides](README.md) · [Workbook guide](model-guide.md) · [Glossary](glossary.md) · [Calculation methods](model-methods.md)

## 1. How to use these benchmarks

Use the figures below to check whether a quote is comparable. Use the [Inputs reference](input-reference.md) to find where to enter your site's terms.

1. Match the location, service date and contract term. Record who supplied the quote and when.
2. Match the billing unit. Divide annual rent per kW by 12 for a monthly input. Multiply a price per kWh by 1,000 for a price per MWh.
3. Check what the price covers. For electricity, separate energy, demand charges and taxes. For leased space, find out whether the host bills power separately.

[Record the evidence](model-guide.md#check-the-evidence) for the selected deal and scenario. Include the source and date. If terms are missing, label the assumption **Estimate** and [test the effect on returns](model-guide.md#test-a-break-even-limit).

### Assumption register

Register date **2026-12-16**. The figures below come from the workbook's synthetic base case for Deal 1 unless a row names another case or source. Other deals and stress settings can change them. The [equipment table](#31-accelerator-and-rack-reference-matrix-2024-2027) and [cooling table](#33-facility-cooling-space-and-slab-tiers) share this date.

| Assumption | Reference value | Where it applies and what to verify |
|---|---|---|
| Capacity | 25, 35 and 40 MW in Q3, Q5 and Q8 | `Inputs` sets critical IT capacity per site. Confirm the power delivery date for each phase. |
| Construction | 4 quarters | `CapEx & D&A` spreads initial facility spend on a straight-line basis through the service quarter. A phase entering service in Q3 spreads its spend over Q1 to Q3. Deposits and later upgrades have separate timing. |
| Electricity | $62/MWh grid and $78/MWh on site | `Inputs` assigns 20% to on-site generation. Replace both prices and the supply mix with project terms. |
| Rentals | 85% committed for 20 quarters | `Revenue & RPO` prices the remaining capacity at spot rates and applies 68% utilization to that pool. Each model quarter has 2,190 hours. |
| Advances | 20% of committed hardware cost | Check the advance against total contracted revenue for each phase and fleet. Excess remains a liability. Resolve the warning before using returns. |
| Hosted capacity | $165/kW per month for 40 quarters | Deal 2 pays rent for each leased hall. Confirm the lease covers the customer term and any refresh. |
| Token sales | $0.45 per million uncached input tokens and $4.20 per million output tokens | Deal 3 prices cached input at 20% of the uncached rate. Check the workload mix and cache hit rate. |
| Borrowing | 4.10% base rate plus 250 or 275 basis points | Deal 1 uses the first spread for property debt and the second for GPU debt. Both are synthetic rates. Check the loan term sheet. |
| Coverage | 1.25x combined DSCR for Years 3–6 | Use all quarters in the selected years. Combined coverage is N/A if total debt service is $0.05M or less. The quarterly low applies that cutoff to each quarter. |
| Project returns | 9.5% discount rate | `Valuation & Returns` excludes construction interest and its depreciation. Project tax applies to positive quarterly operating profit before financing. |
| Sponsor returns | 14.5% discount rate | Common equity funds cash shortfalls and receives distributions and exit proceeds after senior claims. |
| Campus taxes | 21% tax rate | `Three Statements` uses tax depreciation and annual loss offsets for cash tax. Payments settle at year-end after provisional installments. Check eligibility for the assumed 60% bonus on original and refresh equipment. |
| Holding company taxes | 80% loss offset limit | `Corporate Roll-Up` uses annual book profit before tax as a proxy for taxable income. The valuation allowance changes the deferred tax asset and book expense. Cash deductions depend on the loss pool and offset limit. |
| Joint ventures | 4% of gross venture revenue | The venture pays the management fee to the holding company. Check who pays and how it changes cash available to owners. |
| Compute exit | 4.5x campus and 6.5x portfolio | The sale case applies the selected multiple to eligible compute earnings. Deal 1 uses the campus multiple. The portfolio uses its own multiple at each campus's age at sale. |
| Lease renewal | Off by default | Check rights in the quarter after sale. An expiring hall contributes no continuing earnings without renewal. Test renewal, equipment replacement and closure costs separately. Each starts at $0. |
| Preferred equity | 1.80x minimum payoff | Compare the outstanding claim with the multiple of preferred capital drawn. The higher amount ranks ahead of common equity. |

The tax rates and loss treatment are planning conventions. Confirm the tax basis, timing, loss vintage and deductibility for each entity with a tax adviser.

## 2. Public filings, grid tariffs and Wall Street benchmarks

### 2.1 Three economic layers (2025-2026)

Use the same power basis, utilization and contract period for both sides of a comparison [6][7]. A site with 100 MW of critical IT load at a power usage effectiveness (PUE) of 1.14 needs 114 MW of facility power at full load.

| Business | Compare | Cost to check |
|---|---|---|
| Facility owner | Rent per contracted IT kW per month | Land, construction, cooling upgrades, utility commitments and costs passed to the tenant [4][5] |
| Compute operator | Revenue per billable chip-hour | Hardware, power, maintenance, colocation rent and spare capacity [1][8][9] |
| Managed inference | Revenue and cost per million tokens | Active chip time, latency, cache hits and input versus output mix [7][15][19] |

For an integrated project, count external sales once. Reconcile internal charges between the facility and compute businesses before comparing margins.

### 2.2 Key disclosures from SEC filings

Use the filings as starting points for diligence. Record the reporting date and reconcile the issuer's definitions before comparing a figure with the workbook.

| Source | What to reconcile |
|---|---|
| CoreWeave [1][2][28] | Contracted revenue versus upfront cash. Check where hardware depreciation appears before comparing gross margins. |
| Nebius and operator comparisons [3][9][16] | Contract duration, prepayments and hardware lives. At equal cost and zero residual value, four-year straight-line depreciation is 50% higher per year than six-year depreciation. |
| Applied Digital [4][29] | Lease value, energized capacity, equipment deposits and preferred claims. Separate initial terms from extensions. |
| Equinix and Digital Realty [5][33] | Ownership share, consolidated versus unconsolidated projects, recurring maintenance and distributions. |

### 2.3 Institutional Excel model archetypes

A compute cost model links the hardware [bill of materials](glossary.md#bom), power use and utilization to the cost per billable hour [8][9]. A project finance model tracks construction payments, debt draws, service dates and cash available for repayment [10][11].

Use both views. A low unit cost can coexist with an early funding shortfall.

### 2.4 Pre-NTP permitting, utility collateral and corporate filings (2025-2026)

Before notice to proceed, obtain the utility's study terms, security requirements and release dates. Distinguish a generator interconnection process [34][35] from the rules for connecting a large retail load [36][37]. Confirm which process and tariff apply at the site.

Compare cash deposits, letters of credit and upgrade commitments separately [28][29][30][31]. A letter of credit can free cash while using facility capacity and incurring fees. Check recourse and the parent's exposure under each financing agreement [32][33].

## 3. Chip token performance and facility deployment benchmarks

### 3.1 Accelerator and rack reference matrix (2024-2027)

The register below follows `Chip & Cooling Specs`. Treat each entry as a planning input unless the source column identifies a vendor figure. The committed and spot prices are synthetic rates in **$/chip-hour**. Obtain current quotes for the proposed configuration.

Memory capacity and peak bandwidth are per chip. The FP8 and FP4 columns show modeled peak compute in dense PFLOPS per chip. Zero means the model assumes no native FP4 support. Rack power covers IT equipment only.

| Workbook SKU | HBM GB per chip | Peak TB/s per chip | FP8 | FP4 | Chips per rack | IT kW per rack | Peak kW per rack | Committed | Spot | Source and scope |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NVIDIA HGX H200 (8-GPU Air) | 141 | 4.8 | 2 | 0 | 24 | 32 | 38 | 2.65 | 3.80 | Planning input [23] |
| NVIDIA DGX/HGX B200 (8-GPU Air/DLC) | 180 | 8 | 4.5 | 9 | 24 | 44 | 52 | 3.95 | 5.80 | Planning input [23] |
| NVIDIA GB200 NVL72 (72-GPU DLC) | 186 | 8 | 5 | 10 | 72 | 126 | 145 | 5.20 | 10.50 | Planning input [21][23] |
| NVIDIA GB300 NVL72 (72-GPU Warm-Water DLC) | 288 | 8 | 5 | 15 | 72 | 138 | 155 | 5.45 | 8.90 | Planning input [21] |
| NVIDIA Vera Rubin VR200 NVL72 (Fanless DLC) | 288 | 19.2 | 17.5 | 35 | 72 | 210 | 255 | 7.85 | 12.80 | Planning input [22] |
| AMD Instinct MI355X (64-GPU DLC Rack) | 288 | 8 | 5 | 10.1 | 64 | 112 | 128 | 3.90 | 6.90 | Planning input [26] |
| AMD Helios MI455X (72-GPU ORW DLC) | 432 | 23.3 | 20 | 40 | 72 | 220 | 265 | 7.90 | 15.00 | [AMD MI455X](https://www.amd.com/en/products/accelerators/instinct/mi400/mi455x.html) peak bandwidth only. Other fields are planning inputs [27]. |
| Google TPU v7 Ironwood (64-Chip DLC Rack Slice) | 192 | 7.37 | 4.61 | 0 | 64 | 68 | 78 | 2.45 | 4.20 | Planning input [20][24] |
| AWS Trainium3 UltraServer (64-Chip Air/DLC) | 144 | 4.9 | 2.52 | 0 | 64 | 66 | 75 | 2.05 | 3.50 | Planning input [25] |

The MI455X figure of **23.3 TB/s per GPU** describes peak memory bandwidth. Keep rack interconnect bandwidth and measured application throughput separate. The numbered sources provide context for each planning case. They do not verify every field.

### 3.2 Five silicon-to-token performance rules

1. Compare measured tokens per second per chip at the same response speed per user [19][20].
2. Match the workload, batch size and software version before applying a throughput factor.
3. Check how model weights and the cache fit in memory. Communication between nodes can reduce throughput.
4. Price cached input, uncached input and output separately. Verify quality and latency before assuming a gain from lower precision.
5. Use nameplate kW to assess capacity. Use average load and operating hours to estimate energy in MWh.

### 3.3 Facility cooling, space and slab tiers

These screening assumptions come from `Chip & Cooling Specs`. Use the base PUE for comparison. The model adjusts effective PUE for the selected equipment.

| Cooling option | Base PUE | Rack power threshold (IT kW) | Rack weight threshold (kg) |
|---|---:|---:|---:|
| A · Air | 1.38 | 50 | 1100 |
| B · Air with sidecar | 1.33 | 145 | 1600 |
| C · Chilled liquid | 1.20 | 260 | 2000 |
| D · Warm water | 1.14 | 300 | 2100 |

For liquid-cooled racks in Tier D, a modeled inlet limit below 43°C adds **+0.06** to the 1.14 base PUE. At 43°C the adjustment is zero. These numbers are planning choices.

[ASHRAE W45](https://www.ashrae.org/file%20library/technical%20resources/bookstore/supplemental%20files/therm-gdlns-5th-r-e-refcard.pdf#page=8) describes a supply-water class. Confirm whether the site can run without chillers using design weather, heat exchanger approach temperatures, redundancy and supplier approval. Ask the structural engineer to check point loads and floor loading for the actual rack layout.

## 4. What to test

| Area | Question to ask |
|---|---|
| Equipment cost | What does each chip cost per hour or per million tokens?[12][15][19] |
| Power and capacity | How much grid power can the site turn into billable capacity?[9][13][17] |
| Construction cash flow | When do deposits, construction payments, and depreciation start?[10][12][13] |
| Contracts and leases | When do customers pay, when is revenue earned, and what rent and power costs are owed?[1][13][15] |
| Financing and taxes | How much can the project borrow, and how do ownership and tax terms affect returns?[4][12][18] |
| Investment review | What changes the returns and which checks need follow-up?[10][11][14] |

---

## 5. Where benchmarks enter the model

| Benchmark domain | Workbook tabs | Guide |
| --- | --- | --- |
| Case selection, site sizing, and stress tests | `Start Here`, `Inputs`, `Summary` | [Quick start](getting-started.md) · [Inputs reference](input-reference.md) |
| Chip cost and cooling | `Unit Economics`, `Chip & Cooling Specs`, `Sensitivities` | [Workbook guide](model-guide.md) · [Calculation methods](model-methods.md) |
| Portfolio ownership, financing, and taxes | `Corporate Roll-Up` | [Portfolio guide](model-guide.md#corporate-roll-up) |
| Utility deposits, emissions, and transformers | `Pre-NTP & Queue Security` | [Schedule guide](workbook-schedules.md#pre-ntp-and-queue-security) |
| Financial schedules and model checks | `Appendix`, `Checks` | [Calculation schedules](workbook-schedules.md) · [Glossary](glossary.md) |

## Sources

1. [CoreWeave, Inc. — FY2025 Form 10-K (SEC EDGAR)](https://www.sec.gov/Archives/edgar/data/1769628/000176962826000104/crwv-20251231.htm)
2. [CoreWeave SEC Filings, Annotated — AI Capex](https://drops.mts.now/ai-capex/wiki/documents/coreweave-filings)
3. [Nebius Group N.V. — Q3 2026 Shareholder Letter, Form 6-K Ex. 99.2 (SEC EDGAR)](https://www.sec.gov/Archives/edgar/data/1513845/000110465926126008/tm2629571d1_ex99-2.htm)
4. [Applied Digital Corp. — April 2026 Investor Presentation, Ex. 99.2 (SEC EDGAR)](https://www.sec.gov/Archives/edgar/data/1144879/000114487926000036/apld_invxinvestorpresent.htm)
5. [Equinix, Inc. — FY2025 Annual Report & Form 10-K](https://investor.equinix.com/sec-filings/annual-reports/content/0001101239-26-000075/0001101239-26-000075.pdf)
6. [Houlihan Lokey — Data Center Update: Power, Politics, and Capital (Oct 2026)](https://cdn.hl.com/pdf/2026/real-estate-data-center-update-october-2026.pdf)
7. [Pantera Capital — From Megawatts to Margins: AI Compute Supply Chain Unit Economics (Oct 2026)](https://panteracapital.com/megawatts-to-margins)
8. [SemiAnalysis — AI Cloud & TCO Model: GPU Rental Economics & Cost of Ownership](https://semianalysis.com/ai-cloud-tco-model)
9. [American Compute — Neocloud Business Model and Unit Economics (Mar 2026)](https://www.amcompute.com/blog/neocloud-business-model)
10. [Julian R. Sterling — Data Center Development Underwriting Model (Turnkey, Powered Shell, Powered Land)](https://julianrsterling.com/templates/data-center-financial-model)
11. [AllFinancialModels — 15-Year Data Centre Project Finance Model Template](https://allfinancialmodels.com/data-centre-financial-model)
12. [Together AI — Strategic Finance Senior Associate, Compute (Job Description)](https://job-boards.greenhouse.io/togetherai/jobs/5212018007?gh_src=033xxyju7us)
13. [Lambda — Senior FP&A Analyst, Data Center Finance (Job Description)](https://jobs.ashbyhq.com/lambda/c9b27265-ffb4-482a-b778-2c572796b325)
14. [CoreWeave — Finance Analyst, Capacity Finance & Strategic Finance (Job Descriptions)](https://builtin.com/job/finance-analyst-capacity-finance/9973713)
15. [Perplexity — Strategic Finance Lead, Compute (Job Description)](https://jobs.ashbyhq.com/perplexity/39250c5d-1670-4a63-8a66-bfd495c85e6f)
16. [Neoclouds Operator Comparison — AI Capex Wiki](https://drops.mts.now/ai-capex/wiki/operators/neoclouds)
17. [OpenAI — Strategic Finance, Compute (Job Description)](https://jobs.khoslaventures.com/companies/openai-3-3b1ed8d5-5b3a-45b4-af49-e30a27910b3b/jobs/59886848-strategic-finance-compute)
18. [Andromeda — Strategic Compute Finance Lead (Job Description)](https://www.builtinsf.com/job/strategic-compute-finance-lead/9162568)
19. [SemiAnalysis — InferenceMAX / InferenceX: Open Source Inference Benchmarking & Tokens per MW](https://inferencex.semianalysis.com/blog/inferencemax-open-source-inference-benchmarking)
20. [SemiAnalysis — TPUv7 Ironwood vs. Blackwell B200/B300 InferenceX Benchmarks (Sep 2026)](https://inferencex.semianalysis.com/blog/tpu-inferencex-full-steam)
21. [NVIDIA GB300 NVL72 Price, Power, Cooling & Facility Specs (Sep 2026)](https://enzu.com/nvidia-gb300-nvl72.php)
22. [NVIDIA Vera Rubin NVL72 Cost, Power, Liquid Cooling & Rack Specs (2026)](https://enzu.com/nvidia-vera-rubin.php)
23. [2026 AI Accelerators Compared: H200, B200, GB300, MI355X, TPUv7, Trainium2/3 Specs](https://safeguard.sh/resources/blog/ai-chips-compared-2026-nvidia-b200-h200-amd-mi355x-intel-gaudi-3-google-tpu-aws-trainium-every-metric)
24. [Google Cloud Documentation — TPU7x (Ironwood) & Trillium Architecture Specs](https://docs.cloud.google.com/tpu/docs/tpu7x)
25. [AWS Trainium3 vs. Nvidia GB300 vs. Google TPUv7 Power, Cooling & TCO Comparison](https://fsm.global/sg/article/rcms388860)
26. [AMD Instinct MI350 Series (MI350X/MI355X) & MI400 Helios Rack-Scale Specifications](https://www.amd.com/en/blogs/2025/amd-instinct-mi350-series-and-beyond-accelerating-the-future-of-ai-and-hpc.html)
27. [AMD Helios AI Rack-Scale Solution (72x MI455X, HBM4, ORW Liquid Cooling) Datasheet](https://www.amd.com/content/dam/amd/en/documents/solutions/ai/amd-helios-bro.pdf)
28. [CoreWeave, Inc. — Q3 2026 Form 10-Q (SEC EDGAR)](https://www.sec.gov/Archives/edgar/data/1769628/000176962826000465/crwv-20260930.htm)
29. [Applied Digital Corp. — FY2026 Form 10-K (SEC EDGAR)](https://www.sec.gov/Archives/edgar/data/1144879/000114487926000048/apld-20260531.htm)
30. [TeraWulf Inc. — Q3 2026 Form 10-Q (SEC EDGAR)](https://www.sec.gov/Archives/edgar/data/1083301/000162828026071671/wulf-20260930.htm)
31. [Core Scientific, Inc. — Q3 2026 Form 10-Q (SEC EDGAR)](https://www.sec.gov/Archives/edgar/data/1839341/000183934126000030/core-20260930.htm)
32. [IREN Limited — FY2026 Form 10-K (SEC EDGAR)](https://www.sec.gov/Archives/edgar/data/1878848/000187884826000052/iren-20260630.htm)
33. [Digital Realty Trust, Inc. — FY2025 Form 10-K (SEC EDGAR)](https://www.sec.gov/Archives/edgar/data/1297996/000110465926015365/dlr-20251231x10k.htm)
34. [FERC Order No. 2023-A — Improvements to Generator Interconnection Procedures and Agreements (89 FR 27006)](https://www.federalregister.gov/documents/2024/04/16/2024-06563/improvements-to-generator-interconnection-procedures-and-agreements)
35. [PJM Manual 14H: New Service Requests Cycle Process (Rev. 06, Aug 2026)](https://www.pjm.com/-/media/DotCom/documents/manuals/archive/m14h/m14hv06-new-service-requests-cycle-process-08-19-2026.pdf)
36. [PJM Large Load & Retail ESA Credit Support Filing (Docket ER26-3380-000, Sep 2026)](https://www.pjm.com/-/media/DotCom/documents/ferc/filings/2026/20260910-er26-3380-000.pdf)
37. [ERCOT Large Load Interconnection Process (Planning Guide Sec. 9 / PGRR115 & Texas SB 6)](https://www.ercot.com/files/docs/2025/12/24/Large-Load-Interconnection-Process-Q-A.pdf)
