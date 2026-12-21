"""DCC-GARCH (Engle, 2002) and hedging of one asset with another (Papathanasiou et al., 2022).

One DCC is estimated per pair of assets, on their common dates: an asset enters when its data
start, and the 50 assets stay fast to estimate. The parameters use the full sample (as in the
articles), so these results describe the past: they are not a backtest.
"""
import numpy as np
import pandas as pd
from arch import arch_model
from scipy.optimize import minimize
from scipy.signal import lfilter


def garch_volatility(returns):
    """GARCH(1,1) of each asset. Return the conditional volatilities and the parameters.

    The volatility of date t only depends on the returns up to t-1.
    """
    volatilities, parameters = {}, {}
    for name in returns:
        r = returns[name].dropna()
        scale = r.std()
        fit = arch_model(r / scale, mean="Constant", vol="GARCH", p=1, q=1, rescale=False).fit(disp="off")
        volatilities[name] = fit.conditional_volatility * scale
        parameters[name] = {"alpha": fit.params["alpha[1]"], "beta": fit.params["beta[1]"],
                            "converged": fit.convergence_flag == 0}
    return pd.DataFrame(volatilities), pd.DataFrame(parameters).T


def dcc_correlation(e1, e2, a, b):
    """Correlation of each date t given the data up to t-1 (Engle, 2002, eq. 25)."""
    target = np.mean(e1 * e2), np.mean(e1 ** 2), np.mean(e2 ** 2)
    q = []
    for product, mean in zip((e1 * e2, e1 ** 2, e2 ** 2), target):
        # q_t = (1 - a - b) * mean + a * product_t-1 + b * q_t-1, with q_0 = mean
        shocks = (1 - a - b) * mean + a * np.concatenate([[mean], product[:-1]])
        q.append(lfilter([1], [1, -b], shocks, zi=[b * mean])[0])
    return q[0] / np.sqrt(q[1] * q[2])


def fit_dcc(e1, e2):
    """Return a and b that maximize the correlation part of the likelihood (Engle, 2002, eq. 29)."""
    def loss(parameters):
        a, b = parameters
        if a < 0 or b < 0 or a + b >= 0.9999:
            return 1e10
        rho = dcc_correlation(e1, e2, a, b)
        return 0.5 * np.sum(np.log(1 - rho ** 2) + (e1 ** 2 + e2 ** 2 - 2 * rho * e1 * e2) / (1 - rho ** 2))

    fits = [minimize(loss, start, method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-3})
            for start in ((0.02, 0.95), (0.05, 0.80))]
    return min(fits, key=lambda fit: fit.fun).x


def pair_correlation(returns, volatilities, first, second):
    """Estimate the DCC of a pair on its common dates. Return the correlations and (a, b)."""
    r = returns[[first, second]].dropna()
    e = ((r - r.mean()) / volatilities.loc[r.index, [first, second]]).values
    a, b = fit_dcc(e[:, 0], e[:, 1])
    return pd.Series(dcc_correlation(e[:, 0], e[:, 1], a, b), index=r.index), (a, b)


def hedge_pair(returns, volatilities, correlation, asset, hedge):
    """Daily hedge ratio, optimal weight and returns of the two protected positions.

    - hedge ratio: amount of `hedge` sold for 1 dollar of `asset` (eq. 8)
    - optimal weight: share of `asset` in a portfolio of the two, between 0 and 1 (eq. 9 and 10).
      The denominator of eq. 9 is h_i - 2 h_ij + h_j (Kroner and Ng, 1998). The article prints
      "- h_j", which is a typo: the weights would not minimize the variance.
    """
    r = returns.loc[correlation.index]
    s = volatilities.loc[correlation.index]
    h_i, h_j = s[asset] ** 2, s[hedge] ** 2
    h_ij = correlation * s[asset] * s[hedge]
    ratio = h_ij / h_j
    weight = ((h_j - h_ij) / (h_i - 2 * h_ij + h_j)).clip(0, 1)
    return pd.DataFrame({
        "ratio": ratio, "weight": weight, "asset": r[asset],
        "hedged": r[asset] - ratio * r[hedge],
        "mixed": weight * r[asset] + (1 - weight) * r[hedge],
    })


def hedging_effectiveness(protected, unprotected):
    """Share of the variance removed by the protection (eq. 11). Negative: the risk increased."""
    return 1 - protected.var() / unprotected.var()
