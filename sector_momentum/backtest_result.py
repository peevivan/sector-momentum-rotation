"""
backtest_result.py
------------------
simply defines and shows what each backtest produced. 


vocab used below (taken from the internet):
    signal_weights  what the strategy wanted at each month-end 
    held_weights    what we actually held during each month (= signal_weights delayed by one month)
    gross / net     portfolio return of each month before / after trading costs
    turnover        fraction of the portfolio traded at the start of each month
"""

import pandas as pd


class BacktestResult:
    """Output of one backtest."""

    def __init__(self, strategy_name, signal_weights, held_weights, asset_returns,
                 gross, net, turnover, cost_bps):
        self.strategy_name = strategy_name
        self.signal_weights = signal_weights
        self.held_weights = held_weights
        self.asset_returns = asset_returns
        self.gross = gross
        self.net = net
        self.turnover = turnover
        self.cost_bps = cost_bps

    @property
    def months(self) -> pd.DatetimeIndex:
        """Defines the months in which we have stock."""
        return self.net.index

    def equity_curve(self, start_value: float = 100.0) -> pd.Series:
        """ shows what our starting value would have grown to each month after costs."""
        # (1 + r).cumprod() multiplies the monthly growth factors together.
        return start_value * (1 + self.net).cumprod()

    def drawdown(self, start_value: float = 100.0) -> pd.Series:
        """
       shows how far below the most recent peak the portfolio is. it does this each month. 0.25 = 0.25% for example. starting value counts as the first peak.
        """
        equity = self.equity_curve(start_value)
        peak = equity.cummax().clip(lower=start_value)
        return equity / peak - 1
