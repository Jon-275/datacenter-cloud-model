"""Reconcile evaluated workbook results with the campus schedules and a direct cash-flow check."""

from __future__ import annotations

import math
import re
from typing import Any

from analyst_model import Record, Release, require
from contracts import ACCOUNTING
from model_data import run_model
from xl_styles import q_col


def quarter(index: int | float | str) -> str:
    """Convert a one-based quarter in the v0.5 forecast to a calendar label."""
    if not isinstance(index, (int, float)) or not 1 <= index <= 40:
        return "N/A"
    offset = int(index) - 1
    return f"Q{offset % 4 + 1} {2027 + offset // 4}"


def reconcile(release: Release, case: Record, values: dict[tuple[str, str], Any]) -> None:
    """Compare independent projections, preserve every warning and locate each model result."""
    locations = {}

    def read(name: str) -> Any:
        """Resolve the protected output by metric ID."""
        ref = release.metrics[name].ref
        locations[name] = f"{ref.sheet}!{ref.coord}"
        return values[ref.sheet, ref.coord]

    def series(sheet: str, label: str) -> list[float]:
        """Require one matching schedule row in the pinned template."""
        rows = [
            coord[1:]
            for (tab, coord), v in values.items()
            if tab == sheet and re.fullmatch(r"A\d+", coord) and v == label
        ]
        require(len(rows) == 1, f"Missing or ambiguous schedule row {label}")
        locations[label] = f"{sheet}!{q_col(1)}{rows[0]}:{q_col(40)}{rows[0]}"
        return [values[sheet, q_col(q) + rows[0]] for q in range(1, 41)]

    differences = []

    def compare(key: str, actual: Any, expected: Any) -> None:
        """Do not let a missing return compare equal to a zero return."""
        if expected is None and actual in (None, "N/A", ""):
            return
        if (
            isinstance(actual, (int, float))
            and expected is not None
            and math.isclose(actual, expected, abs_tol=1e-6, rel_tol=0)
        ):
            return
        differences.append(f"{key} returned {actual}, expected {expected}")

    inputs = case["inputs"]
    model = run_model(inputs)
    debt = release.metrics["debt.tot_debt_end"].ref
    balances = [values[debt.sheet, q_col(i) + str(debt.row)] for i in range(1, 41)]
    locations["peak_debt"] = f"{debt.sheet}!{q_col(1)}{debt.row}:{q_col(40)}{debt.row}"
    for i, balance in enumerate(balances):
        compare("Debt at " + quarter(i + 1), balance, model["propco_debt_end"][i] + model["ddtl_end"][i])
    start, end = int(read("debt.dscr_start_year")), int(read("debt.dscr_end_year"))
    window = range(4 * (start - 1), 4 * end)
    service = model["tot_debt_service"]
    threshold = ACCOUNTING.dscr_min_debt_svc_m
    total = sum(service[i] for i in window)
    eligible = [i for i in window if service[i] > threshold]
    worst = min(eligible, key=lambda i: model["dscr"][i], default=None)
    compare(
        "Combined coverage",
        read("summary.required_dscr"),
        sum(model["cfads"][i] for i in window) / total if total > threshold else None,
    )
    compare("Quarterly low", read("debt.dscr_low"), model["dscr"][worst] if eligible else None)
    compare("Excluded quarters", read("debt.dscr_excluded"), len(window) - len(eligible))
    if eligible and not math.isclose(
        read("debt.dscr_low"), model["dscr"][int(read("debt.dscr_low_q")) - 1], abs_tol=1e-6
    ):
        differences.append("Review the quarter of minimum debt coverage.")
    for key, other in [
        ("rev", "total_rev_m"),
        ("gaap_gp", "gaap_gross_profit"),
        ("burd_gp", "burdened_compute_gp"),
        ("adj_ebitda", "adj_ebitda"),
    ]:
        compare(key, read("fin." + key), sum(model[other][8:12]))
    compare("Equity invested", read("fin.eq_issued"), sum(model["common_eq_issued"]))
    for basis, label, rate in (
        ("unlev", "Total Unlevered Project Cash Flow", "wacc"),
        ("lev", "Total Levered Sponsor Common Cash Flow", "cost_of_equity"),
    ):
        cash = series("Valuation & Returns", label)
        for i, amount in enumerate(cash):
            compare(label + " " + quarter(i + 1), amount, model[basis + "_cf_vec"][i])
        for measure in ("irr", "npv", "moic"):
            key = basis + "_" + measure
            compare(key, read("val." + key), model[key])
        if model[basis + "_npv"] is not None:
            pv = sum(amount / (1 + inputs[rate]) ** (q / 4) for q, amount in enumerate(cash, 1))
            compare(basis + " discounted cash flow", read("val." + basis + "_npv"), pv)
    checks = {}
    for (sheet, addr), code in values.items():
        if sheet == "Checks" and re.fullmatch(r"A\d+", addr) and re.fullmatch(r"(CHK|ADV)-\d+|MASTER", str(code)):
            row = addr[1:]
            checks[code] = dict(
                cell="Checks!D" + row,
                name=values[sheet, "B" + row],
                status=values[sheet, "D" + row],
                detail=values[sheet, "E" + row],
            )
    require(len(checks) == 18 and "MASTER" in checks, "Incomplete check inventory")
    mode = inputs["operating_mode"]
    price_key = {
        1: "unit.active_price_hr",
        2: "unit.active_price_hr",
        3: "inputs.blended_tok_price",
        4: "inputs.propco_lease_kw_mo",
    }[mode]
    case.update(
        checks=checks,
        differences=differences,
        locations=locations,
        metrics=dict(
            project_irr=read("val.unlev_irr"),
            project_npv=read("val.unlev_npv"),
            equity_irr=read("val.lev_irr"),
            equity_npv=read("val.lev_npv"),
            moic=read("val.lev_moic"),
            equity=read("fin.eq_issued"),
            distributions=sum(series("Valuation & Returns", "Interim Common Cash Distributions")),
            sale=sum(series("Valuation & Returns", "Net Exit Equity Proceeds (After Debt, DefRev & Pref Floor)")),
            peak_debt=max(balances),
            peak_quarter=quarter(balances.index(max(balances)) + 1) if max(balances) > 0 else "N/A",
            dscr=read("summary.required_dscr"),
            low=read("debt.dscr_low"),
            low_quarter=quarter(read("debt.dscr_low_q")),
            excluded=read("debt.dscr_excluded"),
            debt_yield=read("summary.advisory_yield"),
            price=read(price_key) * read("inputs.scen_price_mult") if mode == 4 else read(price_key),
            price_unit={1: "$/chip-hour", 2: "$/chip-hour", 3: "$/1M tokens", 4: "$/kW-month"}[mode],
            mw=read("inputs.total_campus_mw"),
            revenue=read("fin.rev"),
            ebitda=read("fin.adj_ebitda"),
        ),
    )
