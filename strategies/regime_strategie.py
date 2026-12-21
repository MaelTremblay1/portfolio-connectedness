"""Regime-based strategy (work in progress).

Idea
----
The strategy changes with the market regime. For now there are two regimes:
- calm: one strategy, not chosen yet
- stress: another strategy, not chosen yet

Open decisions
--------------
1. How to detect the regime at each date.
use the TCI de diebold yilmaz
use NET of my code R to compute this two index I can use TVP VAR SV but not enough asset or I can use TVP VAR
use the anormal volume of our portfolio or on the order book
we can use the credit spread to see that if it rises we can say that we are in a stress regime
we have to find the safe haven to see that if this asset receive a lot of volume or their NET increase; can be a signal of change regime
maybe we can use the covariance matrix of the DCC GARCH to see if the variance go up
Decision: the DCC GARCH could detect a regime change, but it is too heavy to compute.
We prefer the TVP VAR to get the TCI and the NET: it is recursive, so one run gives every date.
2. Which strategy to use in the calm regime.
3. Which strategy to use in the stress regime.

Results
-------
Same metrics as the other strategies (metrics.compute_metrics), plus the transaction costs.

Transaction costs
-----------------
Fees are unknown and vary between banks, so they stay as a symbol in the results:
- proportional fee: total traded amount x fee, for example 430 x fee
- fixed fee: number of trades x fee
traded_amount() must be computed for every strategy so they can be compared.
"""

import pandas as pd

from data_loading import prepare_data
from strategies.eigen_markowitz import window_t

CALM = "calm"
STRESS = "stress"


def detect_regime(data_window):
    """Return CALM or STRESS using only the data up to the current date."""
    raise NotImplementedError("Regime detection not chosen yet")


def calm_weights(data_window):
    """Return the asset weights used in the calm regime (sum = 1)."""
    raise NotImplementedError("Calm regime strategy not chosen yet")


def stress_weights(data_window):
    """Return the asset weights used in the stress regime (sum = 1)."""
    raise NotImplementedError("Stress regime strategy not chosen yet")


def backtest_regime(prices, rebalancing_step=5, window_type="expanding", amount=100000, window=120):
    """Apply the strategy of the current regime at each rebalancing.

    Return the portfolio value, the amount in each asset and the regime at each rebalancing.
    """
    prices, returns, dates = prepare_data(prices, window)
    date_prices = prices.loc[dates].values

    value = amount
    values = {dates[0]: amount}
    allocations, regimes = {}, {}

    for t in range(len(dates) - 1):
        if t % rebalancing_step == 0:
            data_window = window_t(returns, dates[t], window, window_type)
            regime = detect_regime(data_window)
            weights = stress_weights(data_window) if regime == STRESS else calm_weights(data_window)
            allocation = weights * value
            quantities = allocation / date_prices[t]
            allocations[dates[t]] = allocation
            regimes[dates[t]] = regime

        # keep the same quantities between two rebalancings
        value = float(quantities @ date_prices[t + 1])
        values[dates[t + 1]] = value

    allocations = pd.DataFrame.from_dict(allocations, orient="index", columns=prices.columns)
    return pd.Series(values, name="amount"), allocations, pd.Series(regimes, name="regime")


def traded_amount(allocations, prices, name=None):
    """Return the raw transaction data of a strategy, without assuming any fee.

    allocations: amount in each asset at each rebalancing, as returned by the backtests.
    Includes the first purchase, but not a final sale of the portfolio.
    Fees are not deducted from the portfolio value.
    """
    held_prices = prices.loc[allocations.index, allocations.columns]

    # value at each rebalancing of what was bought at the previous one, before trading
    quantities = allocations / held_prices
    before_trading = (quantities.shift(1) * held_prices).fillna(0)

    trades = (allocations - before_trading).abs()
    total_traded = trades.sum().sum()
    nb_trades = int((trades > 0.01).sum().sum())     # smaller differences are rounding errors

    if name is not None:
        print(f"--- {name} ---")
        print(f"Proportional fee : {total_traded:,.0f} x fee")
        print(f"Fixed fee        : {nb_trades:,} x fee")

    return {"Traded amount": total_traded, "Number of trades": nb_trades}
