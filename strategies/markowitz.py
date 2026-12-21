import pandas as pd

from data_loading import prepare_data
from strategies.eigen_markowitz import markowitz, window_t


def backtest_markowitz(prices, risk_aversion=10, rebalancing_step=5, floor=0.0, window_type="expanding",
                       amount=100000, window=120):
    """Maximize wᵀmu - lambda * wᵀΣw on all the assets, with no short selling.

    Return the portfolio value and the amount in each asset at each rebalancing.
    """
    prices, returns, dates = prepare_data(prices, window)
    date_prices = prices.loc[dates].values

    value = amount
    values = {dates[0]: amount}
    allocations = {}

    for t in range(len(dates) - 1):
        if t % rebalancing_step == 0:
            data_window = window_t(returns, dates[t], window, window_type)
            mu = data_window.mean().values * 252
            sigma = data_window.cov().values * 252
            allocation = markowitz(mu, sigma, risk_aversion, floor) * value
            quantities = allocation / date_prices[t]
            allocations[dates[t]] = allocation

        # keep the same quantities between two rebalancings
        value = float(quantities @ date_prices[t + 1])
        values[dates[t + 1]] = value

    allocations = pd.DataFrame.from_dict(allocations, orient="index", columns=prices.columns)
    return pd.Series(values, name="amount"), allocations
