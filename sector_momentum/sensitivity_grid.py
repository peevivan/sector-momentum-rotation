"""
sensitivity_grid.py
-------------------
Robustness check. SensitivityGrid re-runs the strategy for several lookbacks T and
portfolio sizes N over the same months and records the Sharpe ratio of each
combination, so that the result can be drawn as a heatmap
(see ResultPlotter.sensitivity_heatmap).

If neighbouring cells look similar, the result does not depend on one particular
setting. If one cell stands out from poor neighbours, it is probably luck.
"""

from typing import Sequence

import pandas as pd

from .backtester import Backtester
from .metrics import PerformanceMetrics
from .price_history import PriceHistory
from .strategy import SectorMomentumStrategy


class SensitivityGrid:
    """Compute the Sharpe ratio of the sector momentum strategy across a grid of settings."""

    def __init__(self, backtester: Backtester, metrics: PerformanceMetrics,
                 lookbacks: Sequence[int] = (3, 6, 9, 12),
                 top_ns: Sequence[int] = (1, 2, 3, 4)):
        """
        `lookbacks` are the lookback windows T (in months) and `top_ns` the numbers
        of ETFs held N. Every combination is tested.
        """
        self.backtester = backtester
        self.metrics = metrics
        self.lookbacks = list(lookbacks)
        self.top_ns = list(top_ns)

    def run(self, history: PriceHistory) -> pd.DataFrame:
        """Return a table of Sharpe ratios, with lookbacks T as rows and N as columns."""
        sharpe = pd.DataFrame(index=self.lookbacks, columns=self.top_ns, dtype=float)
        sharpe.index.name = "Lookback T (months)"
        sharpe.columns.name = "ETFs held (N)"

        for lookback in self.lookbacks:
            for top_n in self.top_ns:
                strategy = SectorMomentumStrategy(lookback_months=lookback, top_n=top_n)
                result = self.backtester.run(history, strategy)
                stats = self.metrics.calculate(result.net)
                sharpe.loc[lookback, top_n] = stats["sharpe"]
        return sharpe
