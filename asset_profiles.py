"""Which assets are safe havens, which are very volatile, and does the volume help to choose?

1. Each asset is measured on the worst weeks of the S&P 500 and on its falls of at least 15%.
2. The volume known at date t is compared with the return and the volatility of the next 20 days.

The classification uses the full history since 2002: it is a description. A strategy would have to
compute it again at each date with the past only.

Run from the project root, after asset_study.py: python asset_profiles.py
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from asset_study import ASSETS, CLASSES, load_volumes
from data_loading import FOLDER
from strategies.dynamic_universe import load_growing_prices

MARKET = "S&P_500"
WEEK = 5
WORST = 0.05            # share of the weeks of the S&P 500 used as bad weeks
FALL = 0.15             # smallest fall of the S&P 500 studied
VERY_VOLATILE = 35      # annualized volatility in %, almost twice the S&P 500
COLORS = {"Safe haven": "#1baf7a", "Partial haven": "#2a78d6", "Very volatile": "#eb6834", "Other": "#c3c2bd"}


def market_falls(index_prices):
    """Peak and lowest date of each fall of at least 15%."""
    falls, peak, low = [], index_prices.index[0], index_prices.index[0]
    for date, price in index_prices.items():
        if price >= index_prices[peak]:
            if index_prices[low] / index_prices[peak] - 1 <= -FALL:
                falls.append((peak, low))
            peak = low = date
        elif price < index_prices[low]:
            low = date
    if index_prices[low] / index_prices[peak] - 1 <= -FALL:
        falls.append((peak, low))
    return falls


def measure(prices, falls):
    """Volatility, behaviour on the worst weeks of the market, and return during its falls."""
    daily = prices.pct_change(fill_method=None)
    weekly = prices.iloc[::WEEK].pct_change(fill_method=None).iloc[1:]
    rows = {}
    for asset in prices:
        returns = weekly[asset].dropna()
        market = weekly.loc[returns.index, MARKET]
        bad = market <= market.quantile(WORST)
        rows[asset] = {"volatility": 100 * np.sqrt(252) * daily[asset].std(),
                       "bad_weeks": int(bad.sum()), "mean_in_bad_weeks": 100 * returns[bad].mean(),
                       "up_in_bad_weeks": 100 * (returns[bad] > 0).mean(),
                       "largest_fall": 100 * (prices[asset] / prices[asset].cummax() - 1).min()}
        for peak, low in falls:
            rows[asset][f"{peak:%Y-%m} to {low:%Y-%m}"] = 100 * (prices.at[low, asset] / prices.at[peak, asset] - 1)
    return pd.DataFrame(rows).T


def classify(table):
    """Safe haven: rises on average, and more than half of the time, in the bad weeks.
    Partial haven: loses less than 1% on average in these weeks, rises in more than half of the large
    falls, and is less volatile than the S&P 500. Very volatile: at least 35% a year."""
    falls = table[[column for column in table if " to " in column]]
    rises = (falls > 0).sum(axis=1) / falls.notna().sum(axis=1)
    haven = (table["mean_in_bad_weeks"] > 0) & (table["up_in_bad_weeks"] > 50)
    partial = ((table["mean_in_bad_weeks"] > -1) & (rises > 0.5)
               & (table["volatility"] < table.at[MARKET, "volatility"]))
    volatile = table["volatility"] >= VERY_VOLATILE
    return pd.Series(np.select([haven, partial, volatile], ["Safe haven", "Partial haven", "Very volatile"], "Other"),
                     index=table.index)


def volume_test(prices, volumes, horizon=20, days=5):
    """Rank correlation between the volume known at t and what follows, across the assets.

    One date every 20 days, so the periods do not overlap. The volume of the last 5 days is divided
    by the usual volume of the asset, and what follows starts at t+1.
    """
    returns = prices.pct_change(fill_method=None)
    ratio = volumes.rolling(days, min_periods=3).mean() / volumes.shift(days).rolling(250, min_periods=120).median()
    usual = returns.rolling(250, min_periods=120).std()
    following = {"next return": returns.rolling(horizon).sum().shift(-horizon),
                 "size of the next return": returns.rolling(horizon).sum().shift(-horizon).abs() / usual,
                 "next volatility": returns.rolling(horizon).std().shift(-horizon) / usual,
                 "return of the same days": returns.rolling(days).sum()}
    past_volatility = returns.rolling(horizon).std() / usual
    rows = []
    for name, table in following.items():
        values, controlled = [], []
        for date in prices.index[250:-horizon:horizon]:
            known = pd.concat([ratio.loc[date], table.loc[date], past_volatility.loc[date]], axis=1).dropna()
            if len(known) >= 15:
                (_, a, b), (_, _, c), _ = known.corr("spearman").values
                values.append(a)
                # partial correlation: what the volume adds to the recent volatility
                controlled.append((a - b * c) / np.sqrt((1 - b ** 2) * (1 - c ** 2)))
        row = {"compared with": name, "dates": len(values)}
        for label, numbers in (("", pd.Series(values)), ("_at_equal_past_volatility", pd.Series(controlled))):
            row[f"rank_correlation{label}"] = numbers.mean()
            row[f"t_statistic{label}"] = numbers.mean() / numbers.std() * np.sqrt(len(numbers))
        rows.append(row)
    return pd.DataFrame(rows)


def plot_profiles(table, file):
    """Volatility against the mean return in the worst weeks of the S&P 500."""
    fig, ax = plt.subplots(figsize=(12, 8))
    for profile, color in COLORS.items():
        group = table[table["profile"] == profile]
        ax.scatter(group["volatility"], group["mean_in_bad_weeks"], s=70, color=color, edgecolor="white",
                   linewidth=1, label=profile, zorder=3)
    for asset, row in table.iterrows():
        if row["profile"] != "Other" or asset in LABELLED:
            dx, dy = LABEL_SHIFTS.get(asset, (7, 0))
            ax.annotate(asset.replace("_", " "), (row["volatility"], row["mean_in_bad_weeks"]), xytext=(dx, dy),
                        textcoords="offset points", va="center", ha="right" if dx < 0 else "left", fontsize=9,
                        color="#2b2a27")
    ax.axhline(0, color="#898781", linewidth=1)
    ax.set_xscale("log")
    ax.set_xticks([2, 5, 10, 20, 35, 50, 100], ["2%", "5%", "10%", "20%", "35%", "50%", "100%"])
    ax.minorticks_off()
    ax.yaxis.set_major_formatter(lambda y, _: f"{y:+.0f}%" if y else "0%")
    ax.set_xlabel("Volatility per year (log scale)")
    ax.set_ylabel("Mean return in the 5% worst weeks of the S&P 500")
    ax.set_title("Safe havens hold or rise when the S&P 500 has its worst weeks", loc="left")
    ax.grid(color="#ecebe8")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower left")
    fig.tight_layout()
    fig.savefig(file, dpi=150)


LABELLED = ["S&P_500", "USHighYield", "USInvestmentGrade", "USInflationLinked", "USFinancials", "Walmart", "Corn"]
LABEL_SHIFTS = {"USInflationLinked": (-7, 6), "USInvestmentGrade": (-7, 0), "S&P_500": (-7, 0),
                "USFinancials": (-7, 0), "USHomebuilders": (-7, -8)}


if __name__ == "__main__":
    prices = load_growing_prices()[ASSETS]
    falls = market_falls(prices[MARKET])
    table = measure(prices, falls)
    table.insert(0, "profile", classify(table))
    classes = {asset: name for name, assets in CLASSES.items() for asset in assets}
    table.insert(1, "class", table.index.map(classes))
    table = table.sort_values("mean_in_bad_weeks", ascending=False).rename_axis("asset")

    volumes, _ = load_volumes(prices.index)
    test = volume_test(prices[volumes.columns], volumes)

    table.round(2).to_csv(FOLDER / "results" / "asset_profiles.csv")
    test.round(3).to_csv(FOLDER / "results" / "asset_volume_test.csv", index=False)
    plot_profiles(table.astype({"volatility": float, "mean_in_bad_weeks": float}),
                  FOLDER / "figures" / "asset_profiles.png")
    for profile in COLORS:
        print(f"{profile}: {', '.join(table.index[table['profile'] == profile])}")
    print(test.round(3).to_string(index=False))
