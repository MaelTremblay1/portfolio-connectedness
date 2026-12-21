"""Portfolio measures of the articles that metrics.py does not have.

Turnover and break-even cost (Wang et al., 2024; Peralta and Zareei, 2016), and the test of
Ledoit and Wolf (2008) to know if two Sharpe ratios are really different.
"""
import numpy as np
import pandas as pd
from scipy.optimize import brentq


def traded_shares(allocations, prices):
    """Share of the portfolio traded at each rebalancing: sum of |new weight - weight just before|.

    allocations: amount in each asset just after each rebalancing. The first purchase is excluded.
    """
    weights = allocations.div(allocations.sum(axis=1), axis=0)
    date_prices = prices.loc[allocations.index]
    # weights just before the rebalancing: the prices moved since the previous one
    before = weights.shift() * (date_prices / date_prices.shift())
    before = before.fillna(0)
    before = before.div(before.sum(axis=1), axis=0)
    return (weights - before).abs().sum(axis=1).iloc[1:]


def break_even_costs(value, traded):
    """Return the two break-even costs, in basis points (1 bp = 0.01%).

    - fixed: cost per rebalancing, whatever the amount traded (Wang et al., eq. 20)
    - proportional: cost per dollar traded that brings the total return to 0 (Peralta, eq. G.1)
    """
    returns = value.pct_change().dropna()
    holding_period = len(returns) / (len(traded) + 1)
    fixed = returns.mean() * holding_period
    growth = np.log(value.iloc[-1] / value.iloc[0])
    remaining = lambda cost: growth + np.log(1 - cost * traded.values).sum()
    highest = 0.999 / traded.max()
    proportional = brentq(remaining, 0, highest) if remaining(highest) < 0 else np.nan
    return 1e4 * fixed, 1e4 * proportional


def sharpe_moments(r1, r2):
    """Difference of the daily Sharpe ratios, and its gradient on the means and mean squares."""
    m1, m2, s1, s2 = r1.mean(-1), r2.mean(-1), (r1 ** 2).mean(-1), (r2 ** 2).mean(-1)
    v1, v2 = s1 - m1 ** 2, s2 - m2 ** 2
    gradient = np.stack([s1 / v1 ** 1.5, -s2 / v2 ** 1.5, -m1 / (2 * v1 ** 1.5), m2 / (2 * v2 ** 1.5)], -1)
    return m1 / np.sqrt(v1) - m2 / np.sqrt(v2), gradient


def sharpe_test(returns_1, returns_2, block=5, draws=5000, seed=42):
    """p-value of "the two strategies have the same Sharpe ratio" (Ledoit and Wolf, 2008).

    Studentized circular block bootstrap, blocks of 5 days and 5,000 draws as in Peralta and Zareei.
    """
    r1, r2 = np.asarray(returns_1), np.asarray(returns_2)
    T = len(r1) // block * block
    r1, r2 = r1[-T:], r2[-T:]
    difference, gradient = sharpe_moments(r1, r2)

    # influence of each day on the difference, then a standard error robust to autocorrelation
    centered = np.column_stack([r1 - r1.mean(), r2 - r2.mean(),
                                r1 ** 2 - (r1 ** 2).mean(), r2 ** 2 - (r2 ** 2).mean()])
    influence = centered @ gradient
    lags = int(4 * (T / 100) ** (2 / 9))
    variance = influence @ influence / T
    for lag in range(1, lags + 1):
        variance += 2 * (1 - lag / (lags + 1)) * (influence[lag:] @ influence[:-lag]) / T
    statistic = abs(difference) / np.sqrt(variance / T)

    rng = np.random.default_rng(seed)
    larger = 0
    for _ in range(draws):
        starts = rng.integers(0, T, T // block)
        index = ((starts[:, None] + np.arange(block)) % T).ravel()
        b1, b2 = r1[index], r2[index]
        drawn, gradient = sharpe_moments(b1, b2)
        centered = np.column_stack([b1 - b1.mean(), b2 - b2.mean(),
                                    b1 ** 2 - (b1 ** 2).mean(), b2 ** 2 - (b2 ** 2).mean()])
        blocks = (centered @ gradient).reshape(-1, block).sum(axis=1) / np.sqrt(block)
        error = np.sqrt((blocks @ blocks) / len(blocks) / T)
        larger += abs(drawn - difference) / error >= statistic
    return difference * np.sqrt(252), (larger + 1) / (draws + 1)
