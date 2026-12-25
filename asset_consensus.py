"""Which assets does each method point to, why, and do the methods agree?

Every 20 trading days since 2002, each method gives a score to each asset, using only the data
up to that date: 1 = its favourite asset, 0 = the one it avoids most. Then:
- "why": correlation of the scores with simple characteristics of the assets
- "agreement": number of methods that put the asset in their top third
- "check": what the group chosen with the past only does afterwards

Needs universe_50/ (data_universe.py) and article_results/ (python -m article_metrics.run connectedness).
Run from the project root: python asset_consensus.py (less than 1 minute)
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from data_loading import FOLDER
from strategies.betweenness import mst_betweenness
from strategies.dynamic_universe import (PairwiseMoments, hierarchical_risk_parity_weights, load_growing_prices,
                                         nco_markowitz_weights, nco_minimum_variance_weights)
from strategies.eigen_diversified import common_movement_correlation

WINDOW, STEP = 120, 20
NB_VOTES = 4                # an asset is in the common group if at least 4 of the 6 methods favour it
EVENTS = {"Lehman": "2008-09-12", "Covid": "2020-02-19", "SVB": "2023-03-08"}      # last close before the shock


def load_net():
    """Volatility sent minus received (NET), in the largest universe known at each date."""
    tables = [pd.read_csv(FOLDER / "article_results" / "connectedness" / f"volatility_daily_{universe}" / "NET.csv",
                          index_col=0, parse_dates=True) for universe in ("50_assets", "45_assets", "29_assets")]

    def net_at(date):
        table = next((table for table in tables if table.index[0] <= date), None)
        return None if table is None else table.loc[:date].iloc[-1]
    return net_at


def measure(returns, dates):
    """Return the scores of each method and the characteristics of the assets, at each date."""
    enough_data = (returns.notna().cumsum() >= WINDOW).values
    moments, net_at = PairwiseMoments(returns), load_net()
    scores, characteristics = {}, {}
    for date in dates:
        end = returns.index.get_loc(date) + 1
        assets = np.flatnonzero(enough_data[end - 1])
        moments.update(end)
        rolling = returns.iloc[end - WINDOW:end, assets]
        common = common_movement_correlation(rolling)
        raw = pd.DataFrame({
            "HRP": hierarchical_risk_parity_weights(rolling, moments, assets),
            "NCO (minimum variance)": nco_minimum_variance_weights(rolling, moments, assets),
            "NCO-Markowitz": nco_markowitz_weights(rolling, moments, assets),
            "Eigen-diversified": -common,
            "Network (not central)": -mst_betweenness(rolling).reindex(rolling.columns),
        }, index=rolling.columns)
        net = net_at(date)
        raw["Volatility (receives)"] = np.nan if net is None else -net.reindex(raw.index)
        # the optimisers give almost 0 to many assets: these are ties, not a ranking
        optimised = ["NCO (minimum variance)", "NCO-Markowitz"]
        raw[optimised] = raw[optimised].where(raw[optimised] > 1e-3, 0)
        rank = raw.rank()
        scores[date] = (rank - 1) / (rank.notna().sum() - 1)

        mu, _ = moments.get(assets)
        characteristics[date] = pd.DataFrame({"Volatility": rolling.std() * np.sqrt(252),
                                              "Correlation with the common movement": common,
                                              "Past return": mu * 252}, index=rolling.columns)
    return pd.concat(scores, names=["Date", "Asset"]), pd.concat(characteristics, names=["Date", "Asset"])


def votes(scores):
    """Number of methods that put each asset in their top third, and in their bottom third."""
    return pd.DataFrame({"Votes for": (scores > 2 / 3).sum(axis=1), "Votes against": (scores < 1 / 3).sum(axis=1)})


def expected_by_chance(scores, draws=5000, seed=42):
    """Number of assets with NB_VOTES votes or more if the methods had nothing in common.

    The scores of each method are shuffled between the assets. Return the mean and the
    95th percentile over the draws, for the votes for and against.
    """
    rng = np.random.default_rng(seed)
    shuffled = [votes(pd.DataFrame({name: rng.permutation(scores[name]) for name in scores})) for _ in range(draws)]
    sizes = pd.DataFrame([(draw >= NB_VOTES).sum() for draw in shuffled])
    return pd.DataFrame({"mean": sizes.mean(), "95th percentile": sizes.quantile(0.95)})


def plot_scores(table, file, title="Which assets does each method favour? Average 2002-2026",
                note="100 = its favourite asset (blue), 0 = the one it avoids most (orange). "
                     "Assets sorted by mean score.", columns=None):
    """Heatmap of the mean scores: one row per asset, one column per method."""
    methods = ["HRP", "NCO (minimum variance)", "NCO-Markowitz", "Eigen-diversified",
               "Network (not central)", "Volatility (receives)"]
    scores = table.sort_values("Mean score", ascending=False)[methods] * 100
    colors = LinearSegmentedColormap.from_list("", ["#eb6834", "#f0efec", "#2a78d6"])
    figure, axis = plt.subplots(figsize=(9, 14))
    axis.pcolormesh(scores, cmap=colors, vmin=0, vmax=100, edgecolors="white", linewidth=1.5)
    for row, values in enumerate(scores.values):
        for column, value in enumerate(values):
            axis.text(column + 0.5, row + 0.5, f"{value:.0f}", ha="center", va="center", fontsize=8.5,
                      color="white" if abs(value - 50) > 38 else "#0b0b0b")
    axis.set_xticks(np.arange(scores.shape[1]) + 0.5, columns or [name.replace(" (", "\n(") for name in scores])
    axis.set_yticks(np.arange(len(scores)) + 0.5, [name.replace("_", " ") for name in scores.index])
    axis.invert_yaxis()
    axis.xaxis.tick_top()
    axis.tick_params(length=0, labelsize=9.5)
    axis.spines[:].set_visible(False)
    axis.set_title(title, loc="left", fontsize=13, pad=52)
    axis.text(0, 1.036, note, transform=axis.transAxes, fontsize=9, color="#52514e")
    figure.savefig(file, dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    prices = load_growing_prices()
    returns = prices.pct_change(fill_method=None).iloc[1:]
    dates = list(returns.index[WINDOW - 1::STEP])
    dates = sorted({*dates, *pd.to_datetime(list(EVENTS.values()))})
    scores, characteristics = measure(returns, dates)

    average = scores.groupby("Asset").mean()
    chance = expected_by_chance(average)
    average = average.join(votes(average)).assign(**{"Mean score": average.mean(axis=1)})
    print((average[["Votes for", "Votes against"]] >= NB_VOTES).sum().to_string(), "\nby chance\n", chance.to_string())
    by_asset = characteristics.groupby("Asset").mean()
    table = average.join(by_asset).sort_values("Mean score", ascending=False)
    table.round(3).to_csv(FOLDER / "results" / "asset_consensus.csv")
    plot_scores(table, FOLDER / "figures" / "asset_consensus.png")
    print(table.round(2).to_string())

    # why: rank correlation at each date, then averaged over the dates
    why = pd.DataFrame({name: scores.groupby("Date").apply(
        lambda day: day.corrwith(characteristics.loc[day.index, name], method="spearman")).mean()
        for name in characteristics})
    why.round(2).to_csv(FOLDER / "results" / "asset_consensus_why.csv")
    print(why.round(2).to_string())
    between = sum(day.corr("spearman").fillna(0) for _, day in scores.loc["2005":].groupby("Date")) \
        / scores.loc["2005":].index.get_level_values(0).nunique()
    between.round(2).to_csv(FOLDER / "results" / "asset_consensus_links.csv")
    print(between.round(2).to_string())

    # check: the group chosen with the past only, and what it does afterwards (20 trading days)
    complete = scores.dropna(subset=["Volatility (receives)"])
    count = votes(complete)
    rows = {}
    for date in complete.index.get_level_values(0).unique():
        position = prices.index.get_loc(date)
        if position + 20 >= len(prices):
            continue
        day = count.loc[date]
        change = (prices.iloc[position + 20] / prices.iloc[position] - 1)[day.index]
        volatility = (returns.iloc[position:position + 20].std() * np.sqrt(252))[day.index]
        groups = {"favoured": day["Votes for"] >= NB_VOTES, "avoided": day["Votes against"] >= NB_VOTES}
        groups["others"] = ~(groups["favoured"] | groups["avoided"])
        rows[date] = {"S&P 500": change["S&P_500"]}
        for name, group in groups.items():
            rows[date].update({f"Assets, {name}": group.sum(), f"Change, {name}": change[group].mean(),
                               f"Volatility, {name}": volatility[group].median()})
        for name in ("favoured", "avoided"):
            rows[date][f"Names, {name}"] = ", ".join(day.index[groups[name]])
    check = pd.DataFrame.from_dict(rows, orient="index")
    check.round(4).to_csv(FOLDER / "results" / "asset_consensus_check.csv", index_label="Date")
    regular = check.drop(pd.to_datetime(list(EVENTS.values())))
    print(check.loc[list(EVENTS.values())].round(3).T.to_string())
    print(regular.select_dtypes("number").mean().round(4).to_string())
    print("worst 10% of the months of the S&P 500")
    print(regular[regular["S&P 500"] <= regular["S&P 500"].quantile(0.1)].select_dtypes("number").mean().round(4).to_string())
    for vote in count:
        member = (count[vote] >= NB_VOTES).unstack().astype(float)
        print(f"{vote}: share of the dates in the group\n", member.mean().nlargest(15).round(2).to_string())
