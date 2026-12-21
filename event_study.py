"""Event study: did each asset move abnormally after a bank failure or a crash?

Abnormal return = daily return - usual mean return of the asset, estimated before the event.
CAR = sum of the abnormal returns over the first 1, 5 or 20 trading days, event day included.

Volatility was already high before September 2008, and all the assets share the same date.
A standard t-test would find too many significant effects, so the test used here is:
1. divide each CAR by the recent volatility of the asset (known the day before the event);
2. compare it with the same ratio on all the other dates of the asset (empirical p-value);
3. compare the number of significant assets with the number found on the other dates.

Run from the project root, after data_universe.py: python event_study.py
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from data_loading import FOLDER
from strategies.dynamic_universe import load_growing_prices

EVENTS = {"Lehman": "2008-09-15", "SVB": "2023-03-10", "Covid": "2020-02-24"}
HORIZONS = [1, 5, 20]
ESTIMATION = 250       # the usual return is measured from 250 to 31 trading days before
GAP = 30
MIN_DAYS = 120         # an asset needs at least 120 returns in this period
DECAY = 0.94           # RiskMetrics weight for the recent volatility
EXCLUSION = 60         # trading days around the events that are not used as normal dates
LEVEL = 0.05


def usual_return(returns):
    """Mean daily return from 250 to 31 days before each date."""
    return returns.shift(GAP + 1).rolling(ESTIMATION - GAP, min_periods=MIN_DAYS).mean()


def recent_volatility(returns):
    """Exponentially weighted volatility, using the data up to the day before each date."""
    variance = (returns ** 2).ewm(alpha=1 - DECAY, min_periods=60).mean()
    return np.sqrt(variance).shift(1)


def cumulative_abnormal_returns(returns, horizon):
    """CAR of the window that starts at each date."""
    future_sum = returns.rolling(horizon).sum().shift(-(horizon - 1))
    return future_sum - horizon * usual_return(returns)


def study(returns, horizon):
    """Return the table of each event and the test on the number of significant assets."""
    car = cumulative_abnormal_returns(returns, horizon)
    score = car / (recent_volatility(returns) * np.sqrt(horizon))

    # normal dates: far from the three events
    normal = pd.Series(True, index=returns.index)
    for date in EVENTS.values():
        position = returns.index.get_loc(pd.Timestamp(date))
        normal.iloc[max(0, position - EXCLUSION):position + EXCLUSION + 1] = False
    normal_scores = score[normal].abs()

    # limit above which an asset is significant at 5%, from its own normal dates
    limits = normal_scores.quantile(1 - LEVEL)

    tables, summary = {}, []
    for event, date in EVENTS.items():
        date = pd.Timestamp(date)
        assets = score.columns[score.loc[date].notna()]
        event_scores = score.loc[date, assets]
        p_values = ((normal_scores[assets] >= event_scores.abs()).sum() + 1) / (normal_scores[assets].count() + 1)
        significant = event_scores.abs() > limits[assets]

        # same count on the normal dates on which all these assets have data
        available = normal_scores[assets].dropna()
        normal_counts = (available > limits[assets]).sum(axis=1)

        # for comparison: standard t-test with the volatility of the estimation period
        past = returns[assets].shift(GAP + 1).rolling(ESTIMATION - GAP, min_periods=MIN_DAYS).std().loc[date]
        standard = (car.loc[date, assets] / (past * np.sqrt(horizon))).abs() > 1.96

        tables[event] = pd.DataFrame({"CAR": car.loc[date, assets], "score": event_scores,
                                      "p_value": p_values, "significant": significant})
        summary.append({"event": event, "horizon": horizon, "assets": len(assets),
                        "significant": int(significant.sum()),
                        "expected": round(LEVEL * len(assets), 1),
                        "share_of_normal_dates_with_as_many": (normal_counts >= significant.sum()).mean(),
                        "normal_dates": len(available),
                        "significant_standard_test": int(standard.sum()),
                        "median_CAR": car.loc[date, assets].median()})
    return tables, summary


def recovery_days(prices, date, first_days=60):
    """Trading days needed to come back to the price of the day before the event.

    Counted from the event, after the lowest price of the first 60 days, so a short rebound
    before the low is not a recovery. Empty if the asset never came back.
    """
    position = prices.index.get_loc(pd.Timestamp(date))
    before = prices.iloc[position - 1].dropna()
    result = {}
    for asset, price in before.items():
        path = prices[asset].iloc[position:].values
        low = path[:first_days].argmin()
        back = np.flatnonzero(path[low:] >= price)
        result[asset] = low + back[0] + 1 if len(back) else np.nan
    return pd.Series(result)


def run(prices):
    returns = prices.pct_change(fill_method=None).iloc[1:]
    results, summary = [], []
    for horizon in HORIZONS:
        tables, lines = study(returns, horizon)
        summary += lines
        price_change = prices.shift(-(horizon - 1)) / prices.shift(1) - 1
        for event, table in tables.items():
            table.insert(0, "price_change", price_change.loc[EVENTS[event], table.index])
            results.append(table.rename_axis("asset").reset_index().assign(event=event, horizon=horizon))
    return pd.concat(results, ignore_index=True), pd.DataFrame(summary)


def plot_ranking(results, event, horizon, file):
    """Bar chart of the CAR of every asset, significant ones in blue."""
    table = results[(results["event"] == event) & (results["horizon"] == horizon)].sort_values("CAR", ascending=False)
    fig, ax = plt.subplots(figsize=(9, 11))
    for significant, color, label in [(True, "#2a78d6", "Significant at 5%"), (False, "#c3c2bd", "Not significant")]:
        ax.barh(table["asset"], table["CAR"].where(table["significant"] == significant) * 100,
                color=color, height=0.7, label=label)
    ax.axvline(0, color="#55534e", linewidth=1)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:+.0f}%")
    ax.set_title(f"{event}: abnormal return of each asset over {horizon} trading days", loc="left")
    ax.grid(axis="x", color="#ecebe8")
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.margins(y=0.01)
    ax.legend(frameon=False, loc="lower left")
    fig.tight_layout()
    fig.savefig(file, dpi=150)


def plot_paths(prices, assets, file, before=10, after=60):
    """Price change since the day before each event, one panel per event."""
    fig, axes = plt.subplots(1, len(EVENTS), figsize=(13, 5), sharey=True)
    for ax, (event, date) in zip(axes, EVENTS.items()):
        position = prices.index.get_loc(pd.Timestamp(date))
        window = prices.iloc[position - 1 - before:position + after]
        change = (window / prices.iloc[position - 1] - 1) * 100
        for (asset, label), color in zip(assets.items(), ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]):
            ax.plot(np.arange(-before, after + 1), change[asset], color=color, linewidth=2, label=label)
        ax.axvline(0, color="#898781", linewidth=1, linestyle=":")
        ax.set_title(f"{event} ({date})", loc="left")
        ax.set_xlabel("Trading days (0 = day before the event)")
        ax.grid(axis="y", color="#ecebe8")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].yaxis.set_major_formatter(lambda y, _: f"{y:+.0f}%")
    fig.legend(*axes[0].get_legend_handles_labels(), frameon=False, ncol=len(assets), loc="lower center")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(file, dpi=150)


if __name__ == "__main__":
    prices = load_growing_prices()
    results, summary = run(prices)
    recovery = pd.DataFrame({event: recovery_days(prices, date) for event, date in EVENTS.items()})

    folder = FOLDER / "results"
    results.round(4).to_csv(folder / "event_study.csv", index=False)
    summary.round(4).to_csv(folder / "event_study_summary.csv", index=False)
    recovery.rename_axis("asset").to_csv(folder / "event_study_recovery_days.csv")
    plot_ranking(results, "Lehman", 20, FOLDER / "figures" / "event_study_lehman.png")
    plot_paths(prices, {"S&P_500": "S&P 500", "USFinancials": "US financials", "Gold": "Gold",
                        "USTreasury20Y": "US Treasuries 20Y+"}, FOLDER / "figures" / "event_study_paths.png")

    print(summary.round(4).to_string(index=False))
    print(recovery.to_string())
