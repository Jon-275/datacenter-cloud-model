Focus review on financial model integrity, accounting identities, and physical-to-financial constraints:

1. **Three-Statement & Balance Sheet Conservation:** Verify every revenue, D&A, deferred revenue (prepayment), vendor deposit, CapEx AP, ASC 842 lease, deferred tax, debt, preferred, and equity movement preserves `Assets = Liabilities + Equity` across all quarters and operating modes.
2. **Excel Formula Compatibility & Non-Circularity:** Reject circular cell references, dynamic-array-only syntax that breaks legacy Excel without CSE, unguarded divisions that can emit `#DIV/0!`, or hardcoded literals inside calculated schedule cells.
3. **Engineering-to-Finance Consistency:** Check that rack power (kW), PUE, cooling tier limits, CDU counts, slab weight limits, and token throughput formulas remain dimensionally consistent (`MW`, `MWh`, `$/GPU-hr`, `$/1M tokens`).
