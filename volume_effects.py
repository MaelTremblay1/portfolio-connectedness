"""How does a high volume act? What happens before, during and after it. This is a description, not a signal.

Two measures make the assets comparable:
- volume: the volume of the day divided by the median of the 250 days before,
- move: the return of the day divided by the standard deviation of the 250 days before.

Run from the project root, after asset_study.py: python volume_effects.py
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from asset_study import ASSETS, load_volumes
from strategies.dynamic_universe import load_growing_prices
from volume_episodes import DOWN, GREY, INK, UP, clean

MARKET = "S&P_500"
CLASSES = {"below 0.5": (0, 0.5), "0.5 to 1": (0.5, 1), "1 to 1.5": (1, 1.5), "1.5 to 2": (1.5, 2),
           "2 to 3": (2, 3), "3 to 5": (3, 5), "above 5": (5, np.inf)}
PEAK = 3                # a volume peak: 3 times the usual volume, and none in the 20 days before
BEFORE, AFTER = 10, 40
LARGE = 1.5             # a large move, in usual standard deviations
WINDOW = 20


def load_measures():
    prices = load_growing_prices()[ASSETS]
    volumes, _ = load_volumes(prices.index)
    returns = prices[volumes.columns].pct_change(fill_method=None)
    volume = volumes / volumes.shift(1).rolling(250, min_periods=120).median()
    move = returns / returns.shift(1).rolling(250, min_periods=120).std()
    known = volume.gt(0) & move.notna()
    return volume.where(known), move.where(known)


def by_volume_class(volume, move):
    data = pd.DataFrame({"volume": volume.stack(), "move": move.stack()}).dropna()
    rows = {}
    for name, (low, high) in CLASSES.items():
        chosen = data.move[(data.volume > low) & (data.volume <= high)]
        rows[name] = {"days": len(chosen), "size_of_move": chosen.abs().mean(),
                      "days_up": 100 * (chosen > 0).mean(), "very_large_moves": 100 * (chosen.abs() > 2).mean()}
    return pd.DataFrame(rows).T


def around_peaks(volume, move):
    """Median volume and mean size of the move around each peak, for the peaks on a rise and on a fall."""
    rows = []
    for asset in volume:
        v, m = volume[asset].values, move[asset].values
        for i in np.where(v >= PEAK)[0]:
            past = v[max(i - 20, 0):i]
            if i < 20 or i + AFTER >= len(v) or np.isnan(past).all() or np.nanmax(past) >= PEAK or m[i] == 0:
                continue
            for day in range(-BEFORE, AFTER + 1):
                rows.append(("rise" if m[i] > 0 else "fall", day, v[i + day], abs(m[i + day])))
    table = pd.DataFrame(rows, columns=["peak_on", "day", "volume", "size_of_move"])
    return table.groupby(["peak_on", "day"]).agg(peaks=("day", "size"), volume=("volume", "median"),
                                                 size_of_move=("size_of_move", "mean")).reset_index()


def falls_and_rises(volume, move):
    """Typical volume (geometric mean) of each asset on its own large falls and large rises,
    and on the large falls of the S&P 500."""
    log = np.log(volume)
    market = move[MARKET]
    table = pd.DataFrame({"large_falls": np.exp(log.where(move < -LARGE).mean()),
                          "large_rises": np.exp(log.where(move > LARGE).mean()),
                          "days_of_falls": (move < -LARGE).sum(), "days_of_rises": (move > LARGE).sum(),
                          "falls_of_sp500": np.exp(log[market < -2].mean())})
    table["rise_over_fall"] = table.large_rises / table.large_falls
    return table.sort_values("rise_over_fall")


def links_between_assets(volume, move):
    """For each period of 20 days: volume of the median asset, mean absolute correlation, size of the moves."""
    rows = []
    for i in range(0, len(move) - WINDOW + 1, WINDOW):
        window = move.iloc[i:i + WINDOW].dropna(axis=1, thresh=15)
        if window.shape[1] < 15:
            continue
        links = window.corr(min_periods=12).values[np.triu_indices(window.shape[1], 1)]
        rows.append({"start": move.index[i], "volume": volume.iloc[i:i + WINDOW].median(axis=1).mean(),
                     "correlation": np.nanmean(np.abs(links)), "size_of_move": window.abs().mean().mean()})
    return pd.DataFrame(rows)


def partial(table, a, b, given):
    r = table[[a, b, given]].corr("spearman")
    return (r.loc[a, b] - r.loc[a, given] * r.loc[b, given]) / np.sqrt((1 - r.loc[a, given] ** 2) * (1 - r.loc[b, given] ** 2))


def plot(classes, peaks, sides, links):
    figure, axes = plt.subplots(2, 2, figsize=(13.5, 12.5), gridspec_kw={"height_ratios": [1, 1.5]})
    axis = axes[0, 0]
    axis.bar(classes.index, classes.size_of_move, color=UP, width=0.62)
    for k, (size, up) in enumerate(zip(classes.size_of_move, classes.days_up)):
        axis.text(k, size + 0.03, f"{size:.2f}\n{up:.0f}% up", ha="center", fontsize=9, color=INK)
    axis.set_ylim(0, classes.size_of_move.max() * 1.22)
    axis.set_title("1. More volume, larger moves, but up as often as down", loc="left", fontsize=11.5)
    axis.set_xlabel("Volume of the day / usual volume", fontsize=9, color=GREY)
    axis.set_ylabel("Size of the move (1 = usual standard deviation)", fontsize=9, color=GREY)

    axis = axes[0, 1]
    for side, color in (("fall", DOWN), ("rise", UP)):
        path = peaks[peaks.peak_on == side]
        axis.plot(path.day, path.volume, color=color, linewidth=2, label=f"peak on a day of {side}")
    axis.axhline(1, color=GREY, linewidth=0.8)
    axis.set_ylim(0)
    axis.legend(frameon=False, fontsize=9.5)
    axis.set_title("2. The volume jumps in one day, then fades over weeks", loc="left", fontsize=11.5)
    axis.set_xlabel("Trading days from the peak", fontsize=9, color=GREY)
    axis.set_ylabel("Volume / usual volume (median)", fontsize=9, color=GREY)

    axis = axes[1, 0]
    rows = np.arange(len(sides))
    axis.hlines(rows, sides.large_falls, sides.large_rises, color="#c3c2b7", linewidth=2, zorder=1)
    axis.scatter(sides.large_falls, rows, color=DOWN, s=42, zorder=2, label="on its large falls")
    axis.scatter(sides.large_rises, rows, color=UP, s=42, zorder=2, label="on its large rises")
    axis.set_yticks(rows, sides.index)
    axis.set_ylim(-0.8, len(sides) - 0.2)
    axis.legend(frameon=False, fontsize=9.5, loc="lower right")
    axis.set_title("3. Most assets are traded more when they fall", loc="left", fontsize=11.5)
    axis.set_xlabel("Volume / usual volume", fontsize=9, color=GREY)

    axis = axes[1, 1]
    axis.scatter(links.volume, links.correlation, color=UP, s=24, alpha=0.55, linewidth=0)
    for name, date in {"Lehman": "2008-10-10", "Covid": "2020-03-16"}.items():
        row = links[links.start <= date].iloc[-1]
        axis.scatter(row.volume, row.correlation, color=INK, s=40)
        axis.annotate(name, (row.volume, row.correlation), xytext=(-8, 6), textcoords="offset points", ha="right", fontsize=9.5)
    axis.set_title("4. Volume and links between assets: a weak relation", loc="left", fontsize=11.5)
    axis.set_xlabel("Volume of the median asset / usual (one point = 20 days)", fontsize=9, color=GREY)
    axis.set_ylabel("Mean absolute correlation between assets", fontsize=9, color=GREY)
    for axis in axes.flat:
        clean(axis)
    axes[1, 0].grid(False)
    figure.tight_layout(h_pad=2.5, w_pad=2.5)
    figure.savefig("figures/volume_effects.png", dpi=170)
    plt.close(figure)


if __name__ == "__main__":
    volume, move = load_measures()
    classes = by_volume_class(volume, move)
    peaks = around_peaks(volume, move)
    sides = falls_and_rises(volume, move)
    links = links_between_assets(volume, move)
    for name, table in {"classes": classes, "around_peaks": peaks, "falls_and_rises": sides, "links": links}.items():
        table.round(3).to_csv(f"results/volume_effects_{name}.csv", index=name in ("classes", "falls_and_rises"))
    plot(classes, peaks, sides, links)
    print(classes.round(2).to_string())
    print(peaks[peaks.day.isin([-10, -5, -1, 0, 1, 2, 5, 10, 20, 40])].round(2).to_string())
    print("rank correlation of volume and links:", round(links.volume.corr(links.correlation, "spearman"), 2),
          "| at equal size of moves:", round(partial(links, "volume", "correlation", "size_of_move"), 2), len(links))
