import numpy as np
import pandas as pd
from scipy.stats import kurtosis, norm, skew


def eigen_risk(weights, returns, window=120):
    """Split the risk of a portfolio between the eigenvectors of the correlation matrix.

    weights: one row per rebalancing date (weights or amounts), one column per asset.
    returns: daily returns of the same assets. Only the last `window` days up to each date are used.

    Return one row per date:
    - "Risk on EV1": share of the portfolio variance that comes from the first eigenvector
      (1 = the portfolio only follows the common movement of the assets)
    - "Effective bets": number of independent movements that share the risk (Meucci, 2009),
      from 1 to the number of assets. It is the exponential of the entropy of the shares.
    """
    results = {}
    for date, row in weights.iterrows():
        data = returns.loc[:date].iloc[-window:].dropna(axis=1)
        w = row[data.columns].values / row.sum()
        eigenvalues, eigenvectors = np.linalg.eigh(np.corrcoef(data.values.T))

        # variance along each eigenvector: lambda_i * (exposure to eigenvector i) ** 2
        exposures = eigenvectors.T @ (w * data.values.std(axis=0, ddof=1))
        shares = np.clip(eigenvalues, 0, None) * exposures ** 2
        shares = shares / shares.sum()
        positive = shares[shares > 0]
        results[date] = {"Risk on EV1": shares[-1],
                         "Effective bets": np.exp(-(positive * np.log(positive)).sum())}
    return pd.DataFrame.from_dict(results, orient="index")


def expected_best_sharpe(sharpe_ratios, nb_trials):
    """Best Sharpe ratio expected by luck alone when `nb_trials` strategies without skill are tested.

    sharpe_ratios: Sharpe ratios of the strategies tested. The result has the same frequency
    (daily in, daily out). Bailey and Lopez de Prado (2014).
    """
    euler = np.euler_gamma
    best = (1 - euler) * norm.ppf(1 - 1 / nb_trials) + euler * norm.ppf(1 - 1 / (nb_trials * np.e))
    return np.std(sharpe_ratios, ddof=1) * best


def deflated_sharpe(returns, sharpe_ratios, nb_trials):
    """Probability that the true Sharpe ratio is above the best one expected by luck.

    returns: daily returns of the strategy, above the risk-free rate.
    sharpe_ratios: daily Sharpe ratios (not annualized) of all the strategies tested.
    Fat tails and negative skewness make the Sharpe ratio less reliable, and lower the result.
    """
    sharpe = returns.mean() / returns.std()
    threshold = expected_best_sharpe(sharpe_ratios, nb_trials)
    uncertainty = 1 - skew(returns) * sharpe + (kurtosis(returns, fisher=False) - 1) / 4 * sharpe ** 2
    return norm.cdf((sharpe - threshold) * np.sqrt((len(returns) - 1) / uncertainty))


def compute_metrics(value, name, weights, risk_free_rate=0.0, returns=None):
    """Print and return the metrics of a portfolio value curve.

    weights: DataFrame with one column per asset and one row per date.
    risk_free_rate: annual rate.
    returns: optional daily returns of the assets, to add the eigenvalue metrics (see eigen_risk).
    """
    dollars = lambda x: f"${x:,.0f}"
    asset_returns = returns
    returns = value.pct_change().dropna()

    # annualized return: over the actual calendar length in years
    nb_years = (value.index[-1] - value.index[0]).days / 365.25
    annualized_return = (value.iloc[-1] / value.iloc[0]) ** (1 / nb_years) - 1

    # annualized volatility of daily returns
    volatility = returns.std() * np.sqrt(252)

    # max drawdown: largest fall from a previous high
    drawdown = value / value.cummax() - 1
    trough_date = drawdown.idxmin()
    peak_date = value.loc[:trough_date].idxmax()

    # returns above the annual risk-free rate
    excess = returns - risk_free_rate / 252

    # Sharpe: excess return per unit of volatility
    sharpe = excess.mean() / excess.std() * np.sqrt(252)

    # Sortino: like Sharpe, but only falls count as risk
    downside_volatility = np.sqrt((excess.clip(upper=0) ** 2).mean())
    sortino = excess.mean() / downside_volatility * np.sqrt(252)

    # Calmar: annualized return relative to the max drawdown
    calmar = annualized_return / abs(drawdown.min())

    # effective number of assets: 1 / sum of squared weights, averaged over dates
    weights = weights.div(weights.sum(axis=1), axis=0)
    effective_assets = (1 / (weights ** 2).sum(axis=1)).mean()

    print(f"--- {name} ---")
    print(f"Final value           : {dollars(value.iloc[-1])}")
    print(f"Annualized return     : {annualized_return:.2%}")
    print(f"Annualized volatility : {volatility:.2%}")
    print(f"Sharpe                : {sharpe:.2f}")
    print(f"Sortino               : {sortino:.2f}")
    print(f"Calmar                : {calmar:.2f}")
    print(f"Max drawdown          : {drawdown.min():.2%}")
    print(f"   peak   : {dollars(value[peak_date])} on {peak_date.date()}")
    print(f"   trough : {dollars(value[trough_date])} on {trough_date.date()}")
    print(f"Effective assets      : {effective_assets:.1f} out of {weights.shape[1]}")

    # the criteria used to compare all the strategies
    results = {
        "Annualized return": annualized_return,
        "Annualized volatility": volatility,
        "Sharpe": sharpe,
        "Sortino": sortino,
        "Calmar": calmar,
        "Max drawdown": drawdown.min(),
        "Effective assets": effective_assets,
    }

    # eigenvalue metrics, averaged over dates
    if asset_returns is not None:
        eigen_metrics = eigen_risk(weights, asset_returns).mean()
        print(f"Risk on EV1           : {eigen_metrics['Risk on EV1']:.0%}")
        print(f"Effective bets        : {eigen_metrics['Effective bets']:.1f}")
        results.update(eigen_metrics)
    return results

# max gains 