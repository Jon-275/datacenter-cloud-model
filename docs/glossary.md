# Glossary of terms and acronyms

Definitions for the commercial, permitting, engineering, silicon, finance, and accounting terms used across the workbook and documentation.

[Contracts](#business-models-and-commercial-contracts) · [Permits and grid](#site-permitting-power-grid-and-pre-construction) · [Power and cooling](#data-center-power-space-and-cooling) · [Chips and tokens](#ai-chips-cluster-hardware-and-token-economics) · [Finance](#project-finance-credit-covenants-and-returns) · [Accounting and tax](#accounting-standards-reit-metrics-and-tax) · [Check codes](#workbook-audit-and-provenance-codes)

**On Summary** · [Sponsor equity](#sponsor-equity) · [Peak debt](#peak-debt) · [IRR](#irr) · [DSCR](#dscr) · [Debt yield](#debt-yield) · [Burdened margin](#burdened-gm)

## Business models and commercial contracts

### Who owns the site and what the customer buys

[Choose an operating model](model-guide.md#inputs) · [Check rent and operating costs](workbook-schedules.md#opex-and-leases)

| Term | Meaning |
| --- | --- |
| <a id="colocation"></a>**Colocation (colo)** | The operator rents data center space, power and cooling from a landlord. |
| <a id="hyperscaler"></a>**Hyperscaler** | A large cloud provider that builds or leases data centers. |
| <a id="neocloud"></a>**Neocloud** | A cloud provider that rents out GPU capacity. |
| <a id="opco"></a>**OpCo** (Operating company) | Runs the computing business and owns the servers. |
| <a id="propco"></a>**PropCo** (Property company) | Owns the site and its power and cooling equipment. |
| <a id="token-factory"></a>**Token factory** | Runs AI models and charges customers for the tokens they use. |

### Contract terms and revenue

[Trace a contract from signing to revenue](workbook-schedules.md#revenue-and-rpo) · [Compare sample terms](requirements-and-benchmarks.md)

| Term | Meaning |
| --- | --- |
| <a id="acv"></a>**ACV** (Annual contract value) | Average revenue per year over the contract term. |
| <a id="api"></a>**API** (Application programming interface) | How software sends requests to a service. In the token example, customers pay by usage. |
| <a id="chip-hour"></a>**Chip-hour** | One chip for one hour. At `$6.10` per chip-hour, 100 committed chip-hours cost the customer `$610`. |
| <a id="cross-connect"></a>**Cross-connect** | A fiber link between the customer's equipment and a network. The model charges a monthly fee. |
| <a id="cud"></a>**CUD** (Committed-use discount) | A lower rate in exchange for a minimum spend or usage commitment. |
| <a id="mrr"></a>**MRR** (Monthly recurring revenue) | Monthly rent and cross-connect fees, billed per kilowatt or cabinet. |
| <a id="nnn"></a>**NNN** (Triple-net lease) | In the landlord example, the tenant pays base rent plus electricity, property taxes and maintenance. |
| <a id="ppa"></a>**PPA** (Power purchase agreement) | A long-term contract to buy electricity at agreed rates from a utility or generator. |
| <a id="rpo"></a>**RPO** (Remaining performance obligations) | Contracted revenue the company has yet to earn. |
| <a id="current-rpo"></a>**Current RPO** | The part of RPO the workbook expects to recognize in the next 24 months. |
| <a id="sla"></a>**SLA** (Service-level agreement) | The uptime or response speed promised to customers, such as tokens per second. |
| <a id="spot"></a>**Spot or on-demand capacity** | Spare GPU capacity sold by the hour without a long-term commitment. |
| <a id="take-or-pay"></a>**Take-or-pay** | The customer pays for reserved capacity even if some goes unused. |
| <a id="tcv"></a>**TCV** (Total contract value) | The value of the contract over its full term. |
| <a id="token"></a>**Token** | A unit of text the service reads or generates. The workbook prices input and output separately per million tokens. |

## Site permitting, power grid and pre-construction

[Review the Pre-NTP & Queue Security schedule](workbook-schedules.md#pre-ntp-and-queue-security) · [Check site assumptions](input-reference.md)

### Site and construction milestones

| Term | Meaning |
| --- | --- |
| <a id="brownfield"></a>**Brownfield** | A former industrial site that may already have power lines, substations or industrial zoning. |
| <a id="greenfield"></a>**Greenfield** | Undeveloped land that may need zoning approval, environmental studies and new power infrastructure. |
| <a id="pre-ntp"></a>**Pre-NTP** | The period before construction approval. Work includes securing land, permits, grid studies and transformer orders. |
| <a id="ntp"></a>**NTP** (Notice to proceed) | Authorization to start construction once the project meets its land, permit and power requirements. |
| <a id="cip"></a>**CIP** (Construction in progress) | Capacity or spending under construction between NTP and handover. [Track construction costs](workbook-schedules.md#capex-and-da). |
| <a id="s-curve"></a>**Straight-line spending** | The model spreads land, shell and building systems costs evenly over each phase's construction quarters. Server payments follow a separate schedule. |
| <a id="rfs"></a>**RFS** (Ready for service) | The quarter a hall has power, passes commissioning and can start earning revenue. |

### Grid connection and deposits

| Term | Meaning |
| --- | --- |
| <a id="btm"></a>**BTM** (Behind-the-meter power) | A generator supplies the site directly, bypassing the retail distribution network. |
| <a id="crd"></a>**CRD** (Commercial readiness deposit) | Cash or a letter of credit that holds a place in the grid connection queue. |
| <a id="esa"></a>**ESA** (Electric service agreement) | The utility contract sets power delivery terms and the security required for minimum demand. |
| <a id="gis"></a>**GIS** (Gas-insulated switchgear) | Compact high-voltage substation equipment. Delivery can take years. |
| <a id="hv"></a>**HV** (High voltage) | The grid feeds campus transformers at 115 to 500 kV in these examples. |
| <a id="lgia"></a>**LGIA** (Large generator interconnection agreement) | The generator's grid contract specifies substation upgrades, deadlines and collateral requirements. |
| <a id="loa"></a>**LOA** (Letter of authorization) | Allows early spending on engineering or substation equipment before the parties sign the full contract. |
| <a id="mpt"></a>**MPT** (Main power transformer) | Reduces grid voltage so the campus can distribute power. |

### Grid operators and rules

| Term | Meaning |
| --- | --- |
| <a id="ercot"></a>**ERCOT** (Electric Reliability Council of Texas) | Manages wholesale power and large grid connections across most of Texas. |
| <a id="ferc"></a>**FERC** (Federal Energy Regulatory Commission) | The U.S. agency overseeing interstate power transmission and interconnection rules. |
| <a id="ferc-2023"></a>**FERC Order 2023** | Groups generator connection requests for study and sets readiness deposits and withdrawal penalties. |
| <a id="iso-rto"></a>**ISO / RTO** (Independent system operator / regional transmission organization) | Runs regional power markets and manages applications to connect to the grid. |
| <a id="nyiso"></a>**NYISO** (New York Independent System Operator) | Manages New York's wholesale electricity market and transmission connections. |
| <a id="pgrr115"></a>**PGRR115 / SB 6** | Texas planning rules and legislation covering studies and security for large loads. The example uses 75 MW as the threshold. |
| <a id="pjm"></a>**PJM Interconnection** | Regional grid operator serving Virginia's data center corridor, Ohio, Pennsylvania and other areas. |
| <a id="puc"></a>**PUC** (Public utility commission) | State regulator that reviews utility rates and collateral requirements. |

### Air permits and generators

The workbook estimates emissions. Confirm the rules, operating limits and timing with the permitting authority for each site.

| Term | Meaning |
| --- | --- |
| <a id="bact"></a>**BACT** (Best available control technology) | The emissions controls a permit may require for a major source. |
| <a id="epa"></a>**EPA** (Environmental Protection Agency) | The U.S. agency that regulates generator emissions and site cleanup. |
| <a id="nepa"></a>**NEPA** (National Environmental Policy Act) | Federal environmental review law relevant to some permits, wetlands and transmission corridors. |
| <a id="nox"></a>**NOx** (Nitrogen oxides) | Pollutants that diesel generators emit during tests and outages. |
| <a id="nsps-iiii"></a>**NSPS Subpart IIII** | EPA emissions standards for stationary diesel engines, including standby generators, under 40 CFR Part 60. |
| <a id="pbr"></a>**PBR** (Permit by rule) | A site can qualify for air authorization by meeting specific conditions. [Texas requirements](https://www.tceq.texas.gov/permitting/air/permitbyrule) |
| <a id="psd"></a>**PSD** (Prevention of Significant Deterioration) | Air review before construction or a major change at a qualifying site. The source and pollutants matter. [EPA overview](https://www.epa.gov/nsr/prevention-significant-deterioration-basic-information) |
| <a id="rice"></a>**RICE** (Reciprocating internal combustion engine) | A stationary diesel or gas engine used for backup power and subject to EPA air rules. |
| <a id="scr"></a>**SCR** (Selective catalytic reduction) | Exhaust treatment that reduces NOx. Check supplier data against expected operating hours. |
| <a id="synthetic-minor"></a>**Synthetic minor** | A site with enforceable operating or emissions limits that keep potential emissions below major-source thresholds. |
| <a id="title-v"></a>**Title V** | The Clean Air Act operating permit program for major sources and some other sites. [EPA criteria](https://www.epa.gov/title-v-operating-permits/who-has-obtain-title-v-permit) |
| <a id="tpy"></a>**tpy** (Tons per year) | Annual emissions in short tons. One short ton weighs 2,000 pounds. |

## Data center power, space and cooling

### Power and floor space

[Check how much capacity fits on site](workbook-schedules.md#capacity-and-power) · [Compare cost per chip-hour](model-guide.md#unit-economics)

| Term | Meaning |
| --- | --- |
| <a id="critical-it-mw"></a>**Critical IT MW** | Power available to servers, switches and storage. Excludes cooling and electrical losses. |
| <a id="provisioned-utility-mw"></a>**Provisioned utility MW** | Peak power the site needs from the grid, including cooling and electrical losses. |
| <a id="pue"></a>**PUE** (Power usage effectiveness) | Total facility power divided by IT power. At 1.14 PUE, a 100 MW IT load needs 114 MW from the grid. |
| <a id="kw-mw-gw"></a>**kW / MW / GW** (Kilowatt / megawatt / gigawatt) | Units of power. 1 MW equals 1,000 kW. 1 GW equals 1,000 MW. |
| <a id="metered-mwh"></a>**Metered MWh** (Megawatt-hours) | Electricity consumed. A 100 MW load uses 100 MWh in one hour. |
| <a id="thermal-load-factor"></a>**Thermal load factor** | Average power draw as a share of rated rack power. Examples range from 85% to 95% for training and 65% to 80% for inference. |
| <a id="core-and-shell"></a>**Core and shell** | The slab, frame, roof and walls before electrical and cooling equipment goes in. |
| <a id="mep"></a>**MEP** (Mechanical, electrical and plumbing) | Equipment that powers and cools the hall, including generators, switchgear, batteries, chillers, dry coolers and pipes. |
| <a id="ups"></a>**UPS** (Uninterruptible power supply) | Batteries or flywheels that supply power during brief outages or while generators start. |
| <a id="sqft"></a>**SqFt** (Square feet) | Unit of area for the building and the usable space inside it. |
| <a id="white-space"></a>**White space** | Floor area for servers, networking and cooling equipment inside the data hall. |

### Rack dimensions and floor loading

[Compare rack weight and floor limits](model-guide.md#chip-and-cooling-specs)

| Term | Meaning |
| --- | --- |
| <a id="eia-rack"></a>**EIA rack** | The model uses a 600 mm cabinet for 19-inch equipment as its standard rack width. |
| <a id="ocp-orw"></a>**OCP ORW** (Open Rack Wide) | A 750 mm cabinet, 25% wider than the standard rack. AMD Helios is one example. |
| <a id="kn-m2"></a>**kN/m²** (Kilonewtons per square meter) | Weight per unit of floor area. A rack can meet the weight limit and still exceed the floor's load limit. |
| <a id="slab-on-grade"></a>**Slab on grade** | A concrete floor supported by the ground. Heavy racks can weigh 1,500 to 1,800 kg or more. SLAB-UPGRADED indicates reinforcement. |

### Cooling equipment

[Check cooling limits and upgrades](model-methods.md#physical-power-cooling-compatibility-and-structural-coupling)

| Term | Meaning |
| --- | --- |
| <a id="ashrae-w45"></a>**ASHRAE W45** | Cooling class for supply water up to 45°C. The site and equipment determine whether the hall needs a chiller. |
| <a id="auto-retrofit"></a>**AUTO-RETROFIT** | The workbook adds liquid cooling costs when high-density racks require an upgrade in an air-cooled hall. See CHK-08. |
| <a id="cdu"></a>**CDU** (Coolant distribution unit) | Pumps coolant to servers and transfers heat from that loop. |
| <a id="crah"></a>**CRAH** (Computer room air handler) | Uses chilled water and fans to cool the air in the server room. |
| <a id="dlc"></a>**DLC** (Direct liquid cooling) | Liquid runs through plates on the chips to carry heat away. |
| <a id="l2a"></a>**L2A sidecar** (Liquid-to-air heat exchanger) | A cabinet beside the rack transfers heat from the coolant to the room's air system in Tier B. |
| <a id="pg-25"></a>**PG-25** | Water mixed with 25% propylene glycol circulates between the server cooling plates and the CDUs. |
| <a id="trim-chiller"></a>**Trim chiller** | Lowers the supply water temperature. In Tier 4, the model adds 0.06 to PUE if the inlet rating falls below 43°C. |

## AI chips, cluster hardware and token economics

### Hardware and cost

[Compare chip specifications](model-guide.md#chip-and-cooling-specs) · [Review price and performance assumptions](requirements-and-benchmarks.md)

| Term | Meaning |
| --- | --- |
| <a id="ai"></a>**AI** (Artificial intelligence) | The examples cover training models and running them to answer requests, also called inference. |
| <a id="asic"></a>**ASIC** (Application-specific integrated circuit) | A chip built for a particular task. Google's TPU and AWS Trainium are examples. |
| <a id="bom"></a>**BOM** (Bill of materials) | The hardware list and its cost, including servers, GPUs, switches, optics, cables and storage. |
| <a id="dgx-hgx"></a>**DGX / HGX** | NVIDIA systems and platforms. Examples use eight H100, H200, B200 or B300 GPUs per server, with air or liquid cooling. |
| <a id="gpu"></a>**GPU** (Graphics processing unit) | A processor that performs many calculations at once to train models and generate responses. |
| <a id="hbm"></a>**HBM / HBM3e / HBM4** (High bandwidth memory) | Stacked memory beside the chip. Its speed can limit how fast the model produces tokens. |
| <a id="oem"></a>**OEM** (Original equipment manufacturer) | A server, chip or transformer supplier that may require a deposit before delivery. |
| <a id="pflops"></a>**PFLOPS / PF / EF** | Computing speed. A petaflop is 10¹⁵ floating-point operations per second. An exaflop is 10¹⁸. |
| <a id="rma"></a>**RMA** (Return merchandise authorization) | The RMA reserve holds spare GPUs for failures. The example sets aside 3% and excludes them from billable capacity. |
| <a id="sku"></a>**SKU** (Stock-keeping unit) | Identifies a chip platform, such as GB300 NVL72 or TPU v7 Ironwood. `Inputs!C9` shows the active selection from 1 to 9. |
| <a id="tco"></a>**TCO** (Total cost of ownership) | Cost per chip-hour or per million tokens, including equipment depreciation, site or lease costs, power, operations and interest. |
| <a id="tdp-tbp"></a>**TDP / TBP** (Thermal design power / total board power) | TDP indicates how much heat cooling must remove. TBP measures power draw for the entire board. Both use watts. |
| <a id="tpu"></a>**TPU** (Tensor processing unit) | Google's AI chip. Examples include TPU v6e and TPU v7 Ironwood. |

### Connections and shared memory

| Term | Meaning |
| --- | --- |
| <a id="ep"></a>**EP** (Expert parallelism) | Splits a model's specialized components across linked GPUs so each chip stores fewer of them. |
| <a id="ici-ocs"></a>**ICI / OCS** (Inter-chip interconnect / optical circuit switch) | Google uses these links and switches to connect thousands of TPUs in one group. |
| <a id="nic"></a>**NIC** (Network interface card) | A 400G or 800G adapter that connects servers over InfiniBand or Ethernet. |
| <a id="nvlink"></a>**NVLink / NVL72** | NVIDIA links that let GPUs share data. The examples connect eight GPUs in a server or 72 in an NVL72 rack. |
| <a id="oam-ubb"></a>**OAM / UBB** (OCP accelerator module / universal baseboard) | Open standards for mounting eight accelerators on a server tray, as in AMD Instinct systems. |
| <a id="scale-up-domain"></a>**Scale-up domain** | A group of accelerators with fast connections for sharing model data. |
| <a id="ualink"></a>**UALink** (Ultra Accelerator Link) | An open standard for connecting accelerators. The example links 72 AMD Instinct GPUs in one rack. |

### Tokens, speed and pricing

[Compare cost and selling price](model-guide.md#unit-economics) · [Trace the token calculations](model-methods.md#token-throughput-and-interactivity-pareto-math)

| Term | Meaning |
| --- | --- |
| <a id="prefill"></a>**Prefill** | Reading the customer's prompt before generating a response. This step uses substantial computing power. |
| <a id="decode"></a>**Decode** | Generating the response one token at a time. Memory speed can limit output. The example charges more for output tokens. |
| <a id="interactivity"></a>**Interactivity (tok/s/user)** | Tokens delivered to one user each second. A higher speed target can reduce the number of requests processed together and raise cost. |
| <a id="throughput"></a>**Throughput (tok/s/chip)** | Tokens each billable chip produces per second across all users. |
| <a id="pareto-frontier"></a>**Pareto frontier** | The highest throughput per chip at each target speed per user. |
| <a id="joules-per-token"></a>**Joules per token** | Energy used to process one token. `Unit Economics!C28` divides facility power in watts at inference load by tokens processed per second. |
| <a id="bf16-fp8"></a>**BF16 / FP8** | 16-bit and 8-bit number formats for training models and running inference. |
| <a id="fp4"></a>**FP4 / NVFP4 / MXFP4** | Four-bit formats can fit roughly twice as many values in memory as eight-bit formats and improve speed on supported chips. |
| <a id="kv-cache"></a>**KV cache** (Key-value cache) | Chip memory that stores earlier context so the model can reuse it. |
| <a id="prompt-cache"></a>**Prompt cache hit rate** | Share of input tokens the service can reuse from memory and bill at a discount. |
| <a id="moe"></a>**MoE** (Mixture of experts) | Only part of the model runs for each token. The full model still needs enough shared memory. |
| <a id="mtp"></a>**MTP** (Multi-token prediction) | Drafts and checks several response tokens at once to increase throughput. |
| <a id="pd-disagg"></a>**PD disaggregation** (Prefill and decode separation) | Separate groups of GPUs read prompts and generate responses to increase throughput. |

## Project finance, credit covenants and returns

### Funding and loan terms

[Trace borrowing and repayment](workbook-schedules.md#debt-and-preferred) · [Check a lender's assumptions](input-reference.md#covenant-years)

| Term | Meaning |
| --- | --- |
| <a id="sponsor-equity"></a>**Sponsor common equity** | Cash the sponsor puts into the project. Summary shows contributions separately from distributions and sale proceeds. |
| <a id="peak-debt"></a>**Peak debt** | The highest combined quarter-end balance of property and GPU loans, excluding preferred equity. Summary shows the first quarter at that peak. |
| <a id="bps"></a>**bps** (Basis points) | 100 basis points equal one percentage point. A 250 bps spread adds 2.50 percentage points to the loan rate. |
| <a id="sofr"></a>**SOFR** (Secured Overnight Financing Rate) | The U.S. dollar reference rate for property and GPU loans. Add the lender's spread to get the borrowing rate. |
| <a id="ddtl"></a>**DDTL** (Delayed draw term loan) | The borrower draws the loan in stages as equipment becomes available. |
| <a id="idc"></a>**IDC** (Interest during construction) | Interest added to the cost of building the facility. Project IRR excludes it. |
| <a id="ltc"></a>**LTC** (Loan to cost) | Construction loan principal divided by the facility costs eligible for financing. |
| <a id="ltv"></a>**LTV** (Loan to value) | Loan principal divided by the asset's appraised or market value. |
| <a id="ig"></a>**IG** (Investment grade) | A credit rating of BBB- or Baa3 or better. Stronger credit can mean larger loans, lower spreads and less utility collateral. |
| <a id="abs"></a>**ABS** (Asset-backed securities) | Bonds backed by a pool of lease payments or GPU contract cash flows. |
| <a id="convertible-notes"></a>**Convertible notes** | Debt that can convert into shares. The model assumes cash interest and repays principal at sale. |
| <a id="perpetual-preferred"></a>**Perpetual preferred equity** | Dividends accrue during construction. Cash payments start after the last phase opens. A minimum payout applies at sale. |
| <a id="pik"></a>**PIK** (Payment in kind) | Unpaid interest or dividends increase the balance owed. |

### Coverage and cash requirements

Check [combined DSCR](workbook-schedules.md#debt-and-preferred) against the lender's minimum. The weakest quarter shows when cash is tightest.

| Term | Meaning |
| --- | --- |
| <a id="cfads"></a>**CFADS** (Cash flow available for debt service) | Adjusted EBITDA less cash taxes and maintenance spending. |
| <a id="dscr"></a>**DSCR** (Debt service coverage ratio) | Divide total CFADS by principal and interest due over the same period. At 1.25x, the project has `$1.25` for every `$1` due. |
| <a id="debt-yield"></a>**Debt yield** | Annualized adjusted EBITDA divided by outstanding debt. The model uses a target to size the loan and checks it again in Year 3, Q4. |
| <a id="restricted-cash"></a>**Restricted cash** | Cash held as collateral until the counterparty releases it. |
| <a id="standby-lc"></a>**Standby L/C** (Standby letter of credit) | For a fee, a bank agrees to pay the utility or landlord if the project fails to meet its obligation. |
| <a id="equity-cure"></a>**Equity cure** | Additional cash the sponsor contributes to restore the minimum cash balance. |
| <a id="cash-sweep"></a>**Cash sweep** | After ramp-up, the sponsor receives a share of cash above the higher of the minimum reserve and the distribution threshold. Payments stop at sale. |

### Returns and sale value

[Trace project and sponsor cash flows](workbook-schedules.md#valuation-and-returns) · [Test an assumption](model-guide.md#sensitivities)

| Term | Meaning |
| --- | --- |
| <a id="irr"></a>**IRR** (Internal rate of return) | The annual rate that makes cash inflows and outflows equal in today's dollars. Project IRR excludes financing. Sponsor IRR reflects it. |
| <a id="moic"></a>**MOIC** (Multiple on invested capital) | Cash returned divided by cash invested. At 2.50x, the investor receives `$2.50` for each `$1` invested. |
| <a id="npv"></a>**NPV** (Net present value) | The value today of future cash flows less the investment cost. |
| <a id="fcff"></a>**FCFF** (Free cash flow to the firm) | Project cash flow after taxes but before borrowing, interest and principal payments. |
| <a id="fcfe"></a>**FCFE** (Free cash flow to equity) | Cash for common owners after financing. At the parent, use distributions and net sale proceeds less contributions. |
| <a id="ke"></a>**Ke** (Cost of equity) | The return the sponsor requires. The model discounts sponsor cash flows at 14.5% by default. |
| <a id="wacc"></a>**WACC** (Weighted average cost of capital) | The combined cost of debt and equity. The model uses this rate to discount project cash flows. |
| <a id="ev-ebitda"></a>**EV/EBITDA** (Enterprise value multiple) | Business value divided by earnings before interest, taxes, depreciation and amortization. The model applies this multiple only to continuing operations. |
| <a id="exit-cap-rate"></a>**Exit cap rate** | Year 10 stabilized site NOI divided by the property sale price. In landlord mode, divide that NOI by the assumed rate to estimate sale value. |
| <a id="yoc"></a>**YoC** (Yield on cost) | Annual site operating income at steady operation divided by the cost to build the facility. |
| <a id="development-spread"></a>**Development spread** | Stabilized yield on cost minus the assumed exit cap rate. |
| <a id="percentage-point"></a>**Percentage point (pp)** | A return falling from 20% to 18% drops two percentage points. |
| <a id="break-even"></a>**Break-even interval** | Two adjacent assumptions where one meets the target and the other misses it. Smaller steps narrow the estimate. |

### Ownership and investment review

[Follow cash to the parent company](model-guide.md#corporate-roll-up)

| Term | Meaning |
| --- | --- |
| <a id="gp-lp"></a>**GP / LP** (General partner / limited partner) | The GP manages the venture. The LP contributes capital. |
| <a id="holdco"></a>**HoldCo** (Holding company) | The parent owns stakes in project companies and pays shared costs and financing expenses. |
| <a id="ic"></a>**IC** (Investment committee) | The group that reviews the assumptions, returns, risks and loan terms before approving an investment. |
| <a id="spv"></a>**SPV** (Special purpose vehicle) | A company set up to hold one site or GPU fleet and its nonrecourse debt, separate from the parent. |
| <a id="fx"></a>**FX** (Foreign exchange) | Currency movements can change the U.S. dollar (USD) value of construction costs, equipment purchases or revenue in other currencies. |

## Accounting standards, REIT metrics and tax

### Earnings and margins

[Reconcile the three statements](workbook-schedules.md#three-statements) · [Compare gross margins](model-guide.md#summary)

| Term | Meaning |
| --- | --- |
| <a id="gaap"></a>**GAAP** (Generally accepted accounting principles) | U.S. financial reporting standards for the income statement, balance sheet and cash flow statement. |
| <a id="site-noi"></a>**Site NOI** (Site net operating income) | Revenue less power, water, rent, site staff, maintenance, property tax and insurance. |
| <a id="cogs"></a>**COGS** (Cost of goods sold) | Direct site operating costs plus facility depreciation and amortization. |
| <a id="gm"></a>**GM** (Gross margin) | Gross profit divided by revenue. The workbook's GAAP measure excludes IT equipment depreciation. |
| <a id="burdened-gm"></a>**Burdened compute gross margin** | Subtract depreciation on servers, GPUs, switches and storage from GAAP gross profit, then divide by revenue. |
| <a id="adjusted-ebitda"></a>**Adjusted EBITDA** | Site NOI less platform support, research, administration, early project expenses and standby letter of credit fees. |
| <a id="opex"></a>**OpEx** (Operating expenses) | Costs of running the business. Below gross profit, the model deducts engineering, research, overhead, early development costs and letter of credit fees. |
| <a id="sga"></a>**SG&A** (Selling, general and administrative) | Overhead for sales, management, legal, finance and public company reporting. |
| <a id="sre"></a>**SRE** (Site reliability engineering) | The cost of the team that keeps servers, networks and cloud services running. The model deducts this below site NOI. |
| <a id="ebit-ebt"></a>**EBIT / EBT** | EBIT is earnings before interest and taxes. EBT includes interest but excludes income taxes. |
| <a id="sbc"></a>**SBC** (Stock-based compensation) | Employee pay in shares. It reduces GAAP EBIT. The parent adds the noncash expense back when calculating FCFE. |
| <a id="cfo-cfi-cff"></a>**CFO / CFI / CFF** | Cash flows from operations (CFO), investments such as equipment and escrow (CFI), and financing such as loans and equity (CFF). |
| <a id="fpa"></a>**FP&A** (Financial planning and analysis) | The finance team that manages budgets, unit costs, cash needs and forecasts. |
| <a id="edgar-sec"></a>**EDGAR / SEC** | EDGAR is the U.S. Securities and Exchange Commission's filings database. The benchmarks cite forms 10-K, 10-Q, S-1 and 6-K. |

### Construction costs, leases and working capital

[Check capital spending](workbook-schedules.md#capex-and-da) · [Review lease balances](workbook-schedules.md#opex-and-leases) · [Trace customer advances](workbook-schedules.md#revenue-and-rpo)

| Term | Meaning |
| --- | --- |
| <a id="capex"></a>**CapEx** (Capital expenditures) | Spending on long-lived assets such as land, buildings, electrical and cooling equipment, and GPU clusters. |
| <a id="devex"></a>**DevEx** (Development spending) | Legal work, zoning, soil tests and grid studies before construction approval. |
| <a id="da"></a>**D&A** (Depreciation and amortization) | Spreads building, equipment, debt fee and connection costs over time. Each quarter's expense reduces earnings without a new cash payment. |
| <a id="ppe"></a>**PP&E** (Property, plant and equipment) | The book value of land, buildings, building systems and computing equipment after depreciation. |
| <a id="aro"></a>**ARO** (Asset retirement obligation) | A legal obligation to pay for future cleanup or removal, such as asbestos removal on a former industrial site. |
| <a id="uncommenced-lease"></a>**Uncommenced lease** | The undiscounted rent commitment on a signed lease for a hall the host has yet to deliver. |
| <a id="rou-asset"></a>**ROU asset** (Right-of-use asset) | Right to use leased space. The model initially records the present value of lease payments when the lease starts. |
| <a id="ap-dpo"></a>**AP / DPO** (Accounts payable / days payable outstanding) | AP is the amount owed to suppliers. DPO estimates how long operating bills remain unpaid. Equipment invoices are separate. |
| <a id="ar-dso"></a>**AR / DSO** (Accounts receivable / days sales outstanding) | AR is the amount customers owe. DSO estimates the time to collect invoices after applying advances. |
| <a id="deferred-revenue"></a>**Deferred revenue** | Customer cash received before the company delivers the service. The balance remains a liability until earned. See CHK-05. |

### Ownership and property returns

[Review a portfolio](model-guide.md#corporate-roll-up) · [Compare public companies](requirements-and-benchmarks.md)

| Term | Meaning |
| --- | --- |
| <a id="jv"></a>**JV** (Joint venture) | A project the operator or developer owns with an investment partner. |
| <a id="nci"></a>**NCI** (Noncontrolling interest) | The partner's share of a consolidated venture's income, cash after financing and sale proceeds. Its share is 100% less the sponsor's stake. |
| <a id="pipeline-multiple"></a>**Pipeline multiple** | Multiply the group's MW by this figure to estimate additional planned capacity before construction. |
| <a id="reit"></a>**REIT** (Real estate investment trust) | A property business with special tax treatment. The benchmarks compare landlords such as Equinix and Digital Realty using NOI, FFO and AFFO. |
| <a id="ffo"></a>**FFO** (Funds from operations) | Net income plus facility depreciation, amortization of connection rights and growth in the asset retirement liability from the passage of time. |
| <a id="affo"></a>**AFFO** (Adjusted funds from operations) | FFO less recurring capital spending to maintain the facility. |

### Accounting references

These entries describe how the workbook applies each Accounting Standards Codification (ASC) topic.

| Term | Meaning |
| --- | --- |
| <a id="asc-323"></a>**ASC 323** (Equity method) | In Mode 3 on Corporate Roll-Up, the parent records its share of the venture's after-tax earnings. The venture keeps its debt on its own books. |
| <a id="asc-350"></a>**ASC 350** (Intangibles) | The model spreads the cost of power connection rights evenly over their useful life. |
| <a id="asc-410-20"></a>**ASC 410-20** (Asset retirement obligations) | The model adds cleanup costs to the asset and records a matching liability at the start. The liability grows each quarter. |
| <a id="asc-606"></a>**ASC 606** (Revenue recognition) | The model tracks contracted backlog and recognizes customer advances as revenue over the service period. |
| <a id="asc-740"></a>**ASC 740** (Income taxes) | Covers deferred taxes, loss carryforwards and allowances for tax benefits the business may be unable to use. |
| <a id="asc-805-50"></a>**ASC 805-50** (Asset acquisitions) | The model records purchased utility service and grid connection rights as intangible assets. |
| <a id="asc-810-vie"></a>**ASC 810 / VIE** (Variable interest entity) | In Mode 2 on Corporate Roll-Up, the parent consolidates 100% of a controlled venture and deducts the partner's share. |
| <a id="asc-815"></a>**ASC 815** (Derivatives and hedging) | Covers the fair value of interest rate swaps, caps and power hedges. |
| <a id="asc-842"></a>**ASC 842** (Leases) | When a colocation lease starts, the model records a right-of-use asset and a lease liability. |
| <a id="asc-970-360"></a>**ASC 970-360** (Real estate development costs) | The model expenses early work on speculative sites in Q1 and capitalizes engineering costs when development is probable. |

### Tax assumptions

[Review the book and tax schedules](model-methods.md#po-to-cash-to-rfs-timing-and-depreciation-cohorts)

| Term | Meaning |
| --- | --- |
| <a id="bonus-depreciation"></a>**Bonus depreciation** | A first-year deduction for part of the cost of eligible equipment. Set eligibility and rates separately for the original and replacement fleets. |
| <a id="dta"></a>**DTA** (Deferred tax asset) | A future tax benefit the company records today. |
| <a id="dtl"></a>**DTL** (Deferred tax liability) | Future taxes arising from differences in the timing of income or expenses for book and tax purposes. |
| <a id="nol"></a>**NOL** (Net operating loss) | A tax loss the company can carry forward to reduce taxable income in later years. |
| <a id="valuation-allowance"></a>**Valuation allowance** | Reduces the tax benefit recorded as an asset. A separate deduction limit determines how much loss can offset taxable income each year. |
| <a id="irc-172"></a>**IRC Sec. 172** (Loss deduction) | The model assumes post-2017 losses can offset up to 80% of taxable income each year. |
| <a id="irc-197"></a>**IRC Sec. 197** (Amortization of intangibles) | Covers deductions over time for certain acquired business and contract rights. |
| <a id="macrs"></a>**IRS MACRS** (Modified Accelerated Cost Recovery System) | The U.S. tax depreciation system. The planning model simplifies the calculation by spreading remaining cost evenly over each recovery period. |
| <a id="tcja"></a>**TCJA** (Tax Cuts and Jobs Act) | The 2017 U.S. law underlying the model's assumptions about bonus depreciation and the 80% limit on loss deductions. |
| <a id="vat-gst"></a>**VAT / GST** (Value-added tax / goods and services tax) | Consumption taxes that may apply to imported racks and construction materials outside the United States. |

## Workbook audit and provenance codes

An **ID** identifies a deal or scenario. Choose a name or number in `Inputs!C4` for the deal and `Inputs!C5` for the scenario.

| Code | Meaning | Where to look |
| --- | --- | --- |
| <a id="master"></a>**`MASTER`** | Overall status for model integrity and required debt coverage. Review the two advisories separately. | `Checks!D18` |
| <a id="chk-01-13"></a>**`CHK-01` to `CHK-15`** | Checks for model errors, debt coverage, engineering limits, contract terms and portfolio totals. | `Checks!A6:E16`, `Checks!A26:E29` |
| <a id="adv-01"></a>**`ADV-01`** | REVIEW means Year 3 Q4 debt yield fell below the target in `Inputs!C97` while a material loan balance remained. | `Checks!C17:D17` |
| <a id="adv-02"></a>**`ADV-02`** | Review emissions for every site with generators. For a leased site, ask the host for its emissions data. | `Checks!C30:E30` |
| <a id="ctx-sig"></a>**`CTX-SIG`** | Identifies the deal, scenario, equipment, cooling, asset life and capacity. Summary page 4 lists the assumptions. | `Checks!C19`, `Summary!B147` |

[Look up a check](workbook-schedules.md#checks) · [Workbook guide](model-guide.md) · [Walkthrough](getting-started.md) · [All guides](README.md)
