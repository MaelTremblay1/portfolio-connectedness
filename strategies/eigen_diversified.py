"""Eigen-diversified strategy: hold more of the assets that do not follow the common movement.

The first eigenvector of the correlation matrix describes the common movement of the assets.
Buying it (strategies/eigen.py) concentrates the portfolio on the common risk. Here the first
eigenvector is used the other way round:

    weight of asset i proportional to 1 - (correlation of asset i with the common movement)

An asset that follows the common movement exactly gets 0, an unrelated asset gets 1, and an asset
that moves against it gets up to 2 (before scaling the sum to 1). There is no parameter to
calibrate except the window.
"""
import numpy as np
import pandas as pd

from data_loading import prepare_data


def common_movement_correlation(data_window, reference="S&P_500"):
    """Correlation of each asset with the first principal component of the window."""
    eigenvalues, eigenvectors = np.linalg.eigh(data_window.corr().values)
    first = eigenvectors[:, -1]
    # the sign of an eigenvector is arbitrary: the reference asset is always on the positive side
    if first[data_window.columns.get_loc(reference)] < 0:
        first = -first
    return first * np.sqrt(eigenvalues[-1])


def diversified_weights(data_window, reference="S&P_500"):
    """Long-only weights (sum = 1), lower for the assets that follow the common movement."""
    weights = np.clip(1 - common_movement_correlation(data_window, reference), 0, None)
    return weights / weights.sum()


def backtest_eigen_diversified(prices, rebalancing_step=5, amount=100000, window=120, reference="S&P_500"):
    """Return the portfolio value and the amount in each asset at each rebalancing."""
    prices, returns, dates = prepare_data(prices, window)
    date_prices = prices.loc[dates].values

    value = amount
    values = {dates[0]: amount}
    allocations = {}

    for t in range(len(dates) - 1):
        if t % rebalancing_step == 0:
            data_window = returns.loc[:dates[t]].iloc[-window:]
            allocation = diversified_weights(data_window, reference) * value
            quantities = allocation / date_prices[t]
            allocations[dates[t]] = allocation

        # keep the same quantities between two rebalancings
        value = float(quantities @ date_prices[t + 1])
        values[dates[t + 1]] = value

    allocations = pd.DataFrame.from_dict(allocations, orient="index", columns=prices.columns)
    return pd.Series(values, name="amount"), allocations
