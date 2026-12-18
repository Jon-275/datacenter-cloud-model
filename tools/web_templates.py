"""Deterministic HTML and Markdown template renderers for the showcase site and synchronized docs."""

from __future__ import annotations

import html
import re
from typing import Any


_CHECK_REVIEW_LABELS = {
    "REVIEW HOST SLAB": "Host slab review",
    "REVIEW TENANT COOLING": "Tenant cooling review",
}


def _esc(val: str) -> str:
    """HTML-escape text cleanly with straight quotes."""
    return html.escape(val, quote=True)


def _badge_html(flag: str) -> str:
    """Render an accessible status pill with explicit text."""
    cls = {"PASS": "badge-pass", "ALL CHECKS PASS": "badge-pass", "N/A": "badge-na"}.get(flag, "badge-warn")
    label = _CHECK_REVIEW_LABELS.get(flag, flag)
    return f'<span class="badge {cls}">{_esc(label)}</span>'


def _fmt_dscr(deal: Any) -> str:
    """Distinguish an exempt covenant from a measured zero in every deal view."""
    return "N/A" if deal.dscr_flag == "N/A" else f"{deal.avg_dscr:.2f}x"


def render_index_html(fx: Any) -> str:
    """Render `site/index.html` deterministically from `ModelFixtures`."""
    d1 = fx.deals[0]
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="datacenter-public-guides" content="v4">
    <title>Data Center, Cloud &amp; Compute Financial Model | Excel</title>
    <meta name="description" content="Compare data center costs, cash flow, financing, and returns in Excel. Model one site or a portfolio.">
    <meta property="og:title" content="Compare data center projects in Excel">
    <meta property="og:description" content="Compare costs, cash flow, financing, and returns for one site or a portfolio.">
    <meta property="og:type" content="website">
    <meta property="og:image" content="https://jon-275.github.io/datacenter-cloud-model/assets/social-preview.png">
    <meta name="theme-color" content="#122d36">
    <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
    <link rel="stylesheet" href="styles.css">
  </head>
  <body>
    <a class="skip" href="#main">Skip to content</a>
    <header class="wrap">
      <a class="brand" href="./" aria-label="Data Center and Cloud Model home">
        <span class="mark" aria-hidden="true">dc</span>Data Center &amp; Cloud Model
      </a>
      <nav aria-label="Main navigation">
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/getting-started.md">Walkthrough</a>
        <a id="modes" href="explorer.html"><span id="canvas-heading">Explorer</span></a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/README.md">Guides on GitHub</a>
      </nav>
    </header>
    <main id="main">
      <section id="start" class="hero wrap">
        <div id="overview" class="hero-copy">
          <p class="eyebrow">Excel financial model</p>
          <h1>Compare data center investments</h1>
          <p class="lead">Estimate how much equity you need, when debt peaks and what the sponsor earns. Review one site or a portfolio.</p>
          <div class="actions">
            <a class="button primary" href="downloads/datacenter-neocloud-model.xlsx" download>Download the workbook</a>
            <a class="button secondary" href="downloads/datacenter-ic-example.pdf">View the summary (PDF)</a>
          </div>
          <div id="compatibility" class="requirements">
            <!-- desktop-validation -->
          </div>
        </div>
        <figure id="report" class="hero-report">
          <a href="downloads/datacenter-ic-example.pdf" aria-label="View the example Summary PDF">
            <img src="assets/summary.png" width="1160" height="1500" alt="Example Summary comparing Base and Downside for a GB300 self-build">
          </a>
          <figcaption>Example · {d1.unlev_irr_pct:.1%} project IRR · {d1.lev_irr_pct:.1%} sponsor equity IRR · {_fmt_dscr(d1)} combined DSCR</figcaption>
        </figure>
      </section>
    </main>
    <footer class="wrap">
      <div>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/model-guide.md#items-to-estimate-separately">Model scope</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/workbook-schedules.md">Schedules</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/model-methods.md">Methods</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/requirements-and-benchmarks.md">Benchmarks</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/glossary.md">Glossary</a>
      </div>
      <a href="downloads/LICENSE.txt">Apache 2.0 license</a>
    </footer>
  </body>
</html>
"""


def render_explorer_html(fx: Any) -> str:
    """Render `site/explorer.html` deterministically from `ModelFixtures`."""
    d1, d2 = fx.deals[:2]
    max_mtoks = max(c.mtoks_per_100mw for c in fx.chips)
    max_tco_hr = max(c.tco_chip_hr for c in fx.chips)
    max_tco_mtok = max(c.tco_per_mtok for c in fx.chips)
    c_h200, c_gb300 = fx.chips[0], fx.chips[3]
    t1_air, t4_w45 = fx.cooling_tiers[0], fx.cooling_tiers[3]

    def deal_cols(fn: Any, cls: str = "num") -> str:
        return "".join(
            f'<td class="{cls}{" focal-col" if idx_d == 0 else ""}">{fn(d)}</td>' for idx_d, d in enumerate(fx.deals)
        )

    su_rows_html = "\n".join(
        [
            f'<tr><th scope="row">PropCo Senior Facility Debt Draws</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.propco_debt_m:,.1f}M")}</tr>',
            f'<tr><th scope="row">GPU DDTL SPV Debt Draws</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.ddtl_debt_m:,.1f}M")}</tr>',
            f'<tr><th scope="row">Customer Upfront Prepayments</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.prepay_inflows_m:,.1f}M")}</tr>',
            f'<tr><th scope="row">Perpetual Preferred Equity Draws</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.pref_equity_m:,.1f}M")}</tr>',
            f'<tr><th scope="row">Sponsor Common Equity Invested</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.sponsor_equity_m:,.1f}M")}</tr>',
            f'<tr><th scope="row">Operating Cash Flow Reinvested</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.reinvested_ocf_m:,.1f}M")}</tr>',
            f'<tr><th scope="row">Total 10-Year Capital Sources (= Uses)</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.total_m:,.1f}M", "num strong")}</tr>',
            f'<tr><th scope="row">Facility Land, Shell, MEP &amp; IDC CapEx</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.fac_capex_m:,.1f}M")}</tr>',
            f'<tr><th scope="row">Gen-1 Initial GPU &amp; Fabric BOM</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.it_g1_capex_m:,.1f}M")}</tr>',
            f'<tr><th scope="row">Gen-2 Year-6 Refresh GPU BOM</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.it_g2_capex_m:,.1f}M")}</tr>',
            f'<tr><th scope="row">Upfront Debt Arrangement Fees</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.debt_fees_m:,.1f}M")}</tr>',
            f'<tr><th scope="row">Minimum Cash Reserve &amp; Working Buffer</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.cash_reserve_m + d.sources_uses.surplus_buffer_m:,.1f}M")}</tr>',
        ]
    )

    chip_rows_html: list[str] = []
    for c in fx.chips:
        pct_w = max(4, int(round(100.0 * c.mtoks_per_100mw / max_mtoks)))
        pct_hr = max(6, int(round(100.0 * c.tco_chip_hr / max_tco_hr)))
        pct_mtok = max(5, int(round(100.0 * c.tco_per_mtok / max_tco_mtok)))
        row_cls = ' class="focal-row"' if c.sku_id == 4 else ""
        chip_rows_html.append(
            f"""              <tr{row_cls}>
                <th scope="row">{c.sku_id}. {_esc(c.name)}</th>
                <td class="text">{_esc(c.vendor)}</td>
                <td class="num">{c.rack_it_kw:.1f}</td>
                <td class="num">{c.rack_weight_kg:,.0f}</td>
                <td class="num">{c.eff_pue:.2f}</td>
                <td class="num">{c.crit_it_mw:.1f}</td>
                <td class="num">{c.compute_racks:,.1f}</td>
                <td class="num">{c.billable_chips:,}</td>
                <td class="num">${c.total_capex_m:,.1f}M</td>
                <td class="num strong"><span class="bar-cell"><span class="bar-track" aria-hidden="true"><span class="bar-fill bar-cost" style="width:{pct_hr}%"></span></span><span>${c.tco_chip_hr:.2f}</span></span></td>
                <td class="num">${c.committed_rate_hr:.2f}</td>
                <td class="num"><span class="bar-cell"><span class="bar-track" aria-hidden="true"><span class="bar-fill" style="width:{pct_w}%"></span></span><span>{c.mtoks_per_100mw:.2f}</span></span></td>
                <td class="num">{c.joules_per_tok:.3f}</td>
                <td class="num strong"><span class="bar-cell"><span class="bar-track" aria-hidden="true"><span class="bar-fill bar-cost" style="width:{pct_mtok}%"></span></span><span>${c.tco_per_mtok:.2f}</span></span></td>
              </tr>"""
        )

    cooling_rows_html: list[str] = []
    for ct in fx.cooling_tiers:
        ct_cls = ' class="focal-row"' if ct.tier_id == 4 else ""
        cooling_rows_html.append(
            f"""              <tr{ct_cls}>
                <th scope="row">Tier {ct.tier_id}: {_esc(ct.code)}</th>
                <td class="text">{_esc(ct.name)}</td>
                <td class="num strong">{ct.base_pue:.2f}</td>
                <td class="num">{ct.max_rack_kw_native:.0f} kW</td>
                <td class="num">{ct.slab_rating_kg:,.0f} kg</td>
                <td class="num">{ct.mep_capex_mult:.2f}x</td>
                <td class="num">${ct.cdu_piping_m_per_mw:.2f}M</td>
                <td class="num">{ct.sidecar_slot_penalty:.0%}</td>
                <td class="num">{ct.whitespace_sqft_rack:.0f}</td>
                <td class="num">{ct.mep_area_ratio:.2f}x</td>
              </tr>"""
        )

    deal_headers = "".join(
        f'<th scope="col"{' class="focal-head"' if idx_d == 0 else ""}>{_esc(d.short_label)}</th>'
        for idx_d, d in enumerate(fx.deals)
    )

    def fmt_tco(d: Any) -> str:
        return (
            f"${d.tco_chip_hr:.2f}"
            if d.tco_chip_hr is not None
            else '<span class="badge badge-na">N/A - Tenant Fleet</span>'
        )

    def fmt_rate(d: Any) -> str:
        if d.mode_id == 4:
            return f"${d.propco_lease_kw_mo:.0f}/kW-mo"
        if d.mode_id == 3:
            return f"${d.api_rev_per_mtok:.2f}/1M tok"
        return f"${(d.committed_rate_hr or 0.0):.3f}/hr"

    def fmt_mtok(d: Any) -> str:
        return (
            f"${d.tco_per_mtok:.2f}"
            if d.tco_per_mtok is not None
            else '<span class="badge badge-na">N/A - Tenant Fleet</span>'
        )

    def fmt_life(d: Any) -> str:
        return f"{d.gpu_life_yrs} yrs" if d.gpu_life_yrs > 0 else "N/A"

    def fmt_low(d: Any) -> str:
        """Report the lowest service quarter within the selected window."""
        if d.lowest_dscr is None or d.dscr_flag == "N/A":
            return "N/A"
        return f"{d.lowest_dscr:.2f}x · Q{d.lowest_dscr_q}"

    low_row = (
        f'<tr><th scope="row">Lowest quarterly DSCR</th><td class="unit">x · model quarter</td>{deal_cols(fmt_low)}</tr>'
        if d1.dscr_excluded is not None
        else ""
    )

    def fmt_debt_yield(d: Any) -> str:
        """Render the measured debt yield when the workbook applies the advisory."""
        return f"{d.y3_debt_yield_pct:.1%}" if d.debt_yield_flag != "N/A" else "N/A"

    def fmt_lender_status(flag: str, target: str) -> str:
        """Show an independent outcome and its own threshold."""
        badge = _badge_html(flag)
        return badge if flag == "N/A" else f'{badge} <span class="check-target">{target}</span>'

    def fmt_adjustments(d: Any) -> str:
        """Show applied engineering changes independently of lender outcomes."""
        flags = [flag for flag in (d.cooling_flag, d.slab_flag) if flag != "PASS"]
        return " ".join(_badge_html(flag) for flag in flags) if flags else "No adjustments"

    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Deal &amp; Chip Explorer | Data Center &amp; Cloud Model</title>
    <meta name="description" content="Compare example data center projects, equipment costs, and cooling needs.">
    <meta name="workbook-sha256" content="{fx.workbook_sha256}">
    <meta property="og:title" content="5 Reference Cases &amp; 9 Accelerator SKUs | Data Center &amp; Cloud Model">
    <meta property="og:description" content="Compare $/chip-hr TCO, $/1M token costs, GAAP vs. burdened margins, debt coverage, and IRR/MOIC across operating modes.">
    <meta property="og:type" content="website">
    <meta property="og:image" content="https://jon-275.github.io/datacenter-cloud-model/assets/social-preview.png">
    <meta name="theme-color" content="#122d36">
    <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
    <link rel="stylesheet" href="styles.css">
  </head>
  <body>
    <a class="skip" href="#main">Skip to content</a>
    <header class="wrap">
      <a class="brand" href="./" aria-label="Data Center and Cloud Model home">
        <span class="mark" aria-hidden="true">dc</span>Data Center &amp; Cloud Model
      </a>
      <nav aria-label="Main navigation">
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/getting-started.md">Walkthrough</a>
        <a href="explorer.html" aria-current="page">Explorer</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/README.md">Guides on GitHub</a>
      </nav>
    </header>
    <div class="subnav-bar">
      <nav class="subnav wrap" aria-label="Explorer sections">
        <a href="#deals">Deals</a>
        <a href="#chips">Chips</a>
        <a href="#cooling">Cooling</a>
        <a href="#methodology">References</a>
      </nav>
    </div>
    <main id="main">
      <section class="page-hero wrap">
        <h1>Compare deals and equipment</h1>
        <p class="lead">These are fictional Base cases. Use the workbook to test your own offer.</p>
        <div class="actions">
          <a class="button primary" href="downloads/datacenter-neocloud-model.xlsx" download>Download the workbook</a>
          <a class="button secondary" href="downloads/datacenter-ic-example.pdf">View the summary (PDF)</a>
        </div>
      </section>

      <section id="deals" class="wrap section-tight">
        <h2 id="deals-heading">Five Base Case snapshots</h2>
        <p>Each site opens in three phases of 25, 35 and 40 MW. The shaded column shows the self-build.</p>
        <div class="story-callout">
          The leased case shows ${d2.sources_uses.total_m / 1000:,.2f}B in 10-year capital uses and a {d2.lev_irr_pct:.1%} sponsor equity IRR.
          The self-build case shows ${d1.sources_uses.total_m / 1000:,.2f}B and {d1.lev_irr_pct:.1%}.
          The cases also differ in cooling, GPU life, and service timing.
        </div>
        <div class="table-scroll" tabindex="0" role="region" aria-labelledby="deals-heading">
          <table class="data-table">
            <caption>Five Base Case snapshots across 40 quarters (FY2027E to FY2036E)</caption>
            <thead>
              <tr>
                <th scope="col">Financial &amp; Operating Metric</th>
                <th scope="col" class="col-text">Units</th>
                {deal_headers}
              </tr>
            </thead>
            <tbody>
              <tr class="group-row"><th colspan="7" scope="colgroup">Architecture and Phased Timing</th></tr>
              <tr><th scope="row">Operating Mode</th><td class="unit">Mode</td>{deal_cols(lambda d: _esc(d.mode_label), "text")}</tr>
              <tr><th scope="row">Gen-1 Accelerator Fleet</th><td class="unit">SKU</td>{deal_cols(lambda d: _esc(d.chip1_short), "text")}</tr>
              <tr><th scope="row">Cooling Architecture</th><td class="unit">Tier</td>{deal_cols(lambda d: _esc(d.cooling_short), "text")}</tr>
              <tr><th scope="row">GPU GAAP Useful Life</th><td class="unit">Years</td>{deal_cols(fmt_life)}</tr>
              <tr><th scope="row">Effective Phase 1-3 RFS</th><td class="unit">Quarter</td>{deal_cols(lambda d: _esc(d.rfs_schedule), "text")}</tr>
              <tr><th scope="row">Effective Facility PUE</th><td class="unit">PUE</td>{deal_cols(lambda d: f"{d.eff_pue:.2f}")}</tr>
              <tr><th scope="row">Stabilized Billable Chips</th><td class="unit">Chips</td>{deal_cols(lambda d: f"{d.billable_chips:,}")}</tr>
              <tr class="group-row"><th colspan="7" scope="colgroup">Unit Economics and Stabilized Year-3 Margins</th></tr>
              <tr><th scope="row">All-In Burdened Unit TCO</th><td class="unit">$/Chip-hr</td>{deal_cols(fmt_tco, "num strong")}</tr>
              <tr><th scope="row">Primary Commercial Rate</th><td class="unit">Contract</td>{deal_cols(fmt_rate)}</tr>
              <tr><th scope="row">Serving Cost per 1M Tokens</th><td class="unit">$/1M Tok</td>{deal_cols(fmt_mtok)}</tr>
              <tr><th scope="row">Year-3 Total Revenue</th><td class="unit">$M / yr</td>{deal_cols(lambda d: f"${d.y3_rev_m:,.1f}M")}</tr>
              <tr><th scope="row">Year-3 GAAP Gross Margin</th><td class="unit">% Rev</td>{deal_cols(lambda d: f"{d.y3_gaap_gm_pct:.1%}" + (" (property)" if d.mode_id == 4 else ""))}</tr>
              <tr><th scope="row">Year-3 Burdened Compute GM</th><td class="unit">% Rev</td>{deal_cols(lambda d: "N/A" if d.mode_id == 4 else f"{d.y3_burdened_gm_pct:.1%}", "num strong")}</tr>
              <tr><th scope="row">Year-3 Adjusted EBITDA Margin</th><td class="unit">% Rev</td>{deal_cols(lambda d: f"{d.y3_ebitda_margin_pct:.1%}")}</tr>
              <tr><th scope="row">Year-3 REIT / PropCo AFFO</th><td class="unit">$M / yr</td>{deal_cols(lambda d: f"${d.y3_affo_m:,.1f}M")}</tr>
              <tr class="group-row"><th colspan="7" scope="colgroup">Capital Stack and Lender Metrics</th></tr>
              <tr><th scope="row">10-Year Total Capital Uses</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.total_m:,.1f}M")}</tr>
              <tr><th scope="row">Peak Senior + DDTL Debt</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.peak_debt_m:,.1f}M")}</tr>
              <tr><th scope="row">Sponsor Common Equity</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sponsor_equity_m:,.1f}M")}</tr>
              <tr><th scope="row">Peak Unsatisfied RPO Backlog</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.peak_rpo_m:,.1f}M")}</tr>
              <tr><th scope="row">Combined DSCR (Years {d1.dscr_start_year}–{d1.dscr_end_year})</th><td class="unit">x</td>{deal_cols(_fmt_dscr, "num strong")}</tr>
              {low_row}
              <tr><th scope="row">Year-3 Annualized Debt Yield</th><td class="unit">%</td>{deal_cols(fmt_debt_yield)}</tr>
              <tr><th scope="row">Stabilized Site NOI Yield on Cost</th><td class="unit">%</td>{deal_cols(lambda d: f"{d.yield_on_cost_pct:.2%}")}</tr>
              <tr class="group-row"><th colspan="7" scope="colgroup">Lender and Engineering Decisions</th></tr>
              <tr><th scope="row">Required DSCR (Years {d1.dscr_start_year}–{d1.dscr_end_year})</th><td class="unit">Status</td>{deal_cols(lambda d: fmt_lender_status(d.dscr_flag, f"Min {d.min_dscr:.2f}x"), "text")}</tr>
              <tr><th scope="row">Debt yield advisory (Year 3 Q4)</th><td class="unit">Status</td>{deal_cols(lambda d: fmt_lender_status(d.debt_yield_flag, f"Target {d.debt_yield_target_pct:.2%}"), "text")}</tr>
              <tr><th scope="row">Engineering adjustments</th><td class="unit">Status</td>{deal_cols(fmt_adjustments, "text")}</tr>
              <tr><th scope="row">Air diligence</th><td class="unit">Action</td>{deal_cols(lambda d: "Host review required" if d.mode_id == 2 else "Site air review required", "text")}</tr>
              <tr class="group-row"><th colspan="7" scope="colgroup">Project &amp; Sponsor Returns</th></tr>
              <tr><th scope="row">Unlevered Project IRR</th><td class="unit">%</td>{deal_cols(lambda d: f"{d.unlev_irr_pct:.1%}", "num strong")}</tr>
              <tr><th scope="row">Unlevered Project NPV (@ WACC)</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.unlev_npv_m:,.1f}M")}</tr>
              <tr><th scope="row">Unlevered Project MOIC</th><td class="unit">x</td>{deal_cols(lambda d: f"{d.unlev_moic_x:.2f}x")}</tr>
              <tr><th scope="row">Levered Sponsor Equity IRR</th><td class="unit">%</td>{deal_cols(lambda d: f"{d.lev_irr_pct:.1%}", "num strong")}</tr>
              <tr><th scope="row">Levered Sponsor NPV (@ Ke)</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.lev_npv_m:,.1f}M")}</tr>
              <tr><th scope="row">Levered Sponsor MOIC</th><td class="unit">x</td>{deal_cols(lambda d: f"{d.lev_moic_x:.2f}x")}</tr>
              <tr><th scope="row">Sustained Sponsor Equity Payback</th><td class="unit">Years</td>{deal_cols(lambda d: f"{d.payback_yrs:.2f} yrs")}</tr>
            </tbody>
          </table>
        </div>
        <details class="drawer">
          <summary>Inspect 10-year capital sources and uses ($M) across all 5 reference cases</summary>
          <div class="table-scroll" tabindex="0" role="region" aria-label="Ten-year capital sources and uses breakdown">
            <table class="data-table">
              <caption>Balanced 10-year cumulative capital sources and uses ($M, including Year-6 refresh where enabled)</caption>
              <thead>
                <tr>
                  <th scope="col">Capital Stack Line Item</th>
                  <th scope="col" class="col-text">Units</th>
                  {deal_headers}
                </tr>
              </thead>
              <tbody>
                {su_rows_html}
              </tbody>
            </table>
          </div>
        </details>
      </section>

      <section id="chips" class="wrap section-tight">
        <h2 id="chips-heading">Chips at the same power limit</h2>
        <p>Compare how many tokens per second a site can serve with each chip type. All chips use the self-build assumptions.</p>
        <div class="story-callout">
          Modeled serving cost per million tokens is <strong>${c_gb300.tco_per_mtok:.2f}</strong> for the GB300 NVL72 and <strong>${c_h200.tco_per_mtok:.2f}</strong> for the H200.
        </div>
        <div class="table-scroll" tabindex="0" role="region" aria-labelledby="chips-heading">
          <table class="data-table">
            <caption>Cross-architecture specs, deployed CapEx, $/chip-hour TCO, and $/1M token cost across 9 accelerator SKUs</caption>
            <thead>
              <tr>
                <th scope="col">SKU &amp; Rack Platform</th>
                <th scope="col" class="col-text">Vendor</th>
                <th scope="col">Rack kW</th>
                <th scope="col">Wet kg</th>
                <th scope="col">Eff PUE</th>
                <th scope="col">Crit IT MW</th>
                <th scope="col">Racks</th>
                <th scope="col">Billable Chips</th>
                <th scope="col">IT + Fac CapEx</th>
                <th scope="col">All-In $/hr</th>
                <th scope="col">Commit $/hr</th>
                <th scope="col">Campus M Tok/s</th>
                <th scope="col">Joules / Tok</th>
                <th scope="col">TCO $/1M Tok</th>
              </tr>
            </thead>
            <tbody>
{chr(10).join(chip_rows_html)}
            </tbody>
          </table>
        </div>
        <p><a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/model-methods.md#token-throughput-pareto-speed-curves-and-joules-per-token">How the model calculates energy per token</a></p>
      </section>

      <section id="cooling" class="wrap section-tight">
        <h2 id="cooling-heading">Cooling and floor loads</h2>
        <div class="story-callout">
          At a fixed power limit, less energy spent on cooling leaves more for the racks. Compare air cooling ({t1_air.base_pue:.2f} PUE) with warm water ({t4_w45.base_pue:.2f} PUE).
        </div>
        <div class="table-scroll" tabindex="0" role="region" aria-labelledby="cooling-heading">
          <table class="data-table">
            <caption>Facility cooling tiers, native rack density limits, slab ratings, and MEP cost multipliers</caption>
            <thead>
              <tr>
                <th scope="col">Cooling Tier</th>
                <th scope="col" class="col-text">Architecture Description</th>
                <th scope="col">Base PUE</th>
                <th scope="col">Native Limit</th>
                <th scope="col">Slab Rating</th>
                <th scope="col">MEP Mult</th>
                <th scope="col">CDU Loop / MW</th>
                <th scope="col">Sidecar Loss</th>
                <th scope="col">SqFt / Rack</th>
                <th scope="col">MEP Area Ratio</th>
              </tr>
            </thead>
            <tbody>
{chr(10).join(cooling_rows_html)}
            </tbody>
          </table>
        </div>
        <p><a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/model-methods.md#power-cooling-and-floor-loads">Cooling and floor loads</a> · <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/workbook-schedules.md#checks-how-to-audit-a-status-flag">Check a warning</a></p>
      </section>

      <section id="methodology" class="wrap section-tight">
        <h2 id="methodology-heading">References</h2>
        <div class="actions">
          <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/input-reference.md">Inputs</a>
          <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/model-methods.md">Calculation methods</a>
          <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/requirements-and-benchmarks.md">Benchmarks</a>
        </div>
      </section>
    </main>
    <footer class="wrap">
      <span>Data Center &amp; Cloud Model</span>
      <div>
        <a href="index.html">Home</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/README.md">Guides on GitHub</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/glossary.md">Glossary</a>
        <a href="downloads/LICENSE.txt">Apache 2.0 license</a>
      </div>
    </footer>
  </body>
</html>
"""


def render_deal_answer_key_markdown(fx: Any) -> str:
    """Compare the five Base examples and isolate the two self-build exercises."""
    returns = [
        "### Returns and borrowing",
        "",
        "| Deal | Project IRR / sponsor IRR (equity multiple) | Peak debt / combined coverage |",
        "| --- | --- | --- |",
    ]
    margins = [
        "### Pricing and Year 3 margins",
        "",
        "| Deal | Unit cost / selling price | Gross margin |",
        "| --- | --- | --- |",
    ]
    reviews = [
        "### Site checks",
        "",
        "| Deal | Business model | Cooling | Follow-up |",
        "| --- | --- | --- | --- |",
    ]
    for d in fx.deals:
        if d.mode_id == 4:
            unit_col = f"N/A (tenant fleet) / ${d.propco_lease_kw_mo:.0f}/kW-mo NNN"
        elif d.mode_id == 3:
            unit_col = f"${(d.tco_per_mtok or 0.0):.2f}/1M tok TCO / ${d.api_rev_per_mtok:.2f}/1M tok API"
        else:
            unit_col = f"${(d.tco_chip_hr or 0.0):.2f}/chip-hr TCO / ${(d.committed_rate_hr or 0.0):.3f}/hr rate"

        gm_col = (
            f"{d.y3_gaap_gm_pct:.1%} property GAAP"
            if d.mode_id == 4
            else f"{d.y3_gaap_gm_pct:.1%} GAAP / {d.y3_burdened_gm_pct:.1%} burdened compute"
        )
        irr_col = f"{d.unlev_irr_pct:.1%} / {d.lev_irr_pct:.1%} ({d.lev_moic_x:.2f}x MOIC)"
        debt_col = f"${d.peak_debt_m:,.1f}M / {_fmt_dscr(d)}"
        stat_col = (
            "Model integrity and required debt coverage pass"
            if d.cooling_flag == "PASS" and d.slab_flag == "PASS" and d.dscr_flag == "PASS"
            else ", ".join(
                _CHECK_REVIEW_LABELS.get(flag, f"`{flag}`")
                for flag in (d.cooling_flag, d.slab_flag, d.dscr_flag)
                if flag != "PASS"
            )
        )
        site_review = "Host review required" if d.mode_id == 2 else "Site air review required"
        name = f"**{d.short_label}**"
        returns.append(f"| {name} | {irr_col} | {debt_col} |")
        margins.append(f"| {name} | {unit_col} | {gm_col} |")
        reviews.append(f"| {name} | {d.mode_label} | {d.cooling_short} | {stat_col} · {site_review} |")

    p = fx.probes
    first = fx.deals[0]
    coverage = "N/A" if p.delay_stress_dscr_flag == "N/A" else f"{p.delay_stress_dscr_x:.2f}x"
    trials = [
        "### Delay the opening",
        "",
        "Choose Deal 1 and set `Inputs!C5` to 4 for a six-month delay. This scenario also changes costs, "
        "borrowing rates and utilization. Set `C5` back to 1 when you finish.",
        "",
        f"| Project IRR | Sponsor IRR | Sponsor equity | Combined DSCR, Years {first.dscr_start_year}–{first.dscr_end_year} |",
        "| ---: | ---: | ---: | ---: |",
        f"| {p.delay_stress_u_irr_pct:.1%} | {p.delay_stress_l_irr_pct:.1%} | ${p.delay_stress_eq_m:,.1f}M | {coverage} |",
        "",
        "### Change equipment life",
        "",
        "In Deal 1 Base, choose **Select All** in the **Show** filter at `Inputs!D6`. "
        "Change the book life in `E12`. Restore it to 5 years after the test.",
        "",
        "| Book life | All-in cost | Year 3 margin after depreciation |",
        "| --- | ---: | ---: |",
        f"| 4 years | ${p.life_4yr_tco_hr:.2f}/chip-hr | {p.life_4yr_burd_gm_pct:.1%} |",
        f"| 6 years | ${p.life_6yr_tco_hr:.2f}/chip-hr | {p.life_6yr_burd_gm_pct:.1%} |",
        "",
        f"Year 3 GAAP gross margin stays at {p.life_gaap_gm_pct:.1%} in both cases.",
    ]
    return "\n\n".join("\n".join(rows) for rows in (returns, margins, reviews, trials))


def _slugify_section(title: str) -> str:
    """Create stable kebab-case anchor ID for a section heading."""
    cleaned = re.sub(r"^\d+\.\s*", "", title.strip()).lower()
    cleaned = cleaned.replace("&", "and")
    cleaned = re.sub(r"[^a-z0-9]+", "-", cleaned).strip("-")
    return cleaned


def render_inputs_dictionary_markdown(fx: Any) -> str:
    """Render all monotonic row-ordered section tables for `docs/input-reference.md`."""
    sections: list[tuple[str, list[Any]]] = []
    for ir in fx.inputs_rows:
        if not sections or sections[-1][0] != ir.section_title:
            sections.append((ir.section_title, [ir]))
        else:
            sections[-1][1].append(ir)

    blocks: list[str] = []
    for sec_title, items in sections:
        r_min, r_max = items[0].row_num, items[-1].row_num
        anchor = _slugify_section(sec_title)
        heading_clean = re.sub(r"^\d+\.\s*", "", sec_title.strip())
        if heading_clean and heading_clean[0].isupper() and not heading_clean.startswith(("ASC", "RPO", "GPU")):
            words = heading_clean.split()
            acronyms = {
                "RFS",
                "IT",
                "MW",
                "PropCo",
                "OpCo",
                "RPO",
                "ASC",
                "842",
                "COGS",
                "OpEx",
                "GPU",
                "DDTL",
                "SOFR",
                "GAAP",
                "WACC",
                "SLA",
                "FP4",
                "MXFP4",
                "API",
                "BTM",
                "NNN",
                "LTC",
                "DSCR",
                "MOIC",
                "PIK",
                "EV/EBITDA",
                "Col",
                "Cols",
            }
            new_words = [words[0]]
            for w in words[1:]:
                core_w = w.strip("(),/")
                is_xl_ref = bool(re.fullmatch(r"\$?[A-Z]{1,3}(?:\$?\d+|:[A-Z]{1,3})", core_w))
                if core_w in acronyms or is_xl_ref:
                    new_words.append(w)
                else:
                    new_words.append(w.lower())
            heading_clean = " ".join(new_words)

        if anchor == "capital-markets-loan-sizing-tax-and-valuation-parameters":
            blocks.append('<a id="capital-markets-4-way-lender-covenants-tax-and-valuation-parameters"></a>\n')
        blocks.append(f'<a id="{anchor}"></a>\n\n## {heading_clean}\n\n**Rows {r_min}-{r_max}.**\n')
        blocks.append("| Row | Parameter | Units | Default | Bounds | Modes | Notes |")
        blocks.append("| ---: | --- | --- | ---: | --- | --- | --- |")
        for it in items:
            lbl_e = it.label.replace("|", "\\|")
            unit_e = it.unit.replace("|", "\\|")
            note_e = it.note.replace("|", "\\|")
            blocks.append(
                f"| {it.row_num} | {lbl_e} | {unit_e} | {it.default_display} | {it.bounds_display} | {it.modes_display} | {note_e} |"
            )
        blocks.append("")

    return "\n".join(blocks).rstrip()
