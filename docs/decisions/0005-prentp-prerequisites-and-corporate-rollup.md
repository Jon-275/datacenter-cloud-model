# ADR 0005: Pre-NTP Permitting & Queue Security Prerequisites and Modular Multi-Campus Corporate Roll-Up

- **Status:** Accepted
- **Date:** 2026-11-25
- **Schema:** `ModelContracts/v2` (`17` Canonical Tabs)

## Context

Underwriting modern AI infrastructure requires two structural capabilities beyond a standalone post-NTP 100 MW campus:

1. **Pre-NTP Permitting, Interconnection & Queue Security Prerequisites:** Before Notice to Proceed (`NTP = Q1'27`), developers must clear ISO/RTO interconnection queues (`FERC Order No. 2023` Cluster/Facilities Studies, `PJM Manual 14H` Decision Points `RD1-RD3`, `ERCOT PGRR145` Batch Zero / `Texas SB 6`), retail large-load tariff collateral (`AEP Ohio Schedule DCT`, `Dominion Virginia Schedule GS-5`, `PPL Schedule LP-6`), air-quality permitting (`EPA NSPS Subpart IIII` `100 tpy` NOx ceiling separating `Tier-4 SCR` `0.67 g/kW-hr` minor permits from `12-24+` month `Title V / PSD` major-source permits), high-voltage main power transformer (`MPT`) slot reservations (`80-210` week lead times), `ASC 805-50` acquired ESA connection rights, `ASC 970-360` pre-development costs, and `ASC 410-20` brownfield environmental remediation asset retirement obligations (`AROs`).
2. **Modular Multi-Campus Corporate Scaling:** Public digital infrastructure platforms (`CoreWeave`, `Applied Digital`, `Equinix`, `Digital Realty`, `TeraWulf`, `Core Scientific`, `IREN`, `Nebius`) operate heterogeneous portfolios spanning wholly-owned campuses, consolidated VIEs with redeemable noncontrolling interests (`TopCo` preferred JVs), and unconsolidated equity-method JVs (`xScale` / private hyperscale funds), layered atop unallocated HoldCo R&D/G&A, HoldCo Revolving Letter of Credit (`L/C`) facilities substituting Standby L/Cs for trapped campus cash utility escrows, HoldCo convertible senior notes, and consolidated federal Net Operating Loss (`NOL`) carryforwards (`IRC Sec. 172` `80%` cap and `ASC 740` valuation allowances).

## Decision

1. **Add `Pre-NTP & Queue Security` (`Tab 9`, immediately following `Appendix` and preceding `Capacity & Power`):**
   - Houses editable Deal `1..5` blue assumptions (`Cols E:I` -> Active `Col C`, protected by `<dataValidations>` and `CHK-13` paste guards) plus a 54-column (`10-Yr`, `FY2027E-FY2036E`, `Q1'27-Q4'36`) schedule.
   - Integrates `Restricted Cash — Utility & Queue Escrows`, `Standby L/C & Surety Fees`, `MPT / Switchgear Slot Reservation Deposits`, `ASC 970-360` expensed vs. capitalized Pre-NTP DevEx, `ASC 805-50` ESA Connection Rights Amortization, and `ASC 410-20` Brownfield ARO Asset/Liability/Accretion directly into `CapEx & D&A`, `OpEx & Leases`, `Three Statements` (`Assets = Liabilities + Equity` to `< 1e-12`), `Valuation & Returns`, and `Checks` (`CHK-11`).
2. **Add `Corporate Roll-Up` (`Tab 7`, immediately preceding `Appendix`) and `tools/corporate_engine.py`:**
   - `tools/corporate_engine.py` scales `run_model(...)` to an arbitrary `1..N` sequence of `CampusSlotSpec` instances over 40 quarters (`CONSOLIDATED`, `VIE_WITH_NCI`, and `EQUITY_METHOD_JV` modes) with a 5-stage GW capacity funnel, HoldCo L/C escrow substitution, HoldCo convertible debt, and `IRC Sec. 172` (`80%` cap) + Valuation Allowance consolidated NOL carryforwards.
   - `Corporate Roll-Up` (`Tab 7`) exposes an interactive 5-cluster Campus Portfolio Builder + HoldCo Platform ledger in pure non-circular Excel formulas (`Archetype 0` exact single-campus link + `Archetypes 1..5` live stress-linked 100 MW engines), verified via `CHK-12`.

## Consequences

- `TAB_ORDER` expands cleanly from `15` to `17` tabs (`CONTRACT_SCHEMA = "ModelContracts/v2"`), while preserving `< 95 KB` per-module cohesion, zero circularity (`0` cycles), `< 1e-12` Balance Sheet conservation, and deterministic single-campus collapsible parity.
