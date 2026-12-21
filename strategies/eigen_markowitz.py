import cvxpy as cp
import numpy as np
import pandas as pd

from data_loading import prepare_data


def eigen_from_corr(correlation):
    # decomposition of the correlation matrix, eigenvalues in decreasing order
    # (same matrix as strategies/eigen.py)
    values, vectors = np.linalg.eigh(correlation)
    return values[::-1], vectors[:, ::-1]


def truncated_vector(vectors, i, floor=0.01):
    # orient the vector, set negative components to 0, then normalize
    v = vectors[:, i]
    if v.sum() < 0:
        v = -v
    v = np.clip(v, 0, None)
    n = len(v)
    if n * floor > 1:                    # floor impossible with too many assets
        floor = 1 / n
    if v.sum() == 0:
        return np.ones(n) / n
    v = v / v.sum()
    # each asset receives the floor, the rest follows the vector
    return floor + (1 - n * floor) * v


def markowitz(mu, sigma, risk_aversion, floor=0.0):
    # max wᵀmu - lambda * wᵀΣw  subject to  w >= floor  and  sum of w = 1
    n = len(mu)
    if n == 1:
        return np.array([1.0])
    if n * floor > 1:                    # floor impossible with too many assets
        floor = 0.0
    w = cp.Variable(n)
    prob = cp.Problem(
        cp.Maximize(mu @ w - risk_aversion * cp.quad_form(w, cp.psd_wrap(sigma))),
        [w >= floor, cp.sum(w) == 1],
    )
    try:
        prob.solve()
    except Exception:
        pass
    if w.value is None:                  # solver failure -> equal weights
        return np.ones(n) / n
    w = np.clip(w.value, 0, None)
    return w / w.sum()


def window_t(returns, date, window, window_type):
    # data up to t only (no look-ahead bias)
    history = returns.loc[:date]
    if window_type == "expanding":
        return history                   # from the start of the data up to t
    return history.iloc[-window:]        # from t-119 to t


def eigen_portfolios(data_window, nb_eigenvalues, risk_aversion, floor):
    mu = data_window.mean().values * 252
    sigma = data_window.cov().values * 252      # still used by the Markowitz step
    _, vectors = eigen_from_corr(data_window.corr().values)

    portfolios = []
    for i in range(nb_eigenvalues):
        if i == 0:
            # eigenvalue 1: market factor, with a floor on each asset
            portfolios.append(truncated_vector(vectors, 0, floor))
        else:
            # other eigenvalues: Markowitz on the positive assets of the original vector
            raw_vector = vectors[:, i] if vectors[:, i].sum() >= 0 else -vectors[:, i]
            assets = raw_vector > 0
            w = np.zeros(len(raw_vector))
            w[assets] = markowitz(mu[assets], sigma[np.ix_(assets, assets)], risk_aversion, floor)
            portfolios.append(w)
    return np.array(portfolios)


def eigenvalue_weights(portfolios, data_window, risk_aversion):
    # return and covariance of each eigenvalue portfolio, then the first optimizer
    portfolio_returns = data_window.values @ portfolios.T
    mu = portfolio_returns.mean(axis=0) * 252
    sigma = np.atleast_2d(np.cov(portfolio_returns, rowvar=False)) * 252
    return markowitz(mu, sigma, risk_aversion)


def backtest_eigen_markowitz(prices, nb_eigenvalues=5, risk_aversion=10, rebalancing_step=5, floor=0.01,
                window_type="expanding", amount=100000, window=120):
    """Split the money between eigenvalue 1 and one restricted Markowitz portfolio per other eigenvalue.

    Return the portfolio value, the amount in each asset and the weight of each eigenvalue
    at each rebalancing.
    """
    prices, returns, dates = prepare_data(prices, window)
    date_prices = prices.loc[dates].values

    value = amount
    values = {dates[0]: amount}
    allocations, weights = {}, {}

    for t in range(len(dates) - 1):
        if t % rebalancing_step == 0:
            data_window = window_t(returns, dates[t], window, window_type)
            portfolios = eigen_portfolios(data_window, nb_eigenvalues, risk_aversion, floor)
            a = eigenvalue_weights(portfolios, data_window, risk_aversion)
            allocation = (a * value) @ portfolios
            quantities = allocation / date_prices[t]
            allocations[dates[t]] = allocation
            weights[dates[t]] = a

        # keep the same quantities between two rebalancings
        value = float(quantities @ date_prices[t + 1])
        values[dates[t + 1]] = value

    allocations = pd.DataFrame.from_dict(allocations, orient="index", columns=prices.columns)
    weights = pd.DataFrame.from_dict(weights, orient="index",
                                     columns=[f"EV{i+1}" for i in range(nb_eigenvalues)])
    return pd.Series(values, name="amount"), allocations, weights
