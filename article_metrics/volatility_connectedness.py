"""Volatility spillovers between assets: TVP-VAR connectedness (Antonakakis et al., 2020).

The model is the same as R/tvp_var_light.R. The difference is the input: the articles use the
VOLATILITY of each asset, while R/01_connectedness.R uses its returns.
"""
import numpy as np
import pandas as pd


def absolute_returns(prices):
    """Daily volatility |ln P_t - ln P_t-1| (Papathanasiou et al., 2022), in %."""
    return 100 * np.log(prices).diff().iloc[1:].abs()


def weekly_realized_volatility(prices):
    """Weekly realized volatility, annualized in % (Ramesh et al., 2025, eq. 1).

    Square root of the mean of the squared daily returns of the calendar week.
    """
    squared_returns = np.log(prices).diff().iloc[1:] ** 2
    weeks = squared_returns.resample("W-FRI")
    volatility = 100 * np.sqrt(252 * weeks.mean())
    # the last date is the last trading day of the week, not always Friday.
    # A week of one or two days is too short to give a volatility.
    volatility.index = squared_returns.index.to_series().resample("W-FRI").max()
    return volatility[(weeks.size() >= 3).values]


def ols_prior(x, size):
    """VAR(1) with a constant on the first `size` observations.

    Return the coefficients, the covariance of the residuals and the covariance of the coefficients.
    """
    y, regressors = x[1:size], np.column_stack([np.ones(size - 1), x[:size - 1]])
    inverse = np.linalg.inv(regressors.T @ regressors)
    coefficients = inverse @ regressors.T @ y
    residuals = y - regressors @ coefficients
    sigma = residuals.T @ residuals / (size - 1)
    return coefficients[1:].T, sigma, np.kron(sigma, inverse[1:, 1:])


def generalized_fevd(A, sigma, horizon=10):
    """Share of the forecast error variance of i (row) that comes from j (column).

    Diebold and Yilmaz (2012), eq. 1 and 2: each row sums to 1.
    """
    power = np.eye(len(A))
    numerator, denominator = np.zeros_like(A), np.zeros(len(A))
    for _ in range(horizon):
        response = power @ sigma
        numerator += response ** 2
        denominator += (response * power).sum(axis=1)
        power = A @ power
    theta = numerator / np.diag(sigma) / denominator[:, None]
    return theta / theta.sum(axis=1, keepdims=True)


def tvpvar_fevd(data, prior_size, kappa1=0.99, kappa2=0.99, horizon=10):
    """TVP-VAR(1) estimated with a Kalman filter. Return the dates and one FEVD matrix per date.

    The first `prior_size` observations are only used to start the model, and are not returned:
    the result at date t never uses data after t.
    """
    x = data.values - data.values[:prior_size].mean(axis=0)
    n = x.shape[1]
    A, sigma, S = ols_prior(x, prior_size)
    Q, stable_A = sigma, A
    fevd = []

    for t in range(1, len(x)):
        previous = x[t - 1]
        error = x[t] - A @ previous
        Q = kappa2 * Q + (1 - kappa2) * np.outer(error, error)

        R = S if t == 1 else S / kappa1
        # the regressors of the equation i are the previous values: R F' and F R without building F
        RF = (R.reshape(-1, n) @ previous).reshape(n * n, n)
        FR = np.tensordot(previous, R.reshape(n, n, -1), axes=(0, 1))
        FRF = (FR.reshape(-1, n) @ previous).reshape(n, n)
        gain = RF @ np.linalg.inv(Q + FRF)
        S = R - gain @ FR
        updated = A + (gain @ error).reshape(n, n)

        # not stable: keep the last stable coefficients, slightly reduced for the next date (as in R)
        if np.abs(np.linalg.eigvals(updated)).max() <= 1:
            A = stable_A = updated
        else:
            A = 0.99 * A
        if t >= prior_size:
            fevd.append(generalized_fevd(stable_A, Q, horizon))

    return data.index[prior_size:], np.array(fevd)


def connectedness_measures(dates, fevd, assets):
    """TCI, TO, FROM and NET in %, one row per date (Diebold and Yilmaz, 2012, eq. 3 to 6)."""
    own = np.einsum("tii->ti", fevd)
    received = 100 * (fevd.sum(axis=2) - own)
    sent = 100 * (fevd.sum(axis=1) - own)
    table = lambda values: pd.DataFrame(values, index=dates, columns=assets)
    return {
        "TCI": pd.Series(received.mean(axis=1), index=dates, name="TCI"),
        "TO": table(sent), "FROM": table(received), "NET": table(sent - received),
    }


def net_pairwise(fevd):
    """NPDC in %: row i, column j > 0 when i sends more to j than it receives (eq. 7)."""
    return 100 * (np.swapaxes(fevd, -1, -2) - fevd)


def pairwise_connectedness(fevd):
    """PCI between 0 and 1 for each pair of assets (Ramesh et al., 2025, eq. 15)."""
    own = np.diagonal(fevd, axis1=-2, axis2=-1)
    both = fevd + np.swapaxes(fevd, -1, -2)
    pci = 2 * both / (own[..., :, None] + own[..., None, :] + both)
    index = np.arange(fevd.shape[-1])
    pci[..., index, index] = 1
    return pci

