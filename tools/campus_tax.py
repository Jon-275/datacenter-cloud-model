"""Fiscal cash settlements and the sponsor book-to-cash tax bridge."""

from dataclasses import dataclass

import numpy as np
from contracts import ACCOUNTING


def annual_cash_tax_schedule(taxable_earnings: np.ndarray, tax_rate: float) -> tuple[np.ndarray, np.ndarray]:
    """Roll post-2017 losses at year-end and true up provisional cash payments in Q4."""
    if len(taxable_earnings) % 4:
        raise ValueError("The tax schedule requires complete four-quarter fiscal years")
    loss_carryforward = np.zeros(len(taxable_earnings))
    cash_taxes = np.zeros(len(taxable_earnings))
    opening_nol = 0.0
    for first in range(0, len(taxable_earnings), 4):
        year_to_date = 0.0
        installments = 0.0
        for q in range(first, first + 4):
            year_to_date += float(taxable_earnings[q])
            taxable_profit = max(0.0, year_to_date)
            used_nol = min(opening_nol, ACCOUNTING.irc172_nol_offset_cap * taxable_profit)
            payment = (taxable_profit - used_nol) * tax_rate - installments
            if q == first + 3:
                opening_nol += max(0.0, -year_to_date) - used_nol
            else:
                payment = max(0.0, payment)
            cash_taxes[q] = payment
            installments += payment
            loss_carryforward[q] = opening_nol
    return loss_carryforward, cash_taxes


@dataclass(frozen=True)
class TaxSchedule:
    """Current payments, tax expense and ending carryforwards in $M."""

    payments: np.ndarray
    nol: np.ndarray
    expense: np.ndarray
    deferred_expense: np.ndarray
    deferred_balance: np.ndarray


def tax_schedule(ebt: np.ndarray, tax_ebt: np.ndarray, rate: float) -> TaxSchedule:
    """Keep cash NOL eligibility separate from the book liability floor."""

    def z() -> np.ndarray:
        """Allocate one period per earnings observation."""
        return np.zeros(len(ebt))

    # Book vs. Cash Taxes with NOL Carryforward & Deferred Tax Liability
    book_nol_beg, book_nol_end = z(), z()
    book_tax_prov, def_tax_exp = z(), z()
    dtl_beg, dtl_end = z(), z()

    tax_nol_end, cash_tax_paid = annual_cash_tax_schedule(tax_ebt, rate)
    for q in range(len(ebt)):
        book_nol_beg[q] = book_nol_end[q - 1] if q > 0 else 0.0
        dtl_beg[q] = dtl_end[q - 1] if q > 0 else 0.0

        if ebt[q] < 0:
            book_nol_end[q] = book_nol_beg[q] - ebt[q]
            book_taxable = 0.0
        else:
            used_b = min(book_nol_beg[q], ebt[q])
            book_nol_end[q] = book_nol_beg[q] - used_b
            book_taxable = ebt[q] - used_b
        book_tax_prov[q] = book_taxable * rate

        raw_dtl_delta = book_tax_prov[q] - cash_tax_paid[q]
        if dtl_beg[q] + raw_dtl_delta < 0:
            def_tax_exp[q] = -dtl_beg[q]
            book_tax_prov[q] = cash_tax_paid[q] + def_tax_exp[q]
        else:
            def_tax_exp[q] = raw_dtl_delta
        dtl_end[q] = dtl_beg[q] + def_tax_exp[q]

    return TaxSchedule(cash_tax_paid, tax_nol_end, book_tax_prov, def_tax_exp, dtl_end)
