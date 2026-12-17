"""Measure isolated downside shocks and bounded threshold crossings on a reconciled Base."""

from __future__ import annotations

from collections.abc import Callable
from math import isclose, isfinite

from analyst_model import Record
from contracts import ACCOUNTING
from model_data import get_scenario, run_model


def boundary(
    points: dict[float, float | None], target: float, refine: Callable[[float], float | None] | None
) -> Record:
    """Bracket one monotone crossing. Preserve missing results and never interpolate a delay."""
    valid = [(x, y) for x, y in sorted(points.items()) if y is not None]
    missing = [x for x, y in points.items() if y is None]
    passes = [x for x, y in valid if y >= target]
    result = dict(missing=missing, passes=passes)
    if len(valid) < 2 or any(valid[0][0] < x < valid[-1][0] for x in missing):
        return result | dict(status="Unavailable")
    changes = [b - a for (_, a), (_, b) in zip(valid, valid[1:])]
    if min(changes) < -1e-10 and max(changes) > 1e-10:
        return result | dict(status="Nonmonotone")
    if not passes or len(passes) == len(valid):
        return result | dict(status="All pass" if passes else "None pass")
    crossings = [(a, b) for a, b in zip(valid, valid[1:]) if (a[1] >= target) != (b[1] >= target)]
    if len(crossings) != 1:
        return result | dict(status="Nonmonotone")
    a, b = crossings[0]
    good, bad = (a, b) if a[1] >= target else (b, a)
    if refine:
        for _ in range(12):
            x = (good[0] + bad[0]) / 2
            y = refine(x)
            if y is None:
                return result | dict(status="Unavailable", missing=missing + [x])
            if y < bad[1] - 1e-10 or y > good[1] + 1e-10:
                return result | dict(status="Nonmonotone")
            if y >= target:
                good = x, y
            else:
                bad = x, y
    return result | {
        "status": "Minimum" if good[0] > bad[0] else "Maximum",
        "pass": good[0],
        "fail": bad[0],
        "pass_value": good[1],
        "fail_value": bad[1],
    }


def metrics(model: Record, years: list[int]) -> Record:
    """Match the workbook combined coverage window, sponsor cash raised and annual equity IRR."""
    section = slice(4 * (years[0] - 1), 4 * years[1])
    service = sum(model["tot_debt_service"][section])
    return dict(
        equity_irr=model["lev_irr"],
        equity=float(sum(model["common_eq_issued"])),
        dscr=float(sum(model["cfads"][section]) / service) if service > ACCOUNTING.dscr_min_debt_svc_m else None,
    )


def analyze(plan: Record) -> Record:
    """Keep the Base terms and credit years fixed. Reprice from the effective rate, including catalog pricing."""
    case = plan["cases"][0]
    inputs = case["inputs"]
    mode = inputs["operating_mode"]
    model = run_model(inputs)
    base = metrics(model, plan["years"])
    price, unit = {
        1: (model["eff_g1_commit_rate_hr"], "$/chip-hour"),
        2: (model["eff_g1_commit_rate_hr"], "$/chip-hour"),
        3: (model["blended_tok_price"], "$/1M tokens"),
        4: (inputs["propco_lease_kw_mo"], "$/kW-month"),
    }[mode]
    for k, v in (base | dict(price=price)).items():
        actual = case["metrics"][k]
        matched = (
            actual in (None, "N/A", "")
            if v is None
            else isinstance(actual, (int, float)) and isclose(v, actual, abs_tol=1e-6, rel_tol=0)
        )
        if not matched or case["differences"] or inputs["scenario_id"] != 1:
            return dict(status="Review Base differences in audit.md before using sensitivity results.", rows=[])
    targets = {"lender": inputs["propco_min_dscr_cov"]}
    targets.update(plan["request"].get("hurdles", {}))
    rows = []
    downside = get_scenario(3)

    def test(
        key: str,
        label: str,
        unit: str,
        start: float,
        shock: float,
        grid: list[float] | None = None,
        unsupported: str = "",
    ) -> None:
        """Share each complete rerun across the ranking and every applicable hurdle."""
        row: Record = dict(
            key=key, label=label, unit=unit, base=start, shock=shock, irr_pp=None, equity_delta=None, dscr_delta=None
        )
        rows.append(row)
        cache = {start: base}

        def project(x: float) -> Record:
            """Change one economic factor, retaining model clipping and automatic debt resizing."""
            if x not in cache:
                if key in ("utilization", "secondary_rate_retain"):
                    changed = run_model(inputs | {util_key if key == "utilization" else key: x / 100})
                else:
                    value = x
                    if key == "price_mult":
                        value = min(1.5, max(0.4, x / start))
                    elif key == "power_price_mult":
                        value = min(3, x / start)
                    changed = run_model(inputs, sensitivity=(key, value))
                cache[x] = metrics(changed, plan["years"])
            return cache[x]

        if unsupported:
            row.update(reason=unsupported, shock=None, base=None)
        else:
            stressed = project(shock)
            row["stressed"] = stressed
            for name, delta, scale in (
                ("equity_irr", "irr_pp", 100),
                ("equity", "equity_delta", 1),
                ("dscr", "dscr_delta", 1),
            ):
                if stressed[name] is not None and base[name] is not None:
                    row[delta] = float((stressed[name] - base[name]) * scale)
            if start == shock:
                row.update(reason="No change at model bound", irr_pp=None)
            elif row["irr_pp"] is None:
                row["reason"] = "IRR unavailable"
        if grid is None:
            return
        limits: Record = {}
        row.update(limits=limits)
        if unsupported or min(grid) == max(grid):
            for name in targets:
                limits[name] = dict(status="Unsupported")
            return
        points = sorted(set([*grid, start, shock]))
        row["samples"] = [dict(input=x, **project(x)) for x in points]
        for name, target in targets.items():
            metric = "equity_irr" if name == "equity_irr" else "dscr"

            def evaluate(x: float) -> float | None:
                """Treat unavailable returns and absent service as gaps."""
                value = project(x)[metric]
                return float(value) if value is not None and isfinite(value) else None

            limits[name] = boundary(
                {x: evaluate(x) for x in points}, target, None if key == "delay_quarters" else evaluate
            )

    power = inputs["grid_power_mwh"] * (1 - inputs["btm_gas_share"]) + inputs["btm_power_mwh"] * inputs["btm_gas_share"]
    util_key = "inference_fleet_util" if mode == 3 else "spot_base_util"
    cap = 90 if mode == 3 else 98
    raw = inputs[util_key] * 100
    test(
        "price_mult", "Selling price", unit, price, price * downside.price_mult, [price * i / 10 for i in range(4, 16)]
    )
    test(
        "power_price_mult",
        "Blended power",
        "$/MWh",
        power,
        power * downside.power_price_mult,
        [power * i / 4 for i in range(13)],
    )
    test("delay_quarters", "Energization delay", "quarters", 0, get_scenario(4).delay_quarters, list(range(9)))
    test(
        "utilization",
        "Inference utilization" if mode == 3 else "Spot utilization",
        "%",
        min(cap, raw),
        min(cap, max(0, raw + 100 * downside.spot_util_delta)),
        [*range(0, cap, 5), cap],
        "Unsupported for landlords" if mode == 4 else "",
    )
    test("capex_mult", "Build and hardware cost", "x", 1, downside.capex_mult)
    test("debt_spread_delta_bps", "Debt spread increase", "bps", 0, downside.debt_spread_delta_bps)
    retention = inputs["secondary_rate_retain"] * 100
    test(
        "secondary_rate_retain",
        "Post-contract rate retained",
        "%",
        min(95, max(20, retention)),
        min(95, max(20, retention + 100 * downside.post_contract_retain_delta)),
        unsupported="Unsupported outside rental" if mode > 2 else "",
    )
    rows.sort(key=lambda r: -abs(r["irr_pp"]) if r["irr_pp"] is not None else 1)
    return dict(status="Calculated", base=base, targets=targets, rows=rows)
