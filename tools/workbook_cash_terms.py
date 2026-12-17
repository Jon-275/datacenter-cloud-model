"""Invoice timing and cash available for distribution, expressed as workbook formulas."""

from collections.abc import Mapping
from openpyxl.worksheet.worksheet import Worksheet

from contracts import PHYSICS, WorkbookRegistry
from xl_styles import FMT_CURR_M, q_col, write_ts_row


def outstanding_formula(quarter: int, source: str, row: int, weights: int) -> str:
    """Multiply each outstanding invoice by the unpaid share for its age."""
    invoices = f"{source}!{q_col(1)}{row}:{q_col(quarter)}{row}"
    unpaid = f"{q_col(PHYSICS.n_quarters - quarter + 1)}{weights}:{q_col(PHYSICS.n_quarters)}{weights}"
    return f"=SUMPRODUCT({invoices},{unpaid})"


def write_invoice_balance(
    ws: Worksheet,
    reg: WorkbookRegistry | None,
    *,
    key: str,
    label: str,
    note: str,
    balance_row: int,
    weights_row: int,
    source: str,
    invoices_row: int,
    days: str,
) -> None:
    """Age uniformly invoiced costs or billings using the account's stated credit terms."""
    # Reverse the age axis so the rightmost weight applies to current-quarter billings.
    for remaining in range(PHYSICS.n_quarters):
        col = q_col(PHYSICS.n_quarters - remaining)
        ws[f"{col}{weights_row}"] = f"=MAX(0,MIN(1,{days}/{PHYSICS.days_per_quarter:g}-{remaining}))"
    ws.row_dimensions[weights_row].hidden = True
    if reg is not None:
        reg.register_ts_row("fin", key + "_weights", ws.title, weights_row)

    write_ts_row(
        ws,
        balance_row,
        label,
        "$M",
        note,
        lambda q, cl, pl: outstanding_formula(q, source, invoices_row, weights_row),
        FMT_CURR_M,
        "end",
        reg=reg,
        ns="fin",
        key=key,
    )


def distribution_formula(a: Mapping[str, str], cash: str, quarter: str, horizon: str) -> str:
    """Keep both the sweep threshold and the operating minimum before distributing."""
    retained = f"MAX({a['min_cash_buffer_m']},{a['cash_sweep_threshold_m']})"
    return f"=IF(AND({quarter}<>{horizon},{quarter}>{a['last_active_rfs_q']}+2),MAX(0,{cash}-{retained})*{a['common_dist_sweep_pct']},0)"
