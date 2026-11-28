# Glossary of terms and acronyms

Plain-English definitions for the commercial, permitting, engineering, silicon, finance, and accounting terms used across the 17-tab workbook and documentation.

[Documentation hub](README.md) · [Quick start](getting-started.md) · [Workbook guide](model-guide.md) · [Inputs reference](input-reference.md) · [Calculation schedules](workbook-schedules.md) · [Calculation rules](model-methods.md)

**Jump by topic:** [Business & contracts](#business-models-and-commercial-contracts) · [Permitting & grid](#site-permitting-power-grid-and-pre-construction) · [Power, space & cooling](#data-center-power-space-and-cooling) · [Chips & tokens](#ai-chips-cluster-hardware-and-token-economics) · [Finance & credit](#project-finance-credit-covenants-and-returns) · [Accounting & tax](#accounting-standards-reit-metrics-and-tax) · [Audit codes](#workbook-audit-and-provenance-codes)

---

## Business models and commercial contracts

| Term / Acronym | Full name | Plain-English meaning | Where used |
| --- | --- | --- | --- |
| <a id="acv"></a>**ACV** | Annual Contract Value | Average yearly revenue locked in under a multi-year customer contract. | Benchmarks |
| <a id="api"></a>**API** | Application Programming Interface | Software endpoint that bills customers per million input and output tokens used. | `Inputs`, `Revenue & RPO` |
| <a id="colocation"></a>**Colocation (Colo)** | Third-Party Data Center Lease | Renting finished data center space, power, and cooling from a landlord instead of building a facility. | `Inputs`, `OpEx & Leases` |
| <a id="cross-connect"></a>**Cross-Connect** | Fiber Interconnection Patch | Monthly recurring fee for physical fiber links connecting racks to carriers or cloud networks. | `Inputs`, `Revenue & RPO` |
| <a id="cud"></a>**CUD** | Committed-Use Discount | Price discount given to customers who commit to a minimum spend or capacity term. | Benchmarks |
| <a id="current-rpo"></a>**Current RPO** | Near-Term Contracted Backlog | Portion of signed contract backlog scheduled to convert into revenue within the next 24 months. | `Revenue & RPO`, `Summary` |
| <a id="hyperscaler"></a>**Hyperscaler** | Large Cloud Platform | Major cloud or frontier model operator leasing or building 100+ MW data center campuses. | Benchmarks |
| <a id="mrr"></a>**MRR** | Monthly Recurring Revenue | Predictable monthly lease and cross-connect revenue billed per kilowatt or cabinet. | `Revenue & RPO` |
| <a id="neocloud"></a>**Neocloud** | Specialized GPU Cloud Operator | Operator that buys AI server clusters and rents bare-metal or managed GPU capacity to customers. | `Start Here`, `Inputs` |
| <a id="nnn"></a>**NNN** | Triple-Net Lease | Property lease where the tenant pays base rent plus pass-through electricity, property taxes, and maintenance. | `Inputs`, `Revenue & RPO` |
| <a id="opco"></a>**OpCo** | Operating / Fleet Company | Business layer that owns and operates servers, GPUs, networking, and cloud software. | `Inputs`, `Summary` |
| <a id="ppa"></a>**PPA** | Power Purchase Agreement | Long-term contract to buy electricity from a utility or generator at agreed rates. | `Inputs`, `OpEx & Leases` |
| <a id="propco"></a>**PropCo** | Property / Facility Company | Business layer that owns powered land, building shells, electrical gear, and cooling plants. | `Inputs`, `Summary` |
| <a id="rpo"></a>**RPO** | Remaining Performance Obligations | Unbilled future revenue still owed under signed non-cancellable customer contracts. | `Revenue & RPO`, `Summary` |
| <a id="sla"></a>**SLA** | Service-Level Agreement | Target response speed and uptime promised to users, such as tokens streamed per second. | `Inputs`, `Unit Economics` |
| <a id="spot"></a>**Spot / On-Demand** | Uncontracted Compute Capacity | Spare GPU capacity rented by the hour with no long-term customer commitment. | `Inputs`, `Revenue & RPO` |
| <a id="take-or-pay"></a>**Take-or-Pay** | Fixed Capacity Commitment | Contract requiring the customer to pay for reserved GPUs or megawatts whether used or idle. | `Inputs`, `Revenue & RPO` |
| <a id="tcv"></a>**TCV** | Total Contract Value | Full dollar value of a customer contract across its entire multi-year term. | `Revenue & RPO` |
| <a id="token-factory"></a>**Token Factory** | Managed Inference Platform | Operating mode (`Mode 3`) that turns campus power and GPUs directly into priced API tokens. | `Inputs`, `Unit Economics` |

---

## Site permitting, power grid and pre-construction

| Term / Acronym | Full name | Plain-English meaning | Where used |
| --- | --- | --- | --- |
| <a id="bact"></a>**BACT** | Best Available Control Technology | Strict emission-control standard required when site air pollution crosses major-source limits. | `Pre-NTP & Queue Security` |
| <a id="brownfield"></a>**Brownfield** | Former Industrial Site | Retired factory, smelter, or power plant with existing grid lines, substations, or industrial zoning. | `Pre-NTP & Queue Security` |
| <a id="btm"></a>**BTM** | Behind-the-Meter Power | On-site or direct generator connection supplying a campus without routing through retail distribution lines. | `Pre-NTP & Queue Security` |
| <a id="cip"></a>**CIP** | Construction in Progress | Megawatts or capital spend actively under construction between Notice to Proceed and handover. | `Corporate Roll-Up`, `CapEx & D&A` |
| <a id="crd"></a>**CRD** | Commercial Readiness Deposit | Refundable cash or letter-of-credit deposit required to hold a spot in a grid interconnection queue. | `Pre-NTP & Queue Security` |
| <a id="epa"></a>**EPA** | Environmental Protection Agency | U.S. federal agency that regulates backup generator air emissions and site remediation. | `Pre-NTP & Queue Security` |
| <a id="ercot"></a>**ERCOT** | Electric Reliability Council of Texas | Grid operator managing wholesale power and large-load interconnections across most of Texas. | `Pre-NTP & Queue Security` |
| <a id="esa"></a>**ESA** | Electric Service Agreement | Binding retail utility contract committing power delivery and minimum demand security for a campus. | `Pre-NTP & Queue Security` |
| <a id="ferc"></a>**FERC** | Federal Energy Regulatory Commission | U.S. agency regulating interstate power transmission and grid interconnection queues. | `Pre-NTP & Queue Security` |
| <a id="ferc-2023"></a>**FERC Order 2023** | Cluster Interconnection Rule | Federal rule replacing first-come queues with group studies, readiness deposits, and withdrawal penalties. | `Pre-NTP & Queue Security` |
| <a id="gis"></a>**GIS** | Gas-Insulated Switchgear | Compact high-voltage substation breakers with multi-year factory lead times. | `Pre-NTP & Queue Security` |
| <a id="greenfield"></a>**Greenfield** | Undeveloped Site | Raw land requiring new zoning, environmental studies, substation builds, and utility lines. | `Pre-NTP & Queue Security` |
| <a id="hv"></a>**HV** | High Voltage | Utility transmission voltage (`115 kV` to `500 kV`) feeding campus main power transformers. | `Pre-NTP & Queue Security` |
| <a id="iso-rto"></a>**ISO / RTO** | Independent System Operator / Regional Transmission Organization | Regional grid operator (such as PJM, ERCOT, or NYISO) running power markets and interconnection queues. | `Pre-NTP & Queue Security` |
| <a id="lgia"></a>**LGIA** | Large Generator Interconnection Agreement | Final binding grid contract specifying substation upgrades, schedule milestones, and collateral. | `Pre-NTP & Queue Security` |
| <a id="loa"></a>**LOA** | Letter of Authorization | Early agreement funding utility engineering and long-lead substation procurement before full contract signing. | `Pre-NTP & Queue Security` |
| <a id="mpt"></a>**MPT** | Main Power Transformer | Custom high-voltage substation transformer stepping grid power down to campus distribution voltage. | `Pre-NTP & Queue Security`, `CapEx & D&A` |
| <a id="nepa"></a>**NEPA** | National Environmental Policy Act | U.S. environmental review law covering federal permits, wetlands, and transmission corridors. | `Pre-NTP & Queue Security` |
| <a id="nox"></a>**NOx** | Nitrogen Oxides | Regulated exhaust gas emitted by diesel backup generators during testing and grid outages. | `Pre-NTP & Queue Security`, `Checks` |
| <a id="nsps-iiii"></a>**NSPS Subpart IIII** | Stationary Diesel Engine Rule | Federal EPA emission standard (`40 CFR Part 60`) governing standby diesel generators. | `Pre-NTP & Queue Security` |
| <a id="ntp"></a>**NTP** | Notice to Proceed | Milestone when permits, land, and power agreements clear so physical construction can start. | `Pre-NTP & Queue Security`, `Corporate Roll-Up` |
| <a id="nyiso"></a>**NYISO** | New York Independent System Operator | Grid operator managing wholesale electricity and transmission interconnections in New York. | Benchmarks |
| <a id="pbr"></a>**PBR** | Permit-by-Rule | Air authorization for activities that meet the applicable jurisdiction's conditions. Confirm eligibility and timing with the site permitting authority. [Texas Commission on Environmental Quality](https://www.tceq.texas.gov/permitting/air/permitbyrule) | `Pre-NTP & Queue Security` |
| <a id="pgrr115"></a>**PGRR115 / SB 6** | Texas Large-Load Grid Rules | ERCOT planning rules and Texas law setting study fees and security for `>=75 MW` loads. | `Pre-NTP & Queue Security` |
| <a id="pjm"></a>**PJM** | PJM Interconnection | Largest U.S. regional grid operator, covering Virginia's Data Center Alley, Ohio, and Pennsylvania. | `Pre-NTP & Queue Security` |
| <a id="pre-ntp"></a>**Pre-NTP** | Pre-Construction Phase | Development stage before construction starts, covering land control, air permits, queue studies, and transformer slots. | `Pre-NTP & Queue Security` |
| <a id="psd"></a>**PSD** | Prevention of Significant Deterioration | Preconstruction air review for qualifying new major sources or major changes to existing sources. Applicability depends on the source, pollutants and site. [EPA PSD overview](https://www.epa.gov/nsr/prevention-significant-deterioration-basic-information) | `Pre-NTP & Queue Security` |
| <a id="puc"></a>**PUC** | Public Utility Commission | State regulator approving retail data center power tariffs and collateral rules. | `Pre-NTP & Queue Security` |
| <a id="rfs"></a>**RFS** | Ready for Service | Quarter when a data hall is energized, commissioned, and handed over to start earning revenue. | `Inputs`, `Capacity & Power` |
| <a id="rice"></a>**RICE** | Reciprocating Internal Combustion Engine | Stationary diesel or natural-gas backup generator engine regulated under EPA air rules. | `Pre-NTP & Queue Security` |
| <a id="s-curve"></a>**S-Curve** | Construction Spend Schedule | Quarterly distribution of land, shell, and electrical build outlays ahead of hall energization. | `CapEx & D&A` |
| <a id="scr"></a>**SCR** | Selective Catalytic Reduction | Exhaust treatment that reduces nitrogen oxides. Use the supplier's emissions data and the site's operating assumptions. | `Pre-NTP & Queue Security` |
| <a id="synthetic-minor"></a>**Synthetic Minor** | Enforceable Emissions Limits | A source with enforceable limits on its potential emissions. Confirm the applicable limits and operating conditions for the site. | `Pre-NTP & Queue Security` |
| <a id="title-v"></a>**Title V** | Clean Air Act Operating Permit | Operating permit program for major sources and some other facilities. Applicability depends on the source and location. [EPA criteria](https://www.epa.gov/title-v-operating-permits/who-has-obtain-title-v-permit) | `Pre-NTP & Queue Security` |
| <a id="tpy"></a>**tpy** | Tons per Year | Annual mass of emitted pollutants in short tons of `2,000 lb` each. | `Pre-NTP & Queue Security` |

---

## Data center power, space and cooling

| Term / Acronym | Full name | Plain-English meaning | Where used |
| --- | --- | --- | --- |
| <a id="ashrae-w45"></a>**ASHRAE W45** | 45 C Warm-Water Cooling Class | Liquid-cooling standard allowing coolant up to `45 C` so dry coolers reject heat without chillers. | `Chip & Cooling Specs`, `Inputs` |
| <a id="auto-retrofit"></a>**Auto-Retrofit** | Automated Cooling Upgrade | Model rule (`CHK-08`) that adds liquid-cooling CapEx when high-density racks are placed in an air hall. | `Chip & Cooling Specs`, `Checks` |
| <a id="cdu"></a>**CDU** | Coolant Distribution Unit | Pump and heat-exchanger cabinet that circulates treated liquid coolant through server cold plates. | `Chip & Cooling Specs`, `Capacity & Power` |
| <a id="core-and-shell"></a>**Core & Shell** | Building Envelope & Structure | Concrete slab, steel frame, roof, and walls of a data center before electrical and cooling fit-out. | `Inputs`, `CapEx & D&A` |
| <a id="crah"></a>**CRAH** | Computer Room Air Handler | Chilled-water fan unit that cools server-room air in traditional air-cooled halls. | `Chip & Cooling Specs` |
| <a id="critical-it-mw"></a>**Critical IT MW** | IT Rack Power Capacity | Usable electrical power delivered to servers, switches, and storage, excluding cooling and power-loss overhead. | `Inputs`, `Capacity & Power` |
| <a id="dlc"></a>**DLC** | Direct Liquid Cooling | Closed-loop cold plates mounted directly on hot chips to carry heat away via liquid instead of air. | `Chip & Cooling Specs` |
| <a id="pg-25"></a>**PG-25** | 25% Propylene Glycol Coolant | Treated water-glycol coolant loop (`25%` glycol) circulated between server cold plates and `CDUs`. | `Inputs`, Benchmarks |
| <a id="eia-rack"></a>**EIA Rack** | Standard 19-Inch Server Cabinet | Standard `600 mm` wide data center cabinet (`1.00x` floor pitch). | `Chip & Cooling Specs` |
| <a id="kn-m2"></a>**kN/m2** | Kilonewtons per Square Meter | Structural floor-load pressure metric tested against heavy liquid-cooled racks (`CHK-09`). | `Chip & Cooling Specs`, `Checks` |
| <a id="kw-mw-gw"></a>**kW / MW / GW** | Kilowatt / Megawatt / Gigawatt | Power capacity units (`1 MW = 1,000 kW`; `1 GW = 1,000 MW`). | All tabs |
| <a id="l2a"></a>**L2A Sidecar** | Liquid-to-Air Heat Exchanger | Adjacent cabinet (`Tier B`) that cools liquid racks by dumping heat into existing room air handlers. | `Chip & Cooling Specs`, `Capacity & Power` |
| <a id="mep"></a>**MEP** | Mechanical, Electrical & Plumbing | Generators, switchgear, UPS batteries, chillers, dry coolers, and piping that power and cool a hall. | `Inputs`, `CapEx & D&A` |
| <a id="metered-mwh"></a>**Metered MWh** | Consumed Megawatt-Hours | Actual electrical energy drawn over time (`MW x hours`), which drives utility bills. | `Capacity & Power`, `OpEx & Leases` |
| <a id="ocp-orw"></a>**OCP ORW** | Open Rack Wide | Double-wide `750 mm` Open Compute cabinet (`1.25x` width pitch) used by ultra-dense racks like AMD Helios. | `Chip & Cooling Specs` |
| <a id="provisioned-utility-mw"></a>**Provisioned Utility MW** | Total Grid Power Draw | Peak grid power required by the campus, equal to `Critical IT MW x Effective PUE`. | `Capacity & Power`, `Unit Economics` |
| <a id="pue"></a>**PUE** | Power Usage Effectiveness | Ratio of total facility power to IT rack power (`1.14` means `14%` cooling and electrical overhead). | `Chip & Cooling Specs`, `Summary` |
| <a id="slab-on-grade"></a>**Slab-on-Grade** | Heavy Structural Concrete Floor | Ground-supported concrete floor built to carry `1,500-1,800+ kg` liquid-cooled racks (`SLAB-UPGRADED` when reinforced). | `Chip & Cooling Specs`, `Checks` |
| <a id="sqft"></a>**SqFt** | Square Feet | Floor area measurement for IT white space and gross building footprint. | `Capacity & Power` |
| <a id="thermal-load-factor"></a>**Thermal Load Factor** | Average Power Draw Ratio | Average share of nameplate rack power actually drawn under training (`~85%-95%`) vs. inference (`~65%-80%`). | `Chip & Cooling Specs`, `Capacity & Power` |
| <a id="trim-chiller"></a>**Trim Chiller** | Supplemental Chiller Plant | Mechanical cooling penalty (`+0.06` PUE) triggered when a liquid chip needs cooler water than `<43 C` in Tier 4. | `Chip & Cooling Specs` |
| <a id="ups"></a>**UPS** | Uninterruptible Power Supply | Battery or flywheel system that bridges power cleanly during utility dips or generator start-up. | Benchmarks |
| <a id="white-space"></a>**White Space** | IT Hall Floor Area | Interior data-hall square footage housing compute racks, networking frames, and in-row CDUs. | `Capacity & Power`, `Unit Economics` |

---

## AI chips, cluster hardware and token economics

| Term / Acronym | Full name | Plain-English meaning | Where used |
| --- | --- | --- | --- |
| <a id="ai"></a>**AI** | Artificial Intelligence | Machine-learning training and inference workloads running on campus accelerator clusters. | `Start Here`, Benchmarks |
| <a id="asic"></a>**ASIC** | Application-Specific Integrated Circuit | Custom AI accelerator chip (such as Google TPU or AWS Trainium) built specifically for neural networks. | `Chip & Cooling Specs` |
| <a id="bf16-fp8"></a>**BF16 / FP8** | 16-Bit / 8-Bit Floating Point | Standard numerical formats used for model training (`BF16`/`FP8`) and high-accuracy inference (`FP8`). | `Chip & Cooling Specs` |
| <a id="bom"></a>**BOM** | Bill of Materials | Total hardware purchase cost covering servers, GPUs, switches, optical transceivers, cabling, and storage. | `Chip & Cooling Specs`, `CapEx & D&A` |
| <a id="decode"></a>**Decode** | Output Token Generation | Memory-bandwidth-bound step that generates response tokens one step at a time and commands higher API prices. | `Inputs`, `Unit Economics` |
| <a id="dgx-hgx"></a>**DGX / HGX** | NVIDIA 8-GPU Server Baseboard | Modular 8-GPU server chassis (`H100`, `H200`, `B200`, `B300`) deployed in air-cooled or liquid-cooled racks. | `Inputs`, `Chip & Cooling Specs` |
| <a id="ep"></a>**EP** | Expert Parallelism | Splitting Mixture-of-Experts weights across many fast-linked GPUs inside a rack so each chip holds fewer experts. | Benchmarks |
| <a id="fp4"></a>**FP4 / NVFP4 / MXFP4** | 4-Bit Low-Precision Formats | Compact 4-bit number formats that roughly double model memory capacity and boost token speed on supported chips. | `Inputs`, `Chip & Cooling Specs` |
| <a id="gpu"></a>**GPU** | Graphics Processing Unit | Parallel processor used to train models and serve inference tokens. | All tabs |
| <a id="hbm"></a>**HBM / HBM3e / HBM4** | High Bandwidth Memory | Ultra-fast stacked memory mounted beside an AI chip that governs how fast large models generate tokens. | `Chip & Cooling Specs` |
| <a id="ici-ocs"></a>**ICI / OCS** | Inter-Chip Interconnect / Optical Circuit Switch | Google's direct chip-to-chip links and optical switches joining thousands of TPUs into one pod. | Benchmarks |
| <a id="interactivity"></a>**Interactivity (`tok/s/user`)** | Per-User Streaming Speed | How fast tokens stream to each individual user; higher speed per user lowers batch size and raises unit cost. | `Inputs`, `Unit Economics` |
| <a id="joules-per-token"></a>**Joules / Token** | Active Energy per Token | Electrical energy (in watt-seconds, including campus PUE) consumed to produce one blended token (`Unit Economics!C28`). | `Unit Economics` |
| <a id="kv-cache"></a>**KV Cache** | Key-Value Attention Cache | Chip memory storing conversation context so the model does not recompute earlier prompt tokens. | Benchmarks |
| <a id="moe"></a>**MoE** | Mixture-of-Experts | Large model design where only a fraction of weights activate per token, needing large shared rack memory. | `Chip & Cooling Specs`, `Unit Economics` |
| <a id="mtp"></a>**MTP** | Multi-Token Prediction | Inference technique that drafts and verifies multiple output tokens per step to raise throughput. | Benchmarks |
| <a id="nic"></a>**NIC** | Network Interface Card | High-speed (`400G-800G`) InfiniBand or Ethernet adapter connecting server nodes across the cluster fabric. | `Inputs`, Benchmarks |
| <a id="nvlink"></a>**NVLink / NVL72** | NVIDIA High-Speed GPU Fabric | High-bandwidth interconnect linking `8` GPUs in a server or `72` GPUs (`NVL72`) as one shared-memory rack. | `Chip & Cooling Specs` |
| <a id="oam-ubb"></a>**OAM / UBB** | OCP Accelerator Module / Universal Baseboard | Open-standard 8-accelerator server tray format used by AMD Instinct systems. | Benchmarks |
| <a id="oem"></a>**OEM** | Original Equipment Manufacturer | Server, GPU, or transformer vendor requiring upfront cash deposits ahead of hardware delivery. | `Inputs`, `CapEx & D&A` |
| <a id="pareto-frontier"></a>**Pareto Frontier** | Throughput vs. Speed Curve | Trade-off curve showing maximum `tokens/sec/chip` achievable at each target `tokens/sec/user` speed. | `Unit Economics`, `Sensitivities` |
| <a id="pd-disagg"></a>**PD Disaggregation** | Prefill / Decode Separation | Running prompt prefill and token decode on separate GPU pools to boost cluster throughput. | `Inputs`, `Unit Economics` |
| <a id="pflops"></a>**PFLOPS / PF / EF** | PetaFLOPS / ExaFLOPS | Quadrillions (`10^15`) or quintillions (`10^18`) of floating-point operations per second. | `Chip & Cooling Specs` |
| <a id="prefill"></a>**Prefill** | Input Prompt Processing | Compute-bound phase that reads a user's prompt before generating the first output token. | `Inputs`, `Unit Economics` |
| <a id="prompt-cache"></a>**Prompt Cache Hit Rate** | Reused Input Token Share | Share of input tokens served from saved KV memory at a discounted API price. | `Inputs`, `Revenue & RPO` |
| <a id="rma"></a>**RMA** | Return Merchandise Authorization | Non-billable hot-spare GPU buffer (`~3%`) held aside to swap failed hardware without breaching customer SLAs. | `Inputs`, `Capacity & Power` |
| <a id="scale-up-domain"></a>**Scale-Up Domain (`2 TB Cliff`)** | Intra-Rack Shared Memory Pool | Fast chip-to-chip memory pool; 8-GPU servers (`~2.3 TB`) slow down on `1T+` models that fit inside 72-GPU racks (`13-31 TB`). | `Chip & Cooling Specs`, `Unit Economics` |
| <a id="sku"></a>**SKU** | Stock-Keeping Unit | Specific accelerator rack platform (`1..9` in `Inputs!C9`, such as `GB300 NVL72` or `TPU v7 Ironwood`). | `Inputs`, `Chip & Cooling Specs` |
| <a id="tco"></a>**TCO** | Total Cost of Ownership | All-in hourly or per-token cost combining hardware D&A, facility/colo, power, operations, and debt interest. | `Summary`, `Unit Economics` |
| <a id="tdp-tbp"></a>**TDP / TBP** | Thermal Design / Total Board Power | Maximum continuous heat and electrical draw (`watts`) of a chip or accelerator board. | `Chip & Cooling Specs` |
| <a id="throughput"></a>**Throughput (`tok/s/chip`)** | Chip Token Output Rate | Total tokens produced per billable chip each second across all concurrent users. | `Chip & Cooling Specs`, `Unit Economics` |
| <a id="tpu"></a>**TPU** | Tensor Processing Unit | Google's custom liquid-cooled AI accelerator pod architecture (`TPU v6e`, `TPU v7 Ironwood`). | `Chip & Cooling Specs` |
| <a id="ualink"></a>**UALink** | Ultra Accelerator Link | Open high-speed rack interconnect joining `72` AMD Instinct GPUs into one shared memory domain. | `Chip & Cooling Specs` |

---

## Project finance, credit covenants and returns

| Term / Acronym | Full name | Plain-English meaning | Where used |
| --- | --- | --- | --- |
| <a id="abs"></a>**ABS** | Asset-Backed Securities | Bond financing backed by pools of contracted data center leases or GPU cash flows. | Benchmarks |
| <a id="bps"></a>**bps** | Basis Points | Interest-rate unit equal to `0.01%` (`100 bps = 1.00%`). | `Inputs`, `Debt & Preferred` |
| <a id="cash-sweep"></a>**Cash Sweep** | Excess Cash Distribution | Post-stabilization rule distributing cash above the operating reserve threshold to common equity. | `Inputs`, `Three Statements` |
| <a id="cfads"></a>**CFADS** | Cash Flow Available for Debt Service | Quarterly cash earnings (`Adjusted EBITDA - Cash Taxes - Maintenance CapEx`) available to pay lenders. | `Debt & Preferred`, `Summary` |
| <a id="convertible-notes"></a>**Convertible Notes** | Convertible Senior Notes | Low-coupon parent HoldCo debt that can convert into parent stock at maturity or above a strike price. | `Corporate Roll-Up` |
| <a id="ddtl"></a>**DDTL** | Delayed Draw Term Loan | Credit line inside a ring-fenced GPU SPV drawn as hardware arrives and repaid inside customer contract life. | `Inputs`, `Debt & Preferred` |
| <a id="debt-yield"></a>**Debt Yield** | Lender Debt Yield Ratio | Annualized `Adjusted EBITDA` divided by ending debt, measuring unlevered cash return on lender principal (`ADV-01`). | `Debt & Preferred`, `Summary` |
| <a id="development-spread"></a>**Development Spread** | Build Yield Minus Exit Cap Rate | Value-creation margin (`Stabilized Yield on Cost - Exit Cap Rate`) earned by developing rather than buying a site. | `Valuation & Returns` |
| <a id="dscr"></a>**DSCR** | Debt Service Coverage Ratio | `CFADS` divided by scheduled interest plus principal; `1.25x` means `25%` cash cushion above debt payments (`CHK-10`). | `Debt & Preferred`, `Summary` |
| <a id="equity-cure"></a>**Equity Cure** | Minimum-Cash Sponsor Injection | Sponsor common equity automatically contributed whenever pre-financing cash would dip below the cash floor. | `Three Statements` |
| <a id="ev-ebitda"></a>**EV/EBITDA** | Enterprise Value Multiple | Horizon exit valuation multiple applied to Year-10 `Adjusted EBITDA` in compute operating modes (`Modes 1-3`). | `Inputs`, `Valuation & Returns` |
| <a id="exit-cap-rate"></a>**Exit Cap Rate** | Property Exit Capitalization Rate | Stabilized Year-10 `Site NOI` divided by property sale value, used to value landlord assets (`Mode 4`). | `Inputs`, `Valuation & Returns` |
| <a id="fcfe"></a>**FCFE** | Free Cash Flow to Equity | Cash available to common shareholders after operating costs, taxes, CapEx, debt service, and escrow changes. | `Valuation & Returns`, `Corporate Roll-Up` |
| <a id="fcff"></a>**FCFF** | Free Cash Flow to the Firm | Unlevered after-tax project cash flow before any debt draws, interest, or principal repayments. | `Valuation & Returns` |
| <a id="fx"></a>**FX** | Foreign Exchange | Currency conversion exposure when non-U.S. construction, equipment, or customer revenue is priced outside USD. | `Workbook guide` |
| <a id="gp-lp"></a>**GP / LP** | General Partner / Limited Partner | Managing sponsor (`GP`) and institutional capital partner (`LP`) in real-estate or infrastructure joint ventures. | `Workbook guide` |
| <a id="holdco"></a>**HoldCo** | Parent Holding Company | Corporate parent above individual campus SPVs that carries executive G&A, shared R&D, L/C lines, and converts. | `Corporate Roll-Up` |
| <a id="ic"></a>**IC** | Investment Committee | Executive capital-allocation group reviewing project returns, risks, covenants, and assumptions on `Summary`. | `Start Here`, `Summary` |
| <a id="idc"></a>**IDC** | Interest During Construction | Loan interest accrued on un-energized facility build phases and added into depreciable building cost. | `Debt & Preferred`, `CapEx & D&A` |
| <a id="ig"></a>**IG** | Investment Grade | High credit quality (`BBB-` / `Baa3` or better) allowing higher debt advance rates, tighter spreads, and lower utility collateral. | Benchmarks |
| <a id="irr"></a>**IRR** | Internal Rate of Return | Annualized compound percentage return earned on unlevered project outlays or levered sponsor equity. | `Summary`, `Valuation & Returns` |
| <a id="ke"></a>**Ke** | Cost of Equity | Annual return hurdle rate (`14.5%` default) used to discount levered sponsor equity cash flows. | `Inputs`, `Valuation & Returns` |
| <a id="ltc"></a>**LTC** | Loan-to-Cost Ratio | Senior construction loan principal divided by total capitalizable facility build cost. | `Inputs`, `Debt & Preferred` |
| <a id="ltv"></a>**LTV** | Loan-to-Value Ratio | Debt principal divided by appraised or market enterprise value of the underlying asset. | Benchmarks |
| <a id="moic"></a>**MOIC** | Multiple on Invested Capital | Total cumulative cash returned divided by total cash invested (`2.50x` means `$2.50` back per `$1.00` invested). | `Summary`, `Valuation & Returns` |
| <a id="npv"></a>**NPV** | Net Present Value | Present dollar value created above the discount hurdle (`WACC` for project; `Ke` for equity). | `Summary`, `Valuation & Returns` |
| <a id="perpetual-preferred"></a>**Perpetual Preferred** | Structured Preferred Equity | Senior facility equity tranche earning `PIK` dividends in build, cash post-RFS, and a minimum `MOIC` payoff at exit. | `Inputs`, `Debt & Preferred` |
| <a id="pik"></a>**PIK** | Payment-in-Kind | Non-cash dividend or interest that compounds onto principal during construction instead of draining cash. | `Debt & Preferred` |
| <a id="restricted-cash"></a>**Restricted Cash** | Escrowed Collateral Cash | Cash locked on the Balance Sheet to secure utility interconnection queues or retail power tariffs until release. | `Pre-NTP & Queue Security`, `Three Statements` |
| <a id="sofr"></a>**SOFR** | Secured Overnight Financing Rate | Floating U.S. dollar benchmark interest rate to which senior facility and GPU loan spreads are added. | `Inputs`, `Debt & Preferred` |
| <a id="spv"></a>**SPV** | Special Purpose Vehicle | Bankruptcy-remote project subsidiary holding one campus or GPU cluster and its non-recourse debt. | `Debt & Preferred`, `Corporate Roll-Up` |
| <a id="standby-lc"></a>**Standby L/C** | Standby Letter of Credit | Bank guarantee posted to utilities or landlords in place of cash escrow in exchange for an annual fee. | `Pre-NTP & Queue Security`, `Corporate Roll-Up` |
| <a id="wacc"></a>**WACC** | Weighted Average Cost of Capital | Blended debt-and-equity hurdle rate (`9.5%` default) used to discount unlevered project cash flows. | `Inputs`, `Valuation & Returns` |
| <a id="yoc"></a>**Yield on Cost (YoC)** | Stabilized Development Yield | Stabilized annual `Site NOI` divided by total facility development CapEx. | `Summary`, `Valuation & Returns` |

---

## Accounting standards, REIT metrics and tax

| Term / Acronym | Full name | Plain-English meaning | Where used |
| --- | --- | --- | --- |
| <a id="adjusted-ebitda"></a>**Adjusted EBITDA** | Operating Cash Earnings | `Site NOI` minus platform SRE, R&D, and SG&A, before depreciation, interest, taxes, and non-cash stock comp. | `Three Statements`, `Summary` |
| <a id="affo"></a>**AFFO** | Adjusted Funds From Operations | REIT cash-flow metric equal to `FFO` minus recurring facility maintenance CapEx. | `Three Statements`, `Summary` |
| <a id="ap-dpo"></a>**AP / DPO** | Accounts Payable / Days Payable Outstanding | Unpaid operating bills at quarter-end scaled by average payment days (`DPO`), separate from CapEx payables. | `Inputs`, `Three Statements` |
| <a id="ar-dso"></a>**AR / DSO** | Accounts Receivable / Days Sales Outstanding | Billed customer invoices awaiting cash collection, scaled off non-prepaid revenue by `DSO`. | `Inputs`, `Three Statements` |
| <a id="aro"></a>**ARO** | Asset Retirement Obligation | Legal liability (`ASC 410-20`) for future environmental cleanup or asbestos removal on brownfield sites. | `Pre-NTP & Queue Security`, `Three Statements` |
| <a id="asc-323"></a>**ASC 323** | Equity-Method Joint Venture Accounting | Accounting rule (`Mode 3` on `Corporate Roll-Up`) keeping JV debt off-balance-sheet and booking net profit share after tax. | `Corporate Roll-Up` |
| <a id="asc-350"></a>**ASC 350** | Intangibles Accounting | GAAP rule governing straight-line amortization of finite-lived power connection rights. | `Pre-NTP & Queue Security` |
| <a id="asc-410-20"></a>**ASC 410-20** | Asset Retirement Obligations | GAAP standard capitalizing brownfield cleanup obligations at day one and accreting the liability quarterly. | `Pre-NTP & Queue Security`, `Three Statements` |
| <a id="asc-606"></a>**ASC 606** | Revenue Recognition Standard | GAAP standard governing `RPO` backlog disclosures and ratable recognition of upfront customer prepayments. | `Revenue & RPO` |
| <a id="asc-740"></a>**ASC 740** | Income Taxes Standard | GAAP rule governing deferred tax liabilities (`DTL`), `NOL` tax shields, and valuation allowances. | `Three Statements`, `Corporate Roll-Up` |
| <a id="asc-805-50"></a>**ASC 805-50** | Asset Acquisition Accounting | GAAP rule capitalizing purchased shovel-ready utility `ESA` and grid connection rights as intangibles. | `Pre-NTP & Queue Security` |
| <a id="asc-810-vie"></a>**ASC 810 / VIE** | Variable Interest Entity Consolidation | GAAP rule (`Mode 2` on `Corporate Roll-Up`) consolidating `100%` of a controlled JV campus while deducting the partner's `NCI` share. | `Corporate Roll-Up` |
| <a id="asc-815"></a>**ASC 815** | Derivatives and Hedging | GAAP standard governing fair-value accounting for interest-rate swaps, caps, and power hedges. | `Workbook guide` |
| <a id="asc-842"></a>**ASC 842** | Lease Accounting Standard | GAAP rule booking commenced colocation leases on the Balance Sheet as an `ROU Asset` and `Lease Liability`. | `OpEx & Leases`, `Three Statements` |
| <a id="asc-970-360"></a>**ASC 970-360** | Real Estate Development Costs | GAAP rule expensing early speculative site pursuit (`Q1`) and capitalizing probable pre-construction engineering. | `Pre-NTP & Queue Security` |
| <a id="bonus-depreciation"></a>**Bonus Depreciation** | Accelerated First-Year Tax Write-Off | U.S. tax rule allowing immediate Year-1 deduction (`60%` default) of qualified server and equipment cost. | `Inputs`, `CapEx & D&A` |
| <a id="burdened-gm"></a>**Burdened Compute Gross Margin** | Hardware-Burdened Gross Margin | Gross profit after deducting server, GPU, switch, and storage depreciation (`GAAP Gross Profit - IT D&A`). | `Summary`, `Three Statements` |
| <a id="capex"></a>**CapEx** | Capital Expenditures | Long-lived spending on land, shells, electrical/cooling gear, and GPU clusters capitalized onto the Balance Sheet. | `CapEx & D&A`, `Three Statements` |
| <a id="cfo-cfi-cff"></a>**CFO / CFI / CFF** | Operating / Investing / Financing Cash Flows | Three sections of the Cash Flow Statement tracking operations (`CFO`), CapEx/escrows (`CFI`), and debt/equity (`CFF`). | `Three Statements` |
| <a id="cogs"></a>**COGS** | Cost of Goods (Revenue) Sold | Direct site cash costs (power, water, colo rent, hall staff, RMA maintenance, property tax) plus facility D&A. | `OpEx & Leases`, `Three Statements` |
| <a id="da"></a>**D&A** | Depreciation and Amortization | Non-cash quarterly write-down of buildings, MEP gear, GPUs, debt fees, and `ESA` connection intangibles. | `CapEx & D&A`, `Three Statements` |
| <a id="deferred-revenue"></a>**Deferred Revenue** | Unearned Customer Prepayments | Balance Sheet liability for upfront customer cash collected before compute service is delivered (`CHK-05`). | `Revenue & RPO`, `Three Statements` |
| <a id="devex"></a>**DevEx** | Pre-Construction Development Spend | Early legal, zoning, geotechnical, and grid-study spending incurred prior to Notice to Proceed. | `Pre-NTP & Queue Security` |
| <a id="dtl"></a>**DTL** | Deferred Tax Liability | Cumulative tax timing difference caused by taking faster `MACRS` tax depreciation than straight-line book `D&A`. | `Three Statements` |
| <a id="ebit-ebt"></a>**EBIT / EBT** | Operating Income / Pre-Tax Income | Earnings before interest and taxes (`EBIT`), and earnings after interest before income taxes (`EBT`). | `Three Statements`, `Corporate Roll-Up` |
| <a id="edgar-sec"></a>**EDGAR / SEC** | Securities and Exchange Commission Filings | Official U.S. public-company `10-K`, `10-Q`, `S-1`, and `6-K` disclosures cited in the benchmark survey. | Benchmarks |
| <a id="ffo"></a>**FFO** | Funds From Operations | Real-estate earnings metric equal to `GAAP Net Income + Facility Book D&A + Brownfield ARO Accretion`. | `Three Statements`, `Summary` |
| <a id="fpa"></a>**FP&A** | Financial Planning and Analysis | Internal finance team managing capacity budgets, unit economics, liquidity, and multi-year forecasts. | Benchmarks |
| <a id="gaap"></a>**GAAP** | Generally Accepted Accounting Principles | Standard U.S. financial-reporting rules governing the Income Statement, Balance Sheet, and Cash Flows. | `Three Statements`, `Summary` |
| <a id="gm"></a>**GM** | Gross Margin | Gross profit as a percentage of revenue, reported on both an unburdened GAAP and hardware-burdened basis. | `Summary`, `Three Statements` |
| <a id="irc-172"></a>**IRC Sec. 172** | Federal NOL Deduction Cap | U.S. tax rule allowing prior tax losses (`NOLs`) to shelter up to `80%` of positive taxable income each year. | `Corporate Roll-Up` |
| <a id="irc-197"></a>**IRC Sec. 197** | Tax Intangible Amortization | U.S. tax rule governing amortization of acquired business and contract intangibles. | `Pre-NTP & Queue Security` |
| <a id="macrs"></a>**IRS MACRS** | Modified Accelerated Cost Recovery System | U.S. tax depreciation schedules (`39-yr` shell, `15-yr` MEP, `5-yr` IT hardware). | `CapEx & D&A`, `Three Statements` |
| <a id="jv"></a>**JV** | Joint Venture | Co-owned campus partnership between the operator/developer and an institutional capital partner. | `Corporate Roll-Up` |
| <a id="nci"></a>**NCI** | Noncontrolling Interest | Minority partner's share (`1 - Sponsor Stake`) of net income, levered cash flow, and exit value in a consolidated `VIE`. | `Corporate Roll-Up` |
| <a id="nol"></a>**NOL** | Net Operating Loss Carryforward | Accumulated prior-period tax losses carried forward to reduce future cash income taxes. | `Three Statements`, `Corporate Roll-Up` |
| <a id="opex"></a>**OpEx** | Operating Expenses | Ongoing operating costs below gross profit, including platform SRE, R&D, SG&A, pursuit DevEx, and L/C fees. | `OpEx & Leases`, `Three Statements` |
| <a id="ppe"></a>**PP&E** | Property, Plant and Equipment | Balance Sheet carrying value of land, buildings, MEP systems, and GPU clusters net of accumulated book depreciation. | `CapEx & D&A`, `Three Statements` |
| <a id="reit"></a>**REIT** | Real Estate Investment Trust | Tax-advantaged property landlord company (such as Equinix or Digital Realty) evaluated on `NOI`, `FFO`, and `AFFO`. | `Three Statements`, Benchmarks |
| <a id="rou-asset"></a>**ROU Asset** | Right-of-Use Asset | Present value of commenced colocation lease payments recorded on the Balance Sheet under `ASC 842`. | `OpEx & Leases`, `Three Statements` |
| <a id="sbc"></a>**SBC** | Stock-Based Compensation | Non-cash employee equity pay deducted in `GAAP EBIT` and added back to Corporate `FCFE`. | `Corporate Roll-Up` |
| <a id="sga"></a>**SG&A** | Selling, General and Administrative | Sales, executive, legal, finance, and public-company overhead expense. | `Inputs`, `OpEx & Leases`, `Corporate Roll-Up` |
| <a id="site-noi"></a>**Site NOI** | Site Net Operating Income | Campus revenue minus direct site cash operating costs (`Power`, `Water`, `Colo Rent`, `Staff`, `RMA`, `Tax/Ins`). | `Three Statements`, `Summary` |
| <a id="sre"></a>**SRE** | Site Reliability Engineering | Cluster orchestration, networking, and cloud-platform engineering payroll below `Site NOI`. | `Inputs`, `OpEx & Leases` |
| <a id="tcja"></a>**TCJA** | Tax Cuts and Jobs Act | 2017 U.S. tax law that introduced phased bonus depreciation and the `80%` annual `NOL` offset cap. | `Corporate Roll-Up` |
| <a id="uncommenced-lease"></a>**Uncommenced Lease** | Signed Pre-RFS Lease Commitment | Undiscounted colocation rent owed on signed halls that have not yet reached `RFS` handover. | `OpEx & Leases` |
| <a id="valuation-allowance"></a>**Valuation Allowance** | Tax Benefit Reserve | Accounting toggle (`ASC 740`) that blocks `NOL` tax-shield utilization when future taxable profits are uncertain. | `Corporate Roll-Up` |
| <a id="vat-gst"></a>**VAT / GST** | Value-Added / Goods and Services Tax | Non-U.S. consumption taxes assessed on imported server racks and construction materials outside U.S. sales-tax rules. | `Workbook guide` |

---

## Workbook audit and provenance codes

On **Inputs**, an **ID** is the whole number that identifies a deal or scenario. The first two input controls use these numbers.

| Code | Meaning in plain English | Sheet & cell |
| --- | --- | --- |
| <a id="chk-01-13"></a>**`CHK-01` .. `CHK-13`** | Model integrity, required DSCR and engineering checks. | `Checks!A6:E16`, `Checks!A42:E43` |
| <a id="adv-01"></a>**`ADV-01`** | Debt-yield advisory. `REVIEW` flags annualized Year 3 Q4 debt yield below the active target in `Inputs!C97` when ending debt is material. | `Checks!C17:D17` |
| <a id="master"></a>**`MASTER`** | Overall verdict for model integrity and the required DSCR check. The debt-yield advisory has its own status. | `Checks!D18` |
| <a id="ctx-sig"></a>**`CTX-SIG`** | Readable scenario context showing selected case and model identifiers. The page-four assumption record shows the active values separately. | `Checks!C19`, `Summary!B147` |
