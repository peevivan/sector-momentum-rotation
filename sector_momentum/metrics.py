"""
metrics.py
----------
PerformanceMetrics turns a series of monthly returns into the metrics used to judge
a strategy:

    CAGR           compound annual growth rate
    Volatility     how much the monthly returns bounce around, scaled to a year
    Sharpe ratio   extra return over the risk-free rate, per unit of volatility
    Max drawdown   the biggest fall from a previous peak
    Hit rate       share of months with a positive return
"""

import numpy as np
import pandas as pd

from .backtest_result import BacktestResult


class PerformanceMetrics:
    """Calculate performance metrics from monthly returns."""

    def __init__(self, risk_free_rate: float = 0.04):
        # Yearly risk-free rate (0.04 = 4%). Only the Sharpe ratio uses it.
        self.risk_free_rate = risk_free_rate

    def comparison_table(self, results: dict[str, BacktestResult]) -> pd.DataFrame:
        """
        Return a table comparing several strategies, with one column per strategy.

        `results` maps each strategy's name to its BacktestResult.
        """
        rf_label = f"{self.risk_free_rate * 100:g}%"        # e.g. "4%"
        columns = {}
        for name, result in results.items():
            s = self.calculate(result.net)
            columns[name] = {
                "$100 became": s["final_value_of_100"],
                "CAGR (%)": s["cagr_pct"],
                "Volatility (%)": s["ann_vol_pct"],
                f"Sharpe (risk-free {rf_label})": s["sharpe"],
                "Max drawdown (%)": s["max_drawdown_pct"],
                "Months with a gain (%)": s["hit_rate_pct"],
                "Avg monthly turnover (%)": float(result.turnover.mean() * 100),
            }
        return pd.DataFrame(columns)

    def calculate(self, returns: pd.Series) -> dict:
        """Return the performance metrics of a series of monthly returns, as a dictionary."""
        returns = returns.dropna()
        n_months = len(returns)
        if n_months == 0:
            raise ValueError("Cannot calculate metrics for an empty return series.")

        years = n_months / 12

        # Value of 1 unit invested at the start. The leading 1.0 makes a loss in the
        # first month count as a drawdown.
        equity = np.concatenate([[1.0], (1 + returns).cumprod().to_numpy()])
        peak = np.maximum.accumulate(equity)        # highest value reached so far
        drawdown = equity / peak - 1                # fall from that peak (0 at a new high)

        std = returns.std(ddof=1)                   # sample standard deviation
        sqrt12 = np.sqrt(12)                        # volatility scales with the square root of time

        # Convert the yearly risk-free rate to a monthly rate by compounding.
        monthly_rf = (1 + self.risk_free_rate) ** (1 / 12) - 1

        # Annualised Sharpe ratio. It needs at least two months to have a standard deviation.
        if n_months < 2 or std == 0:
            sharpe = float("nan")
        else:
            sharpe = float((returns.mean() - monthly_rf) / std * sqrt12)

        return {
            "final_value_of_100": float(100 * equity[-1]),
            "cagr_pct": float((equity[-1] ** (1 / years) - 1) * 100),
            "ann_vol_pct": float(std * sqrt12 * 100),
            "sharpe": sharpe,
            "max_drawdown_pct": float(drawdown.min() * 100),
            "hit_rate_pct": float((returns > 0).mean() * 100),
        }
