# Market benchmarks

Use these examples to check a quote before you put it in the workbook. The sample prices are fictional. Get current terms for your site.

[Sample assumptions](#assumption-register) · [Company filings](#company-filings) · [Chips and racks](#chips-and-racks) · [Cooling limits](#cooling-limits) · [Sources](#sources)

## 1. How to use these benchmarks

1. **Match the terms.** Check location, service date, contract length and who pays for power. Separate energy, demand charges and taxes.
2. **Match the units.** Divide annual rent per kW by 12 for monthly rent. Multiply a price per kWh by 1,000 for the price per MWh.
3. **Enter the quote.** Find the [input cell](input-reference.md) and [record the source and date](model-guide.md#check-the-evidence) for that deal and scenario.

For example, annual rent of $1,980 per kW works out to $165 per kW per month. It matches Deal 2 only if the two rents cover the same services.

Mark any missing term as an **Estimate** and [test its effect on returns](model-guide.md#test-a-break-even-limit).

### Assumption register

Register date **2026-12-16**. These values come from Deal 1 in Base unless noted. The same date applies to equipment and cooling.

| Assumption | Sample value | What to check |
| --- | --- | --- |
| Capacity | 25, 35 and 40 MW in Q3, Q5 and Q8 | Confirm the utility can deliver each phase's IT load on time. |
| Construction | 4 quarters | Straight-line spending starts no earlier than Q1. A phase opening in Q3 has three payments. Deposits and upgrades follow separate schedules. |
| Electricity | $62/MWh grid and $78/MWh on site | On-site generation supplies 20%. Replace both prices and the mix. |
| Rentals | 85% committed for 20 quarters | Spot sales use 68% of the remaining capacity. Each quarter has 2,190 hours. |
| Advances | 20% of committed hardware cost | Compare each advance with contracted revenue by phase and fleet. Any excess stays a liability and blocks returns. |
| Hosted capacity | $165/kW per month for 40 quarters | Deal 2 pays per leased hall. Does the lease cover the customer term and equipment refresh? |
| Token sales | $0.45 per million uncached input tokens and $4.20 per million output tokens | Deal 3 charges 20% of the input rate for cached tokens. Check the mix and cache hit rate. |
| Borrowing | 4.10% base rate plus 250 or 275 basis points | Check the spread on each loan. Property debt adds 250 basis points. GPU debt adds 275. |
| Coverage | 1.25x combined DSCR for Years 3–6 | Use all quarters in the [covenant period](model-methods.md#lender-tests). Debt service of $0.05M or less gives N/A. For the quarterly low, apply that cutoff to each quarter. |
| Preferred equity | 1.80x minimum payoff | The higher of the accrued claim and the minimum on capital drawn ranks ahead of common equity. |
| Project returns | 9.5% discount rate | Exclude construction interest and its depreciation. Tax positive operating profit before financing each quarter. |
| Sponsor returns | 14.5% discount rate | Common equity covers shortfalls and receives distributions and sale proceeds after senior claims. |
| Campus taxes | 21% tax rate | Check the 60% bonus assumption for each equipment purchase. Cash taxes settle annually after interim payments and loss offsets. |
| Holding company taxes | 80% loss offset limit | The parent estimates taxable income from book profit before tax. The loss balance and deduction limit affect cash tax. The valuation allowance affects only book and deferred tax. |
| Joint ventures | 4% of gross venture revenue | Check how the management fee paid to the parent affects cash available to partners. |
| Compute exit | 4.5x campus and 6.5x portfolio | Apply the relevant multiple to eligible earnings at each site's age at sale. |
| Lease renewal | Off by default | Check rights after sale. Without renewal an expiring hall contributes no continuing earnings. Renewal, replacement and closure costs each start at $0. |

Confirm tax basis, timing, loss vintage and deductibility for each entity with a tax adviser. See the [tax calculations](model-methods.md#depreciation-and-taxes) for the assumptions behind the estimates.

<a id="2-public-filings-grid-tariffs-and-wall-street-benchmarks"></a>

## 2. Compare similar businesses

<a id="21-three-economic-layers-2025-2026"></a>

### Match the business and billing unit

Use the same power basis, utilization and contract period [6][7]. A site with 100 MW of IT load and a power usage effectiveness (PUE) of 1.14 needs 114 MW from the utility at full load.

| Business | Compare revenue per | Check these costs |
| --- | --- | --- |
| Facility owner | Contracted IT kW per month | Land, construction, cooling upgrades, utility commitments and tenant reimbursements [4][5] |
| Compute operator | Billable chip-hour | Equipment, power, maintenance, leased space and spare capacity [1][8][9] |
| Managed inference | Million tokens | Chip time, response speed, cache hits and input versus output mix [7][15][19] |

If you own the facility and sell compute, reconcile internal charges and count each outside sale once.

<a id="22-key-disclosures-from-sec-filings"></a>

### Company filings

Record the reporting date. Check how each company defines the measure before comparing it with your deal.

| Company | What to look for |
| --- | --- |
| CoreWeave [1][2][28] | Separate contracted revenue from upfront cash. Find where equipment depreciation enters gross margin. |
| Nebius and peers [3][9][16] | Compare contract length, prepayments and hardware lives. With the same cost and no residual value, four-year straight-line depreciation is 50% higher per year than six-year depreciation. |
| Applied Digital [4][29] | Compare lease value, energized capacity, equipment deposits and preferred claims. Separate extensions from the original lease. |
| Equinix and Digital Realty [5][33] | Check which ventures each company consolidates, its ownership share, recurring investment and distributions. |

<a id="23-institutional-excel-model-archetypes"></a>

### Unit costs and funding

A low cost per chip-hour can still leave a cash shortfall during construction. Check the [bill of materials](glossary.md#bom), power use and utilization behind each billable hour [8][9]. Then compare payment dates with loan draws, service dates and cash available for repayment [10][11].

<a id="24-pre-ntp-permitting-utility-collateral-and-corporate-filings-2025-2026"></a>

### Utility commitments

Before giving notice to proceed, ask the utility for its study terms, collateral requirements and release dates. Confirm whether the site falls under generator interconnection rules [34][35] or large retail load rules [36][37]. Get the applicable tariff.

Compare cash deposits, letters of credit and upgrade commitments separately [28][29][30][31]. A letter of credit frees cash but uses borrowing capacity and incurs fees. Check when lenders can seek payment from the parent [32][33].

<a id="3-chip-token-performance-and-facility-deployment-benchmarks"></a>

## 3. Equipment and facilities

<a id="31-accelerator-and-rack-reference-matrix-2024-2027"></a>

### Chips and racks

The table follows **Chip & Cooling Specs**. Committed and spot rates are in **$/chip-hour**. These are planning estimates unless a row cites a specific vendor value. Other sources provide background on each design.

- Memory and peak bandwidth are per chip. FP8 and FP4 show peak dense PFLOPS per chip. Zero means the workbook assumes no native FP4 support.
- Rack power covers IT equipment only. Use rated kW for capacity. Estimate MWh from average load and operating hours.

| Workbook SKU | HBM GB | TB/s per chip | FP8 | FP4 | Chips per rack | IT kW per rack | Peak kW per rack | Committed | Spot | Source |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NVIDIA HGX H200 (8-GPU Air) | 141 | 4.8 | 2 | 0 | 24 | 32 | 38 | 2.65 | 3.80 | Planning input [23] |
| NVIDIA DGX/HGX B200 (8-GPU Air/DLC) | 180 | 8 | 4.5 | 9 | 24 | 44 | 52 | 3.95 | 5.80 | Planning input [23] |
| NVIDIA GB200 NVL72 (72-GPU DLC) | 186 | 8 | 5 | 10 | 72 | 126 | 145 | 5.20 | 10.50 | Planning input [21][23] |
| NVIDIA GB300 NVL72 (72-GPU Warm-Water DLC) | 288 | 8 | 5 | 15 | 72 | 138 | 155 | 5.45 | 8.90 | Planning input [21] |
| NVIDIA Vera Rubin VR200 NVL72 (Fanless DLC) | 288 | 19.2 | 17.5 | 35 | 72 | 210 | 255 | 7.85 | 12.80 | Planning input [22] |
| AMD Instinct MI355X (64-GPU DLC Rack) | 288 | 8 | 5 | 10.1 | 64 | 112 | 128 | 3.90 | 6.90 | Planning input [26] |
| AMD Helios MI455X (72-GPU ORW DLC) | 432 | 23.3 | 20 | 40 | 72 | 220 | 265 | 7.90 | 15.00 | [AMD MI455X](https://www.amd.com/en/products/accelerators/instinct/mi400/mi455x.html) bandwidth only [27] |
| Google TPU v7 Ironwood (64-Chip DLC Rack Slice) | 192 | 7.37 | 4.61 | 0 | 64 | 68 | 78 | 2.45 | 4.20 | Planning input [20][24] |
| AWS Trainium3 UltraServer (64-Chip Air/DLC) | 144 | 4.9 | 2.52 | 0 | 64 | 66 | 75 | 2.05 | 3.50 | Planning input [25] |

AMD's **23.3 TB/s per GPU** measures peak memory bandwidth. Check rack interconnect speed and actual application performance separately.

<a id="32-five-silicon-to-token-performance-rules"></a>

### Token performance

Compare tokens per second per chip at the same response speed per user [19][20]. Match the workload, batch size and software version. Check that model weights and cache fit in memory. Communication between machines can reduce throughput.

Price cached input, uncached input and output separately. Confirm that lower precision still meets quality and response-time requirements before assuming a cost saving.

<a id="33-facility-cooling-space-and-slab-tiers"></a>

### Cooling limits

**Chip & Cooling Specs** uses these screening assumptions. The workbook adjusts PUE for the selected equipment.

| Cooling option | Base PUE | Max IT kW per rack | Max kg per rack |
|---|---:|---:|---:|
| A · Air | 1.38 | 50 | 1100 |
| B · Air with sidecar | 1.33 | 145 | 1600 |
| C · Chilled liquid | 1.20 | 260 | 2000 |
| D · Warm water | 1.14 | 300 | 2100 |

In Tier D, liquid-cooled equipment with an inlet limit below 43°C needs a trim chiller in the model. The PUE adjustment is **+0.06**, taking PUE from 1.14 to 1.20. At 43°C or above, it stays at 1.14.

[ASHRAE W45](https://www.ashrae.org/file%20library/technical%20resources/bookstore/supplemental%20files/therm-gdlns-5th-r-e-refcard.pdf#page=8) describes a supply-water class. Before assuming the site can run without chillers, confirm local weather, heat exchanger approach temperatures, redundancy and supplier approval. Ask the structural engineer to check point loads and floor pressure for the actual layout.

## 4. What to test

| Question | Where to check |
| --- | --- |
| What does each chip-hour or million tokens cost? [12][15][19] | **Unit Economics** |
| How much of the utility supply reaches billable equipment? [9][13][17] | **Capacity & Power** |
| When do deposits, construction payments and depreciation start? [10][12][13] | **CapEx & D&A** |
| When do customers pay, when do you earn revenue and what do you owe the host? [1][13][15] | **Revenue & RPO** and **OpEx & Leases** |
| How much can you borrow? How do tax and ownership affect returns? [4][12][18] | **Debt & Preferred**, **Three Statements** and **Corporate Roll-Up** |
| Which assumptions move returns most? What still needs review? [10][11][14] | **Sensitivities** and **Checks** |

## 5. Where benchmarks enter the model

| For | Start with |
| --- | --- |
| Deal terms, site size and scenario | [Inputs](input-reference.md) |
| Chip and cooling costs | [Chip & Cooling Specs](model-guide.md#chip-and-cooling-specs) |
| Utility deposits, emissions and transformers | [Pre-NTP & Queue Security](workbook-schedules.md#pre-ntp-and-queue-security) |
| Portfolio ownership, financing and taxes | [Corporate Roll-Up](model-guide.md#corporate-roll-up) |

[Walkthrough](getting-started.md) · [Calculation schedules](workbook-schedules.md) · [Calculation methods](model-methods.md) · [Glossary](glossary.md)

## Sources

1. [CoreWeave, FY2025 Form 10-K](https://www.sec.gov/Archives/edgar/data/1769628/000176962826000104/crwv-20251231.htm)
2. [AI Capex, annotated CoreWeave filings](https://drops.mts.now/ai-capex/wiki/documents/coreweave-filings)
3. [Nebius, Q3 2026 shareholder letter, Form 6-K Exhibit 99.2](https://www.sec.gov/Archives/edgar/data/1513845/000110465926126008/tm2629571d1_ex99-2.htm)
4. [Applied Digital, April 2026 investor presentation, Exhibit 99.2](https://www.sec.gov/Archives/edgar/data/1144879/000114487926000036/apld_invxinvestorpresent.htm)
5. [Equinix, FY2025 annual report and Form 10-K](https://investor.equinix.com/sec-filings/annual-reports/content/0001101239-26-000075/0001101239-26-000075.pdf)
6. [Houlihan Lokey, Data Center Update, October 2026](https://cdn.hl.com/pdf/2026/real-estate-data-center-update-october-2026.pdf)
7. [Pantera Capital, From Megawatts to Margins, October 2026](https://panteracapital.com/megawatts-to-margins)
8. [SemiAnalysis, AI Cloud and TCO Model](https://semianalysis.com/ai-cloud-tco-model)
9. [American Compute, Neocloud Business Model and Unit Economics, March 2026](https://www.amcompute.com/blog/neocloud-business-model)
10. [Julian R. Sterling, Data Center Development Underwriting Model](https://julianrsterling.com/templates/data-center-financial-model)
11. [AllFinancialModels, 15-Year Data Centre Project Finance Model](https://allfinancialmodels.com/data-centre-financial-model)
12. [Together AI, Strategic Finance Senior Associate job description](https://job-boards.greenhouse.io/togetherai/jobs/5212018007?gh_src=033xxyju7us)
13. [Lambda, Senior FP&A Analyst in Data Center Finance job description](https://jobs.ashbyhq.com/lambda/c9b27265-ffb4-482a-b778-2c572796b325)
14. [CoreWeave, Finance Analyst in Capacity Finance job description](https://builtin.com/job/finance-analyst-capacity-finance/9973713)
15. [Perplexity, Strategic Finance Lead in Compute job description](https://jobs.ashbyhq.com/perplexity/39250c5d-1670-4a63-8a66-bfd495c85e6f)
16. [AI Capex, neocloud operator comparison](https://drops.mts.now/ai-capex/wiki/operators/neoclouds)
17. [OpenAI, Strategic Finance in Compute job description](https://jobs.khoslaventures.com/companies/openai-3-3b1ed8d5-5b3a-45b4-af49-e30a27910b3b/jobs/59886848-strategic-finance-compute)
18. [Andromeda, Strategic Compute Finance Lead job description](https://www.builtinsf.com/job/strategic-compute-finance-lead/9162568)
19. [SemiAnalysis, InferenceMAX and tokens per MW](https://inferencex.semianalysis.com/blog/inferencemax-open-source-inference-benchmarking)
20. [SemiAnalysis, Ironwood and Blackwell inference benchmarks, September 2026](https://inferencex.semianalysis.com/blog/tpu-inferencex-full-steam)
21. [Enzu, NVIDIA GB300 NVL72 price, power, cooling and facility specifications](https://enzu.com/nvidia-gb300-nvl72.php)
22. [Enzu, NVIDIA Vera Rubin NVL72 pricing and rack specifications](https://enzu.com/nvidia-vera-rubin.php)
23. [Safeguard, 2026 accelerator comparison](https://safeguard.sh/resources/blog/ai-chips-compared-2026-nvidia-b200-h200-amd-mi355x-intel-gaudi-3-google-tpu-aws-trainium-every-metric)
24. [Google Cloud, Ironwood and Trillium architecture](https://docs.cloud.google.com/tpu/docs/tpu7x)
25. [FSM, Trainium3, GB300 and Ironwood comparison](https://fsm.global/sg/article/rcms388860)
26. [AMD, MI350 and MI400 series](https://www.amd.com/en/blogs/2025/amd-instinct-mi350-series-and-beyond-accelerating-the-future-of-ai-and-hpc.html)
27. [AMD, Helios 72-GPU rack datasheet](https://www.amd.com/content/dam/amd/en/documents/solutions/ai/amd-helios-bro.pdf)
28. [CoreWeave, Q3 2026 Form 10-Q](https://www.sec.gov/Archives/edgar/data/1769628/000176962826000465/crwv-20260930.htm)
29. [Applied Digital, FY2026 Form 10-K](https://www.sec.gov/Archives/edgar/data/1144879/000114487926000048/apld-20260531.htm)
30. [TeraWulf, Q3 2026 Form 10-Q](https://www.sec.gov/Archives/edgar/data/1083301/000162828026071671/wulf-20260930.htm)
31. [Core Scientific, Q3 2026 Form 10-Q](https://www.sec.gov/Archives/edgar/data/1839341/000183934126000030/core-20260930.htm)
32. [IREN, FY2026 Form 10-K](https://www.sec.gov/Archives/edgar/data/1878848/000187884826000052/iren-20260630.htm)
33. [Digital Realty, FY2025 Form 10-K](https://www.sec.gov/Archives/edgar/data/1297996/000110465926015365/dlr-20251231x10k.htm)
34. [FERC Order 2023-A, generator interconnection procedures and agreements](https://www.federalregister.gov/documents/2024/04/16/2024-06563/improvements-to-generator-interconnection-procedures-and-agreements)
35. [PJM Manual 14H, New Service Requests Cycle Process, revision 06, August 2026](https://www.pjm.com/-/media/DotCom/documents/manuals/archive/m14h/m14hv06-new-service-requests-cycle-process-08-19-2026.pdf)
36. [PJM, large load and retail credit support filing ER26-3380-000, September 2026](https://www.pjm.com/-/media/DotCom/documents/ferc/filings/2026/20260910-er26-3380-000.pdf)
37. [ERCOT, large load interconnection process and Texas SB 6](https://www.ercot.com/files/docs/2025/12/24/Large-Load-Interconnection-Process-Q-A.pdf)
