"""
plotter.py
----------
Charts for the backtest results. Each method of ResultPlotter returns a matplotlib
Figure and leaves it to the caller to save or show it. matplotlib draws the figures;
seaborn provides the heatmaps and the visual theme.
"""

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.figure import Figure

from .backtest_result import BacktestResult
from .config import BENCHMARK


class ResultPlotter:
    """Draw the project's charts in a common style."""

    def __init__(self, benchmark: str = BENCHMARK):
        sns.set_theme(style="whitegrid")
        self.benchmark = benchmark      # the strategy drawn as a dashed line

    def equity_curves(self, results: dict[str, BacktestResult], log_scale: bool = True) -> Figure:
        """
        Plot what 100 would have grown to after costs, one line per strategy.

        `results` maps each strategy's name to its BacktestResult.
        """
        fig, ax = plt.subplots(figsize=(10, 5))
        for name, result in results.items():
            ax.plot(result.equity_curve(), label=name, linestyle=self._line_style(name),
                    linewidth=2)
        if log_scale:
            # On a log axis equal vertical distances are equal percentage changes, so
            # early growth is as visible as later growth.
            ax.set_yscale("log")
        ax.set_title("Growth of 100 (after costs)")
        ax.set_ylabel("Portfolio value")
        ax.legend(frameon=False)
        fig.tight_layout()
        return fig

    def drawdowns(self, results: dict[str, BacktestResult]) -> Figure:
        """Plot how far each strategy sits below its previous peak, in percent."""
        fig, ax = plt.subplots(figsize=(10, 4))
        for name, result in results.items():
            ax.plot(result.drawdown() * 100, label=name, linestyle=self._line_style(name),
                    linewidth=1.8)
        ax.set_title("Drawdown from previous peak")
        ax.set_ylabel("%")
        ax.legend(frameon=False)
        fig.tight_layout()
        return fig

    def holdings_heatmap(self, result: BacktestResult) -> Figure:
        """
        Draw the weights held in each month, with months across and ETFs down.

        A dark cell means the ETF was held that month, so rotation shows up as blocks
        of colour appearing and disappearing.
        """
        data = result.held_weights.T            # transpose: months across, ETFs down
        fig, ax = plt.subplots(figsize=(12, 4.5))
        sns.heatmap(data, cmap="Blues", vmin=0, vmax=1, cbar_kws={"label": "Portfolio weight"},
                    xticklabels=False, ax=ax)
        self._label_years(ax, list(data.columns))
        ax.set_title(f"Holdings over time: {result.strategy_name}")
        ax.set_xlabel("")
        fig.tight_layout()
        return fig

    def ranking_heatmap(self, ranks: pd.DataFrame, top_n: int,
                        title: str = "Sector rankings over time") -> Figure:
        """
        Draw each ETF's rank in each month (1 = best), laid out like the holdings heatmap.

        `ranks` should come from SectorMomentumStrategy.ranks_used_for_holdings, so that
        each column matches the holdings of the same month. `top_n` is the number of
        ETFs held, and is shown on the colour bar.
        """
        data = ranks.T
        n_etfs = data.shape[0]
        fig, ax = plt.subplots(figsize=(12, 4.5))
        # Blues_r is the Blues colour map reversed, so that rank 1 gets the darkest blue.
        sns.heatmap(data, cmap="Blues_r", vmin=1, vmax=n_etfs,
                    cbar_kws={"label": f"Rank (1 = best, ranks 1 to {top_n} are held)"},
                    xticklabels=False, ax=ax)
        self._label_years(ax, list(data.columns))
        ax.set_title(title)
        ax.set_xlabel("")
        fig.tight_layout()
        return fig

    def sensitivity_heatmap(self, table: pd.DataFrame,
                            title: str = "Sharpe ratio by setting") -> Figure:
        """
        Draw the Sharpe ratio for each lookback T (rows) and number of ETFs held N (columns).

        `table` is the result of SensitivityGrid.run.
        """
        fig, ax = plt.subplots(figsize=(6, 4.5))
        sns.heatmap(table.astype(float), annot=True, fmt=".2f", cmap="Blues", ax=ax)
        ax.set_title(title)
        fig.tight_layout()
        return fig

    def _line_style(self, name: str) -> str:
        """Return a dashed line for the benchmark and a solid line for everything else."""
        return "--" if name == self.benchmark else "-"

    def _label_years(self, ax, dates: list) -> None:
        """Label the x-axis of a heatmap with every second January instead of every month."""
        positions = [i for i, d in enumerate(dates) if d.month == 1 and d.year % 2 == 0]
        ax.set_xticks([p + 0.5 for p in positions])     # +0.5 centres each label on its column
        ax.set_xticklabels([dates[p].year for p in positions], rotation=0)
