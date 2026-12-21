import numpy as np


def compute_metrics(value, name, weights, risk_free_rate=0.0):
    """Print and return the metrics of a portfolio value curve.

    weights: DataFrame with one column per asset and one row per date.
    risk_free_rate: annual rate.
    """
    dollars = lambda x: f"${x:,.0f}"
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
    return {
        "Annualized return": annualized_return,
        "Annualized volatility": volatility,
        "Sharpe": sharpe,
        "Sortino": sortino,
        "Calmar": calmar,
        "Max drawdown": drawdown.min(),
        "Effective assets": effective_assets,
    }

# max gains 