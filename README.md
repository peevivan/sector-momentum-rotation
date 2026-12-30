# Sector Momentum Rotation

A Python backtest of a sector-rotation strategy. Every month it ranks the nine original SPDR sector ETFs by their recent return, holds the best performers, and measures whether this rotation beats simply holding all the sectors, or the S&P 500, after trading costs.

Built as a team project for the KCap Academy (supported by King's Capital, a project of King's Business Club at King's College London). The strategy follows Section 4.1 of Kakushadze & Serur, *151 Trading Strategies* (2018), and the [quantstr.at walkthrough](https://quantstr.at/quant-strategies/sector-momentum-rotation/).

**Research question:** do recent winning sectors continue to outperform?

## Result

Setup: 6-month lookback, top 3 sectors in equal weights, monthly rebalancing, 10 bps trading costs, January 2000 to October 2026 (322 months), 4% risk-free rate.

| | Top 3 sectors | Top 1 sector | Equal-weight (all 9) | SPY |
|---|---|---|---|---|
| $100 became | 695.52 | 685.44 | 989.17 | 822.31 |
| CAGR | 7.50% | 7.44% | 8.92% | 8.17% |
| Volatility | 14.55% | 19.24% | 14.71% | 15.11% |
| Sharpe ratio | 0.30 | 0.27 | 0.39 | 0.34 |
| Max drawdown | -44.80% | -48.37% | -49.16% | -50.78% |
| Avg. monthly turnover | 59.21% | 85.40% | 2.85% | 0.31% |

In this sample, rotating into the previous half-year's best three sectors did not beat holding all nine sectors equally, or buying SPY, on return or Sharpe ratio. It did reduce the worst drawdown, but it required trading about 59% of the portfolio every month. The result is not specific to one setting: with a 0% risk-free rate, only two of the sixteen lookback and portfolio-size combinations tested (9 and 12 months, holding 4 sectors) beat the equal-weight Sharpe ratio.

![Growth of 100 after costs](docs/images/equity_curves.png)

| Which sectors were held | How the sectors ranked |
|---|---|
| ![Holdings over time](docs/images/holdings.png) | ![Sector rankings over time](docs/images/rankings.png) |

Each column of the rankings chart is the ranking that decided that month's holdings (measured at the previous month-end), so it lines up with the holdings chart: the three darkest cells in a column are the sectors held.

## Validation

With `LOOKBACK_MONTHS = 12` and `RISK_FREE_RATE = 0.0` in `config.py`, the top-3 results reproduce the table published in the quantstr.at walkthrough: $100 becomes $937, CAGR 8.69%, volatility 14.75%, Sharpe ratio 0.64, maximum drawdown -39.2%, turnover 46%. Here SPY pays the same one-off 10 bps purchase cost as every other strategy, so its column differs from the walkthrough's by about 0.1%.

## How it works

1. **Momentum.** At each month-end, `R(t) = P(t) / P(t-T) - 1`, using dividend-adjusted month-end prices and a lookback of `T` months.
2. **Selection.** Rank the sectors by momentum and hold the best `N` in equal weights (`1/N` each).
3. **One-month delay.** Weights chosen at the end of month `t` are held during month `t+1`, so no decision uses information from the month it is applied to.
4. **Costs.** Between months the weights drift with prices. Turnover is the sum of `|new weight - drifted weight|`, and each unit of turnover costs `COST_BPS` basis points. The first month buys the whole portfolio.
5. **Metrics.** CAGR; annualised volatility (monthly standard deviation × √12); Sharpe ratio (average monthly return above the monthly risk-free rate, divided by the monthly standard deviation, × √12); maximum drawdown; share of months with a gain.

The benchmarks run through exactly the same backtester: all nine sectors in equal weights (no rotation), and SPY bought and held.

## Getting started

Requires an internet connection (prices are downloaded from Yahoo Finance). Developed with Python 3.15; also run successfully on Python 3.12.

```bash
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python3 -m pip install -r requirements.txt
python3 main.py
```

`main.py` downloads the prices, saves a copy to `data/prices_daily.csv`, prints the results table, saves the charts to `output/` and opens them in windows (close them to end the program).

## Configuration

All settings are in `sector_momentum/config.py`.

| Setting | Default | Meaning |
|---|---|---|
| `LOOKBACK_MONTHS` | 6 | Lookback `T` used to measure momentum |
| `TOP_N` | 3 | Number of sectors held (`N`) |
| `COST_BPS` | 10 | Trading cost per unit of turnover, in basis points |
| `RISK_FREE_RATE` | 0.04 | Yearly risk-free rate, used only for the Sharpe ratio |
| `DATA_START`, `DATA_END` | 1998-12-01, 2026-11-01 | Download window (the end date is exclusive) |
| `FIRST_RETURN_MONTH` | 2000-01-31 | First month with a return, the same for every strategy |
| `SECTORS`, `BENCHMARK` | nine SPDR sector ETFs, SPY | The investment universe and the benchmark |

## Project structure

```
.
├── main.py                   # runs the backtests, prints the table and saves the charts
├── requirements.txt
├── sector_momentum/
│   ├── config.py             # all settings
│   ├── data_loader.py        # YahooLoader: downloads prices and saves a copy
│   ├── price_history.py      # PriceHistory: daily and month-end prices, monthly returns
│   ├── strategy.py           # SectorMomentumStrategy, BuyAndHoldStrategy
│   ├── backtester.py         # Backtester: delay, drift, turnover and costs
│   ├── backtest_result.py    # BacktestResult: returns, weights, turnover, equity curve, drawdown
│   ├── metrics.py            # PerformanceMetrics: metrics and the comparison table
│   ├── sensitivity_grid.py   # SensitivityGrid: Sharpe ratio across lookbacks and portfolio sizes
│   └── plotter.py            # ResultPlotter: all charts
├── docs/images/              # charts shown in this README
├── data/                     # downloaded prices (not committed)
└── output/                   # generated charts (not committed)
```

`main.py` creates the objects and passes results between them; each class has a single job, and the strategies know nothing about costs or returns, which the backtester handles for every strategy in the same way.

## Assumptions and limitations

- Trades happen at month-end closing prices, with a flat 10 bps cost. There is no slippage, bid-ask spread or tax, and the portfolio is long-only and always fully invested.
- The risk-free rate is a constant 4%, a simplification: actual rates varied widely over 2000 to 2026.
- The nine sector ETFs were chosen because they have all traded since December 1998, so the universe is partly chosen with hindsight.
- Prices are dividend-adjusted closes from Yahoo Finance, which can be revised, so results may differ slightly when re-run on another date.
- The results come from a single historical sample, and the differences between strategies are modest. They say nothing certain about future performance.

## References

- Kakushadze, Z. and Serur, J. A. (2018). *151 Trading Strategies*. Palgrave Macmillan. Section 4.1, Strategy: Sector momentum rotation. [SSRN 3247865](https://papers.ssrn.com/abstract=3247865)
- [Sector momentum rotation](https://quantstr.at/quant-strategies/sector-momentum-rotation/), quantstr.at: a Python and R replication of Section 4.1, used as a guide.
