"""Deterministic HTML and Markdown template renderers for the showcase site and synchronized docs."""

from __future__ import annotations

import html
import re
from typing import Any

from contracts import CATALOG_VERSION, CONTRACT_SCHEMA


def _esc(val: str) -> str:
    """HTML-escape text cleanly with straight quotes."""
    return html.escape(val, quote=True)


def _badge_html(flag: str) -> str:
    """Render an accessible status pill with explicit text."""
    cls = "badge-pass" if flag in ("PASS", "ALL CHECKS PASS") else "badge-warn"
    return f'<span class="badge {cls}">{_esc(flag)}</span>'


def render_index_html(fx: Any) -> str:
    """Render `site/index.html` deterministically from `ModelFixtures`."""
    d1 = fx.deals[0]
    tco_hr_s = f"${d1.tco_chip_hr:.2f}" if d1.tco_chip_hr is not None else "N/A"
    rate_hr_s = f"${d1.committed_rate_hr:.2f}" if d1.committed_rate_hr is not None else "N/A"
    mtok_s = f"${d1.tco_per_mtok:.2f}" if d1.tco_per_mtok is not None else "N/A"

    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Data Center &amp; Cloud Model | Excel Infrastructure Underwriting</title>
    <meta name="description" content="Underwrite 100 MW data center builds, colocation leases, GPU cluster TCO, token margins, and project debt covenants in one macro-free Excel workbook.">
    <meta property="og:title" content="Underwrite power, clusters, and tokens in Excel">
    <meta property="og:description" content="Compare self-build campuses, ASC 842 colocation, token factories, and turnkey PropCo leases across 9 accelerator SKUs and 4 cooling tiers.">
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
        <a href="#report">The IC Report</a>
        <a href="explorer.html">Deal &amp; Chip Explorer</a>
        <a href="#start">Get Started</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/README.md">Guides</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model">GitHub</a>
      </nav>
    </header>
    <main id="main">
      <section class="hero wrap">
        <div class="hero-copy">
          <p class="eyebrow">Digital Infrastructure &amp; Compute Underwriting</p>
          <h1>Underwrite power, clusters, and tokens in Excel.</h1>
          <p class="lead">Model {d1.stabilized_it_mw:.0f} MW phased campuses, ASC 842 colocation leases, GPU cluster TCO, token margins, and project debt covenants in one non-circular {fx.tab_count}-tab workbook.</p>
          <div class="actions">
            <a class="button primary" href="downloads/datacenter-neocloud-model.xlsx" download>Download .xlsx Workbook</a>
            <a class="button secondary" href="downloads/datacenter-ic-example.pdf">Preview 4-Page IC Report</a>
          </div>
          <p class="requirements">Desktop Excel for Mac &amp; Windows · LibreOffice Calc · Zero macros required<br>Synthetic 100 MW benchmarks · {fx.formula_count:,} live formulas · Apache 2.0</p>
          <p><a class="text-link" href="explorer.html">Compare all 5 reference deals &amp; 9 accelerator SKUs in your browser &rarr;</a></p>
        </div>
        <figure class="hero-report">
          <div class="report-label">
            <span>Synthetic IC Report</span>
            <span>Page 1 of 4 · 100 MW GB300 ({d1.unlev_irr_pct:.1%} Unlev / {d1.lev_irr_pct:.1%} Lev IRR)</span>
          </div>
          <a href="downloads/datacenter-ic-example.pdf" aria-label="Open the complete four-page synthetic Investment Committee report PDF">
            <img src="assets/summary.png" width="1160" height="1500" alt="Page 1 of the synthetic four-page 100 MW Investment Committee report showing check status, project and sponsor IRRs, unit TCO, and ten-year cash flows">
          </a>
          <figcaption>Executive verdict: {tco_hr_s}/chip-hr TCO vs. {rate_hr_s}/hr committed rate ({mtok_s}/1M tokens) and {d1.avg_dscr:.2f}x average DSCR.</figcaption>
        </figure>
      </section>

      <section class="questions">
        <div class="wrap">
          <p class="eyebrow">Campus-to-Corporate Stack in One Engine</p>
          <h2>Compare operating models and roll up regional campuses without rebuilding formulas.</h2>
          <div class="question-grid">
            <article>
              <span class="rule"></span>
              <h3>Pre-NTP, Self-Build, Colo &amp; PropCo</h3>
              <p>Underwrite pre-NTP utility queue escrows, Standby L/Cs, EPA Title V air permits, HV transformer slot deposits, ASC 842 colocation leases, and NNN PropCo builds on <code>Inputs!C4</code>.</p>
            </article>
            <article>
              <span class="rule"></span>
              <h3>Silicon Physics to Token Margins</h3>
              <p>Couple rack kW, ASHRAE W45 warm-water cooling, slab loading, and 4/5/6-year depreciation directly to <code>$/Chip-hr</code> and <code>$/1M tokens</code>.</p>
            </article>
            <article>
              <span class="rule"></span>
              <h3>SPV Debt &amp; Corporate Roll-Up</h3>
              <p>Size ring-fenced PropCo + RPO-gated GPU DDTL debt per campus, then aggregate Wholly-Owned, Consolidated VIE, and Equity-Method JV clusters with HoldCo L/Cs, converts, and Federal NOLs.</p>
            </article>
          </div>
        </div>
      </section>

      <section id="report" class="wrap section">
        <div class="section-heading">
          <div>
            <p class="eyebrow">Self-Contained 4-Page Output</p>
            <h2>Read the IC package and its assumption ledger.</h2>
          </div>
          <p>Printing <code>Summary</code> exports four portrait pages covering returns, unit TCO bridges, capital stack covenants, and the active input record. All figures shown are synthetic benchmarks.</p>
        </div>
        <div class="report-grid">
          <figure>
            <a href="assets/unit-economics.png">
              <img loading="lazy" src="assets/unit-economics.png" width="1160" height="1500" alt="Page 2 of the synthetic IC report showing unit TCO breakdown, GAAP versus burdened compute gross margin, and the 9-SKU 100 MW benchmark table">
            </a>
            <figcaption>
              <h3>Page 2: Unit TCO &amp; Margin Bridge</h3>
              <p>Reconciles Year-3 GAAP Gross Margin ({d1.y3_gaap_gm_pct:.1%}) to True Burdened Compute Gross Margin ({d1.y3_burdened_gm_pct:.1%}) after server and fabric depreciation.</p>
            </figcaption>
          </figure>
          <figure>
            <a href="assets/capital-covenants.png">
              <img loading="lazy" src="assets/capital-covenants.png" width="1160" height="1500" alt="Page 3 of the synthetic IC report showing balanced 10-year capital sources and uses alongside debt service coverage and debt yield">
            </a>
            <figcaption>
              <h3>Page 3: Sources, Uses &amp; Covenants</h3>
              <p>Tracks ${d1.sources_uses.total_m:,.1f}M of 10-year capital sources and uses, ${d1.peak_debt_m:,.1f}M peak debt, and ${d1.peak_rpo_m:,.1f}M peak RPO backlog.</p>
            </figcaption>
          </figure>
          <figure>
            <a href="assets/input-decisions.png">
              <img loading="lazy" src="assets/input-decisions.png" width="1160" height="1500" alt="Page 4 of the synthetic IC report listing every active capacity, hardware, cooling, pricing, power, and financing input">
            </a>
            <figcaption>
              <h3>Page 4: Input Decisions Record</h3>
              <p>Echoes active capacity, chip, cooling, commercial, power, and debt settings directly from <code>Inputs</code> so every printed PDF carries its own audit trail.</p>
            </figcaption>
          </figure>
        </div>
        <a class="text-link" href="downloads/datacenter-ic-example.pdf">Open the complete four-page synthetic IC report (PDF) &rarr;</a>
      </section>

      <section id="start" class="start section">
        <div class="wrap start-layout">
          <div>
            <p class="eyebrow">Five-Minute Walkthrough</p>
            <h2>Test the five synthetic 100 MW deals first.</h2>
            <p class="lead">You do not need Python or source code. Verify how the workbook behaves on preloaded synthetic cases, then save a separate local copy for proprietary underwriting.</p>
            <div class="actions">
              <a class="button primary" href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/getting-started.md">Follow the 5-minute guide</a>
              <a class="button secondary" href="explorer.html">Open Web Explorer</a>
            </div>
          </div>
          <ol class="steps">
            <li>
              <h3>Save a private .xlsx copy</h3>
              <p>Open <code>datacenter-neocloud-model.xlsx</code> in desktop Excel, confirm calculation is set to Automatic, and save a local working copy.</p>
            </li>
            <li>
              <h3>Switch across Deals 1 to 5 on Inputs</h3>
              <p>Change <code>Inputs!C4</code> from <code>1</code> through <code>5</code> to compare Self-Build, Leased-Colo, Token Factory, Turnkey PropCo, and Brownfield Air Retrofit side by side.</p>
            </li>
            <li>
              <h3>Probe stress overlays and useful life</h3>
              <p>Set <code>Inputs!C5</code> to <code>4</code> to test a 6-month energization delay, or toggle GPU useful life across 4, 5, and 6 years to inspect burdened margin sensitivity.</p>
            </li>
            <li>
              <h3>Export the four-page IC PDF</h3>
              <p>Select <code>Summary</code> and choose <code>File &rarr; Print &rarr; Active Sheets</code> to save all four portrait pages with Page 4 assumptions attached.</p>
            </li>
          </ol>
        </div>
      </section>

      <section id="compatibility" class="wrap section compatibility">
        <div>
          <p class="eyebrow">Scope &amp; Governance</p>
          <h2>Check compatibility and boundaries.</h2>
          <p>Review supported spreadsheet environments, accounting conventions, and items left for separate deal-specific estimation.</p>
          <a class="text-link" href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/model-guide.md#items-to-estimate-separately">Read scope and items estimated separately &rarr;</a>
        </div>
        <div class="faq">
          <details open>
            <summary>Which spreadsheet applications are supported?</summary>
            <p>Desktop Microsoft Excel on macOS and 64-bit Windows and LibreOffice Calc are verified targets. Because the workbook ships in pure OOXML <code>.xlsx</code> format with zero VBA macros, corporate endpoints do not require macro trust-center exceptions, and Excel for the web can open and recalculate saved copies.</p>
          </details>
          <details>
            <summary>Why does the workbook have zero circular references?</summary>
            <p>All {fx.formula_count:,} formulas form a strict directed acyclic graph across {fx.tab_count} sheets (40 quarters, FY2027E to FY2036E). Construction IDC and cash interest calculate on beginning-of-quarter debt balances, and sponsor equity cures fund minimum cash floors directly from pre-equity cash.</p>
          </details>
          <details>
            <summary>How do GAAP Gross Margin and Burdened Compute Gross Margin differ?</summary>
            <p>Public neocloud filings often classify server, GPU, and fabric depreciation inside Technology and Infrastructure operating expense rather than Cost of Revenue. The model reports both unburdened GAAP Gross Margin and True Burdened Compute Gross Margin side by side so deal desks never underprice hardware depreciation.</p>
          </details>
          <details>
            <summary>Where do proprietary deal assumptions go?</summary>
            <p>They stay on your local machine. Both this page and the Deal &amp; Chip Explorer are static HTML and CSS with zero JavaScript, zero forms, zero cookies, and zero network telemetry. Use synthetic figures when opening GitHub issues.</p>
          </details>
        </div>
      </section>

      <section class="wrap final-cta">
        <h2>Start underwriting with the synthetic campus.</h2>
        <p>Download the verified workbook or inspect every reference deal and chip SKU in the read-only browser explorer.</p>
        <div class="actions">
          <a class="button primary" href="downloads/datacenter-neocloud-model.xlsx" download>Download .xlsx Workbook</a>
          <a class="button secondary" href="explorer.html">Explore 5 Deals &amp; 9 Chips</a>
          <a class="text-link" href="https://github.com/Jon-275/datacenter-cloud-model/releases">Releases &amp; SHA-256 checksums</a>
        </div>
      </section>
    </main>
    <footer class="wrap">
      <span>Data Center &amp; Cloud Model · Synthetic institutional benchmarks</span>
      <div>
        <a href="explorer.html">Explorer</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/README.md">Documentation</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/glossary.md">Glossary</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/issues/new/choose">Get help</a>
        <a href="downloads/LICENSE.txt">Apache 2.0 license</a>
      </div>
    </footer>
  </body>
</html>
"""


def render_explorer_html(fx: Any) -> str:
    """Render `site/explorer.html` deterministically from `ModelFixtures`."""
    d1 = fx.deals[0]
    max_mtoks = max(c.mtoks_per_100mw for c in fx.chips)

    def deal_cols(fn: Any, cls: str = "num") -> str:
        return "".join(f'<td class="{cls}">{fn(d)}</td>' for d in fx.deals)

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
        chip_rows_html.append(
            f"""              <tr>
                <th scope="row">{c.sku_id}. {_esc(c.name)}</th>
                <td class="text">{_esc(c.vendor)}</td>
                <td class="num">{c.rack_it_kw:.1f}</td>
                <td class="num">{c.rack_weight_kg:,.0f}</td>
                <td class="num">{c.eff_pue:.2f}</td>
                <td class="num">{c.crit_it_mw:.1f}</td>
                <td class="num">{c.compute_racks:,.1f}</td>
                <td class="num">{c.billable_chips:,}</td>
                <td class="num">${c.total_capex_m:,.1f}M</td>
                <td class="num strong">${c.tco_chip_hr:.2f}</td>
                <td class="num">${c.committed_rate_hr:.2f}</td>
                <td class="num"><span class="bar-cell"><span class="bar-track" aria-hidden="true"><span class="bar-fill" style="width:{pct_w}%"></span></span><span>{c.mtoks_per_100mw:.2f}</span></span></td>
                <td class="num">{c.joules_per_tok:.3f}</td>
                <td class="num strong">${c.tco_per_mtok:.2f}</td>
              </tr>"""
        )

    cooling_rows_html: list[str] = []
    for ct in fx.cooling_tiers:
        cooling_rows_html.append(
            f"""              <tr>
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

    deal_headers = "".join(f'<th scope="col">{_esc(d.short_label)}</th>' for d in fx.deals)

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
        return f"${(d.committed_rate_hr or 0.0):.2f}/hr"

    def fmt_mtok(d: Any) -> str:
        return (
            f"${d.tco_per_mtok:.2f}"
            if d.tco_per_mtok is not None
            else '<span class="badge badge-na">N/A - Tenant Fleet</span>'
        )

    def fmt_life(d: Any) -> str:
        return f"{d.gpu_life_yrs} yrs" if d.gpu_life_yrs > 0 else "N/A"

    def fmt_flags(d: Any) -> str:
        if d.cooling_flag == "PASS" and d.slab_flag == "PASS" and d.dscr_flag == "PASS":
            return _badge_html("ALL CHECKS PASS")
        parts = [f for f in (d.cooling_flag, d.slab_flag, d.dscr_flag) if f != "PASS"]
        return " ".join(_badge_html(p) for p in parts)

    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Deal &amp; Chip Architecture Explorer | Data Center &amp; Cloud Model</title>
    <meta name="description" content="Read-only benchmark explorer comparing 5 synthetic 100 MW data center deals, 9 AI accelerator SKUs, and 4 cooling tiers reconciled to the Excel model.">
    <meta property="og:title" content="5 Reference Deals &amp; 9 Accelerator SKUs | Read-Only Explorer">
    <meta property="og:description" content="Inspect reconciled $/chip-hr TCO, $/1M token costs, GAAP vs. burdened margins, debt covenants, and IRR/MOIC across operating modes.">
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
        <a href="index.html#report">The IC Report</a>
        <a href="explorer.html" aria-current="page">Deal &amp; Chip Explorer</a>
        <a href="index.html#start">Get Started</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/README.md">Guides</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model">GitHub</a>
      </nav>
    </header>
    <div class="subnav-bar">
      <nav class="subnav wrap" aria-label="Explorer sections">
        <a href="#deals">1. Five Reference Deals</a>
        <a href="#chips">2. Nine Accelerator SKUs</a>
        <a href="#cooling">3. Four Cooling Tiers</a>
        <a href="#methodology">4. Provenance &amp; Checksums</a>
      </nav>
    </div>
    <main id="main">
      <section class="page-hero wrap">
        <p class="eyebrow">Reconciled W1 Read-Only Benchmark Explorer</p>
        <h1>Compare 5 reference deals, 9 chips, and 4 cooling tiers.</h1>
        <p class="lead">Every figure on this page is exported deterministically from the {fx.tab_count}-tab Excel model ({CONTRACT_SCHEMA}, catalog {CATALOG_VERSION}) with zero client-side JavaScript. Download the workbook to customize <code>Inputs</code>, prerequisite queue collateral on <code>Pre-NTP &amp; Queue Security</code>, or multi-campus platform consolidation on <code>Corporate Roll-Up</code>.</p>
        <div class="actions">
          <a class="button primary" href="downloads/datacenter-neocloud-model.xlsx" download>Download .xlsx Workbook</a>
          <a class="button secondary" href="downloads/datacenter-ic-example.pdf">Open 4-Page IC PDF</a>
        </div>
        <div class="kpi-strip">
          <div class="kpi-card">
            <span class="kpi-label">Default Campus Envelope</span>
            <span class="kpi-val">{d1.stabilized_it_mw:.1f} MW IT</span>
            <span class="kpi-note">{d1.stabilized_utility_mw:.1f} MW utility @ {d1.eff_pue:.2f} PUE</span>
          </div>
          <div class="kpi-card">
            <span class="kpi-label">Deal 1 Burdened Unit TCO</span>
            <span class="kpi-val">${(d1.tco_chip_hr or 0.0):.2f} / hr</span>
            <span class="kpi-note">${(d1.tco_per_mtok or 0.0):.2f} / 1M blended tokens</span>
          </div>
          <div class="kpi-card">
            <span class="kpi-label">Deal 1 Yr-3 Margin Bridge</span>
            <span class="kpi-val">{d1.y3_burdened_gm_pct:.1%} Burdened</span>
            <span class="kpi-note">{d1.y3_gaap_gm_pct:.1%} unburdened GAAP GM</span>
          </div>
          <div class="kpi-card">
            <span class="kpi-label">Deal 1 Project / Equity IRR</span>
            <span class="kpi-val">{d1.unlev_irr_pct:.1%} / {d1.lev_irr_pct:.1%}</span>
            <span class="kpi-note">{d1.lev_moic_x:.2f}x MOIC · {d1.avg_dscr:.2f}x Avg DSCR</span>
          </div>
        </div>
      </section>

      <section id="deals" class="wrap section-tight">
        <h2 id="deals-heading">1. Five synthetic 100 MW reference deals</h2>
        <p>Corresponds to selecting <code>1</code> through <code>5</code> in <code>Inputs!C4</code> under Base Stress (<code>Inputs!C5 = 1</code>). Scroll horizontally on narrow screens; the metric column stays pinned.</p>
        <div class="table-scroll" tabindex="0" role="region" aria-labelledby="deals-heading">
          <table class="data-table">
            <caption>Side-by-side underwriting comparison across all 5 preloaded 100 MW reference deals (40-quarter horizon, FY2027E to FY2036E)</caption>
            <thead>
              <tr>
                <th scope="col">Underwriting Metric</th>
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
              <tr><th scope="row">Year-3 GAAP Gross Margin</th><td class="unit">% Rev</td>{deal_cols(lambda d: f"{d.y3_gaap_gm_pct:.1%}")}</tr>
              <tr><th scope="row">Year-3 Burdened Compute GM</th><td class="unit">% Rev</td>{deal_cols(lambda d: f"{d.y3_burdened_gm_pct:.1%}", "num strong")}</tr>
              <tr><th scope="row">Year-3 Adjusted EBITDA Margin</th><td class="unit">% Rev</td>{deal_cols(lambda d: f"{d.y3_ebitda_margin_pct:.1%}")}</tr>
              <tr><th scope="row">Year-3 REIT / PropCo AFFO</th><td class="unit">$M / yr</td>{deal_cols(lambda d: f"${d.y3_affo_m:,.1f}M")}</tr>
              <tr class="group-row"><th colspan="7" scope="colgroup">Capital Stack and Lender Covenants</th></tr>
              <tr><th scope="row">10-Year Total Capital Uses</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sources_uses.total_m:,.1f}M")}</tr>
              <tr><th scope="row">Peak Senior + DDTL Debt</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.peak_debt_m:,.1f}M")}</tr>
              <tr><th scope="row">Sponsor Common Equity</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.sponsor_equity_m:,.1f}M")}</tr>
              <tr><th scope="row">Peak Unsatisfied RPO Backlog</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.peak_rpo_m:,.1f}M")}</tr>
              <tr><th scope="row">Average Stabilized DSCR</th><td class="unit">x</td>{deal_cols(lambda d: f"{d.avg_dscr:.2f}x", "num strong")}</tr>
              <tr><th scope="row">Year-3 Annualized Debt Yield</th><td class="unit">%</td>{deal_cols(lambda d: f"{d.y3_debt_yield_pct:.1%}")}</tr>
              <tr><th scope="row">Stabilized Site NOI Yield on Cost</th><td class="unit">%</td>{deal_cols(lambda d: f"{d.yield_on_cost_pct:.2%}")}</tr>
              <tr class="group-row"><th colspan="7" scope="colgroup">Project &amp; Sponsor Returns and Engineering Audit</th></tr>
              <tr><th scope="row">Unlevered Project IRR</th><td class="unit">%</td>{deal_cols(lambda d: f"{d.unlev_irr_pct:.1%}", "num strong")}</tr>
              <tr><th scope="row">Unlevered Project NPV (@ WACC)</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.unlev_npv_m:,.1f}M")}</tr>
              <tr><th scope="row">Unlevered Project MOIC</th><td class="unit">x</td>{deal_cols(lambda d: f"{d.unlev_moic_x:.2f}x")}</tr>
              <tr><th scope="row">Levered Sponsor Equity IRR</th><td class="unit">%</td>{deal_cols(lambda d: f"{d.lev_irr_pct:.1%}", "num strong")}</tr>
              <tr><th scope="row">Levered Sponsor NPV (@ Ke)</th><td class="unit">$M</td>{deal_cols(lambda d: f"${d.lev_npv_m:,.1f}M")}</tr>
              <tr><th scope="row">Levered Sponsor MOIC</th><td class="unit">x</td>{deal_cols(lambda d: f"{d.lev_moic_x:.2f}x")}</tr>
              <tr><th scope="row">Levered Equity Payback</th><td class="unit">Years</td>{deal_cols(lambda d: f"{d.payback_yrs:.2f} yrs")}</tr>
              <tr><th scope="row">Engineering &amp; Covenant Audit</th><td class="unit">Status</td>{deal_cols(fmt_flags, "text")}</tr>
            </tbody>
          </table>
        </div>
        <details class="drawer">
          <summary>Inspect 10-year capital sources and uses ($M) across all 5 reference deals</summary>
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
        <h2 id="chips-heading">2. Nine accelerator SKUs normalized to 100 MW utility power</h2>
        <p>Reconciled to <code>Unit Economics</code> under default Deal 1 baselines (Reasoning SLA <code>75 tok/s/user</code>, native FP4 enabled where supported, <code>5-year</code> GPU useful life, ASHRAE W45 cooling baseline).</p>
        <div class="table-scroll" tabindex="0" role="region" aria-labelledby="chips-heading">
          <table class="data-table">
            <caption>Cross-architecture physics, deployed CapEx, $/chip-hour TCO, and $/1M token serving cost across 9 accelerator SKUs</caption>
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
                <th scope="col">M Tok/s / 100MW</th>
                <th scope="col">Joules / Tok</th>
                <th scope="col">TCO $/1M Tok</th>
              </tr>
            </thead>
            <tbody>
{chr(10).join(chip_rows_html)}
            </tbody>
          </table>
        </div>
        <details class="drawer">
          <summary>How effective token throughput and Joules per token are calculated</summary>
          <p>Each SKU's effective throughput scales base workload tokens/sec/chip by native FP4 support, prefill/decode disaggregation, and scale-up MoE memory domain efficiency (penalizing 8-GPU node domains when 1T+ parameter MoE weights and KV caches spill across scale-out networks, while preserving full efficiency on 72-GPU rack-scale NVLink and UALink domains). Campus-burdened inference energy intensity in <code>Joules / Token</code> (<code>Unit Economics!C28</code>) divides 100 MW campus inference draw by billable chip throughput (incorporating facility PUE, non-compute IT fabric share, and RMA spare buffers) alongside fixed slot depreciation so power tariff changes flow strictly through metered electricity.</p>
        </details>
      </section>

      <section id="cooling" class="wrap section-tight">
        <h2 id="cooling-heading">3. Four facility cooling tiers and physical guardrails</h2>
        <p>Reconciled to <code>Chip &amp; Cooling Specs</code>. Selecting a liquid-cooled rack above a hall's native kW or slab ceiling automatically triggers retrofit CapEx and PUE adjustments rather than allowing physically invalid assumptions.</p>
        <div class="table-scroll" tabindex="0" role="region" aria-labelledby="cooling-heading">
          <table class="data-table">
            <caption>Facility cooling architecture tiers, native rack density limits, structural slab ratings, and MEP multipliers</caption>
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
        <details class="drawer">
          <summary>Physical coupling rules: ASHRAE W45 inlet gate, AUTO-RETROFIT, and SLAB-UPGRADED</summary>
          <p>Deploying a rack whose steady-state kW exceeds the hall's native ceiling sets <code>CHK-08 = AUTO-RETROFIT</code>, adding <code>+$0.75M/MW</code> in Tier 1 Air (with a <code>-0.08</code> liquid-retrofit PUE credit) or <code>+$0.35M/MW</code> in higher tiers. Deploying wet rack mass above the hall's structural rating sets <code>CHK-09 = SLAB-UPGRADED</code> and adds <code>+$0.18M/MW</code> for reinforced slab-on-grade construction. Chillerless Tier 4 (<code>ASHRAE W45</code>) requires coolant inlet capability at or above <code>43C</code>.</p>
        </details>
      </section>

      <section id="methodology" class="wrap section-tight">
        <h2 id="methodology-heading">4. Reconciliation provenance and custom underwriting</h2>
        <p>All browser tables above are read-only projections of the tracked synthetic release candidate. Download the macro-free <code>.xlsx</code> workbook to model confidential customer RPO schedules, power tariffs, or lender term sheets offline.</p>
        <div class="provenance-box">
          <dl class="provenance-grid">
            <div>
              <dt>Contract &amp; Catalog Schema</dt>
              <dd>{_esc(CONTRACT_SCHEMA)} · {_esc(CATALOG_VERSION)} ({_esc(fx.source_mode)})</dd>
            </div>
            <div>
              <dt>Workbook SHA-256 Digest</dt>
              <dd><code>{fx.workbook_sha256}</code></dd>
            </div>
            <div>
              <dt>Formula Graph &amp; Horizon</dt>
              <dd>{fx.formula_count:,} non-circular formulas across {fx.tab_count} sheets (40 quarters, FY2027E-FY2036E)</dd>
            </div>
            <div>
              <dt>Accounting Conservation</dt>
              <dd>40-quarter Balance Sheet identity verified (&lt; $0.01M tolerance across all modes)</dd>
            </div>
          </dl>
        </div>
        <div class="actions">
          <a class="button primary" href="downloads/datacenter-neocloud-model.xlsx" download>Download .xlsx Workbook</a>
          <a class="button secondary" href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/model-methods.md">Read Calculation Methods</a>
          <a class="text-link" href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/input-reference.md">Browse Inputs Reference &rarr;</a>
        </div>
      </section>
    </main>
    <footer class="wrap">
      <span>Data Center &amp; Cloud Model · Read-only synthetic explorer</span>
      <div>
        <a href="index.html">Home</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/README.md">Documentation</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/blob/main/docs/glossary.md">Glossary</a>
        <a href="https://github.com/Jon-275/datacenter-cloud-model/issues/new/choose">Get help</a>
        <a href="downloads/LICENSE.txt">Apache 2.0 license</a>
      </div>
    </footer>
  </body>
</html>
"""


def render_deal_answer_key_markdown(fx: Any) -> str:
    """Render the synchronized Reference Deal Answer-Key block for `docs/getting-started.md`."""
    lines = [
        "| Reference deal (`Inputs!C4`) | Mode & cooling | Unit TCO / primary rate | Yr-3 GAAP vs. Burdened GM | Unlevered / Levered IRR | Peak debt & Avg DSCR | Audit status |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for d in fx.deals:
        if d.mode_id == 4:
            unit_col = f"N/A (tenant fleet) / ${d.propco_lease_kw_mo:.0f}/kW-mo NNN"
        elif d.mode_id == 3:
            unit_col = f"${(d.tco_per_mtok or 0.0):.2f}/1M tok TCO / ${d.api_rev_per_mtok:.2f}/1M tok API"
        else:
            unit_col = f"${(d.tco_chip_hr or 0.0):.2f}/chip-hr TCO / ${(d.committed_rate_hr or 0.0):.2f}/hr rate"

        gm_col = f"{d.y3_gaap_gm_pct:.1%} GAAP / {d.y3_burdened_gm_pct:.1%} Burdened"
        irr_col = f"{d.unlev_irr_pct:.1%} / {d.lev_irr_pct:.1%} ({d.lev_moic_x:.2f}x MOIC)"
        debt_col = f"${d.peak_debt_m:,.1f}M / {d.avg_dscr:.2f}x"
        stat_col = (
            "`ALL CHECKS PASS`"
            if d.cooling_flag == "PASS" and d.slab_flag == "PASS" and d.dscr_flag == "PASS"
            else ", ".join(f"`{fl}`" for fl in (d.cooling_flag, d.slab_flag, d.dscr_flag) if fl != "PASS")
        )
        lines.append(
            f"| **{d.short_label}** | {d.mode_label}, {d.cooling_short} | {unit_col} | {gm_col} | {irr_col} | {debt_col} | {stat_col} |"
        )

    p = fx.probes
    lines.append("")
    lines.append(
        f"- **Global stress overlay probe (`Inputs!C4 = 1`, `Inputs!C5 = 4` 6-Mo Energization Delay):** "
        f"Unlevered IRR shifts to `{p.delay_stress_u_irr_pct:.1%}`, Levered IRR shifts to `{p.delay_stress_l_irr_pct:.1%}`, "
        f"Sponsor Common Equity rises to `${p.delay_stress_eq_m:,.1f}M`, and Average Stabilized DSCR moves to `{p.delay_stress_dscr_x:.2f}x`."
    )
    lines.append(
        f"- **GPU useful life probe on Deal 1 (`4 yr` vs. `6 yr` GAAP life):** "
        f"All-in unit TCO shifts from `${p.life_4yr_tco_hr:.2f}/chip-hr` (`{p.life_4yr_burd_gm_pct:.1%}` Year-3 Burdened GM) at `4` years "
        f"to `${p.life_6yr_tco_hr:.2f}/chip-hr` (`{p.life_6yr_burd_gm_pct:.1%}` Year-3 Burdened GM) at `6` years, while unburdened Year-3 GAAP Gross Margin (`{p.life_gaap_gm_pct:.1%}`) remains unchanged."
    )
    return "\n".join(lines)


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
            # Sentence-case heading while preserving proper acronyms and Excel column/cell ranges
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

        blocks.append(f'<a id="{anchor}"></a>\n\n## {heading_clean}\n\n**Rows {r_min}-{r_max}.**\n')
        blocks.append("| Row | Parameter | Units | Default | Bounds | Modes | Underwriting notes |")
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
