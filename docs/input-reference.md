# Inputs reference

Save a private copy. Choose a deal in `Inputs!C4` and a scenario in `C5`. Select **Deal Setup** in A1 to see the terms for that business. Follow **Edit** in column E to change a value, or select **Enter deal terms** to work down the highlighted column. Use **Show** in D6 and select all rows to see advanced and technical inputs. Column C below the selectors shows the value the model uses.

Enter a site name or location in row 178 under your deal. Check the units beside each amount. A blank required field can leave returns unavailable. Use zero only when you mean zero or when the field specifies a fallback.

| What you want to change | Where to edit | Who it affects |
| --- | --- | --- |
| A deal term | Use column E for Self-build, F for Leased colo, G for Token sales, H for Landlord or I for Retrofit. | The selected deal across scenarios, including sites in the portfolio that use that deal. |
| A standard scenario | In rows 120–126 use E for Base, F for Upside, G for Downside or H for Delay. | Every deal that uses the scenario. |
| A separate test | On [Sensitivities](model-guide.md#sensitivities), edit `F110:F116`. | The Custom column in the comparison. |

### Check the source

**Sample** means the value matches the starting example. **Changed** means it differs. Neither tells you whether a quote is reliable.

Select the link in column G of Deal Setup. In D, type the value you reviewed in the units shown. Choose the source type in E. Enter the document date in F and the reference in G. Enter the value itself. A formula that follows the input cannot confirm the quote.

Keep site names and document references to 80 characters each. Leave missing details blank. If **Checks** flags a paste, check the date, source type and length of the reference as well as the amount.

**Confirmed** means a quote, contract or published source has a date and reference and its recorded value matches the term. Check the document yourself. An estimate, a missing source or a changed value stays **Open**. A zero chip-hour override uses the catalog and stays open. Review each scenario separately. Row 176 counts open terms for the selected case.

### Enter amounts and rates

- For $5 million in a `$M` field, enter `5`. For a share of 20%, enter `20%` or `0.20`.
- A price multiplier of `0.85` cuts the price by 15%. A utilization change of `-5%` takes 80% to 75%. A spread change of `100` basis points adds one percentage point.
- For a committed chip-hour price, enter the customer's quote in row 51. Use `0` to return to catalog pricing. Check **Opening rate** before and after the scenario adjustment.

**Custom assumptions** appears when you change the active deal, scenario, pre-construction assumptions or applicable chip and cooling settings. Restore those inputs to clear the label. Check the [covenant years](#covenant-years) separately. They stay in effect across deals.

For edits on other sheets, see [portfolio ownership](#portfolio-inputs), [site and utility deposits](#site-inputs) and [debt coverage](#covenant-years).

[Workbook guide](model-guide.md#inputs) · [Glossary](glossary.md) · [Calculation rules](model-methods.md) · [Five-minute walkthrough](getting-started.md)

<a id="key-assumptions-start-here"></a>

## Key assumptions (start here)

Start with the inputs that apply to your business. The examples show Deal 1 unless the row lists several sites. Check capacity and service dates with the utility, prices and prepayments with the customer, and financing terms with the lender.

| Sheet & cells | Assumption | Deal 1 default | Primary outputs driven |
| --- | --- | --- | --- |
| `Inputs!E8:I8` | Operating Mode (`1-4`) | `1` (Self-Build) | Switches PropCo build, `ASC 842` colo lease, token API, or landlord rent |
| `Inputs!E9:I9` | Gen-1 Chip Architecture (`1-9`) | `4` (`GB300 NVL72`) | Chips per MW, hardware cost, rack power and weight, and cost per million tokens |
| `Inputs!E11:I11` | Facility Cooling Tier (`1-4`) | `4` (`ASHRAE W45`) | `Effective PUE`, MEP CapEx, `CDU` count, and `AUTO-RETROFIT` flag |
| `Inputs!E12:I12` | GPU GAAP Useful Life (`4-6` yrs) | `5` years | Hourly hardware D&A (`$/Chip-hr` TCO) and Burdened Compute Gross Margin |
| `Inputs!E22:I28` | Data Centers (`1..N`), Phase MW & RFS | `1` x `25/35/40 MW` (`Q3/Q5/Q8`) | Total campus megawatts, construction `IDC`, and sponsor equity cures |
| `Inputs!E51:I51` | Committed Rate Override (`$/hr`) | `$0.00` (`$5.45` cat.) | Contracted [RPO](glossary.md#rpo) backlog, `DSCR`, `Debt Yield`, and project IRR |
| `Inputs!E56:I56` | Upfront Customer Prepayment (`%`) | `20.0%` | Net unprepaid GPU [DDTL](glossary.md#ddtl) loan size and upfront sponsor equity |
| `Inputs!E75:I75` | Utility Grid Power Tariff (`$/MWh`) | `$62.00` | Changes grid electricity costs and unit margins. |
| `Pre-NTP & Queue Security!E23:I23` | Standby L/C Substitution Share (`%`) | `65.0%` | How much collateral the sponsor must post in cash |
| `Corporate Roll-Up!I6:I10` | Cluster Consolidation Mode (`1-3`) | `1, 1, 1, 3, 2` | Which sites contribute to consolidated revenue and debt |

## Selector code tables

Choose a name or number for the deal and scenario. Use whole numbers for the other selectors on Inputs. The Modes column in the detailed tables shows where an input applies. For example, M2 means leased colocation. All means all four modes.

| Selector | Valid codes and meanings |
| --- | --- |
| Reference Deal (`C4`) | `1` = GB300 Self-Build · `2` = GB300 Leased-Colo · `3` = Rubin Token Factory · `4` = Turnkey PropCo · `5` = Air Retrofit / Custom |
| Scenario (`C5`) | `1` = Base Case · `2` = Upside Case · `3` = Downside Case · `4` = 6-Mo Energization Delay (`+2` qtr RFS slip, `+8%` CapEx, 3 percentage point drop in spot and inference utilization, `+5.0%` electricity tariff multiplier, `+75 bps` spread) |
| Operating Mode | `1` = Self-Build Neocloud (`M1`) · `2` = Leased-Colo Neocloud (`M2`) · `3` = Full-Stack Token Factory (`M3`) · `4` = Turnkey PropCo Landlord (`M4`) |
| Accelerator SKU | `1` = HGX H200 Air · `2` = DGX/HGX B200 · `3` = GB200 NVL72 · `4` = GB300 NVL72 · `5` = Vera Rubin VR200 NVL72 · `6` = Instinct MI355X · `7` = Helios MI455X · `8` = TPU v7 Ironwood · `9` = Trainium3 UltraServer |
| Cooling Tier | `1` = Tier A Air (`<=50 kW`) · `2` = Tier B Air + L2A Sidecar (`<=145 kW`) · `3` = Tier C Chiller DLC (`<=260 kW`) · `4` = Tier D Warm-Water DLC (`ASHRAE W45`, `<=300 kW`) |
| GPU Useful Life | `4`, `5`, or `6` years straight-line GAAP book life |
| Workload SLA | `1` = Chat (`60 tok/s/user`) · `2` = Reasoning (`75 tok/s/user`) · `3` = Agentic (`100 tok/s/user`) · `4` = Batch (`20 tok/s/user`) |
| Terminal Method | `1` = Exit Cap Rate (`M4`) or Terminal EV/EBITDA (`M1-M3`) · `2` = Facility & Hardware Asset Salvage |

### Timing and units to check

- **Equipment replacement.** The Year 6 note in the workbook assumes a five-year contract. Count from each phase's service date. A phase that starts in quarter 8 with a 20-quarter term replaces its fleet in quarter 28 if refresh is on.
- **Standalone loan sizing.** Row 137 takes monthly rent per kW. Divide an annual quote per kW by 12. Rows 138 and 139 take annual costs in millions per MW.
- **Sale costs.** Use rows 131–134 for obligations outside the forecast. The model already pays outstanding equipment invoices and settles customer advances at sale.

<!-- BEGIN SYNC:INPUTS_DICTIONARY -->
<a id="deal-and-stress-controls"></a>

## Deal and stress controls

**Rows 4-5.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 4 | Choose a deal | Deal ID | 1 | Self-build, Leased colo, Token sales, Landlord, Retrofit, 1, 2, 3, 4, 5 | All | Choose a deal by name or number to set the active column. |
| 5 | Choose a scenario | Scenario ID | 1 | Base, Upside, Downside, Delay, 1, 2, 3, 4 | All | Choose Base, Upside, Downside or Delay. |

<a id="architecture-operating-mode-and-accounting-selectors"></a>

## Architecture, operating mode & accounting selectors

**Rows 8-20.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 8 | Operating Mode Selector (1-4) | Code 1-4 | 1 | 1..4 | All | 1=Self-Build Neocloud, 2=Leased-Colo, 3=Token Factory, 4=Turnkey PropCo. |
| 9 | Gen-1 Primary Chip Architecture (1-9) | SKU 1-9 | 4 | 1..9 | All | Gen-1 accelerator SKU deployed across Phases 1-3 at initial RFS. |
| 10 | Gen-2 Fleet Refresh Chip Architecture (1-9) | SKU 1-9 | 5 | 1..9 | M1, M2, M3 | If row 15 is on, each phase switches to this chip after the contract term in row 55. |
| 11 | Facility Cooling Architecture Tier (1-4) | Tier 1-4 | 4 | 1..4 | All | 1=Air Hall, 2=Air+L2A Sidecar, 3=Chiller DLC, 4=Warm-Water ASHRAE W45. |
| 12 | GPU & Networking GAAP Useful Life | Years | 5 | 4..6 | M1, M2, M3 | GAAP book straight-line life (4y Nebius, 5y Lambda, 6y CoreWeave). |
| 13 | Target Inference Workload / SLA Profile (1-4) | Prof 1-4 | 2 | 1..4 | M1, M2, M3 | 1=Chat 60 tok/s, 2=Reasoning 75 tok/s, 3=Agentic 100 tok/s, 4=Batch 20 tok/s. |
| 14 | Enable Native FP4 / MXFP4 Serving (0/1) | Binary | 1 | 0..1 | M1, M2, M3 | Enables native FP4/MXFP4 throughput multiplier on supported silicon. |
| 15 | Enable Mid-Life Fleet Refresh After Contract 1 (0/1) | Binary | 1 | 0..1 | M1, M2, M3 | Replaces Gen-1 racks with Gen-2 SKU after initial contract term. |
| 16 | Active Flag: Owns / Builds Facility (PropCo) | Flag | 1 | Calculated | All | Active in Modes 1, 3, 4 |
| 17 | Active Flag: Owns / Operates GPU Fleet (OpCo) | Flag | 1 | Calculated | All | Active in Modes 1, 2, 3 |
| 18 | Active Flag: Leases Turnkey Colocation (ASC 842) | Flag | 0 | Calculated | All | Active in Mode 2 |
| 19 | Active Flag: Monetizes via Token API (Layer 3) | Flag | 0 | Calculated | All | Active in Mode 3 |
| 20 | Active Flag: Pure Turnkey Landlord (Layer 1) | Flag | 0 | Calculated | All | Active in Mode 4 |

<a id="modular-data-center-count-variable-it-capacity-and-energization-rfs-schedule"></a>

## Modular data center count, variable IT capacity & energization (RFS) schedule

**Rows 22-32.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 22 | Data Centers in Campus (1..N) | Count | 1 | 1..200 | All | Number of modular data centers (1 to N) scaled across the campus. |
| 23 | Phase 1 Critical IT Load (per Data Center) | MW | 25.0 | >= 0 | All | Anchor hall Critical IT power capacity per data center energized at Phase 1 RFS. |
| 24 | Phase 1 Base RFS Quarter (1-32) | Qtr # | 3 | 1..32 | All | Base Ready-for-Service quarter for Phase 1 before schedule delay. |
| 25 | Phase 2 Critical IT Load (per Data Center) | MW | 35.0 | >= 0 | All | Second hall Critical IT power capacity per data center energized at Phase 2 RFS. |
| 26 | Phase 2 Base RFS Quarter (1-32) | Qtr # | 5 | 1..32 | All | Base Ready-for-Service quarter for Phase 2 before schedule delay. |
| 27 | Phase 3 Critical IT Load (per Data Center) | MW | 40.0 | >= 0 | All | Third hall Critical IT power capacity per data center energized at Phase 3 RFS. |
| 28 | Phase 3 Base RFS Quarter (1-32) | Qtr # | 8 | 1..32 | All | Base Ready-for-Service quarter for Phase 3 before schedule delay. |
| 29 | Total Planned Critical IT Capacity | MW | 100.0 | Calculated | All | Data Centers (1..N) x Sum of Phases 1-3 |
| 30 | Effective Phase 1 RFS Quarter (incl. Delay) | Qtr # | 3 | Calculated | All | Base RFS + Delay |
| 31 | Effective Phase 2 RFS Quarter (incl. Delay) | Qtr # | 5 | Calculated | All | Base RFS + Delay |
| 32 | Effective Phase 3 RFS Quarter (incl. Delay) | Qtr # | 8 | Calculated | All | Base RFS + Delay |

<a id="facility-development-propco-tax-exemption-and-nnn-lease-terms"></a>

## Facility development (PropCo), tax exemption & NNN lease terms

**Rows 34-47.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 34 | Powered Land & Substation Interconnect Cost | $M / MW | $0.85 | >= 0 | M1, M3, M4 | Non-depreciable powered land and utility substation basis per IT MW. |
| 35 | Core & Shell Civil / Structural Cost | $M / MW | $1.65 | >= 0 | M1, M3, M4 | Powered shell civil and structural cost per Critical IT MW. |
| 36 | Base Electrical & Mechanical (Air Baseline) | $M / MW | $8.40 | >= 0 | M1, M3, M4 | Baseline air-cooled electrical and mechanical plant per IT MW. |
| 37 | Construction quarters per phase | Quarters | 4 | 1..120 | M1, M3, M4 | Spread costs evenly through the service quarter. |
| 38 | State & Local Statutory Sales Tax Rate | % | 6.50% | 0%..100% | All | Statutory state and local sales tax rate before data center exemptions. |
| 39 | Data Center Tax Incentive Exemption Share | % | 85.0% | 0%..100% | All | Share of qualified MEP and IT equipment exempt from sales tax. |
| 40 | Effective After-Exemption Equipment Tax Multiplier | x | 1.01x | Calculated | All | 1 + SalesTax * (1 - Exemption%) |
| 41 | Core & Shell GAAP Useful Life | Years | 30 | 1..60 | M1, M3, M4 | GAAP straight-line depreciation life for core and shell. |
| 42 | Electrical, Mechanical & Cooling Useful Life | Years | 15 | 1..60 | M1, M3, M4 | GAAP straight-line depreciation life for electrical, cooling, and CDUs. |
| 43 | Recurring Facility Maintenance CapEx (% Ex-Pwr Rev) | % | 1.20% | 0%..100% | All | Recurring facility CapEx deducted in REIT AFFO and lender CFADS. |
| 44 | PropCo Base Triple-Net Lease Rate | $/kW-mo | $152.00 | >= 0 | M4 | Base triple-net landlord lease rate billed per Critical IT kW-month. |
| 45 | Annual Lease Escalator | % | 3.00% | 0%..100% | M2, M4 | Annual compounding rent escalator applied to NNN and colocation leases. |
| 46 | Electricity & Water Pass-Through Recovery (NNN) | % | 100.0% | 0%..100% | M4 | Share of metered utility power passed through to PropCo tenants. |
| 47 | Interconnection / Cross-Connect Fee | $/rack-mo | $300.00 | >= 0 | M4 | Monthly recurring fiber cross-connect fee per active rack. |

<a id="compute-fleet-contract-pricing-override-rpo-and-asc-842-colocation"></a>

## Compute fleet, contract pricing override, RPO & ASC 842 colocation

**Rows 49-63.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 49 | Compute Racks Share of Critical IT Power | % | 88.0% | 0%..100% | All | Share of Critical IT MW allocated to compute racks vs fabric/storage. |
| 50 | Hot-Spare / RMA Non-Billable GPU Buffer | % | 3.00% | 0%..100% | M1, M2, M3 | Non-billable hot-spare GPU share reserved for RMA replacements. |
| 51 | Committed Rate Override (0 = Use Chip Catalog) | $/Chip-hr | $0.00 | >= 0 | M1, M2 | Custom committed $/chip-hr override (0 uses Chip & Cooling Specs catalog). |
| 52 | Effective Gen-1 Committed Rate (incl. Stress) | $/Chip-hr | $5.45 | Calculated | M1, M2, M3 | Resolved Gen-1 committed $/chip-hr rate from custom override or catalog times stress. |
| 53 | Effective Gen-2 Committed Rate (incl. Stress) | $/Chip-hr | $7.85 | Calculated | M1, M2, M3 | Resolved Gen-2 committed $/chip-hr rate from custom override or catalog times stress. |
| 54 | Committed Take-or-Pay Capacity Share | % | 85.0% | 0%..100% | M1, M2 | Share of billable fleet contracted under multi-year take-or-pay RPO. |
| 55 | Committed Compute Contract Duration | Quarters | 20 | 1..120 | M1, M2, M3 | Duration of committed take-or-pay compute contracts in quarters. |
| 56 | Upfront Customer Prepayment (% Committed CapEx) | % | 20.0% | 0%..100% | M1, M2 | Upfront customer prepayment as a share of committed IT CapEx. |
| 57 | On-Demand / Spot Pool Base Utilization | % | 68.0% | 0%..100% | M1, M2 | Baseline utilization achieved on the uncontracted spot GPU pool. |
| 58 | Post-Contract Secondary Rental Rate Retention | % | 50.0% | 0%..100% | M1, M2 | Share of the committed rate earned after the contract ends for either generation. The effective share after stress ranges from 20% to 95%. |
| 59 | OEM / GPU Vendor Prepayment Deposit | % | 20.0% | 0%..100% | M1, M2, M3 | OEM hardware deposit paid two quarters ahead of tranche RFS. |
| 60 | CapEx Incurred-but-Unpaid Quarter-End AP | % | 20.0% | 0%..100% | M1, M2, M3 | Share of equipment cost paid one quarter after delivery. Any unpaid balance at sale is due at closing. |
| 61 | Leased Turnkey Colocation Rate (Mode 2) | $/kW-mo | $165.00 | >= 0 | M2 | Turnkey third-party colocation lease rate paid per Critical IT kW-month. |
| 62 | Colocation Lease Term (ASC 842) | Quarters | 40 | 1..120 | M2 | Contiguous host coverage from each hall's RFS. A longer term models an agreed extension. |
| 63 | ASC 842 Incremental Borrowing Rate | % | 7.20% | 1%..50% | M2 | Incremental borrowing rate used to value ASC 842 ROU assets and liabilities. |

<a id="token-factory-managed-inference-api-pricing-and-serving-multipliers"></a>

## Token factory / managed inference API pricing & serving multipliers

**Rows 65-73.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 65 | API Uncached Input Token Price | $ / 1M Tok | $0.45 | >= 0 | M1, M2, M3 | Uncached prompt prefill API price per 1 million input tokens. |
| 66 | Prompt-Cached Input Price Ratio | % of Input | 20.0% | 0%..100% | M1, M2, M3 | Price ratio billed on prefix-cached input tokens relative to uncached. |
| 67 | API Output Decode Token Price | $ / 1M Tok | $4.20 | >= 0 | M1, M2, M3 | Bandwidth-bound decode API price per 1 million output tokens. |
| 68 | Output Tokens Share of Total Token Volume | % | 8.00% | 0%..100% | M1, M2, M3 | Decode output token share of total served token volume. |
| 69 | Prompt Prefix Cache Hit Rate | % | 78.0% | 0%..100% | M1, M2, M3 | Share of input prefill tokens hitting KV prefix cache. |
| 70 | Native FP4 / MXFP4 Serving Throughput Uplift | x | 1.35x | > 0 | M1, M2, M3 | Throughput uplift when native FP4/MXFP4 serving is active. |
| 71 | Prefill/Decode Disagg + Speculative Decoding Mult | x | 1.15x | > 0 | M1, M2, M3 | Throughput uplift from prefill/decode disaggregation and speculative decode. |
| 72 | 24/7 Latency-Bounded Serving Utilization | % | 48.0% | 0%..100% | M1, M2, M3 | 24x7 diurnal latency-bounded serving utilization ceiling. |
| 73 | Effective Realized Revenue per 1M Total Tokens | $ / 1M Tok | $0.492 | Calculated | All | Blended across input/output mix, cache hits & stress |

<a id="power-procurement-site-cogs-corporate-opex-and-working-capital"></a>

## Power procurement, site COGS, corporate OpEx & working capital

**Rows 75-90.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 75 | Utility Grid Firm Electricity Tariff | $ / MWh | $62.00 | >= 0 | All | Firm utility substation electricity tariff in dollars per MWh. |
| 76 | Behind-the-Meter (BTM) Gas Generation Share | % | 20.0% | 0%..100% | All | Share of site electricity supplied by behind-the-meter generation. |
| 77 | Behind-the-Meter All-In Generation Cost | $ / MWh | $78.00 | >= 0 | All | All-in fuel and O&M generation cost for behind-the-meter power. |
| 78 | Annual Electricity Tariff Escalation | % | 2.50% | 0%..100% | All | Annual compounding escalation rate on blended electricity tariffs. |
| 79 | Year-1 Blended Electricity Cost | $ / MWh | $65.20 | Calculated | All | Grid + BTM weighted power rate x Stress |
| 80 | Cooling Water, Glycol & Loop Treatment | $ / MWh | $1.80 | >= 0 | All | Cooling tower makeup water and closed-loop glycol/PG-25 treatment per MWh. |
| 81 | Site Technicians, Critical Ops & Security | $M/MW-yr | $0.095 | >= 0 | All | 24x7 critical facility engineers, rack technicians, and site security. |
| 82 | Hardware Maintenance, Optics & Spare Parts | % IT BOM/yr | 2.20% | 0%..100% | M1, M2, M3 | Annualized out-of-warranty optics, NIC, and server maintenance % of IT BOM. |
| 83 | Property Tax & Facility Insurance | $M/MW-yr | $0.075 | >= 0 | M1, M3, M4 | Annual real-property tax and facility insurance per Critical IT MW. |
| 84 | Cloud Orchestration & SRE Personnel (% Ex-Pwr Rev) | % | 5.50% | 0%..100% | M1, M2, M3 | Cloud orchestration and SRE payroll reported in Tech & Infrastructure. |
| 85 | Platform R&D Fixed Base | $M / Qtr | $4.50 | >= 0 | M1, M2, M3 | Fixed quarterly platform and kernel R&D payroll ($0 in Mode 4). |
| 86 | Platform R&D Variable (% Ex-Pwr Rev) | % | 5.50% | 0%..100% | M1, M2, M3 | Variable R&D scaling with revenue in operating modes 1-3. |
| 87 | Corporate SG&A Fixed Base | $M / Qtr | $4.50 | >= 0 | All | Fixed quarterly corporate G&A base ($1.50M/qtr override in Mode 4). |
| 88 | Sales & G&A Variable (% Ex-Pwr Rev) | % | 5.00% | 0%..100% | All | Variable sales, general, and administrative expense % of revenue. |
| 89 | Accounts Receivable Days (DSO on Cash Billed) | Days | 35.0 | >= 0 | All | Days sales outstanding applied strictly to non-prepaid cash-billed revenue. |
| 90 | Operating Accounts Payable Days (DPO) | Days | 35.0 | >= 0 | All | Days payable outstanding applied to direct cash COGS and cash OpEx. |

<a id="capital-markets-4-way-lender-covenants-tax-and-valuation-parameters"></a>

<a id="capital-markets-loan-sizing-tax-and-valuation-parameters"></a>

## Capital markets, loan sizing, tax & valuation parameters

**Rows 92-117.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 92 | Benchmark Reference Rate (SOFR) | % | 4.10% | 0%..100% | All | Floating benchmark interest rate for PropCo senior and GPU DDTL debt. |
| 93 | PropCo Construction / Term Loan Max LTC | % | 65.0% | 0%..100% | M1, M3, M4 | Maximum senior construction-to-permanent Loan-to-Cost ratio on facility CapEx. |
| 94 | PropCo Debt Credit Spread over SOFR | bps | 250.0 | >= 0 | M1, M3, M4 | Senior PropCo credit spread in basis points over SOFR. |
| 95 | PropCo Term Loan Amortization Schedule | Quarters | 80 | 1..120 | M1, M3, M4 | Post-stabilization straight-line amortization horizon for PropCo debt. |
| 96 | Lender Minimum DSCR Covenant & Sizing Target | x | 1.25x | > 0 | All | Loan sizing and DSCR floor. The test defaults to Years 3–6. |
| 97 | Debt Yield Sizing and Advisory Target | % | 9.50% | 1%..50% | All | Loan sizing and the Year 3 Q4 advisory target. |
| 98 | Enable PropCo Perpetual Preferred Tranche (0/1) | Binary | 1 | 0..1 | M1, M3, M4 | Enables structured perpetual preferred equity tranche on facility build. |
| 99 | Preferred Equity Share of Facility Build | % | 10.0% | 0%..100% | M1, M3, M4 | Share of facility CapEx funded by perpetual preferred equity. |
| 100 | Preferred Dividend Rate (PIK in Build, Cash Post) | % | 12.75% | 0%..100% | M1, M3, M4 | Annual preferred dividend rate. Cash starts after the last active phase is ready. |
| 101 | Preferred Equity Liquidation MOIC Floor | x | 1.80x | > 0 | M1, M3, M4 | Minimum multiple on invested preferred capital at Q40 exit waterfall. |
| 102 | GPU DDTL Advance Rate (% Unprepaid IT CapEx) | % | 65.0% | 0%..100% | M1, M2, M3 | GPU SPV DDTL advance rate against net unprepaid IT hardware CapEx. |
| 103 | GPU DDTL Credit Spread over SOFR | bps | 275.0 | >= 0 | M1, M2, M3 | GPU DDTL credit spread in basis points over SOFR. |
| 104 | GPU DDTL Amortization Tenor | Quarters | 16 | 1..120 | M1, M2, M3 | Requested GPU principal installments after the draw. In Modes 1 and 2 they end by the last contract quarter. |
| 105 | Upfront Debt Arrangement / Structuring Fee | % | 1.50% | 0%..100% | All | Capitalized arrangement and structuring fee paid on debt draws. |
| 106 | Debt Issuance Cost Amortization Period | Quarters | 20 | 1..120 | All | Straight-line non-cash amortization window for debt issuance fees. |
| 107 | Effective Corporate Income Tax Rate | % | 21.0% | 0%..100% | All | Blended federal and state statutory corporate income tax rate. |
| 108 | Original Equipment Tax Bonus Rate | % | 60.0% | 0%..100% | All | First-year accelerated tax bonus depreciation on qualified IT hardware. |
| 109 | Minimum Operating Cash Balance Floor | $M | $25.0 | >= 0 | All | Minimum operating cash floor maintained via sponsor equity cures. |
| 110 | Excess Cash Distribution Threshold | $M | $75.0 | >= 0 | All | Post-stabilization cash balance above which excess cash sweeps to equity. |
| 111 | Quarterly Distributable Surplus Sweep Share | % | 75.0% | 0%..100% | All | Share of post-ramp surplus cash above threshold distributed quarterly. |
| 112 | Weighted Average Cost of Capital (WACC) | % | 9.50% | 1%..50% | All | Weighted Average Cost of Capital used to discount Unlevered Project NPV. |
| 113 | Levered Cost of Equity (Ke) | % | 14.50% | 1%..50% | All | Sponsor Cost of Equity hurdle rate used to discount Levered Equity NPV. |
| 114 | PropCo Exit Capitalization Rate | % | 6.50% | 1%..50% | M4 | Exit capitalization rate applied to Year-10 Site NOI in Mode 4. |
| 115 | Neocloud / Token Terminal EV/EBITDA Multiple | x | 4.50x | > 0 | M1, M2, M3 | Terminal EV / Year-10 Adjusted EBITDA multiple in Modes 1-3. |
| 116 | Terminal Valuation Method (1=Mult/Cap, 2=Salvage) | Code 1-2 | 1 | 1..2 | All | 1 = Exit Cap Rate (Mode 4) or EV/EBITDA (Modes 1-3); 2 = Asset Salvage. |
| 117 | End-of-Horizon Hardware Salvage (% Active BOM) | % | 10.0% | 0%..100% | M1, M2, M3 | Terminal hardware residual value % of active gross IT BOM under Method 2. |

<a id="scenario-drivers-shared-across-all-deals"></a>

## Scenario drivers shared across all deals

**Rows 120-126.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 120 | Commercial Pricing Multiplier | x | 1.00x | > 0 | All | Uses the scenario selected in C5. |
| 121 | Spot / Inference Utilization Delta | % | 0.0% | -50%..50% | All | Uses the scenario selected in C5. |
| 122 | Facility & Hardware CapEx Multiplier | x | 1.00x | > 0 | All | Uses the scenario selected in C5. |
| 123 | Energization / RFS Schedule Slip | Quarters | 0 | 0..8 | All | Uses the scenario selected in C5. |
| 124 | Electricity Tariff Multiplier | x | 1.00x | > 0 | All | Uses the scenario selected in C5. |
| 125 | Debt Credit Spread Delta | bps | 0.0 | -500..1000 | All | Uses the scenario selected in C5. |
| 126 | Post-Contract Secondary Rate Delta | % | 0.0% | -50%..50% | All | Uses the scenario selected in C5. |

<a id="active-construction-timeline"></a>

## Active construction timeline

**Rows 129-129.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 129 | Last Active Phase Ready-for-Service Quarter | Qtr # | 8 | Calculated | All | Latest delayed date among positive-capacity phases. Zero means no active phase. |

<a id="exit-assumptions"></a>

## Exit assumptions

**Rows 131-134.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 131 | Renew Host Leases Ending at Exit (0/1) | Flag | 0 | 0..1 | All | Mode 2 going concern only. Covers halls operating in Q40 with no term left in Q41. |
| 132 | Host Lease Renewal Cost at Exit | $M | $0.0 | >= 0 | All | Enter the Q40 cash equivalent for the selected renewal. Exclude rent already in exit earnings. |
| 133 | Incremental GPU Replacement Cost at Exit | $M | $0.0 | >= 0 | All | Compute going concern only. Enter commitments excluded from the forecast and multiple. |
| 134 | Other Closure Cost at Exit | $M | $0.0 | >= 0 | All | Enter separately identified Q40 obligations. Exclude ARO and lease charges already modeled. |

<a id="property-loan-sizing"></a>

## Property loan sizing

**Rows 136-139.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 136 | Property Loan Cash-Flow Basis | Code 1-2 | 1 | 1..2 | All | 1=Integrated operating cash flow. 2=Standalone property NOI; excludes GPU debt claims. |
| 137 | Standalone Base Rent for Loan Sizing | $/kW-mo | $0.00 | >= 0 | All | Use lender-supported annualized rent for the property at stabilization. Zero implies no rental NOI. |
| 138 | Annual Standalone Owner Operating Cost | $M/MW-yr | $0.00 | >= 0 | All | Annual property costs paid by the owner after tenant reimbursements, per critical IT MW. |
| 139 | Annual Standalone Cash Tax and CapEx Reserve | $M/MW-yr | $0.00 | >= 0 | All | Annual cash taxes and recurring capital reserves per critical IT MW, for the DSCR sizing test. |

<a id="it-tax-depreciation-eligibility"></a>

## IT tax depreciation eligibility

**Rows 141-143.**

| Row | Parameter | Units | Default | Bounds | Modes | Notes |
| ---: | --- | --- | ---: | --- | --- | --- |
| 141 | Original Equipment Eligible for Bonus | % | 100.0% | 0%..100% | All | Eligible share of original equipment placed in service. Verify the acquisition and service dates. |
| 142 | Replacement Equipment Tax Bonus Rate | % | 60.0% | 0%..100% | All | Separate rate for eligible replacements. Verify the law and elections for the placed-in-service date. |
| 143 | Replacement Equipment Eligible for Bonus | % | 100.0% | 0%..100% | All | Eligible share of replacement equipment placed in service. The rest uses the planning life. |
<!-- END SYNC:INPUTS_DICTIONARY -->

<a id="site-inputs"></a>

<a id="pre-ntp--queue-security-assumptions-appendix-tab-9"></a>
<a id="pre-ntp-queue-security-assumptions-appendix-tab-9"></a>

## Pre-NTP & Queue Security assumptions

On **Pre-NTP & Queue Security**, enter the site assumptions for Deals 1–5 in columns E through I. Column D shows the deal selected in `Inputs!C4`. Check the timing, collateral and transformer deposits before reviewing the cash requirement.

The table uses the exact workbook labels. Rows 12–19 show synthetic planning assumptions and screen results. Confirm the emissions basis, permit requirements, and review timetable for each site with the permitting authority. [EPA Title V criteria](https://www.epa.gov/title-v-operating-permits/who-has-obtain-title-v-permit)

| Pre-NTP row | Parameter | Units | Default | Bounds | Notes |
| ---: | --- | --- | ---: | --- | --- |
| 8 | Interconnection & Tariff Regime (1-5) | Code 1-5 | 1 | 1..5 | `1`=FERC 2023 Cluster, `2`=PJM M14H/GS-5, `3`=ERCOT SB 6, `4`=Brownfield, `5`=Hydro. |
| 9 | Pre-NTP Site Control, Zoning & Closed-Loop Water Lead Time | Quarters | 2 | 0..24 | Deed/option, zoning, stormwater, and closed-loop water entitlement lead time. |
| 10 | ISO/RTO Cluster, Batch & Facilities Study Lead Time | Quarters | 5 | 0..24 | Grid impact and facilities study quarters ahead of NTP (`0` in Mode 2 colo). |
| 11 | HV Main Power Transformer (115-500 kV MPT) Lead Time | Quarters | 8 | 0..24 | Custom high-voltage transformer and breaker delivery lead time (`2` on brownfield). |
| 12 | Generator Planning Case (1-3) | Code 1-3 | 1 | 1..3 | Case 1 uses Tier 4 SCR. Case 2 uses Tier 2 diesel. Case 3 uses a grid and fuel-cell scenario. |
| 13 | Standby Diesel / BTM Engine Fleet Sizing (% IT MW) | % IT MW | 100.0% | 0%..150% | Installed backup generator MW relative to Critical IT MW. |
| 14 | Estimated Annual Generator Runtime | Hrs / Yr | 50.0 | 0..500 | Estimated testing, maintenance and outage hours. |
| 15 | Estimated Annual NOx | Short tpy | 3.69 | Calculated | Estimate from modeled generator power, runtime and factor. |
| 16 | Synthetic NOx Comparison | Short tpy | 100.00 | Calculated | Illustrative comparison of 100 or 250 short tons per year. |
| 17 | Air Review Schedule Assumption | Quarters | 2 | Calculated | Synthetic assumptions of 2, 6 or 1 quarters for cases 1, 2 or 3. |
| 18 | Critical-Path Pre-NTP Prerequisite Lead Time | Quarters | 8 | Calculated | Longest modeled dependency across zoning plus queue, air review and transformer delivery. |
| 19 | Air Screen (Site Review Required) | Result | Below screen | Calculated | `ADV-02` shows the result and requires site review. Leased cases get emissions data from the site host. |
| 20 | ISO/RTO Study & Commercial Readiness Deposit (CRD) | $M / MW | $0.045 | >= 0 | Refundable queue study and readiness collateral per un-energized IT MW. |
| 21 | Utility Substation & Network Upgrade Security | $M / MW | $0.260 | >= 0 | Transmission and switchyard build security per un-energized IT MW. |
| 22 | Retail Large-Load ESA / Colocation Lease Security | $M / MW | $0.175 | >= 0 | Minimum utility demand collateral (Modes `1, 3, 4`) or colo lease L/C (Mode `2`). |
| 23 | Standby L/C & Surety Bond Substitution Share | % | 65.0% | 0%..100% | Share of gross utility/lease security posted via off-B/S Standby L/Cs vs. cash. |
| 24 | Standby L/C & Surety Annual Commitment Fee | bps / yr | 175.0 | >= 0 | Annualized fee charged to cash OpEx on posted Standby L/Cs and surety bonds. |
| 25 | Post-Stabilization Collateral Release Tenor | Quarters | 16 | 1..40 | Quarters after the last active phase is ready for service before retail and lease collateral releases. |
| 26 | HV Transformer & Switchgear Slot Reservation Deposit | % MEP | 15.0% | 0%..100% | Paid one quarter before construction, no earlier than Q1. Credited against MEP cost. |
| 27 | Pre-NTP Site Pursuit, Permitting & Engineering DevEx | $M / MW | $0.080 | >= 0 | Pre-construction legal, geotechnical, wetland, and grid engineering spend. |
| 28 | Early Pursuit Share Expensed at Q1 (vs. Capitalized) | % | 25.0% | 0%..100% | Speculative site-screening share expensed in `Q1` OpEx under `ASC 970-360`. |
| 29 | Acquired Shovel-Ready ESA / Connection Rights Intangible | $M / MW | $0.120 | >= 0 | Purchased power connection rights capitalized under `ASC 805-50`. |
| 30 | ESA & Pre-NTP Development Rights Amortization Life | Years | 20 | 5..40 | Straight-line amortization life starting as each campus phase hits RFS. |
| 31 | Brownfield Environmental & Asbestos Remediation ARO | $M / MW | $0.000 | >= 0 | Day-one present value of industrial cleanup obligations (`$0.035M/MW` Deal 5). |
| 32 | ARO Credit-Adjusted Risk-Free Accretion Rate | % | 6.80% | 1%..25% | Annual rate accreting brownfield `ARO` liability across 40 quarters. |

## Covenant years

On **Debt & Preferred**, enter the **First covenant year** in `B51` and the **Last covenant year** in `B52`. Use whole model years from 1 through 10, in order. Enter the same year twice to test a single year. These controls apply across deals until changed.

The default covers Years 3–6. The [required coverage test](workbook-schedules.md#debt-and-preferred) uses the floor in `Inputs!C96`. The lowest quarterly ratio highlights potential shortfalls within the selected years.

<a id="portfolio-inputs"></a>

<a id="corporate-roll-up-portfolio-and-holdco-assumptions-tab-7"></a>

## Corporate Roll-Up portfolio and HoldCo assumptions

Use rows 6–10 for each cluster and rows 14–21 for [HoldCo](glossary.md#holdco). The model resizes the source phases to the selected megawatts per site before calculating campus cash flows. Check column C for any issue with an enabled slot.

### Regional cluster & modular data center columns (`Rows 6-10`)

| Column | Header | Units | Bounds | Preloaded Slots 1-5 (`Rows 6-10`) | Notes |
| --- | --- | --- | --- | --- | --- |
| `B` | Enabled | Binary | 0, 1 | `1, 1, 1, 1, 1` | `1` includes the cluster. `0` turns it off. |
| `D` | Deal | Name or code | 0..5 | `1, 2, 3, 4, 5` | Choose **Follow active** to use the deal on Inputs. A named deal stays fixed. All sites use the active scenario. |
| `E` | Data Centers (N) | Count | 1..200 | `3, 2, 2, 4, 2` | Enter a whole number of sites. |
| `F` | MW / Data Center | MW | 0..5,000 | `100, 75, 50, 100, 125` | Enabled slots require positive MW. Column G shows total site count times MW per site. |
| `H` | Start year | Fiscal year | 1..10 | `1, 1, 2, 1, 2` | Construction start year. Year 1 is FY2027 and Year 10 is FY2036. |
| `I` | Ownership | Name or code | 1..3 | `1, 1, 1, 3, 2` | Choose Wholly owned, Consolidated VIE or Equity-method JV. |
| `J` | Sponsor Stake | % | 0%..100% | `100%, 100%, 100%, 25%, 85%` | Enter the parent's share for a VIE or joint venture. **Wholly owned** always uses 100%, even if J still shows a smaller stake. |
| `K` | Pipeline Mult | x | >= 0 | `1.5x, 1.0x, 2.0x, 1.5x, 1.5x` | At 1.5×, each 100 MW of planned sites adds 150 MW of early pipeline. This capacity is separate from operating sites. |

### Parent HoldCo overhead, L/C line, convertible notes & NOL inputs (`Rows 14-21`)

| Cell | Parameter | Units | Default | Bounds | Notes |
| --- | --- | --- | ---: | --- | --- |
| `D14` | Unallocated HoldCo Executive & Public-Co G&A | $M / Yr | $28.0 | >= 0 | Fixed annual corporate executive, legal, audit, and listing overhead. |
| `D15` | HoldCo Variable G&A (% Consol. Ex-Power Rev) | % | 1.50% | 0%..100% | Variable corporate G&A scaled off consolidated revenue excluding pass-through power. |
| `D16` | Shared Corporate Platform & Orchestration R&D | $M / Yr | $20.0 | >= 0 | Fixed annual multi-cluster orchestration, networking, and software R&D. |
| `D17` | Corporate Stock-Based Compensation (% Rev) | % | 2.00% | 0%..100% | Noncash employee compensation reduces operating income. |
| `D18` | Unconsolidated JV Asset & Dev Mgmt Fee (% Rev) | % | 4.00% | 0%..100% | Each JV pays HoldCo this share of gross revenue each quarter. |
| `D19` | Opening Federal Net Operating Loss (NOL) Pool | $M | $120.0 | >= 0 | Opening corporate Federal NOL carryforward available at `FY2027E` start. |
| `D20` | IRC Sec. 172 Annual NOL Taxable Offset Cap | % | 80.0% | 0%..100% | Maximum share of positive annual book EBT offset by available losses. Set to zero for no deduction. |
| `D21` | Corporate Sponsor Cost of Equity (Ke) | % | 14.5% | 1%..50% | Annual rate converted to a quarterly rate to discount parent equity cash flows. |
| `J14` | HoldCo Revolving L/C Facility Commitment | $M | $250.0 | >= 0 | Parent Standby L/C line limit used to unlock campus cash utility escrows. |
| `J15` | Target Campus Cash Escrow L/C Substitution | % | 80.0% | 0%..100% | Target share of consolidated campus `Restricted Cash` replaced by HoldCo L/Cs. |
| `J16` | HoldCo Issued Standby L/C Annual Fee | bps / yr | 150.0 | >= 0 | Annual fronting and letter-of-credit spread paid on issued HoldCo L/Cs. |
| `J17` | HoldCo Undrawn L/C Revolver Commitment Fee | bps / yr | 35.0 | >= 0 | Annual commitment fee paid on unused HoldCo L/C revolver capacity. |
| `J18` | HoldCo Convertible Senior Notes Principal | $M | $400.0 | >= 0 | Borrowed in Q1 with an enabled campus. Principal is due at sale. |
| `J19` | HoldCo Convertible Senior Notes Coupon | % | 2.75% | 0%..100% | Annual cash coupon rate paid on HoldCo convertible senior notes. |
| `J20` | ASC 740 Full Valuation Allowance Toggle (0/1) | Binary | 0 | 0, 1 | `1` removes the NOL deferred tax asset from the books. Cash tax still uses the cap in `D20`. |
| `J21` | Corporate Platform Terminal EV / EBITDA Mult | x | 6.50x | > 0 | Applied to continuing campus EBITDA for compute businesses using the multiple method. |
