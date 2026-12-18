"""Produce an assumption register, benchmark review, stress comparison, audit and committee materials."""

from __future__ import annotations

from html import escape
from math import isclose
from typing import Any

from markdown_it import MarkdownIt

from analyst_model import Record
from analyst_thresholds import analyze
from contracts import DEAL_PRESETS
from model_data import get_scenario


def safe(value: object) -> str:
    """Keep source material as inert text inside Markdown, tables and slides."""
    return "".join(f"&#{ord(c)};" if c in "\\|![]<>*_~&#()" or ord(c) == 96 else c for c in str(value))


def fmt(value: Any, style: str = "money") -> str:
    """Use the same units on every surface and preserve unavailable ratios."""
    if not isinstance(value, (int, float)):
        return "N/A"
    if style == "money":
        return ("-" if value < 0 else "") + f"${abs(value):,.1f}M"
    if style == "percent":
        return f"{value:.2%}"
    return f"{value:.2f}x"


def table(headings: str, rows: list[list[Any]]) -> str:
    """Assemble a compact table from already escaped values."""
    return "\n".join(
        ["| " + headings + " |", "|" + " --- |" * (1 + headings.count("|"))]
        + ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    )


def basis(plan: Record) -> str:
    """Identify the exact analysis shared by the reports."""
    q = plan["request"]
    return f"{safe(q['name'])} · {q['as_of']} · {q['version']} · Deal {DEAL_PRESETS[int(q['deal']) - 1].short_label} · Study {plan['request_sha256'][:12]}"


def assumptions(plan: Record) -> str:
    """Expose units, origin, cell and precedence, including untouched sample values."""
    lines = []
    for c in plan["cases"]:
        rows = []
        for k, t in c["terms"].items():
            f = plan["fields"][k]
            rows.append(
                [
                    safe(f["label"]),
                    f["cell"],
                    f["default"],
                    f"{t['value']} {safe(t['unit'])}",
                    f"{t['normalized']:g} {f['unit'] if not f['unit'].startswith('%') else 'fraction'}",
                    f"{t['kind']} · {safe(t['source'])} · {t['date']}",
                    "Case" if t["scenario"] else "Base",
                ]
            )
        lines.extend(
            [
                "## " + safe(c["name"]),
                table("Input | Inputs cell | Preset | Received | Stored | Source | From", rows)
                if rows
                else "This case uses the preset terms.",
                "Required terms awaiting evidence — "
                + (", ".join(safe(plan["fields"][key]["label"]) for key in c["missing"]) or "none listed")
                + ".",
            ]
        )
    defaults = [
        [safe(f["label"]), f["cell"], "fraction" if f["unit"].startswith("%") else f["unit"], f["default"]]
        for k, f in plan["fields"].items()
        if k not in plan["cases"][0]["terms"] and plan["cases"][0]["inputs"]["operating_mode"] in f["modes"]
    ]
    return "\n\n".join(
        [
            "The workbook stores percentages as decimal fractions. A quoted 20% appears as 0.2. Cell references are on Inputs.",
            *lines,
            "## Other Base assumptions from the sample",
            table("Input | Cell | Unit | Preset", defaults),
        ]
    )


def benchmarks(plan: Record) -> str:
    """Keep different units, scopes, dates and evidence classes visible."""
    base = plan["cases"][0]
    entries = []
    for b in plan["benchmarks"]:
        k = b["key"]
        f = plan["fields"][k]
        value = base["inputs"][k]
        if k == "commit_rate_override_hr" and value == 0:
            value = base["metrics"]["price"]
        lo, hi = b["low"], b["high"]
        verdict = "Inside"
        if value < lo and not isclose(value, lo, rel_tol=1e-12):
            verdict = "Below"
        if value > hi and not isclose(value, hi, rel_tol=1e-12):
            verdict = "Above"
        if not b["comparable"]:
            verdict = "Excluded from comparison"
        b.update(base=value, position=verdict)
        display_unit = "fraction" if b["unit"].startswith("%") else b["unit"]
        entries.append(
            f"## {safe(f['label'])} · Inputs!{f['cell']}\n\n{verdict}. Base {value:g} against {lo:g} to {hi:g} {display_unit}.\n\n{safe(b['scope'].rstrip('.'))}. {safe(b['source'])} ({b['kind']}, {b['date']}, {b['age']} days old)."
        )
    return "\n\n".join(
        [
            "Ranges use the workbook's stored units. Percentage values are decimal shares. Check dates and scope before adopting a range. Sample quotes provide no market evidence.",
            *entries,
        ]
        if entries
        else ["No benchmarks supplied. The sample assumptions have no external support in this study."]
    )


def comparison(plan: Record) -> str:
    """Compare unrounded returns, cash requirements and effective selling prices."""
    rows = []
    drivers = []
    sensitivities = []
    for case in plan["cases"]:
        m = case["metrics"]
        name = safe(case["name"])
        irr = m["equity_irr"]
        baseline = plan["cases"][0]["metrics"]["equity_irr"]
        gap = (
            f"{100 * (irr - baseline):+.2f} pp" if all(isinstance(x, (int, float)) for x in (irr, baseline)) else "N/A"
        )
        rows.append(
            [
                name,
                fmt(m["project_irr"], "percent"),
                fmt(irr, "percent"),
                gap,
                fmt(m["equity_npv"]),
                fmt(m["equity"]),
                fmt(m["peak_debt"]),
                fmt(m["dscr"], "ratio"),
                fmt(m["low"], "ratio"),
                m["low_quarter"],
            ]
        )
        s = get_scenario(case["stress"])
        edits = [k for k, t in case["terms"].items() if t["scenario"]]
        changes = ", ".join(safe(plan["fields"][k]["label"]) for k in edits) or "none"
        if case["stress"] == 1 and len(edits) == 1 and gap != "N/A":
            k = edits[0]
            old = plan["cases"][0]["inputs"][k]
            new = case["inputs"][k]
            unit = plan["fields"][k]["unit"]
            if unit.startswith("%"):
                unit = "fraction"
            if old != new:
                sensitivities.append(
                    (
                        abs(irr - baseline),
                        f"- {name} · {changes} from {old:g} to {new:g} {unit}. Equity IRR {gap}.",
                    )
                )
        catalog = (
            " (catalog basis)"
            if case["inputs"]["operating_mode"] in (1, 2) and case["inputs"]["commit_rate_override_hr"] == 0
            else ""
        )
        drivers.append(
            f"**{name}** ({case['workbook']}). {s.name}. Effective price {m['price']:.8g} {m['price_unit']}{catalog}. Additional edits — {changes}.\n\nPricing {s.price_mult:g}x, utilization {100 * s.spot_util_delta:+g} pp, build cost {s.capex_mult:g}x, delay {s.delay_quarters} quarters, power {s.power_price_mult:g}x, spreads {s.debt_spread_delta_bps:+g} bps and rental retention {100 * s.post_contract_retain_delta:+g} pp."
        )
    return "\n\n".join(
        [
            table(
                "Case | Project IRR | Equity IRR | vs Base | Equity NPV | Equity invested | Peak debt | Combined DSCR | Low | Quarter",
                rows,
            ),
            "IRR differences are in percentage points. Stress presets move several inputs at once. For a single-driver test use Base with one edit.",
            *(
                [
                    "## Single changes ranked by effect on equity IRR",
                    "\n".join(row for _, row in sorted(sensitivities, reverse=True)),
                ]
                if sensitivities
                else []
            ),
            *drivers,
        ]
    )


def thresholds(plan: Record) -> str:
    """Put the highest-impact shocks first and distinguish the lender floor from study hurdles."""
    data = plan["thresholds"] = analyze(plan)
    if not data["rows"]:
        return data["status"]
    first, last = plan["years"]
    targets = data["targets"]
    columns = {"equity_irr": "Equity IRR", "lender": "Lender DSCR", "dscr": "Study DSCR"}
    names = [k for k in columns if k in targets]
    headers = [columns[k] + " " + fmt(targets[k], "percent" if k == "equity_irr" else "ratio") for k in names]
    ranking = []
    limits = []
    for r in data["rows"]:
        irr, cash, coverage = r["irr_pp"], r["equity_delta"], r["dscr_delta"]
        change = "—" if r["shock"] is None else f"{r['base']:.6g} → {r['shock']:.6g} {r['unit']}"
        ranking.append(
            [
                r["label"],
                change,
                f"{irr:+.2f} pp" if irr is not None else r["reason"],
                f"{cash:+,.2f}" if cash is not None else "N/A",
                f"{coverage:+.3f}x" if coverage is not None else "N/A",
            ]
        )
        if "limits" not in r:
            continue
        grid = r.get("samples", [])
        interval = f"{grid[0]['input']:.6g} to {grid[-1]['input']:.6g} {r['unit']}" if grid else "—"
        row = [r["label"], interval]
        for name in names:
            limit = r["limits"][name]
            label = limit["status"]
            if "pass" in limit:
                label += f" {limit['pass']:.6g}"
            elif label == "Nonmonotone" and r["key"] == "delay_quarters":
                label += " · passing quarters " + (", ".join(map(str, limit["passes"])) or "none")
            if limit.get("missing"):
                label += f" · {len(limit['missing'])} missing"
            row.append(label)
        limits.append(row)
    base = data["base"]
    return "\n\n".join(
        [
            "## What moves sponsor returns most?",
            f"Base equity IRR is {fmt(base['equity_irr'], 'percent')}. The sponsor invests {fmt(base['equity'])}. Combined DSCR in Years {first} through {last} is {fmt(base['dscr'], 'ratio')}.",
            table("Driver | Base → test | Equity IRR change | Extra equity ($M) | DSCR change", ranking),
            "Each row applies one Downside change to Base, except for the two-quarter slip from the delay case. Rows rank by absolute equity IRR change in percentage points (pp). Positive cash changes require more equity. Unranked tests appear last.",
            "## Where does each test pass?",
            "Each column tests its own minimum. The lender floor comes from the workbook. To test a selling price, divide it by the Base price and enter the result in Custom at Sensitivities!F110. Leave the other Custom drivers at Base. This changes all selling prices together."
            + (" No equity IRR hurdle was supplied." if "equity_irr" not in targets else ""),
            table("Driver | Tested range | " + " | ".join(headers), limits),
            "Minimum and maximum show the approximate passing side of a crossing. All pass and None pass cover only available samples. Nonmonotone means the result reversed direction. Review the sampled values and missing points in analysis.json before relying on a limit.",
            "The campus model reruns debt sizing at each point. Selling prices move together, including both generations and spot rates for rentals. The displayed rental price is the initial committed rate. Power scales both supply sources before escalation. Delay shifts all phases in whole quarters. Utilization shows the effective rate after caps.",
        ]
    )


def audit(plan: Record) -> str:
    """List all checks, exceptions and discrepancies, including nonblocking advisories."""
    lines = [
        "The review compares all 40 quarterly project and sponsor cash flows and debt balances with the separate campus model. The checks also cover Year 3 operating results, returns, equity invested and debt coverage. Both calculations share assumptions. Neither validates the contracts."
    ]
    for c in plan["cases"]:
        rows = [
            [code, check["cell"], safe(check["name"]), safe(check["status"]), safe(check["detail"])]
            for code, check in sorted(c["checks"].items())
        ]
        lines.extend(
            [
                "## " + safe(c["name"]),
                f"Checked {c['workbook']} · SHA-256 {c['sha256']}",
                "\n".join("- " + safe(item) for item in c["differences"])
                or "The independent comparisons agree within 0.000001 in model units.",
                table("Check | Source | Test | Result | Follow-up", rows),
            ]
        )
    return "\n\n".join(lines)


def offer_comparison(cases: list[Record]) -> str:
    """Compare the same deal and covenant window before any case-specific edits."""

    def terms(case: Record) -> dict[str, float]:
        """Compare economic values independently of names, sources or units."""
        return {k: t["normalized"] for k, t in case["terms"].items()}

    base = cases[0]
    match = next((c for c in cases[1:] if c["stress"] == 3 and terms(c) == terms(base)), None)
    if match is None:
        return "Add Downside with the same offer to compare funding needs."
    b, d = base["metrics"], match["metrics"]
    if not all(isinstance(m[k], (int, float)) for m in (b, d) for k in ("equity", "equity_irr")):
        return "Check the missing return or funding amount before comparing Downside."
    equity = d["equity"] - b["equity"]
    irr = 100 * (d["equity_irr"] - b["equity_irr"])
    return (
        f"With the same offer, Downside requires {fmt(abs(equity))} {'more' if equity >= 0 else 'less'} common equity. "
        f"Sponsor IRR changes by {irr:+.2f} percentage points. "
        f"Combined coverage moves from {fmt(b['dscr'], 'ratio')} to {fmt(d['dscr'], 'ratio')}."
    )


def reports(plan: Record) -> dict[str, str]:
    """Render the investment screen and a print-ready committee briefing from the same facts."""
    base = plan["cases"][0]
    m = base["metrics"]
    criteria = plan["request"].get("hurdles", {})
    first, last = plan["years"]
    risks: dict[str, list[str]] = {}
    blocked = False
    for c in plan["cases"]:
        warnings = [
            safe(v["name"]) + " (" + code + ") · " + safe(v["status"]).lower()
            for code, v in sorted(c["checks"].items())
            if v["status"] != "PASS" and code != "MASTER"
        ]
        if c["differences"] or c["checks"]["MASTER"]["status"] != "PASS":
            blocked = True
            warnings.insert(
                0,
                f"model verdict {c['checks']['MASTER']['status']}, {len(c['differences'])} reconciliation differences",
            )
        if c["missing"]:
            blocked = True
            warnings.append("Confirm " + ", ".join(safe(plan["fields"][key]["label"]) for key in c["missing"]))
        for key, label in (("equity_irr", "equity IRR"), ("dscr", "combined coverage")):
            result = c["metrics"][key]
            if not isinstance(result, (int, float)):
                warnings.append(label + " unavailable")
                blocked = True
            elif key in criteria and result < criteria[key]:
                warnings.append(label + " below hurdle")
                blocked = True
        for warning in warnings:
            risks.setdefault(warning, []).append(safe(c["name"]))
    hurdles = ", ".join(
        ("equity IRR " + fmt(v, "percent") if k == "equity_irr" else "combined DSCR " + fmt(v, "ratio"))
        for k, v in criteria.items()
    )
    decision = "Hold for review" if blocked else "Continue diligence"
    comparable = [c for c in plan["cases"][1:] if isinstance(c["metrics"]["equity_npv"], (int, float))]
    downside = "Review the source terms before committing capital."
    if comparable and isinstance(m["equity_npv"], (int, float)):
        worst = min(comparable, key=lambda c: c["metrics"]["equity_npv"])
        loss = m["equity_npv"] - worst["metrics"]["equity_npv"]
        if loss > 0:
            downside = f"{safe(worst['name'])} reduces equity NPV by {fmt(loss)} versus Base."
    summary = f"""## {decision}

The Base case covers {m["mw"]:g} MW of planned IT capacity over 10 years. Project IRR is {fmt(m["project_irr"], "percent")} and project NPV is {fmt(m["project_npv"])}. The sponsor invests {fmt(m["equity"])} for an equity IRR of {fmt(m["equity_irr"], "percent")} and NPV of {fmt(m["equity_npv"])}.

{offer_comparison(plan["cases"])}

The screen uses {hurdles or "no additional investment hurdles"}. {downside} Unchanged terms come from the sample workbook."""
    debt_text = (
        f"Debt peaks at {fmt(m['peak_debt'])} in {m['peak_quarter']}."
        if m["peak_debt"]
        else "There is no outstanding debt at quarter end."
    )
    low_text = (
        f"The quarterly low is {fmt(m['low'], 'ratio')} in {m['low_quarter']}."
        if m["low_quarter"] != "N/A"
        else "No quarter qualifies for the quarterly test."
    )
    funding = f"""## Funding and exit

{debt_text} Combined coverage in Years {first} through {last} is {fmt(m["dscr"], "ratio")} against a workbook floor of {fmt(base["inputs"]["propco_min_dscr_cov"], "ratio")}. {low_text} The quarterly test excludes {m["excluded"]:g} quarters with debt service of $0.05M or less.

The sponsor receives {fmt(m["distributions"])} before sale and {fmt(m["sale"])} at exit. Check lease rights, replacement costs and the assumed exit value before relying on proceeds."""
    risks_text = (
        "## Open items\n\n"
        + (
            "\n".join(
                f"- **{'All cases' if len(names) == len(plan['cases']) else ', '.join(names)}** · {warning}"
                for warning, names in risks.items()
            )
            or "No flagged tests."
        )
        + "\n\nRead audit.md for the checks and follow-up. Study sources are in assumptions.md. The evidence register in Excel is for your separate review."
    )
    cases = comparison(plan)
    slides = [summary, funding, "## Case comparison\n\n" + cases.split("\n\n")[0], risks_text]
    files = {
        "assumptions": assumptions(plan),
        "benchmarks": benchmarks(plan),
        "scenarios": cases,
        "audit": audit(plan),
        "thresholds": thresholds(plan),
        "memo": "\n\n".join(slides) + "\n\n[Review ranked sensitivities and break-even tests](thresholds.md).",
    }
    out = {f"{name}.md": f"# {name.title()}\n\n{basis(plan)}\n\n{body}\n" for name, body in files.items()}
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    out["slides.html"] = (
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Investment review</title>
<style>body{overflow-wrap:anywhere;margin:0;color:#112f42;font:1.45rem/1.5 system-ui}section{box-sizing:border-box;min-height:100vh;padding:6vw;break-before:page;overflow:auto;border-top:0.55rem solid #00847b}section:first-child{break-before:auto}h2{font: bold 2.8rem Georgia;color:#075b55}header{font-size:1rem}table{font-size:1rem;border-collapse:collapse;width:100%}td,th{overflow-wrap:normal;text-align:right;padding:.6em;border-bottom:1px solid #adbfc6}th{background:#eaf2f2}td:first-child,th:first-child{text-align:left}@page{size:landscape;margin:1cm}@media print{section{min-height:0;padding:12pt;overflow:visible}body{font-size:15pt}table{font-size:9pt}td,th{padding:.35em}h2{font-size:26pt}header{font-size:10pt}}</style><main>"""
        + "".join(
            f"<section><header>{i} / {len(slides)} · {escape(plan['request']['name'])} · {plan['request']['as_of']} · {plan['request_sha256'][:12]}</header>{md.render(s)}</section>"
            for i, s in enumerate(slides, 1)
        )
        + "</main></html>"
    )
    return out
