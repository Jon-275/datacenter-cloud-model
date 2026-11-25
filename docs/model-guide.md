# Data Center, Neocloud & Compute Financial Model — User & Underwriting Guide

## 1. Overview & Analysis Lens

`workbook/datacenter-neocloud-model.xlsx` is a 13-sheet, 40-quarter (10-year) dynamic financial and physical capacity model built around an **Internal Strategic Finance, Capacity Planning & Deal-Desk primary spine**, paired with an **External Lender & Capital-Markets underwriting layer** for project debt, GPU-backed DDTL facilities, and structured preferred equity discussions.

- **Zero Circularity:** Every formula across all 13 sheets (`10,239+` live Excel formulas) forms a strict directed acyclic graph (DAG). Debt interest and construction IDC calculate off beginning-of-quarter balances, and sponsor equity cures fund minimum cash floors directly from pre-equity cash balances without iterative solver loops.
- **Formatting Convention:**
  - **Blue Font (`#0000FF`):** Hardcoded inputs (centralized in `02_Assumptions` and the reference catalogs on `03_Chip_Cooling_Specs`).
  - **Black Font (`#000000`):** Same-sheet formulas.
  - **Green Font (`#008000`):** Cross-sheet links.

---

## 2. Primary Controls (`02_Assumptions` Rows 6–14)

Switch the entire 13-sheet model across business models, silicon roadmaps, cooling designs, and stress cases using nine dropdown selectors in `02_Assumptions!C6:C14`:

1. **Operating Mode (`C6`):**
   - `1` = **Vertically Integrated Self-Build Neocloud / AI Factory** *(Default — builds campus shell/MEP + owns/finances GPU fleet)*
   - `2` = **Leased-Colocation Neocloud** *(ASC 842 third-party turnkey colocation lease + owned/DDTL-financed GPUs)*
   - `3` = **Full-Stack Token Factory** *(Self-build facility + GPUs + monetized via API `$/1M input & output tokens`)*
   - `4` = **Pure Turnkey Data Center Landlord (PropCo)** *(Triple-net `$/kW-mo` lease, power pass-through, cross-connects & REIT FFO/AFFO)*
2. **Gen-1 Primary Chip Architecture (`C7`) & Gen-2 Refresh Chip (`C8`):**
   - `1` = NVIDIA HGX H200 (8-GPU Air)
   - `2` = NVIDIA DGX/HGX B200 (8-GPU Air/DLC)
   - `3` = NVIDIA GB200 NVL72 (72-GPU DLC)
   - `4` = NVIDIA GB300 NVL72 (72-GPU Warm-Water DLC) *(Gen-1 Default)*
   - `5` = NVIDIA Vera Rubin VR200 NVL72 (72-GPU Fanless DLC) *(Gen-2 Refresh Default)*
   - `6` = AMD Instinct MI355X (64-GPU DLC Rack)
   - `7` = AMD Helios MI455X (72-GPU ORW Double-Wide DLC)
   - `8` = Google TPU v7 Ironwood (64-Chip DLC Pod Slice)
   - `9` = AWS Trainium3 UltraServer (64-Chip Air/DLC)
3. **Facility Cooling Tier (`C9`):**
   - `1` = Tier A: Standard Air-Cooled Hall (`<=50 kW/rack`, PUE `1.38`)
   - `2` = Tier B: Air Hall + Liquid-to-Air (L2A) Sidecar Retrofit (`<=145 kW/rack`, PUE `1.33`, +35% adjacent slot penalty)
   - `3` = Tier C: Chiller-Backed Direct Liquid Cooling (`<=260 kW/rack`, PUE `1.20`)
   - `4` = Tier D: Warm-Water Chillerless DLC (`ASHRAE W45`, `<=300 kW/rack`, PUE `1.14`) *(Default)*
   - *Note:* If an operator selects a high-density liquid-cooled SKU (e.g., GB300 NVL72 at 138 kW/rack) inside an under-rated cooling hall (Tier A Air), `03_Chip_Cooling_Specs` automatically flags `CHK-08 = AUTO-RETROFIT` and adds liquid-retrofit and slab-reinforcement CapEx rather than allowing physically impossible assumptions.
4. **Scenario Selector (`C10`):**
   - `1` = Base Case | `2` = Upside Case | `3` = Downside Case | `4` = 6-Month Energization Delay Stress (+2-quarter RFS slip + 8% CapEx overrun + 75 bps spread widening).
5. **GPU Accounting Useful Life (`C11`):** Toggle `4`, `5`, or `6` years to benchmark Nebius (`4 yr`), Lambda (`5 yr`), and CoreWeave (`6 yr`) depreciation policies on GAAP EBIT and Burdened Compute Gross Margin.
6. **Inference Workload / Interactivity SLA (`C12`):** `1` = Chat (`60 tok/s/user`), `2` = Reasoning (`75 tok/s/user`), `3` = Agentic (`100 tok/s/user`), `4` = Batch (`20 tok/s/user`).

---

## 3. Workflow Guide by Stakeholder

### Internal Strategic Finance, Capacity Planning & Deal Desk
- **Deal-Desk Floor Pricing & Own-vs-Rent (`06_Unit_Economics_Tokens`):**
  - Top matrix compares all 9 chip platforms side-by-side normalized to **100 MW Provisioned Utility Power**—showing how rack kW, PUE, ORW double-wide/CDU floor space, and hardware BOM translate into `All-In $/Chip-hr TCO`, `Millions of Tokens/sec per 100 MW`, and `All-In $/1M Blended Tokens`.
  - Bottom block decomposes the active SKU's unit cost into Server/GPU D&A, Facility/Power/Ops, and Debt Interest to set deal-desk contract floors and calculate breakeven utilization against spot/on-demand rental.
- **PO-to-Cash-to-RFS & Backlog Tracking (`05_CapEx_Depreciation` & `07_Revenue_RPO`):**
  - Separates OEM vendor deposits (paid 2 quarters pre-RFS), construction S-curves, incurred-but-unpaid CapEx AP, and RFS placed-in-service depreciation start.
  - Tracks **Unsatisfied RPO Backlog** (total vs. 24-month current RPO) and **Customer Prepayments (Deferred Revenue)** cash inflows vs. ratable revenue recognition.
- **GAAP vs. True Burdened Gross Margin (`10_Three_Statements`):**
  - Reports both **GAAP Gross Margin** (excluding server/GPU D&A, matching public neocloud filings) and **True Burdened Compute Gross Margin** (deducting server, GPU, switch, and storage D&A).

### Treasury, External Lenders & Infrastructure Investors
- **Capital Stack & Debt Sizing (`01_Dashboard_IC` & `09_Debt_Preferred`):**
  - Models senior **PropCo Construction-to-Permanent Debt** (with capitalized IDC during build and post-RFS principal amortization), **RPO-Backed GPU DDTL SPV Debt** (sized against net unprepaid IT CapEx and amortized over 16 quarters inside the 20-quarter take-or-pay contract), and **Perpetual Preferred Equity** (`12.75%` PIK during construction, cash post-RFS, `1.80x` MOIC exit floor).
- **Lender Covenant Surveillance (`09_Debt_Preferred` Rows 35–39):**
  - Tracks quarterly and annual `CFADS`, `Consolidated DSCR (x)`, `Annualized Debt Yield (%)`, `Debt-to-Net-PP&E (%)`, and `Unsatisfied RPO / Ending DDTL Debt (x)`.
- **Project & Sponsor Returns (`11_Valuation_Returns` & `12_Sensitivities`):**
  - Computes 40-quarter **Unlevered Project IRR, NPV, MOIC, Stabilized Yield on Cost, and Development Spread** alongside **Levered Sponsor Common IRR, NPV, MOIC, and Payback**, backed by five live 2D sensitivity tables on `12_Sensitivities`.

---

## 4. Rebuilding & Auditing the Workbook

```bash
cd /Users/jon/Documents/projects/datacenter-cloud-model
.venv/bin/python tools/build_workbook.py
.venv/bin/python tests/verify_workbook.py
```
