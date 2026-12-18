# Glossary of terms and acronyms

Definitions for the commercial, permitting, engineering, silicon, finance, and accounting terms used across the workbook and documentation.

[All guides](README.md) · [Walkthrough](getting-started.md) · [Workbook guide](model-guide.md) · [Inputs reference](input-reference.md) · [Calculation schedules](workbook-schedules.md) · [Calculation methods](model-methods.md)

[Business & contracts](#business-models-and-commercial-contracts) · [Permitting & grid](#site-permitting-power-grid-and-pre-construction) · [Power, space & cooling](#data-center-power-space-and-cooling) · [Chips & tokens](#ai-chips-cluster-hardware-and-token-economics) · [Finance & credit](#project-finance-credit-covenants-and-returns) · [Accounting & tax](#accounting-standards-reit-metrics-and-tax) · [Audit codes](#workbook-audit-and-provenance-codes)

---

## Business models and commercial contracts

| Term / Acronym | Full name | Definition | Where used |
| --- | --- | --- | --- |
| <a id="acv"></a>**ACV** | Annual Contract Value | The average revenue per year under a contract. | Benchmarks |
| <a id="api"></a>**API** | Application Programming Interface | A way for software to request data or use a service. In the token model, customers pay for the tokens they use. | `Inputs`, `Revenue & RPO` |
| <a id="colocation"></a>**Colocation (Colo)** | Third-Party Data Center Lease | Renting finished data center space, power, and cooling from a landlord instead of building a facility. | `Inputs`, `OpEx & Leases` |
| <a id="cross-connect"></a>**Cross-Connect** | Fiber Interconnection Patch | A fiber link between a customer's equipment and a network. The model charges for it monthly. | `Inputs`, `Revenue & RPO` |
| <a id="cud"></a>**CUD** | Committed-Use Discount | A lower price in exchange for committing to spend or use a set amount. | Benchmarks |
| <a id="current-rpo"></a>**Current RPO** | Near-Term Contracted Backlog | Contracted revenue the workbook expects to recognize within 24 months. | `Revenue & RPO`, `Summary` |
| <a id="hyperscaler"></a>**Hyperscaler** | Large Cloud Platform | A large cloud provider that builds or leases data centers at scale. | Benchmarks |
| <a id="mrr"></a>**MRR** | Monthly Recurring Revenue | Predictable monthly lease and cross-connect revenue billed per kilowatt or cabinet. | `Revenue & RPO` |
| <a id="neocloud"></a>**Neocloud** | Specialized GPU Cloud Operator | A cloud provider that specializes in renting GPU computing capacity. | `Start Here`, `Inputs` |
| <a id="nnn"></a>**NNN** | Triple-Net Lease | Property lease where the tenant pays base rent plus pass-through electricity, property taxes, and maintenance. | `Inputs`, `Revenue & RPO` |
| <a id="opco"></a>**OpCo** | Operating / Fleet Company | The company that runs the computing business and owns its equipment. | `Inputs`, `Summary` |
| <a id="ppa"></a>**PPA** | Power Purchase Agreement | Long-term contract to buy electricity from a utility or generator at agreed rates. | `Inputs`, `OpEx & Leases` |
| <a id="propco"></a>**PropCo** | Property / Facility Company | The company that owns the site and the equipment that powers and cools it. | `Inputs`, `Summary` |
| <a id="rpo"></a>**RPO** | Remaining Performance Obligations | Revenue the company expects to earn as it provides the remaining services under signed contracts. | `Revenue & RPO`, `Summary` |
| <a id="sla"></a>**SLA** | Service-Level Agreement | Target response speed and uptime promised to users, such as tokens streamed per second. | `Inputs`, `Unit Economics` |
| <a id="spot"></a>**Spot / On-Demand** | Uncontracted Compute Capacity | Spare GPU capacity rented by the hour with no long-term customer commitment. | `Inputs`, `Revenue & RPO` |
| <a id="take-or-pay"></a>**Take-or-Pay** | Fixed Capacity Commitment | The customer pays for reserved capacity even when it uses less. | `Inputs`, `Revenue & RPO` |
| <a id="tcv"></a>**TCV** | Total Contract Value | Full dollar value of a customer contract across its entire multi-year term. | `Revenue & RPO` |
| <a id="token-factory"></a>**Token Factory** | Managed Inference Platform | A business that runs AI models and charges customers for the tokens they use. | `Inputs`, `Unit Economics` |

---

## Site permitting, power grid and pre-construction

| Term / Acronym | Full name | Definition | Where used |
| --- | --- | --- | --- |
| <a id="bact"></a>**BACT** | Best Available Control Technology | Strict emission-control standard required when site air pollution crosses major-source limits. | `Pre-NTP & Queue Security` |
| <a id="brownfield"></a>**Brownfield** | Former Industrial Site | Retired factory, smelter, or power plant with existing grid lines, substations, or industrial zoning. | `Pre-NTP & Queue Security` |
| <a id="btm"></a>**BTM** | Behind-the-Meter Power | Power supplied directly to the site from a generator, without using the retail distribution network. | `Pre-NTP & Queue Security` |
| <a id="cip"></a>**CIP** | Construction in Progress | Megawatts or capital spend actively under construction between Notice to Proceed and handover. | `Corporate Roll-Up`, `CapEx & D&A` |
| <a id="crd"></a>**CRD** | Commercial Readiness Deposit | Cash or a letter of credit posted to hold a place in the utility connection queue. | `Pre-NTP & Queue Security` |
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
| <a id="mpt"></a>**MPT** | Main Power Transformer | A transformer that lowers voltage from the grid so the campus can distribute power. | `Pre-NTP & Queue Security`, `CapEx & D&A` |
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
| <a id="s-curve"></a>**Straight-line spending** | Construction Spend Schedule | Each phase spreads land, shell and equipment costs evenly over its modeled construction quarters. | `CapEx & D&A` |
| <a id="scr"></a>**SCR** | Selective Catalytic Reduction | Exhaust treatment that reduces nitrogen oxides. Use the supplier's emissions data and the site's operating assumptions. | `Pre-NTP & Queue Security` |
| <a id="synthetic-minor"></a>**Synthetic Minor** | Enforceable Emissions Limits | A source with enforceable limits on its potential emissions. Confirm the applicable limits and operating conditions for the site. | `Pre-NTP & Queue Security` |
| <a id="title-v"></a>**Title V** | Clean Air Act Operating Permit | Operating permit program for major sources and some other facilities. Applicability depends on the source and location. [EPA criteria](https://www.epa.gov/title-v-operating-permits/who-has-obtain-title-v-permit) | `Pre-NTP & Queue Security` |
| <a id="tpy"></a>**tpy** | Tons per Year | Annual mass of emitted pollutants in short tons of `2,000 lb` each. | `Pre-NTP & Queue Security` |

---

## Data center power, space and cooling

| Term / Acronym | Full name | Definition | Where used |
| --- | --- | --- | --- |
| <a id="ashrae-w45"></a>**ASHRAE W45** | 45 C Warm-Water Cooling Class | A class for facility supply water up to 45 C. Chiller requirements depend on site conditions and equipment. | `Chip & Cooling Specs`, `Inputs` |
| <a id="auto-retrofit"></a>**Auto-Retrofit** | Automated Cooling Upgrade | Model rule (`CHK-08`) that adds liquid-cooling CapEx when high-density racks are placed in an air hall. | `Chip & Cooling Specs`, `Checks` |
| <a id="cdu"></a>**CDU** | Coolant Distribution Unit | Equipment that pumps coolant to servers and transfers heat out of the coolant. | `Chip & Cooling Specs`, `Capacity & Power` |
| <a id="core-and-shell"></a>**Core & Shell** | Building Envelope & Structure | Concrete slab, steel frame, roof, and walls of a data center before electrical and cooling fit-out. | `Inputs`, `CapEx & D&A` |
| <a id="crah"></a>**CRAH** | Computer Room Air Handler | Chilled-water fan unit that cools server-room air in traditional air-cooled halls. | `Chip & Cooling Specs` |
| <a id="critical-it-mw"></a>**Critical IT MW** | IT Rack Power Capacity | Usable electrical power delivered to servers, switches, and storage, excluding cooling and power-loss overhead. | `Inputs`, `Capacity & Power` |
| <a id="dlc"></a>**DLC** | Direct Liquid Cooling | Liquid carries heat away from the chips through cooling plates mounted on them. | `Chip & Cooling Specs` |
| <a id="pg-25"></a>**PG-25** | 25% Propylene Glycol Coolant | Treated water-glycol coolant loop (`25%` glycol) circulated between server cold plates and `CDUs`. | `Inputs`, Benchmarks |
| <a id="eia-rack"></a>**EIA Rack** | Standard 19-Inch Server Cabinet | Standard `600 mm` wide data center cabinet (`1.00x` floor pitch). | `Chip & Cooling Specs` |
| <a id="kn-m2"></a>**kN/m2** | Kilonewtons per Square Meter | A measure of weight spread over floor area. The model checks this pressure against the floor limit. | `Chip & Cooling Specs`, `Checks` |
| <a id="kw-mw-gw"></a>**kW / MW / GW** | Kilowatt / Megawatt / Gigawatt | Power capacity units (`1 MW = 1,000 kW` and `1 GW = 1,000 MW`). | All tabs |
| <a id="l2a"></a>**L2A Sidecar** | Liquid-to-Air Heat Exchanger | Adjacent cabinet (`Tier B`) that cools liquid racks by dumping heat into existing room air handlers. | `Chip & Cooling Specs`, `Capacity & Power` |
| <a id="mep"></a>**MEP** | Mechanical, Electrical & Plumbing | Generators, switchgear, UPS batteries, chillers, dry coolers, and piping that power and cool a hall. | `Inputs`, `CapEx & D&A` |
| <a id="metered-mwh"></a>**Metered MWh** | Consumed Megawatt-Hours | Electricity used over time. One megawatt for one hour uses one megawatt-hour. | `Capacity & Power`, `OpEx & Leases` |
| <a id="ocp-orw"></a>**OCP ORW** | Open Rack Wide | Double-wide `750 mm` Open Compute cabinet (`1.25x` width pitch) used by ultra-dense racks like AMD Helios. | `Chip & Cooling Specs` |
| <a id="provisioned-utility-mw"></a>**Provisioned Utility MW** | Total Grid Power Draw | The peak power the site needs from the grid, including IT equipment, cooling, and electrical losses. | `Capacity & Power`, `Unit Economics` |
| <a id="pue"></a>**PUE** | Power Usage Effectiveness | Total facility power divided by IT power. A PUE of 1.14 means the site uses 14% more power than its IT equipment alone. | `Chip & Cooling Specs`, `Summary` |
| <a id="slab-on-grade"></a>**Slab-on-Grade** | Heavy Structural Concrete Floor | Ground-supported concrete floor built to carry `1,500-1,800+ kg` liquid-cooled racks (`SLAB-UPGRADED` when reinforced). | `Chip & Cooling Specs`, `Checks` |
| <a id="sqft"></a>**SqFt** | Square Feet | Floor area measurement for IT white space and gross building footprint. | `Capacity & Power` |
| <a id="thermal-load-factor"></a>**Thermal Load Factor** | Average Power Draw Ratio | Average share of nameplate rack power actually drawn under training (`~85%-95%`) vs. inference (`~65%-80%`). | `Chip & Cooling Specs`, `Capacity & Power` |
| <a id="trim-chiller"></a>**Trim Chiller** | Supplemental Chiller Plant | Equipment that lowers water temperature further. The model assumes an extra 0.06 PUE below a 43 C inlet rating for Tier 4 liquid cooling. | `Chip & Cooling Specs` |
| <a id="ups"></a>**UPS** | Uninterruptible Power Supply | Battery or flywheel system that bridges power cleanly during utility dips or generator start-up. | Benchmarks |
| <a id="white-space"></a>**White Space** | IT Hall Floor Area | Space inside the data hall for servers, network equipment, and cooling units. | `Capacity & Power`, `Unit Economics` |

---

## AI chips, cluster hardware and token economics

| Term / Acronym | Full name | Definition | Where used |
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
| <a id="interactivity"></a>**Interactivity (`tok/s/user`)** | Per-User Streaming Speed | Tokens delivered per second to one user. Higher speed can reduce batch size and raise cost. | `Inputs`, `Unit Economics` |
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
| <a id="scale-up-domain"></a>**Scale-Up Domain** | Shared Memory Pool | A group of accelerators with fast links for sharing model data. | `Chip & Cooling Specs`, `Unit Economics` |
| <a id="sku"></a>**SKU** | Stock-Keeping Unit | Specific accelerator rack platform (`1..9` in `Inputs!C9`, such as `GB300 NVL72` or `TPU v7 Ironwood`). | `Inputs`, `Chip & Cooling Specs` |
| <a id="tco"></a>**TCO** | Total Cost of Ownership | All-in hourly or per-token cost combining hardware D&A, facility/colo, power, operations, and debt interest. | `Summary`, `Unit Economics` |
| <a id="tdp-tbp"></a>**TDP / TBP** | Thermal Design / Total Board Power | Maximum continuous heat and electrical draw (`watts`) of a chip or accelerator board. | `Chip & Cooling Specs` |
| <a id="throughput"></a>**Throughput (`tok/s/chip`)** | Chip Token Output Rate | Total tokens produced per billable chip each second across all concurrent users. | `Chip & Cooling Specs`, `Unit Economics` |
| <a id="tpu"></a>**TPU** | Tensor Processing Unit | Google's custom liquid-cooled AI accelerator pod architecture (`TPU v6e`, `TPU v7 Ironwood`). | `Chip & Cooling Specs` |
| <a id="ualink"></a>**UALink** | Ultra Accelerator Link | Open high-speed rack interconnect joining `72` AMD Instinct GPUs into one shared memory domain. | `Chip & Cooling Specs` |

---

## Project finance, credit covenants and returns

| Term / Acronym | Full name | Definition | Where used |
| --- | --- | --- | --- |
| <a id="abs"></a>**ABS** | Asset-Backed Securities | Bond financing backed by pools of contracted data center leases or GPU cash flows. | Benchmarks |
| <a id="bps"></a>**bps** | Basis Points | Interest-rate unit equal to `0.01%` (`100 bps = 1.00%`). | `Inputs`, `Debt & Preferred` |
| <a id="cash-sweep"></a>**Cash Sweep** | Excess Cash Distribution | After ramp-up, the sponsor receives a share of cash above the higher of the reserve and sweep threshold. This stops at sale. | `Inputs`, `Three Statements` |
| <a id="cfads"></a>**CFADS** | Cash Flow Available for Debt Service | Cash available to pay debt after cash taxes and maintenance spending. The model starts with adjusted EBITDA. | `Debt & Preferred`, `Summary` |
| <a id="convertible-notes"></a>**Convertible Notes** | Convertible Senior Notes | Debt that may convert into shares. This model assumes cash coupons and principal repayment at sale. | `Corporate Roll-Up` |
| <a id="ddtl"></a>**DDTL** | Delayed Draw Term Loan | A loan that the borrower draws in stages as equipment becomes available. | `Inputs`, `Debt & Preferred` |
| <a id="debt-yield"></a>**Debt Yield** | Lender Debt Yield Ratio | Annualized adjusted EBITDA divided by the outstanding debt balance. | `Debt & Preferred`, `Summary` |
| <a id="development-spread"></a>**Development Spread** | Build Yield Minus Exit Cap Rate | Stabilized yield on cost minus the assumed exit cap rate. | `Valuation & Returns` |
| <a id="break-even"></a>**Break-even interval** | Tested range | Two adjacent input values where one passes a target and the other fails. A narrower step gives a more precise estimate. | `Sensitivities` |
| <a id="dscr"></a>**DSCR** | Debt Service Coverage Ratio | Cash available for debt service divided by scheduled principal and interest. A ratio of 1.25x means cash is 25% above the payments. | `Debt & Preferred`, `Summary` |
| <a id="equity-cure"></a>**Equity Cure** | Minimum-Cash Sponsor Injection | Extra cash the sponsor puts in when cash would otherwise fall below the minimum. | `Three Statements` |
| <a id="ev-ebitda"></a>**EV/EBITDA** | Enterprise Value Multiple | Sale value divided by operating earnings before interest, taxes, depreciation and amortization. The model values only continuing operations under this method. | `Inputs`, `Valuation & Returns` |
| <a id="exit-cap-rate"></a>**Exit Cap Rate** | Property Exit Capitalization Rate | Stabilized Year-10 `Site NOI` divided by property sale value, used to value landlord assets (`Mode 4`). | `Inputs`, `Valuation & Returns` |
| <a id="fcfe"></a>**FCFE** | Free Cash Flow to Equity | Cash available to common owners after financing. For parent returns, count distributions and net sale proceeds less contributions. | `Valuation & Returns`, `Corporate Roll-Up` |
| <a id="fcff"></a>**FCFF** | Free Cash Flow to the Firm | Project cash flow after taxes and before borrowing, interest, and repayment. | `Valuation & Returns` |
| <a id="fx"></a>**FX** | Foreign Exchange | Currency conversion exposure when non-U.S. construction, equipment, or customer revenue is priced outside USD. | `Workbook guide` |
| <a id="gp-lp"></a>**GP / LP** | General Partner / Limited Partner | Managing sponsor (`GP`) and institutional capital partner (`LP`) in real-estate or infrastructure joint ventures. | `Workbook guide` |
| <a id="holdco"></a>**HoldCo** | Parent Holding Company | The parent company that owns stakes in project companies and carries shared costs and financing. | `Corporate Roll-Up` |
| <a id="ic"></a>**IC** | Investment Committee | Executive capital-allocation group reviewing project returns, risks, covenants, and assumptions on `Summary`. | `Start Here`, `Summary` |
| <a id="idc"></a>**IDC** | Interest During Construction | Interest added to facility cost during construction. The unlevered project return excludes it. | `Debt & Preferred`, `CapEx & D&A` |
| <a id="ig"></a>**IG** | Investment Grade | High credit quality (`BBB-` / `Baa3` or better) allowing higher debt advance rates, tighter spreads, and lower utility collateral. | Benchmarks |
| <a id="irr"></a>**IRR** | Internal Rate of Return | The annual rate at which the forecast cash inflows and outflows have equal value today. | `Summary`, `Valuation & Returns` |
| <a id="ke"></a>**Ke** | Cost of Equity | Annual return hurdle rate (`14.5%` default) used to discount levered sponsor equity cash flows. | `Inputs`, `Valuation & Returns` |
| <a id="ltc"></a>**LTC** | Loan-to-Cost Ratio | Senior construction loan principal divided by total capitalizable facility build cost. | `Inputs`, `Debt & Preferred` |
| <a id="ltv"></a>**LTV** | Loan-to-Value Ratio | Debt principal divided by appraised or market enterprise value of the underlying asset. | Benchmarks |
| <a id="moic"></a>**MOIC** | Multiple on Invested Capital | Total cumulative cash returned divided by total cash invested (`2.50x` means `$2.50` back per `$1.00` invested). | `Summary`, `Valuation & Returns` |
| <a id="npv"></a>**NPV** | Net Present Value | The value today of expected future cash flows after subtracting the cost of the investment. | `Summary`, `Valuation & Returns` |
| <a id="percentage-point"></a>**Percentage point** | Difference between two percentages | A return falling from 20% to 18% drops two percentage points (pp). | `Summary`, `Sensitivities` |
| <a id="peak-debt"></a>**Peak debt** | Highest combined loan balance | The largest sum of senior property debt and GPU debt at any quarter end. Preferred equity is separate. | `Summary`, `Debt & Preferred` |
| <a id="perpetual-preferred"></a>**Perpetual Preferred** | Structured Preferred Equity | Investors earn dividends during construction and receive cash after the last phase opens. A minimum payout applies at sale. | `Inputs`, `Debt & Preferred` |
| <a id="pik"></a>**PIK** | Payment-in-Kind | Interest or dividends added to the balance owed instead of paid in cash. | `Debt & Preferred` |
| <a id="restricted-cash"></a>**Restricted Cash** | Escrowed Collateral Cash | Cash set aside as security that the company cannot spend until it is released. | `Pre-NTP & Queue Security`, `Three Statements` |
| <a id="sofr"></a>**SOFR** | Secured Overnight Financing Rate | Floating U.S. dollar benchmark interest rate to which senior facility and GPU loan spreads are added. | `Inputs`, `Debt & Preferred` |
| <a id="sponsor-equity"></a>**Sponsor common equity** | Cash invested by common owners | Cash the sponsor contributes to cover funding needs. Distributions and sale proceeds are shown separately. | `Summary`, `Valuation & Returns` |
| <a id="spv"></a>**SPV** | Special Purpose Vehicle | Bankruptcy-remote project subsidiary holding one campus or GPU cluster and its non-recourse debt. | `Debt & Preferred`, `Corporate Roll-Up` |
| <a id="standby-lc"></a>**Standby L/C** | Standby Letter of Credit | A bank promises to pay the utility or landlord if the project fails to meet an obligation. The project pays a fee. | `Pre-NTP & Queue Security`, `Corporate Roll-Up` |
| <a id="wacc"></a>**WACC** | Weighted Average Cost of Capital | The weighted cost of debt and equity. The model uses it to value project cash flows today. | `Inputs`, `Valuation & Returns` |
| <a id="yoc"></a>**Yield on Cost (YoC)** | Stabilized Development Yield | Annual site operating income at steady operation, divided by the cost to build the facility. | `Summary`, `Valuation & Returns` |

---

## Accounting standards, REIT metrics and tax

| Term / Acronym | Full name | Definition | Where used |
| --- | --- | --- | --- |
| <a id="adjusted-ebitda"></a>**Adjusted EBITDA** | Operating Cash Earnings | Site operating income less platform support, research, administration, project pursuit costs and standby letter of credit fees. | `Three Statements`, `Summary` |
| <a id="affo"></a>**AFFO** | Adjusted Funds From Operations | REIT cash-flow metric equal to `FFO` minus recurring facility maintenance CapEx. | `Three Statements`, `Summary` |
| <a id="ap-dpo"></a>**AP / DPO** | Accounts Payable / Days Payable Outstanding | Operating bills still unpaid at quarter-end. The model applies payment days to each quarter's bills. Equipment invoices are separate. | `Inputs`, `Three Statements` |
| <a id="ar-dso"></a>**AR / DSO** | Accounts Receivable / Days Sales Outstanding | Customer invoices awaiting payment. The model applies collection days to each quarter's billings after advances. | `Inputs`, `Three Statements` |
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
| <a id="bonus-depreciation"></a>**Bonus Depreciation** | Accelerated First-Year Tax Write-Off | A tax deduction for a share of eligible equipment cost when it enters service. The workbook lets original and replacement fleets use separate eligibility and rate assumptions. | `Inputs`, `CapEx & D&A` |
| <a id="burdened-gm"></a>**Burdened Compute Gross Margin** | Hardware-Burdened Gross Margin | Gross profit after deducting server, GPU, switch, and storage depreciation (`GAAP Gross Profit - IT D&A`). | `Summary`, `Three Statements` |
| <a id="capex"></a>**CapEx** | Capital Expenditures | Long-lived spending on land, shells, electrical/cooling gear, and GPU clusters capitalized onto the Balance Sheet. | `CapEx & D&A`, `Three Statements` |
| <a id="cfo-cfi-cff"></a>**CFO / CFI / CFF** | Operating / Investing / Financing Cash Flows | Three sections of the Cash Flow Statement tracking operations (`CFO`), CapEx/escrows (`CFI`), and debt/equity (`CFF`). | `Three Statements` |
| <a id="cogs"></a>**COGS** | Cost of Goods (Revenue) Sold | Direct site cash costs (power, water, colo rent, hall staff, RMA maintenance, property tax) plus facility D&A. | `OpEx & Leases`, `Three Statements` |
| <a id="da"></a>**D&A** | Depreciation and Amortization | Non-cash quarterly write-down of buildings, MEP gear, GPUs, debt fees, and `ESA` connection intangibles. | `CapEx & D&A`, `Three Statements` |
| <a id="deferred-revenue"></a>**Deferred Revenue** | Unearned Customer Prepayments | Balance Sheet liability for upfront customer cash collected before compute service is delivered (`CHK-05`). | `Revenue & RPO`, `Three Statements` |
| <a id="devex"></a>**DevEx** | Pre-Construction Development Spend | Early legal, zoning, geotechnical, and grid-study spending incurred prior to Notice to Proceed. | `Pre-NTP & Queue Security` |
| <a id="dta"></a>**DTA** | Deferred Tax Asset | A future tax benefit recorded today. A valuation allowance reduces the amount recognized. | `Corporate Roll-Up` |
| <a id="dtl"></a>**DTL** | Deferred Tax Liability | Tax expected in later periods because book and tax timing differ. | `Three Statements` |
| <a id="ebit-ebt"></a>**EBIT / EBT** | Operating Income / Pre-Tax Income | Earnings before interest and taxes (`EBIT`), and earnings after interest before income taxes (`EBT`). | `Three Statements`, `Corporate Roll-Up` |
| <a id="edgar-sec"></a>**EDGAR / SEC** | Securities and Exchange Commission Filings | Official U.S. public-company `10-K`, `10-Q`, `S-1`, and `6-K` disclosures cited in the benchmark survey. | Benchmarks |
| <a id="ffo"></a>**FFO** | Funds From Operations | Net income plus facility depreciation, connection rights amortization and accretion of the retirement obligation. | `Three Statements`, `Summary` |
| <a id="fpa"></a>**FP&A** | Financial Planning and Analysis | Internal finance team managing capacity budgets, unit economics, liquidity, and multi-year forecasts. | Benchmarks |
| <a id="gaap"></a>**GAAP** | Generally Accepted Accounting Principles | Standard U.S. financial-reporting rules governing the Income Statement, Balance Sheet, and Cash Flows. | `Three Statements`, `Summary` |
| <a id="gm"></a>**GM** | Gross Margin | Gross profit as a percentage of revenue, reported on both an unburdened GAAP and hardware-burdened basis. | `Summary`, `Three Statements` |
| <a id="irc-172"></a>**IRC Sec. 172** | Federal NOL Deduction | The model uses an 80% annual deduction limit for its assumed pool of post-2017 losses. | `Corporate Roll-Up` |
| <a id="irc-197"></a>**IRC Sec. 197** | Tax Intangible Amortization | U.S. tax rule governing amortization of acquired business and contract intangibles. | `Pre-NTP & Queue Security` |
| <a id="macrs"></a>**IRS MACRS** | Modified Accelerated Cost Recovery System | U.S. tax depreciation framework. The planning schedule uses simplified straight-line recovery periods. | `CapEx & D&A`, `Three Statements` |
| <a id="pipeline-multiple"></a>**Pipeline multiple** | Planned capacity relative to the group | Multiply the group's megawatts by this figure to estimate additional capacity before construction. | `Corporate Roll-Up` |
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
| <a id="valuation-allowance"></a>**Valuation Allowance** | Tax Benefit Reserve | A reduction in the recorded deferred tax asset. The separate deduction cap determines how much loss can offset cash taxes. | `Corporate Roll-Up` |
| <a id="vat-gst"></a>**VAT / GST** | Value-Added / Goods and Services Tax | Non-U.S. consumption taxes assessed on imported server racks and construction materials outside U.S. sales-tax rules. | `Workbook guide` |

---

## Workbook audit and provenance codes

On **Inputs**, an **ID** is the whole number that identifies a deal or scenario. The first two input controls use these numbers.

| Code | Meaning | Sheet & cell |
| --- | --- | --- |
| <a id="chk-01-13"></a>**`CHK-01` .. `CHK-15`** | Model integrity, required DSCR, engineering, portfolio and contract checks. | `Checks!A6:E16`, `Checks!A26:E29` |
| <a id="adv-01"></a>**`ADV-01`** | Debt-yield advisory. `REVIEW` flags annualized Year 3 Q4 debt yield below the active target in `Inputs!C97` when ending debt is material. | `Checks!C17:D17` |
| <a id="master"></a>**`MASTER`** | Overall verdict for model integrity and the required DSCR check. The debt-yield advisory has its own status. | `Checks!D18` |
| <a id="adv-02"></a>**`ADV-02`** | Every generator case needs site air review. Ask the host for emissions data at a leased site. | `Checks!C30:E30` |
| <a id="ctx-sig"></a>**`CTX-SIG`** | Readable scenario context showing selected case and model identifiers. The page-four assumption record shows the active values separately. | `Checks!C19`, `Summary!B147` |
