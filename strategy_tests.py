"""Are the strategies really better than equal weights, once the number of trials is counted?

Runs every strategy of strategies/dynamic_universe.py, plus the minimum variance portfolio, and writes:
- results/strategy_tests.csv: metrics, turnover, Deflated Sharpe Ratio, and test against equal weights
- results/strategy_tests_periods.csv: Sharpe ratio by period
- figures/strategy_tests.png

Run from the project root, after data_universe.py: python strategy_tests.py
"""
from concurrent.futures import ProcessPoolExecutor

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from article_metrics.portfolio_evaluation import break_even_costs, sharpe_test, traded_shares
from data_loading import FOLDER
from metrics import compute_metrics, deflated_sharpe, expected_best_sharpe
from strategies.dynamic_universe import STRATEGIES, backtest_growing, load_growing_prices
from strategies.eigen_markowitz import markowitz

BENCHMARK = "Equal weights (weekly)"
RISK_FREE_RATE = 0.017      # assumed average annual rate, used as a second case next to 0
# number of strategies tried in the project on these data: the 12 below, 8 variants of the
# eigenvector strategy, 2 other windows of Eigen-diversified, and minimum connectedness
NB_TRIALS = 23
PERIODS = {"2002-2009": ("2002", "2009"), "2010-2019": ("2010", "2019"), "2020-2026": ("2020", "2026")}


def minimum_variance_weights(rolling, moments, assets):
    return markowitz(np.zeros(len(assets)), rolling.cov().values * 252, 1)


ALL_STRATEGIES = {**STRATEGIES, "Minimum variance": (minimum_variance_weights, 5, {})}


def evaluate(name):
    weight_function, step, parameters = ALL_STRATEGIES[name]
    prices = load_growing_prices()
    value, allocations, _ = backtest_growing(prices, weight_function, step, **parameters)
    results = compute_metrics(value, name, allocations, returns=prices.pct_change(fill_method=None).iloc[1:])
    traded = traded_shares(allocations, prices)
    results["Turnover per year"] = traded.sum() / ((value.index[-1] - value.index[0]).days / 365.25)
    results["Break-even cost (bp)"] = break_even_costs(value, traded)[1]
    weights = allocations.div(allocations.sum(axis=1), axis=0)
    results["Mean weight of US Treasuries 1-3Y"] = weights["USTreasury1_3Y"].mean()
    return value, results


def holm(p_values):
    """Holm correction: p-values that stay valid when several strategies are tested together."""
    ordered = p_values.sort_values()
    corrected = (ordered * np.arange(len(ordered), 0, -1)).cummax().clip(upper=1)
    return corrected.reindex(p_values.index)


def test_strategies(returns, risk_free_rate):
    """Deflated Sharpe Ratio of each strategy, and test of its Sharpe ratio against equal weights."""
    excess = returns - risk_free_rate / 252
    sharpe = excess.mean() / excess.std()
    others = [name for name in excess if name != BENCHMARK]
    p_values = pd.Series({name: sharpe_test(excess[name], excess[BENCHMARK])[1] for name in others})
    print(f"Risk-free rate {risk_free_rate:.1%}: best annual Sharpe ratio expected by luck:",
          {n: round(expected_best_sharpe(sharpe, n) * np.sqrt(252), 2) for n in (len(sharpe), NB_TRIALS, 100)})
    return pd.DataFrame({
        "Sharpe": sharpe * np.sqrt(252),
        "Deflated Sharpe": {name: deflated_sharpe(excess[name], sharpe, NB_TRIALS) for name in excess},
        "p-value vs equal weights": p_values,
        "p-value, Holm": holm(p_values),
    }).reindex(excess.columns)


def plot_values(values, file):
    shown = {BENCHMARK: ("Equal weights", "#52514e"), "Eigen-diversified": ("Eigen-diversified", "#1baf7a"),
             "Markowitz (lambda = 10)": ("Markowitz (λ = 10)", "#eda100"),
             "NCO-Markowitz (lambda = 10)": ("NCO-Markowitz (λ = 10)", "#eb6834"),
             "HRP": ("HRP", "#2a78d6"), "NCO (minimum variance)": ("NCO (minimum variance)", "#4a3aa7")}
    figure, axis = plt.subplots(figsize=(10, 5))
    for name, (label, color) in shown.items():
        axis.plot(values[name] / 1000, color=color, linewidth=1.6, label=label)
    axis.set_yscale("log")
    axis.set_yticks([100, 200, 500, 1000], ["100", "200", "500", "1,000"])
    axis.minorticks_off()
    axis.set_ylabel("Thousand dollars (log scale)")
    axis.set_title("Value of $100,000 invested in June 2002, before fees", loc="left")
    axis.grid(axis="y", color="#ecebe6")
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(frameon=False, loc="upper left")
    figure.savefig(file, dpi=180, bbox_inches="tight")


if __name__ == "__main__":
    with ProcessPoolExecutor() as pool:
        evaluated = dict(zip(ALL_STRATEGIES, pool.map(evaluate, ALL_STRATEGIES)))
    values = pd.DataFrame({name: value for name, (value, _) in evaluated.items()})
    returns = values.pct_change().iloc[1:]
    table = pd.DataFrame({name: results for name, (_, results) in evaluated.items()}).T.drop(columns="Sharpe")
    for rate in (0, RISK_FREE_RATE):
        table = table.join(test_strategies(returns, rate).add_suffix(f" (rf {rate:.1%})"))
    periods = pd.DataFrame({name: returns.loc[start:end].mean() / returns.loc[start:end].std() * np.sqrt(252)
                            for name, (start, end) in PERIODS.items()})

    table.round(4).to_csv(FOLDER / "results" / "strategy_tests.csv")
    periods.round(2).to_csv(FOLDER / "results" / "strategy_tests_periods.csv")
    plot_values(values, FOLDER / "figures" / "strategy_tests.png")
    print(table.T.round(3).to_string())
    print(periods.round(2).to_string())
