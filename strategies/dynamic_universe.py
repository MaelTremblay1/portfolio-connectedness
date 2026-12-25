"""Backtests on a universe that grows: each asset enters when it has enough data.

An asset can be bought at date t only if it has `window` daily returns up to t, so the
strategies never use an asset before it exists, and never use data after t.

Run from the project root, after data_universe.py: python -m strategies.dynamic_universe
"""
import numpy as np
import pandas as pd

from data_loading import FOLDER
from metrics import compute_metrics
from strategies.betweenness import mst_betweenness, peripheral_assets
from strategies.eigen import weight_t
from strategies.eigen_diversified import diversified_weights
from strategies.eigen_markowitz import markowitz, truncated_vector
from strategies.hierarchical import hrp_weights, nco_weights


def load_growing_prices(file=FOLDER / "universe_50" / "prices_usd.csv", start="2002-01-02"):
    """Return prices in USD: a column is empty before the first price of the asset."""
    return pd.read_csv(file, index_col=0, parse_dates=True).sort_index().loc[start:].ffill()


class PairwiseMoments:
    """Mean and covariance on all the data up to t, when the assets start at different dates.

    Each mean uses the full history of the asset, and each covariance the common history of
    the two assets. With the same start for all, this is the usual mean and covariance.
    """

    def __init__(self, returns):
        self.mask = returns.notna().values.astype(float)
        self.values = returns.fillna(0).values
        n = returns.shape[1]
        self.count, self.sum, self.cross = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
        self.position = 0

    def update(self, end):
        # add the rows before `end` that were not used yet
        x, m = self.values[self.position:end], self.mask[self.position:end]
        self.count += m.T @ m
        self.sum += x.T @ m            # sum of asset i on the dates common with asset j
        self.cross += x.T @ x
        self.position = end

    def get(self, assets):
        index = np.ix_(assets, assets)
        count, total, cross = self.count[index], self.sum[index], self.cross[index]
        mu = np.diag(total) / np.diag(count)
        sigma = (cross - total * total.T / count) / (count - 1)

        # different histories can give small negative eigenvalues: set them to 0
        values, vectors = np.linalg.eigh(sigma)
        if values[0] < 0:
            sigma = (vectors * np.clip(values, 0, None)) @ vectors.T
        return mu, sigma


def equal_weights(rolling, moments, assets):
    return np.ones(len(assets)) / len(assets)


def betweenness_weights(rolling, moments, assets, excluded_share=0.2):
    kept = peripheral_assets(mst_betweenness(rolling), excluded_share)
    weights = rolling.columns.isin(kept).astype(float)
    return weights / weights.sum()


def eigen_weights(rolling, moments, assets):
    # first eigenvector of the correlation matrix, rolling window
    _, vectors = np.linalg.eigh(rolling.corr().values)
    return weight_t(vectors[:, ::-1], 0)


def eigen_diversified_weights(rolling, moments, assets):
    return diversified_weights(rolling)


def markowitz_weights(rolling, moments, assets, risk_aversion=10):
    mu, sigma = moments.get(assets)
    return markowitz(mu * 252, sigma * 252, risk_aversion)


def eigen_markowitz_weights(rolling, moments, assets, risk_aversion=10, nb_eigenvalues=5, floor=0.01):
    mu, sigma = moments.get(assets)
    mu, sigma = mu * 252, sigma * 252
    volatility = np.sqrt(np.diag(sigma))
    vectors = np.linalg.eigh(sigma / np.outer(volatility, volatility))[1][:, ::-1]

    portfolios = [truncated_vector(vectors, 0, floor)]
    for i in range(1, nb_eigenvalues):
        vector = vectors[:, i] if vectors[:, i].sum() >= 0 else -vectors[:, i]
        positive = vector > 0
        weights = np.zeros(len(vector))
        weights[positive] = markowitz(mu[positive], sigma[np.ix_(positive, positive)], risk_aversion, floor)
        portfolios.append(weights)
    portfolios = np.array(portfolios)

    # second Markowitz, between the portfolios
    shares = markowitz(portfolios @ mu, portfolios @ sigma @ portfolios.T, risk_aversion)
    return shares @ portfolios


def hierarchical_risk_parity_weights(rolling, moments, assets):
    return hrp_weights(rolling.cov().values)


def nco_minimum_variance_weights(rolling, moments, assets):
    # same data as HRP, no expected return
    return nco_weights(np.zeros(len(assets)), rolling.cov().values * 252, 1)


def nco_markowitz_weights(rolling, moments, assets, risk_aversion=10):
    # same data as Markowitz and Eigen-Markowitz: all the data up to t
    mu, sigma = moments.get(assets)
    return nco_weights(mu * 252, sigma * 252, risk_aversion)


def backtest_growing(prices, weight_function, rebalancing_step=5, amount=100000, window=120, **parameters):
    """Return the portfolio value, the amount in each asset at each rebalancing,
    and the number of assets available at each rebalancing."""
    returns = prices.pct_change(fill_method=None).iloc[1:]
    dates = returns.index[window - 1:]
    enough_data = (returns.notna().cumsum() >= window).values
    price_values = prices.loc[dates].values
    moments = PairwiseMoments(returns)

    value = amount
    values = {dates[0]: amount}
    allocations, nb_assets = {}, {}

    for t in range(len(dates) - 1):
        if t % rebalancing_step == 0:
            end = t + window                             # data up to dates[t], included
            assets = np.flatnonzero(enough_data[end - 1])
            moments.update(end)
            rolling = returns.iloc[end - window:end, assets]
            weights = weight_function(rolling, moments, assets, **parameters)

            allocation = np.zeros(prices.shape[1])
            allocation[assets] = weights * value
            quantities = allocation[assets] / price_values[t, assets]
            allocations[dates[t]] = allocation
            nb_assets[dates[t]] = len(assets)

        # keep the same quantities between two rebalancings
        value = float(quantities @ price_values[t + 1, assets])
        values[dates[t + 1]] = value

    allocations = pd.DataFrame.from_dict(allocations, orient="index", columns=prices.columns)
    return pd.Series(values, name="amount"), allocations, pd.Series(nb_assets, name="assets")


# name: (weight function, days between two rebalancings, parameters)
STRATEGIES = {
    "Equal weights (weekly)": (equal_weights, 5, {}),
    "Betweenness (exclude 20%)": (betweenness_weights, 5, {}),
    "Eigenvectors (1)": (eigen_weights, 1, {}),
    "Eigen-diversified": (eigen_diversified_weights, 5, {}),
    "Markowitz (lambda = 10)": (markowitz_weights, 5, {"risk_aversion": 10}),
    "Markowitz (lambda = 20)": (markowitz_weights, 5, {"risk_aversion": 20}),
    "Eigen-Markowitz (lambda = 10)": (eigen_markowitz_weights, 5, {"risk_aversion": 10}),
    "Eigen-Markowitz (lambda = 20)": (eigen_markowitz_weights, 5, {"risk_aversion": 20}),
    "HRP": (hierarchical_risk_parity_weights, 5, {}),
    "NCO (minimum variance)": (nco_minimum_variance_weights, 5, {}),
    "NCO-Markowitz (lambda = 10)": (nco_markowitz_weights, 5, {"risk_aversion": 10}),
}


if __name__ == "__main__":
    prices = load_growing_prices()
    returns = prices.pct_change(fill_method=None).iloc[1:]
    results = {}
    for name, (weight_function, step, parameters) in STRATEGIES.items():
        value, allocations, nb_assets = backtest_growing(prices, weight_function, step, **parameters)
        results[name] = compute_metrics(value, name, allocations, returns=returns)
    print(nb_assets[nb_assets.diff() != 0].to_string())     # dates on which assets enter
    print(pd.DataFrame(results).T.round(4).to_string())
