"""Periods when an asset is traded much more than usual for a long time, and what its price does.

A period starts when the average volume of the last 20 days reaches 2 times the usual volume, and
ends when it falls below 1.5 times. The usual volume is the median of the 250 days before these 20
days. It is a long period once it has lasted 60 trading days: this is the signal date, and what
follows is measured from the next day, so nothing uses the future.

Run from the project root, after asset_study.py: python volume_episodes.py
"""
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from asset_study import ASSETS, load_volumes
from strategies.dynamic_universe import load_growing_prices

DAYS = 20
START, END = 2.0, 1.5
LONG = 60
HORIZONS = (60, 120)
UP, DOWN, INK, GREY = "#2a78d6", "#e34948", "#0b0b0b", "#898781"
CRISES = {"Lehman": "2008-09-15", "Covid": "2020-02-24", "SVB": "2023-03-10"}
CASES = [("USFinancials", "US financials, before Lehman", "2006-06", "2009-06"),
         ("USHomebuilders", "US homebuilders, before Lehman", "2006-06", "2009-06"),
         ("USRegionalBanks", "US regional banks, around SVB", "2022-06", "2024-03"),
         ("Bitcoin", "Bitcoin, 2016 to 2018", "2016-06", "2018-12")]


def volume_ratio(volumes):
    usual = volumes.shift(DAYS).rolling(250, min_periods=120).median()
    return volumes.rolling(DAYS, min_periods=14).mean() / usual


def find_periods(ratio, prices):
    """All the long periods. The first day is the day when the 20-day average reaches the threshold."""
    rows = []
    for asset in ratio:
        first = None
        values = ratio[asset].values
        for i, value in enumerate(values):
            if first is None and value >= START:
                first = i
            ended = first is not None and not value >= END
            if first is not None and (ended or i == len(values) - 1):
                if i - first >= LONG:
                    path = prices[asset].iloc[max(first - 1, 0):i + 1]
                    rows.append({"asset": asset, "first_day": ratio.index[first],
                                 "signal": ratio.index[first + LONG - 1], "last_day": ratio.index[i],
                                 "trading_days": i - first + 1, "still_open": not ended,
                                 "highest_ratio": np.nanmax(values[first:i + 1]),
                                 "price_change": 100 * (path.iloc[-1] / path.iloc[0] - 1),
                                 "change_at_signal": 100 * (path.iloc[LONG] / path.iloc[0] - 1)})
                first = None
    return pd.DataFrame(rows)


def what_follows(prices, horizon):
    """Return, volatility and large fall over the next days, for every asset and date."""
    daily = prices.pct_change(fill_method=None)
    entry = prices.shift(-1)
    lowest = prices.iloc[::-1].rolling(horizon).min().iloc[::-1].shift(-2)
    usual = daily.rolling(250, min_periods=120).std()
    return {"return": 100 * (prices.shift(-1 - horizon) / entry - 1),
            "volatility": daily.rolling(horizon).std().shift(-1 - horizon) / usual,
            "fall_20": 100 * (lowest / entry - 1 <= -0.2).where(lowest.notna() & entry.notna()).astype(float)}


def test_signal(prices, periods, ratio):
    """After the signal, compared with the average of the same asset on all its dates.

    Signals of the same quarter count as one observation, because the assets move together.
    """
    rows = []
    groups = {"all": periods.index == periods.index, "price up at the signal": periods.change_at_signal > 0,
              "price down at the signal": periods.change_at_signal < 0}
    for horizon in HORIZONS:
        for name, table in what_follows(prices, horizon).items():
            ordinary = table.where(ratio.notna()).mean()
            for group, chosen in groups.items():
                found = periods[chosen]
                value = pd.Series([table.at[d, a] for d, a in zip(found.signal, found.asset)], index=found.index)
                gap = (value - found.asset.map(ordinary)).dropna()
                quarters = gap.groupby(found.signal.dt.to_period("Q")).mean().dropna()
                rows.append({"horizon": horizon, "measure": name, "group": group, "periods": len(gap),
                             "after_signal": value.mean(), "ordinary": found.asset.map(ordinary)[gap.index].mean(),
                             "median_gap": gap.median(), "quarters": len(quarters),
                             "t": quarters.mean() / quarters.std() * np.sqrt(len(quarters))})
    return pd.DataFrame(rows)


def clean(axis):
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["left", "bottom"]].set_color("#c3c2b7")
    axis.tick_params(colors=GREY, labelsize=8.5)
    axis.grid(axis="y", color="#e1e0d9", linewidth=0.7)
    axis.set_axisbelow(True)


def plot_cases(prices, ratio, periods):
    figure, axes = plt.subplots(4, 2, figsize=(13, 12), gridspec_kw={"height_ratios": [2, 1.1, 2, 1.1]})
    for k, (asset, title, start, end) in enumerate(CASES):
        top, bottom = axes[2 * (k // 2), k % 2], axes[2 * (k // 2) + 1, k % 2]
        price, volume = prices.loc[start:end, asset], ratio.loc[start:end, asset]
        top.plot(100 * price / price.iloc[0], color=INK, linewidth=1.6)
        bottom.plot(volume, color=INK, linewidth=1.6)
        bottom.axhline(1, color=GREY, linewidth=0.8)
        bottom.axhline(START, color=GREY, linewidth=0.8, linestyle=(0, (4, 3)))
        for axis in (top, bottom):
            clean(axis)
            for _, row in periods[periods.asset == asset].iterrows():
                if row.last_day > price.index[0] and row.first_day < price.index[-1]:
                    axis.axvspan(max(row.first_day, price.index[0]), min(row.last_day, price.index[-1]),
                                 color=UP if row.price_change > 0 else DOWN, alpha=0.16, linewidth=0)
            for name, date in CRISES.items():
                if price.index[0] < pd.Timestamp(date) < price.index[-1]:
                    axis.axvline(pd.Timestamp(date), color=INK, linewidth=1, linestyle=":")
                    if axis is top:
                        axis.text(pd.Timestamp(date), 1.0, f" {name}", transform=axis.get_xaxis_transform(),
                                  fontsize=8.5, va="top", color=INK)
            axis.set_xlim(price.index[0], price.index[-1])
            axis.xaxis.set_major_locator(mdates.MonthLocator((1, 7)))
            axis.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
        if asset == "Bitcoin":
            top.set_yscale("log")
        top.set_title(title, loc="left", fontsize=11, color=INK)
        top.set_ylabel("Price (start = 100)" + (", log" if asset == "Bitcoin" else ""), fontsize=8.5, color=GREY)
        bottom.set_ylabel("Volume / usual", fontsize=8.5, color=GREY)
        bottom.set_ylim(0)
    figure.suptitle("Long periods of high volume (shaded): blue if the price rose over the period, red if it fell",
                    x=0.01, ha="left", fontsize=13, color=INK)
    figure.tight_layout(rect=(0, 0, 1, 0.98))
    figure.savefig("figures/volume_episodes_cases.png", dpi=170)
    plt.close(figure)


def plot_timeline(periods, ratio):
    names = [a for a in ASSETS if a in ratio][::-1]
    figure, axis = plt.subplots(figsize=(13, 11))
    clean(axis)
    for y, asset in enumerate(names):
        known = ratio[asset].dropna().index
        axis.plot([known[0], known[-1]], [y, y], color="#e1e0d9", linewidth=1, zorder=1)
        for _, row in periods[periods.asset == asset].iterrows():
            axis.barh(y, row.last_day - row.first_day, left=row.first_day, height=0.62,
                      color=UP if row.price_change > 0 else DOWN, zorder=2)
    for name, date in CRISES.items():
        axis.axvline(pd.Timestamp(date), color=INK, linewidth=1, linestyle=":", zorder=3)
        axis.text(pd.Timestamp(date), len(names) - 0.1, f" {name}", fontsize=9, color=INK)
    axis.set_yticks(range(len(names)), names)
    axis.set_ylim(-0.7, len(names) + 0.8)
    axis.set_xlim(ratio.index[0], ratio.index[-1])
    axis.grid(False)
    axis.xaxis.set_major_locator(mdates.YearLocator(2))
    axis.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=UP), plt.Rectangle((0, 0), 1, 1, color=DOWN)],
                labels=["price rose over the period", "price fell over the period"], ncol=2, frameon=False,
                loc="upper left", bbox_to_anchor=(0, -0.035), fontsize=9.5)
    axis.set_title("When each asset was traded much more than usual for at least 60 trading days", loc="left",
                   fontsize=13, pad=14, color=INK)
    figure.tight_layout()
    figure.savefig("figures/volume_episodes_timeline.png", dpi=170)
    plt.close(figure)


if __name__ == "__main__":
    prices = load_growing_prices()[ASSETS]
    volumes, _ = load_volumes(prices.index)
    prices = prices[volumes.columns]
    ratio = volume_ratio(volumes)
    periods = find_periods(ratio, prices)
    table = test_signal(prices, periods, ratio)
    periods.round(2).to_csv("results/volume_episodes.csv", index=False)
    table.round(3).to_csv("results/volume_episodes_test.csv", index=False)
    plot_cases(prices, ratio, periods)
    plot_timeline(periods, ratio)
    print(f"{len(periods)} long periods, {periods.asset.nunique()} assets, "
          f"price up in {100 * (periods.price_change > 0).mean():.0f}%")
    print(table.round(2).to_string(index=False))
