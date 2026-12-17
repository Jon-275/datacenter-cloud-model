"""Portable workbook IRR certificates, root checks and bounded bisection."""

from openpyxl.worksheet.worksheet import Worksheet
from xl_styles import q_col
from irr_policy import (
    BISECTION_STEPS,
    CERTIFICATE_STEPS,
    COEFFICIENT_TOL,
    MAX_PERIOD_FACTOR,
    MIN_PERIOD_FACTOR,
    RESIDUAL_TOL,
    coefficient_weights,
)


def write_irr_solver(ws: Worksheet, start: int, cash_row: int) -> tuple[str, str]:
    """Build bounded periodic IRR verification using only portable scalar formulas."""
    size = 40
    cash = [f"{q_col(i + 1)}{cash_row}" for i in range(size)]
    abs_row = start + 1
    magnitudes = [f"{q_col(i + 1)}{abs_row}" for i in range(size)]
    flows = f"{cash[0]}:{cash[-1]}"
    abs_flows = f"{magnitudes[0]}:{magnitudes[-1]}"
    meta = start + 6
    raw, at_zero, positive, negative, root_count, reverse, seed, retry, checked, fallback, bracket, resolved, status = (
        f"${col}${meta}" for col in "BCDEFGHIJKLMN"
    )

    global_tolerance = f"$P${meta}"
    ws[global_tolerance] = f"=MAX({abs_flows})*{COEFFICIENT_TOL}*(1+{COEFFICIENT_TOL})"

    fast_left, fast_try, fast_cut, fast_unique = (f"${col}${meta}" for col in "RSTU")
    ws[fast_left] = f"=IF({raw}>1,NPV(1/{MIN_PERIOD_FACTOR}-1,{flows}),0)"
    at_zero_margin = f"{COEFFICIENT_TOL}*SUM({abs_flows})"
    ws[fast_try] = (
        f"=AND(ABS({at_zero})>{at_zero_margin},OR(AND({fast_left}<0,{at_zero}>0),AND({fast_left}>0,{at_zero}<0)))"
    )

    # Locate a deterministic left anchor. This bracket is only a candidate
    # location, so it can be used before uniqueness has been certified.
    for offset in range(CERTIFICATE_STEPS):
        row = start + 7 + offset
        lower, upper = (str(MIN_PERIOD_FACTOR), "1") if offset == 0 else (f"J{row - 1}", f"K{row - 1}")
        mid, residual = f"H{row}", f"I{row}"
        ws[mid] = f"=IF({fast_try},({lower}+{upper})/2,1)"
        ws[residual] = f"=IF({fast_try},NPV(1/{mid}-1,{flows}),0)"
        same_sign = f"AND({residual}<>0,({residual}>0)=({fast_left}>0))"
        ws[f"J{row}"] = f"=IF({fast_try},IF({same_sign},{mid},{lower}),0)"
        ws[f"K{row}"] = f"=IF({fast_try},IF({same_sign},{upper},{mid}),0)"
    ws[fast_cut] = f"=J{row}"

    # Scaled synthetic division. Each nonzero quotient coefficient must have
    # the sign at x=1, and the anchor residual must have the opposite sign.
    quotient_row, scale_row, violation_row = start + 8, start + 9, start + 10
    for i in range(size - 2, -1, -1):
        here, following = q_col(i + 1), q_col(i + 2)
        quotient, scale = f"{here}{quotient_row}", f"{here}{scale_row}"
        next_q = f"{following}{quotient_row}" if i < size - 2 else "0"
        next_scale = f"{following}{scale_row}" if i < size - 2 else "0"
        ws[quotient] = f"=IF({fast_try},{cash[i + 1]}+{fast_cut}*{next_q},0)"
        ws[scale] = f"=IF({fast_try},{magnitudes[i + 1]}+{fast_cut}*{next_scale},0)"
        good = f"IF({at_zero}>0,{quotient}>{COEFFICIENT_TOL}*{scale},{quotient}<-{COEFFICIENT_TOL}*{scale})"
        ws[f"{here}{violation_row}"] = f"=IF(OR({scale}=0,{good}),0,1)"
    anchor = f"({cash[0]}+{fast_cut}*{q_col(1)}{quotient_row})"
    anchor_tolerance = f"{COEFFICIENT_TOL}*({magnitudes[0]}+{fast_cut}*{q_col(1)}{scale_row})"
    good_anchor = f"IF({at_zero}>0,{anchor}<-{anchor_tolerance},{anchor}>{anchor_tolerance})"
    ws[fast_unique] = (
        f"=AND({fast_try},{good_anchor},SUM({q_col(1)}{violation_row}:{q_col(size - 1)}{violation_row})=0)"
    )

    def advance(value: str, prior: str) -> str:
        """Encode both the prior nonzero sign and accumulated changes in one cell."""
        return (
            f"IF({value}=0,{prior},IF({value}>0,MAX(1,ABS({prior})+IF({prior}<0,1,0)),"
            f"-MAX(1,ABS({prior})+IF({prior}>0,1,0))))"
        )

    def weighted_sum(refs: list[str], weights: list[tuple[int, float]]) -> str:
        """Build a scalar weighted sum without Excel-specific array evaluation."""
        return "+".join(f"{refs[i]}*{weight:.17g}" for i, weight in weights)

    for i in range(size):
        column = 15 + i
        previous = q_col(i) if i else ""
        ws.cell(start, column, "=" + advance(cash[i], f"{previous}{start}" if i else "0"))
        ws.cell(abs_row, column, f"=ABS({cash[i]})")
        for side, coef_row, state_row, boundary in (
            ("positive", start + 2, start + 4, size - 1),
            ("negative", start + 3, start + 5, 0),
        ):
            weights = coefficient_weights(size, i, side)
            coefficient = f"{q_col(i + 1)}{coef_row}"
            value = weighted_sum(cash, weights)
            scale = weighted_sum(magnitudes, weights)
            skip = f"OR({raw}<2,{fast_unique},{at_zero}=0)" if i == boundary else f"OR({raw}<2,{fast_unique})"
            ws.cell(coef_row, column, f"=IF({skip},0,{value})")
            prior = f"{previous}{state_row}" if i else "0"
            # The normalized positive weights sum to one. Use their maximum-flow bound
            # before evaluating the exact local tolerance, with a pad for weight rounding.
            magnitude = f"ABS({coefficient})"
            uncertain = f"IF({magnitude}<{global_tolerance},{magnitude}<({scale})*{COEFFICIENT_TOL},FALSE)"
            ws.cell(
                state_row,
                column,
                f"=IF({skip},{prior},IF({prior}=99,99,IF({uncertain},99,{advance(coefficient, prior)})))",
            )

    last_sign = f"{q_col(size)}{start}"
    ws[raw] = f"=MAX(0,ABS({last_sign})-1)"
    ws[at_zero] = f"=SUM({flows})"
    for cell, count_row in ((positive, start + 4), (negative, start + 5)):
        final = f"{q_col(size)}{count_row}"
        ws[cell] = f"=IF({final}=99,99,MAX(0,ABS({final})-1))"

    degree = [(i, float(i)) for i in range(1, size)]
    derivative = weighted_sum(cash, degree)
    slope_scale = weighted_sum(magnitudes, degree)
    ws[root_count] = (
        f"=IF({raw}<2,{raw},IF({fast_unique},1,IF(OR({positive}>1,{negative}>1),99,"
        f"IF({at_zero}<>0,{positive}+{negative},"
        f"IF(ABS({derivative})>({slope_scale})*{COEFFICIENT_TOL},{positive}+{negative}+1,99)))))"
    )
    ws[reverse] = f"=IF({raw}=1,OR(AND({at_zero}<0,{last_sign}>0),AND({at_zero}>0,{last_sign}<0)),{negative}=1)"

    limit_residual, bounded = (f"${col}${meta}" for col in ("A", "O"))

    oriented_row = start + 7
    oriented = [f"{q_col(i + 1)}{oriented_row}" for i in range(size)]
    for i, target in enumerate(oriented):
        ws[target] = f"=IF({fallback},IF({reverse},{cash[size - 1 - i]},{cash[i]}),0)"

    def polynomial_at(factor: str) -> str:
        """Use the same bounded-power expression in either orientation."""
        return "+".join(f"{cell}*{factor}^{j}" for j, cell in enumerate(oriented))

    def valid(rate: str) -> str:
        """Check that a numeric engine claim actually zeros the 40 cash flows."""
        return (
            f"IFERROR(IF(ISNUMBER({rate}),IF(AND(1+{rate}>={MIN_PERIOD_FACTOR},1+{rate}<={MAX_PERIOD_FACTOR}),"
            f"ABS(NPV({rate},{flows}))<=NPV({rate},{abs_flows})*{RESIDUAL_TOL},FALSE),FALSE),FALSE)"
        )

    attempt = f"AND({root_count}=1,{at_zero}<>0)"
    accepted_seed = f"$Q${meta}"
    ws[seed] = f'=IF({attempt},IFERROR(IRR({flows}),""),"")'
    ws[accepted_seed] = f'=IF({valid(seed)},{seed},"")'
    ws[retry] = f'=IF(AND({attempt},NOT(ISNUMBER({accepted_seed}))),IFERROR(IRR({flows},-0.05),""),"")'
    ws[checked] = f'=IF(ISNUMBER({accepted_seed}),{accepted_seed},IF({valid(retry)},{retry},""))'
    ws[fallback] = f"=AND({attempt},NOT(ISNUMBER({checked})))"
    ws[limit_residual] = f"=IF({fallback},{polynomial_at(str(MIN_PERIOD_FACTOR))},0)"
    ws[bounded] = f"=AND({fallback},OR({limit_residual}=0,({limit_residual}>0)<>({at_zero}>0)))"

    for i in range(BISECTION_STEPS):
        row = start + 7 + i
        lower, upper = (str(MIN_PERIOD_FACTOR), "1") if i == 0 else (f"F{row - 1}", f"G{row - 1}")
        midpoint = f"D{row}"
        residual = f"E{row}"
        ws[midpoint] = f"=IF({bounded},({lower}+{upper})/2,0)"
        ws[residual] = f"=IF({bounded},{polynomial_at(midpoint)},0)"
        upper_side = f"OR({residual}=0,({residual}>0)=({at_zero}>0))"
        ws[f"F{row}"] = f"=IF({bounded},IF({upper_side},{lower},{midpoint}),0)"
        ws[f"G{row}"] = f"=IF({bounded},IF({upper_side},{midpoint},{upper}),0)"
    mid = f"((F{row}+G{row})/2)"
    ws[bracket] = f'=IF({bounded},IF({reverse},{mid}-1,1/{mid}-1),"")'
    ws[resolved] = (
        f'=IF({root_count}<>1,"",IF({at_zero}=0,0,IF(ISNUMBER({checked}),{checked},IF({valid(bracket)},{bracket},""))))'
    )
    ws[status] = (
        f'=IF({root_count}=0,IF(SUM({abs_flows})=0,"No cash flows","No IRR root"),IF({root_count}=99,"IRR roots unresolved",'
        f'IF({root_count}>1,"Multiple IRR roots",IF(ISNUMBER({resolved}),"Verified",'
        f'IF(NOT({bounded}),"IRR outside supported range","IRR solver unresolved")))))'
    )
    for row in range(start, start + 7 + BISECTION_STEPS):
        ws.row_dimensions[row].hidden = True
    return f'=IF(ISNUMBER({resolved}),(1+{resolved})^4-1,"N/A")', status
