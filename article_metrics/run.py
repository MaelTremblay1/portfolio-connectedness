"""Compute the metrics of the articles on the 50-asset universe, and save them as CSV files.

Extra packages: pip install -r article_metrics/requirements.txt
From the project root (each line is independent, except the last one, which needs the first):
    python -m article_metrics.run connectedness
    python -m article_metrics.run hedging
    python -m article_metrics.run portfolios
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import cvxpy as cp
import numpy as np
import pandas as pd

from article_metrics import dcc_hedging as hedging
from article_metrics import portfolio_evaluation as evaluation
from article_metrics import volatility_connectedness as connectedness
from data_loading import FOLDER
from metrics import compute_metrics

RESULTS = FOLDER / "article_results"

# The TVP-VAR needs the same assets at all dates: one run per universe, from its first complete date
UNIVERSES = {"29_assets": "2002-01-02", "45_assets": "2008-01-02", "50_assets": "2017-11-09"}
# input: (function, observations used to start the model, observations dropped as calibration)
INPUTS = {
    "returns_daily": (lambda prices: 100 * np.log(prices).diff().iloc[1:], 120, 500),
    "volatility_daily": (connectedness.absolute_returns, 120, 500),
    "volatility_weekly": (connectedness.weekly_realized_volatility, 104, 156),
}

# Ramesh et al. (2025), table 2, limited to our dates, then SVB
CRISES = {
    "Global financial crisis": ("2007-06-01", "2009-02-28"),
    "European sovereign debt": ("2010-01-01", "2012-05-31"),
    "Oil price crash": ("2014-09-01", "2016-11-30"),
    "COVID-19": ("2020-03-01", "2022-02-28"),
    "SVB (one month)": ("2023-03-08", "2023-04-08"),
}


def load_prices():
    return pd.read_csv(FOLDER / "universe_50" / "prices_usd.csv", index_col=0, parse_dates=True)


def universe_prices(universe):
    prices = load_prices().loc[UNIVERSES[universe]:]
    return prices.loc[:, prices.iloc[0].notna()]


def smallest_risk_weights(matrix):
    """Weights >= 0 with sum 1 that minimize w' M w.

    With the covariance: minimum variance portfolio. With the PCI: minimum connectedness portfolio
    (Ramesh et al., 2025, eq. 16). Their formula gives negative weights with many assets, and
    setting these to 0 afterwards would keep the most connected assets: the constraint is needed here.
    """
    values, vectors = np.linalg.eigh(matrix / np.diag(matrix).mean())
    matrix = (vectors * values.clip(min=1e-8)) @ vectors.T     # the PCI can have negative eigenvalues
    weights = cp.Variable(len(matrix), nonneg=True)
    cp.Problem(cp.Minimize(cp.quad_form(weights, cp.psd_wrap(matrix))), [cp.sum(weights) == 1]).solve()
    result = weights.value.clip(min=0)
    return result / result.sum()


def run_connectedness(input_name, universe):
    transform, prior_size, calibration = INPUTS[input_name]
    data = transform(universe_prices(universe))
    dates, fevd = connectedness.tvpvar_fevd(data, prior_size)
    measures = connectedness.connectedness_measures(dates, fevd, data.columns)

    folder = RESULTS / "connectedness" / f"{input_name}_{universe}"
    folder.mkdir(parents=True, exist_ok=True)
    kept = np.arange(len(dates)) >= calibration - prior_size
    for name, table in measures.items():
        table[kept].round(4).to_csv(folder / f"{name}.csv")

    # one matrix per crisis, and one for the full period
    for period, (start, end) in {"All dates": (None, None), **CRISES}.items():
        in_period = kept & np.isin(dates, dates[dates.slice_indexer(start, end)])
        if in_period.sum() < 4:
            continue
        mean = fevd[in_period].mean(axis=0)
        for name, matrix in (("NPDC", connectedness.net_pairwise(mean)),
                             ("PCI", connectedness.pairwise_connectedness(fevd[in_period]).mean(axis=0))):
            table = pd.DataFrame(matrix, index=data.columns, columns=data.columns)
            table.round(4).to_csv(folder / f"{name} - {period}.csv")

    if input_name == "volatility_weekly":
        weights = [smallest_risk_weights(matrix) for matrix in connectedness.pairwise_connectedness(fevd[kept])]
        pd.DataFrame(weights, index=dates[kept], columns=data.columns).to_csv(folder / "MCP_weights.csv")


def run_hedging():
    folder = RESULTS / "hedging"
    folder.mkdir(parents=True, exist_ok=True)
    returns = 100 * np.log(load_prices()).diff().iloc[1:]
    volatilities, parameters = hedging.garch_volatility(returns)
    volatilities.round(5).to_csv(folder / "garch_volatility.csv")
    parameters.to_csv(folder / "garch_parameters.csv")

    rows, correlations = [], {}
    for i, first in enumerate(returns.columns):
        for second in returns.columns[i + 1:]:
            correlation, (a, b) = hedging.pair_correlation(returns, volatilities, first, second)
            correlations[f"{first} / {second}"] = correlation
            for asset, hedge in ((first, second), (second, first)):
                table = hedging.hedge_pair(returns, volatilities, correlation, asset, hedge)
                row = {"asset": asset, "hedge": hedge, "start": table.index[0].date(), "a": a, "b": b,
                       "correlation": correlation.mean(), "hedge ratio": table["ratio"].mean(),
                       "weight of the asset": table["weight"].mean()}
                for period, (start, end) in {"all dates": (None, None), **CRISES}.items():
                    part = table.loc[start:end]
                    # a period is kept only if the pair exists from its first month
                    complete = start is None or table.index[0] <= pd.Timestamp(start) + pd.Timedelta(days=31)
                    for name, column in (("HE hedge", "hedged"), ("HE portfolio", "mixed")):
                        effect = hedging.hedging_effectiveness(part[column], part["asset"])
                        row[f"{name} - {period}"] = effect if complete else np.nan
                rows.append(row)
    pd.DataFrame(rows).round(4).to_csv(folder / "hedging_pairs.csv", index=False)
    pd.DataFrame(correlations).mean(axis=1).rename("mean").round(4).to_csv(folder / "mean_dcc_correlation.csv")


def minimum_variance_weights(rolling, moments, assets):
    """Minimum variance portfolio without short sales, on the last 120 days."""
    return smallest_risk_weights(rolling.cov().values)


def connectedness_weights():
    """Return the MCP weight function and its first date.

    At each date, the last weights known in the largest universe. Before the first date: equal weights.
    """
    tables = [pd.read_csv(RESULTS / "connectedness" / f"volatility_weekly_{universe}" / "MCP_weights.csv",
                          index_col=0, parse_dates=True) for universe in reversed(UNIVERSES)]

    def weights(rolling, moments, assets):
        date = rolling.index[-1]
        table = next((table for table in tables if table.index[0] <= date), None)
        if table is None:
            return np.ones(len(assets)) / len(assets)
        known = table.loc[:date].iloc[-1]
        return known.reindex(rolling.columns).fillna(0).values

    return weights, tables[-1].index[0]


def evaluate_strategy(name):
    """Backtest one strategy, and measure it from the first connectedness portfolio."""
    from strategies.dynamic_universe import STRATEGIES, backtest_growing, load_growing_prices

    mcp_weights, start = connectedness_weights()
    strategies = {**STRATEGIES, "Minimum variance": (minimum_variance_weights, 5, {}),
                  "Minimum connectedness": (mcp_weights, 5, {})}
    weight_function, step, parameters = strategies[name]
    prices = load_growing_prices()
    value, allocations, _ = backtest_growing(prices, weight_function, step, **parameters)

    # same period for all the strategies
    allocations = allocations.loc[start:]
    value = value.loc[allocations.index[0]:]
    traded = evaluation.traded_shares(allocations, prices)
    fixed, proportional = evaluation.break_even_costs(value, traded)
    years = (value.index[-1] - value.index[0]).days / 365.25
    return value, {**compute_metrics(value, name, allocations),
                   "Turnover per rebalancing": traded.mean(), "Turnover per year": traded.sum() / years,
                   "Break-even fixed cost (bp)": fixed, "Break-even proportional cost (bp)": proportional}


def run_portfolios():
    from strategies.dynamic_universe import STRATEGIES

    folder = RESULTS / "portfolios"
    folder.mkdir(parents=True, exist_ok=True)
    strategies = [*STRATEGIES, "Minimum variance", "Minimum connectedness"]
    with ProcessPoolExecutor() as pool:
        evaluated = dict(zip(strategies, pool.map(evaluate_strategy, strategies)))
    values = {name: value for name, (value, _) in evaluated.items()}
    results = {name: result for name, (_, result) in evaluated.items()}

    values = pd.DataFrame(values)
    returns = values.pct_change().iloc[1:]
    market = load_prices()["S&P_500"].pct_change().loc[returns.index]
    for name in strategies:
        results[name]["Hedging effectiveness vs S&P 500"] = hedging.hedging_effectiveness(returns[name], market)
        difference, p_value = (0, np.nan) if name == "Equal weights (weekly)" else \
            evaluation.sharpe_test(returns[name], returns["Equal weights (weekly)"])
        results[name]["Sharpe minus equal weights"] = difference
        results[name]["p-value"] = p_value
    values.round(2).to_csv(folder / "values.csv")
    pd.DataFrame(results).T.round(4).to_csv(folder / "comparison.csv")


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "connectedness":
        for input_name in ([sys.argv[2]] if len(sys.argv) > 2 else INPUTS):
            for universe in ([sys.argv[3]] if len(sys.argv) > 3 else UNIVERSES):
                run_connectedness(input_name, universe)
    elif step == "hedging":
        run_hedging()
    elif step == "portfolios":
        run_portfolios()
