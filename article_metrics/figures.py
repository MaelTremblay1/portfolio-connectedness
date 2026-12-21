"""Figures of the article metrics: python -m article_metrics.figures"""
import matplotlib.pyplot as plt
import pandas as pd

from article_metrics.run import CRISES, RESULTS

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#b5b4af", "xtick.color": "#52514e", "ytick.color": "#52514e"})
LABELS = {"Global financial crisis": "Crise\nfinancière", "European sovereign debt": "Dette\neuropéenne",
          "Oil price crash": "Pétrole", "COVID-19": "Covid-19", "SVB (one month)": "SVB"}


def read(folder, name):
    return pd.read_csv(RESULTS / "connectedness" / folder / f"{name}.csv", index_col=0, parse_dates=True)


def plot_tci():
    figure, axis = plt.subplots(figsize=(10, 4.6))
    for folder, label, color in (("volatility_daily_29_assets", "Volatilité (articles)", "#2a78d6"),
                                 ("returns_daily_29_assets", "Rendements (code actuel)", "#eb6834")):
        axis.plot(read(folder, "TCI"), color=color, linewidth=1.5, label=label)
    for name, (start, end) in CRISES.items():
        start, end = pd.Timestamp(start), pd.Timestamp(end)
        axis.axvspan(start, end, color="#ecebe6", zorder=0)
        axis.text(start + (end - start) / 2, 88, LABELS[name], ha="center", va="top", fontsize=8.5, color="#52514e")
    axis.set(ylabel="TCI (%)", ylim=(35, 88))
    axis.set_title("Part du risque venant des autres actifs, 29 actifs", loc="left")
    axis.legend(frameon=False, loc="lower left", ncols=2)
    figure.savefig(RESULTS / "tci_volatilite_rendements.png", dpi=180, bbox_inches="tight")


def plot_net():
    net = read("volatility_daily_29_assets", "NET").mean().sort_values()
    figure, axis = plt.subplots(figsize=(7.5, 7.5))
    axis.barh([name.replace("_", " ") for name in net.index], net,
              color=["#2a78d6" if value > 0 else "#e34948" for value in net], height=0.7)
    axis.axvline(0, color="#52514e", linewidth=0.8)
    axis.set_xlabel("NET moyen : reçoit (rouge, à gauche) ou transmet (bleu, à droite), en points")
    axis.set_title("Qui transmet la volatilité aux autres ? 29 actifs, 2003-2026", loc="left")
    figure.savefig(RESULTS / "net_volatilite.png", dpi=180, bbox_inches="tight")


if __name__ == "__main__":
    plot_tci()
    plot_net()
