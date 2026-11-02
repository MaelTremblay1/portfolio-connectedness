import cvxpy as cp
import numpy as np
import pandas as pd

from data_loading import prepare_data


def eigen_t(correlations, date):
    # eigenvalues and eigenvectors of the correlation matrix, in decreasing order
    eigenvalues, eigenvectors = np.linalg.eigh(correlations.loc[date])
    return eigenvalues[::-1], eigenvectors[:, ::-1]


def weight_t(eigenvectors, i):
    # long-only portfolio closest to eigenvector i
    v = eigenvectors[:, i]
    if v.sum() < 0:
        v = -v
    v = v / np.abs(v).sum()

    w = cp.Variable(len(v))
    prob = cp.Problem(cp.Minimize(cp.sum_squares(w - v)), [w >= 0, cp.sum(w) == 1])
    prob.solve()
    return w.value


def eigen_strategy(value, correlations, date, nb_eigenvalues):
    eigenvalues, eigenvectors = eigen_t(correlations, date)
    lambdas = eigenvalues[:nb_eigenvalues]
    proportions = lambdas / lambdas.sum()      # lambda_i / sum of the lambdas used

    allocation = 0
    for i in range(nb_eigenvalues):
        allocation = allocation + weight_t(eigenvectors, i) * value * proportions[i]
    return allocation


def backtest_eigen(prices, nb_eigenvalues, amount=100000, window=120):
    """Rebalance every day using the eigenvectors of the rolling correlation matrix.

    Return the portfolio value and the amount in each asset at each rebalancing.
    """
    prices, returns, dates = prepare_data(prices, window)
    correlations = returns.rolling(window).corr()
    date_prices = prices.loc[dates].values

    value = amount
    values = {dates[0]: amount}
    allocations = {}

    for t in range(len(dates) - 1):
        # 1. split the current portfolio value
        allocation = eigen_strategy(value, correlations, dates[t], nb_eigenvalues)
        allocations[dates[t]] = allocation

        # 2. buy quantities at the price of t, value them at the price of t+1
        quantities = allocation / date_prices[t]
        value = float(quantities @ date_prices[t + 1])
        values[dates[t + 1]] = value

    allocations = pd.DataFrame.from_dict(allocations, orient="index", columns=prices.columns)
    allocations.index.name = "Date"
    return pd.Series(values, name="amount"), allocations
