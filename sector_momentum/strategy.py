"""
strategy.py
-----------
Portfolio strategies. A strategy decides, at the end of each month, what share of the
portfolio to hold in each ETF. It knows nothing about trading costs or performance;
the Backtester handles those.

    SectorMomentumStrategy   hold the sectors with the best recent returns
    BuyAndHoldStrategy       hold a single ETF (the benchmark) permanently
"""

from typing import Optional

import pandas as pd

from .config import BENCHMARK, SECTORS
from .price_history import PriceHistory


class SectorMomentumStrategy:
    """
    Hold the N sectors with the best return over the last T months, in equal weights.

    At every month-end the strategy:
        1. measures each ETF's return over the last T months (its momentum),
        2. ranks the ETFs from best to worst,
        3. selects the best N,
        4. gives each selected ETF a weight of 1/N.

    T is `lookback_months` and N is `top_n`. Setting N to the number of ETFs holds
    everything in equal weights, which serves as a no-rotation benchmark.
    """

    def __init__(self, lookback_months: int, top_n: int, tickers=SECTORS,
                 name: Optional[str] = None):
        self.tickers = list(tickers)
        if lookback_months < 1:
            raise ValueError("lookback_months must be at least 1.")
        if not 1 <= top_n <= len(self.tickers):
            raise ValueError(f"top_n must be between 1 and {len(self.tickers)}.")

        self.lookback_months = lookback_months
        self.top_n = top_n
        self.name = name or f"Top {top_n} of {len(self.tickers)} (T={lookback_months}m)"

    def momentum(self, history: PriceHistory) -> pd.DataFrame:
        """
        Return each ETF's price change over the last T months (0.20 means +20%).

        The table has one row per month-end and one column per ETF.
        """
        prices = history.monthly[self.tickers]
        # shift(T) pairs each month with the price T months earlier, so the first T
        # months have no value (NaN).
        return prices / prices.shift(self.lookback_months) - 1

    def ranks(self, momentum: pd.DataFrame) -> pd.DataFrame:
        """Rank the ETFs within each month, from 1 (best momentum) downwards."""
        # Ties are broken by column order. Ranks are therefore always unique, which
        # guarantees that exactly N ETFs are selected.
        return momentum.rank(axis=1, ascending=False, method="first")

    def select(self, momentum: pd.DataFrame, ranks: pd.DataFrame) -> pd.DataFrame:
        """Return 1.0 for the top N ETFs and 0.0 for the rest; NaN before momentum exists."""
        selected = (ranks <= self.top_n).astype(float)
        # A missing rank compares as False and would read as "not selected" (0.0).
        # Restoring NaN keeps months without a signal distinguishable.
        return selected.where(momentum.notna())

    def weights(self, selected: pd.DataFrame) -> pd.DataFrame:
        """Scale each row to sum to 1, so the N selected ETFs each receive 1/N."""
        return selected.div(selected.sum(axis=1), axis=0)

    def target_weights(self, history: PriceHistory) -> pd.DataFrame:
        """
        Return the weight the strategy wants in each ETF at each month-end.

        A row uses prices up to that month-end only. The Backtester applies it from
        the following month.
        """
        momentum = self.momentum(history)
        ranks = self.ranks(momentum)
        selected = self.select(momentum, ranks)
        return self.weights(selected)

    def ranks_used_for_holdings(self, history: PriceHistory,
                                months: pd.DatetimeIndex) -> pd.DataFrame:
        """
        Return the rankings that determined the holdings of the given months.

        A ranking measured at the end of one month sets the holdings of the next, so
        the table is shifted by one month, just as the Backtester does with the weights.
        This keeps a rankings chart aligned with a holdings chart.
        """
        ranks = self.ranks(self.momentum(history))
        return ranks.shift(1).loc[months]


class BuyAndHoldStrategy:
    """Hold 100% of the portfolio in a single ETF at all times (a benchmark)."""

    def __init__(self, ticker: str = BENCHMARK, name: Optional[str] = None):
        self.ticker = ticker
        self.name = name or f"{ticker} buy & hold"

    def target_weights(self, history: PriceHistory) -> pd.DataFrame:
        """Return a weight of 1.0 in the ETF for every month in which it has a price."""
        prices = history.monthly[[self.ticker]]
        return prices.notna().astype(float).where(prices.notna())
