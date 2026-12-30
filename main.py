"""
main.py
-------
Entry point of the project. It contains no logic of its own: it builds the objects,
connects them, and reports the results.

    YahooLoader                 downloads the prices                  (data_loader.py)
    SectorMomentumStrategy,
    BuyAndHoldStrategy          decide the portfolio weights          (strategy.py)
    Backtester                  simulates the strategies with costs   (backtester.py)
    PerformanceMetrics          builds the results table              (metrics.py)
    SensitivityGrid             tests robustness to the settings      (sensitivity_grid.py)
    ResultPlotter               draws the charts                      (plotter.py)

All settings (lookback, number of sectors held, trading costs, risk-free rate, ...)
are in sector_momentum/config.py. To change them, edit that file and run again.
"""

import os

import matplotlib.pyplot as plt

from sector_momentum import config
from sector_momentum.backtester import Backtester
from sector_momentum.data_loader import YahooLoader
from sector_momentum.metrics import PerformanceMetrics
from sector_momentum.plotter import ResultPlotter
from sector_momentum.sensitivity_grid import SensitivityGrid
from sector_momentum.strategy import BuyAndHoldStrategy, SectorMomentumStrategy


def main():
    # 1. Data: download the prices and save a copy in config.SAVED_PRICES_PATH.
    loader = YahooLoader(config.ALL_TICKERS, config.DATA_START, config.DATA_END,
                         config.SAVED_PRICES_PATH)
    history = loader.load()
    print(history.describe())

    # 2. Strategies: the one under study, followed by the benchmarks.
    n_sectors = len(config.SECTORS)
    main_strategy = SectorMomentumStrategy(config.LOOKBACK_MONTHS, config.TOP_N,
                                           name=f"Top {config.TOP_N} of {n_sectors}")
    strategies = {
        main_strategy.name: main_strategy,
        f"Top 1 of {n_sectors}": SectorMomentumStrategy(config.LOOKBACK_MONTHS, 1,
                                                        name=f"Top 1 of {n_sectors}"),
        # Holding every sector in equal weights means no rotation at all.
        f"Equal-weight {n_sectors}": SectorMomentumStrategy(config.LOOKBACK_MONTHS, n_sectors,
                                                            name=f"Equal-weight {n_sectors}"),
        # Buy the benchmark ETF and never trade again.
        config.BENCHMARK: BuyAndHoldStrategy(config.BENCHMARK, name=config.BENCHMARK),
    }

    # 3. Backtests: every strategy, benchmark included, runs through the same backtester
    #    (same start month and same trading costs), so the results are comparable.
    backtester = Backtester(config.COST_BPS, config.FIRST_RETURN_MONTH)
    results = {name: backtester.run(history, strategy) for name, strategy in strategies.items()}
    main_result = results[main_strategy.name]

    # 4. Results table.
    metrics = PerformanceMetrics(config.RISK_FREE_RATE)
    months = main_result.months
    print(f"\nSetup: T = {config.LOOKBACK_MONTHS} months, top {config.TOP_N}, "
          f"costs {config.COST_BPS:g} bps, sample {months[0].date()} to {months[-1].date()} "
          f"({len(months)} months)\n")
    print(metrics.comparison_table(results).round(2).to_string())

    # 5. Charts.
    plotter = ResultPlotter()
    grid = SensitivityGrid(backtester, metrics).run(history)

    # The ranking behind each month's holdings, shifted by one month (as the backtester
    # delays the weights) so that the rankings chart lines up with the holdings chart.
    ranks = main_strategy.ranks_used_for_holdings(history, months)

    figures = {
        "equity_curves": plotter.equity_curves(results),
        "drawdowns": plotter.drawdowns(results),
        "holdings": plotter.holdings_heatmap(main_result),
        "rankings": plotter.ranking_heatmap(
            ranks, config.TOP_N,
            f"Sector rankings over time (T = {config.LOOKBACK_MONTHS} months)"),
        "sensitivity_sharpe": plotter.sensitivity_heatmap(
            grid, f"Sharpe ratio by setting (risk-free {config.RISK_FREE_RATE:.0%})"),
    }

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    for name, figure in figures.items():
        figure.savefig(os.path.join(config.OUTPUT_DIR, f"{name}.png"), dpi=150, bbox_inches="tight")
    print(f"\nCharts saved in the '{config.OUTPUT_DIR}' folder.")

    plt.show()      # open the charts in windows; the program ends when they are closed


if __name__ == "__main__":
    main()
