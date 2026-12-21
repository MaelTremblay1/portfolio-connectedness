"""Do large failures spread to the other markets, or is Lehman an exception?

Same event study as event_study.py, on all the failures of US companies and banks with at least
40 billion dollars of assets since 2002. The rule is fixed before looking at the results, so the
sample is not limited to the failures known for their consequences. Wirecard and FTX are smaller:
they are shown, but not used in the averages.

Run from the project root, after data_universe.py and shock_transmission.py: python failures_study.py
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from data_loading import FOLDER
from event_study import EVENTS, EXCLUSION, HORIZONS, LEVEL, recent_volatility, usual_return
from shock_transmission import before_after
from strategies.dynamic_universe import load_growing_prices

# First trading day after the news, and assets at the time of the failure (billions of dollars)
FAILURES = {
    "WorldCom": ("2002-07-22", 104), "Conseco": ("2002-12-18", 61), "Lehman": ("2008-09-15", 691),
    "Washington Mutual": ("2008-09-26", 328), "General Motors": ("2009-06-01", 91),
    "CIT": ("2009-11-02", 80), "MF Global": ("2011-10-31", 41), "Energy Future": ("2014-04-29", 41),
    "PG&E": ("2019-01-29", 71), "SVB": ("2023-03-10", 209), "First Republic": ("2023-05-01", 229),
}
OTHERS = {"Wirecard": ("2020-06-25", np.nan), "FTX": ("2022-11-11", np.nan)}
DRAWS = 20000


def significant_share(returns, horizon):
    """Share of the assets that move abnormally in the window that starts at each date.

    An asset is significant when its CAR, divided by its recent volatility, is larger than on 95%
    of its ordinary dates. The usual return is 0 when there is not enough data before (WorldCom).
    """
    future = returns.rolling(horizon).sum().shift(-(horizon - 1))
    score = (future - horizon * usual_return(returns).fillna(0)) / (recent_volatility(returns) * np.sqrt(horizon))
    # same ordinary dates as in event_study.py
    ordinary = pd.Series(True, index=returns.index)
    for date in EVENTS.values():
        t = returns.index.get_loc(pd.Timestamp(date))
        ordinary.iloc[max(0, t - EXCLUSION):t + EXCLUSION + 1] = False
    limits = score[ordinary].abs().quantile(1 - LEVEL)
    known = score.notna()
    return (score.abs() > limits).astype(float).where(known).mean(axis=1), known.sum(axis=1), score


def market_before(prices):
    """State of the S&P 500 the day before each date: volatility (%) and fall from its one-year high (%)."""
    stocks = prices["S&P_500"]
    returns = stocks.pct_change()
    return pd.DataFrame({"volatility_before": 100 * np.sqrt(252) * recent_volatility(returns.to_frame()).iloc[:, 0],
                         "fall_before": 100 * (stocks / stocks.rolling(250, min_periods=60).max() - 1).shift(1)})


def placebo(share, dates, generator, spacing=21):
    """How often the same number of random dates has an average share at least as high."""
    values = share.dropna()
    observed = share.loc[dates].mean()
    draws = values.values[generator.integers(0, len(values), size=(DRAWS, len(dates)))].mean(axis=1)
    return observed, values.mean(), (draws >= observed).mean()


def plot_failures(table, everyday, file):
    """Share of the assets hit in 20 days, and change of the TCI, one line per failure."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.6), sharey=True)
    rows = np.arange(len(table))[::-1]
    for ax, column, title in ((axes[0], "share_20", "Assets that move abnormally in 20 days (%)"),
                              (axes[1], "tci_change", "Change of the TCI, 60 days before and after (points)")):
        factor = 100 if column == "share_20" else 1
        ax.barh(rows, table[column] * factor, height=0.62,
                color=["#c3c2bd" if name in OTHERS else "#2a78d6" for name in table.index])
        for row, value in zip(rows, table[column] * factor):
            text = "no data" if np.isnan(value) else f"{value:.0f}" if column == "share_20" else f"{round(value):+d}".replace("+0", "0")
            position = 0 if np.isnan(value) else value
            ax.annotate(text, (position, row), xytext=(-5 if position < 0 else 5, 0), textcoords="offset points",
                        va="center", ha="right" if position < 0 else "left", color="#2b2a27",
                        bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
        ax.set_title(title, loc="left", fontsize=11)
        ax.axvline(0, color="#898781", linewidth=1)
        ax.grid(axis="x", color="#ecebe8")
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.margins(x=0.1)
    axes[0].axvline(100 * everyday, color="#55534e", linestyle=":", linewidth=1.5)
    axes[0].text(100 * everyday + 1, -0.75, "average of all dates", fontsize=9, color="#55534e", va="center")
    axes[0].set_yticks(rows, [f"{name} ({date:%Y})" for name, date in zip(table.index, table["date"])])
    fig.tight_layout()
    fig.savefig(file, dpi=150)


if __name__ == "__main__":
    prices = load_growing_prices()
    returns = prices.pct_change(fill_method=None).iloc[1:]
    history = pd.read_csv(FOLDER / "results" / "shock_transmission_history.csv", index_col=0, parse_dates=True)
    before, after = before_after(history[["TCI"]])

    events = {**FAILURES, **OTHERS}
    dates = pd.to_datetime([date for date, _ in events.values()])
    table = pd.DataFrame({"date": dates, "assets_bn": [size for _, size in events.values()]}, index=list(events))
    shares = {}
    for horizon in HORIZONS:
        shares[horizon], number, _ = significant_share(returns, horizon)
        table["studied"] = number.loc[dates].values
        table[f"share_{horizon}"] = shares[horizon].loc[dates].values
        table[f"rank_{horizon}"] = [(shares[horizon].dropna() >= value).mean() for value in table[f"share_{horizon}"]]
    # the news can come before the filing: highest share when the window starts up to 20 days before
    earlier = shares[20].rolling(21).max()
    table["share_20_earlier"] = earlier.reindex(dates).values
    table["rank_20_earlier"] = [(earlier.dropna() >= value).mean() for value in table["share_20_earlier"]]
    table["sp500_20"] = (prices["S&P_500"].shift(-19) / prices["S&P_500"].shift(1) - 1).loc[dates].values
    table["tci_before"] = before["TCI"].reindex(dates).values
    table["tci_change"] = (after - before)["TCI"].reindex(dates).values
    table = table.join(market_before(prices), on="date").rename_axis("failure")

    generator = np.random.default_rng(0)
    groups = {"all": list(FAILURES),
              "without Lehman and Washington Mutual": [n for n in FAILURES if n not in ("Lehman", "Washington Mutual")]}
    tests = []
    for name, members in groups.items():
        for horizon in HORIZONS:
            observed, usual, p_value = placebo(shares[horizon], table.loc[members, "date"], generator)
            tests.append({"failures": name, "number": len(members), "horizon": horizon, "mean_share": observed,
                          "mean_share_all_dates": usual, "p_value": p_value})
    tests = pd.DataFrame(tests)

    table.round(4).to_csv(FOLDER / "results" / "failures_study.csv")
    tests.round(4).to_csv(FOLDER / "results" / "failures_study_tests.csv", index=False)
    plot_failures(table, shares[20].mean(), FOLDER / "figures" / "failures_study.png")
    print(table.round(2).to_string())
    print(tests.round(3).to_string(index=False))
