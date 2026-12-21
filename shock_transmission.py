"""How does the shock of a crisis spread between assets? Lehman, Covid and SVB.

1. Speed: price change of each group of assets, day after day, compared with its usual moves.
2. Direction: who sends volatility to whom, before and after (TVP-VAR connectedness on groups).
3. Contagion test: are the links really stronger, or is it only the higher volatility
   (Forbes and Rigobon, 2002)? A beta is also compared: the move of an asset when the
   source moves by 1%. It does not rise mechanically with the volatility of the source.

Parts 2 and 3 compare each event with the same measure on the ordinary dates since 2002.
They use data after the event: they describe the crises, they are not trading signals.

Run from the project root, after data_universe.py: python shock_transmission.py
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from article_metrics.volatility_connectedness import connectedness_measures, net_pairwise, tvpvar_fevd
from data_loading import FOLDER
from event_study import EVENTS, recent_volatility
from strategies.dynamic_universe import load_growing_prices

# Assets with data since 2002, so the groups are the same for the three events
GROUPS = {
    "US banks": ["USFinancials"],
    "US stocks": ["S&P_500"],
    "Foreign stocks": ["SMI", "Japan", "Brazil"],
    "European bank": ["DeutscheBank"],
    "Corporate bonds": ["USInvestmentGrade"],
    "US Treasuries": ["USTreasury1_3Y", "USTreasury20Y"],
    "Precious metals": ["Gold", "Silver"],
    "Copper and gas": ["Copper", "Natural_Gas"],
    "Agriculture": ["Corn", "Coffee", "Sugar", "Cocoa", "Cotton", "LiveCattle"],
    "Currencies": ["EuroFX", "BritishPound", "JapaneseYen", "SwissFranc"],
}
START = "2002-07-30"      # first price of the bond ETFs
DAYS = [1, 5, 10, 20, 40, 60]
WINDOW = 60               # trading days compared before and after each event
CALIBRATION = 500         # first dates of the TVP-VAR, not used
# where the shock starts: this asset is the source in the contagion test
SOURCES = {"Lehman": "USFinancials", "SVB": "USRegionalBanks", "Covid": "S&P_500"}
CALM = (250, 31)          # calm period of the contagion test, in days before the event


def position(index, event):
    return index.get_loc(pd.Timestamp(EVENTS[event]))


def ordinary_dates(index, before, after):
    """True for the dates whose windows do not touch one of the three events."""
    ordinary = pd.Series(True, index=index)
    for event in EVENTS:
        t = position(index, event)
        ordinary.iloc[max(0, t - after):t + before + 1] = False
    return ordinary


# 1. Speed
def spread_over_time(returns):
    """Price change of each group after 1, 5, ... days, and its ratio to the usual move."""
    groups = pd.DataFrame({name: returns[assets].mean(axis=1) for name, assets in GROUPS.items()})
    volatility = recent_volatility(groups)
    rows = []
    for event in EVENTS:
        t = position(groups.index, event)
        path = (1 + groups.iloc[t:t + max(DAYS)]).cumprod() - 1
        for days in DAYS:
            change = path.iloc[days - 1]
            for name in GROUPS:
                rows.append({"event": event, "group": name, "days": days, "change": change[name],
                             "score": change[name] / (volatility[name].iloc[t] * np.sqrt(days)),
                             "day_of_low": path[name].values.argmin() + 1})
    return pd.DataFrame(rows)


# 2. Direction
def group_volatility(returns, average_days=1):
    """Mean absolute return of the assets of each group, in %."""
    absolute = 100 * np.log1p(returns.rolling(average_days).sum() if average_days > 1 else returns).abs()
    return pd.DataFrame({name: absolute[assets].mean(axis=1) for name, assets in GROUPS.items()}).dropna()


def before_after(table):
    """Mean over the WINDOW days before each date, and over the WINDOW days from this date."""
    before = table.rolling(WINDOW).mean().shift(1)
    after = table.rolling(WINDOW).mean().shift(-(WINDOW - 1))
    return before, after


def transmission(volatility, **options):
    """Return the change of TCI and NET around each event, and the flows between groups."""
    dates, fevd = tvpvar_fevd(volatility, 120, **options)
    dates, fevd = dates[CALIBRATION - 120:], fevd[CALIBRATION - 120:]
    measures = connectedness_measures(dates, fevd, volatility.columns)
    table = measures["NET"].assign(TCI=measures["TCI"])
    before, after = before_after(table)
    change = after - before
    ordinary = change[ordinary_dates(dates, WINDOW, WINDOW).values].dropna()

    rows, flows = [], []
    for event in EVENTS:
        date = pd.Timestamp(EVENTS[event])
        t = position(dates, event)
        for name in table:
            rows.append({"event": event, "measure": name, "before": before.loc[date, name],
                         "after": after.loc[date, name], "change": change.loc[date, name],
                         "p_value": (ordinary[name].abs() >= abs(change.loc[date, name])).mean()})
        for period, window in {"before": fevd[t - WINDOW:t], "after": fevd[t:t + WINDOW]}.items():
            mean = window.mean(axis=0)
            net = net_pairwise(mean)
            for i, sender in enumerate(volatility.columns):
                for j, receiver in enumerate(volatility.columns):
                    if i != j:
                        flows.append({"event": event, "period": period, "sender": sender, "receiver": receiver,
                                      "sent": 100 * mean[j, i], "net": net[i, j]})
    return pd.DataFrame(rows), pd.DataFrame(flows), table


# 3. Contagion test
def links_with_source(calm, crisis, source):
    """Correlation of each asset with the source (calm, crisis, crisis corrected) and beta.

    A higher volatility of the source raises the correlation even if the link does not change.
    Forbes and Rigobon (2002): corrected = r / sqrt(1 + d (1 - r^2)),
    where d is the relative increase of the variance of the source.
    """
    calm_correlation = calm.corrwith(calm[source])
    raw = crisis.corrwith(crisis[source])
    d = crisis[source].var() / calm[source].var() - 1
    corrected = raw / np.sqrt(1 + d * (1 - raw ** 2))
    return pd.DataFrame({"calm": calm_correlation, "crisis": raw, "corrected": corrected,
                         "beta_calm": calm_correlation * calm.std() / calm[source].std(),
                         "beta_crisis": raw * crisis.std() / crisis[source].std()})


def contagion(returns, step=5):
    """Compare the change of each correlation with the changes found on the ordinary dates.

    Two-day returns, because the markets do not close at the same time.
    """
    two_days = np.log1p(returns).rolling(2).sum().iloc[1:]

    def links(t, source):
        calm, crisis = two_days.iloc[t - CALM[0]:t - CALM[1] + 1], two_days.iloc[t:t + WINDOW]
        available = calm.columns[calm.notna().all()]
        table = links_with_source(calm[available], crisis[available], source).drop(index=source)
        for name, before, after in (("raw", "calm", "crisis"), ("corrected", "calm", "corrected"),
                                    ("beta", "beta_calm", "beta_crisis")):
            table[f"change_{name}"] = table[after] - table[before]
        return table

    ordinary = np.flatnonzero(ordinary_dates(two_days.index, CALM[0], WINDOW))
    ordinary = ordinary[(ordinary >= CALM[0]) & (ordinary < len(two_days) - WINDOW)][::step]
    tables = []
    for event, source in SOURCES.items():
        first = two_days[source].first_valid_index()
        reference = pd.concat([links(t, source) for t in ordinary if two_days.index[t - CALM[0]] >= first])
        table = links(position(two_days.index, event), source)
        for name in ("raw", "corrected", "beta"):
            # two-sided: a link can become stronger, weaker, or change sign
            changes = reference[f"change_{name}"].abs().groupby(level=0)
            table[f"p_{name}"] = [((changes.get_group(asset) >= abs(value)).sum() + 1)
                                  / (len(changes.get_group(asset)) + 1)
                                  for asset, value in table[f"change_{name}"].items()]
        tables.append(table.rename_axis("asset").reset_index().assign(event=event, source=source))
    return pd.concat(tables, ignore_index=True)


def plot_speed(speed, file, limit=5):
    """Table of the price changes, colored by their size compared with the usual moves."""
    colors = LinearSegmentedColormap.from_list("fall_rise", ["#eb6834", "#f4f3f0", "#2a78d6"])
    fig, axes = plt.subplots(1, len(EVENTS), figsize=(14, 5.4), sharey=True, layout="constrained")
    for ax, event in zip(axes, EVENTS):
        table = speed[speed["event"] == event]
        change, score = (table.pivot(index="group", columns="days", values=value).loc[list(GROUPS)]
                         for value in ("change", "score"))
        image = ax.imshow(score, cmap=colors, vmin=-limit, vmax=limit, aspect="auto")
        for i in range(len(change)):
            for j in range(len(DAYS)):
                ax.text(j, i, f"{100 * change.iloc[i, j]:+.0f}%", ha="center", va="center", color="#2b2a27",
                        fontsize=9)
        ax.set_xticks(range(len(DAYS)), DAYS)
        ax.set_yticks(range(len(GROUPS)), list(GROUPS))
        ax.set_xticks(np.arange(len(DAYS) + 1) - 0.5, minor=True)
        ax.set_yticks(np.arange(len(GROUPS) + 1) - 0.5, minor=True)
        ax.grid(which="minor", color="white", linewidth=2)
        ax.tick_params(which="both", length=0)
        ax.spines[:].set_visible(False)
        ax.set_title(f"{event} ({EVENTS[event]})", loc="left")
        ax.set_xlabel("Trading days since the event")
    fig.colorbar(image, ax=axes, shrink=0.8, extend="both", label="Move divided by the usual move")
    fig.suptitle("Price change since the day before the event", x=0.01, ha="left")
    fig.savefig(file, dpi=150)


def plot_net(changes, file):
    """NET of each group before and after each event. A star marks a rare change (5%)."""
    fig, axes = plt.subplots(1, len(EVENTS), figsize=(14, 5.4), sharex=True, sharey=True)
    names = list(GROUPS)[::-1]
    for ax, event in zip(axes, EVENTS):
        table = changes[changes["event"] == event].set_index("measure")
        tci, table = table.loc["TCI"], table.loc[names]
        rows = np.arange(len(names))
        ax.hlines(rows, table["before"], table["after"], color="#c3c2bd", linewidth=2, zorder=1)
        ax.scatter(table["before"], rows, color="#a3a19b", s=55, zorder=2, label="60 days before")
        ax.scatter(table["after"], rows, color="#2a78d6", s=55, zorder=3, label="60 days after")
        for row, (_, line) in zip(rows, table.iterrows()):
            if line["p_value"] < 0.05:
                ax.text(max(line["before"], line["after"]) + 4, row, "*", va="center", fontsize=14, color="#2b2a27")
        ax.axvline(0, color="#898781", linewidth=1)
        ax.set_yticks(rows, names)
        ax.set_title(f"{event}: TCI {tci['before']:.0f}% to {tci['after']:.0f}%", loc="left")
        ax.set_xlabel("NET: receives (< 0) or sends (> 0) volatility")
        ax.grid(axis="x", color="#ecebe8")
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
    fig.legend(*axes[0].get_legend_handles_labels(), frameon=False, ncol=2, loc="lower center")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(file, dpi=150)


if __name__ == "__main__":
    prices = load_growing_prices(start=START)
    returns = prices.pct_change(fill_method=None).iloc[1:]
    speed = spread_over_time(returns)
    changes, flows, history = transmission(group_volatility(returns))
    links = contagion(returns)

    folder = FOLDER / "results"
    speed.round(4).to_csv(folder / "shock_speed.csv", index=False)
    changes.round(4).to_csv(folder / "shock_transmission.csv", index=False)
    flows.round(3).to_csv(folder / "shock_flows.csv", index=False)
    links.round(4).to_csv(folder / "shock_contagion.csv", index=False)
    history.round(3).to_csv(folder / "shock_transmission_history.csv")
    plot_speed(speed, FOLDER / "figures" / "shock_speed.png")
    plot_net(changes, FOLDER / "figures" / "shock_net.png")

    print(changes.round(2).to_string(index=False))
    for event, table in links.groupby("event", sort=False):
        counts = {name: int((table[f"p_{name}"] < 0.05).sum()) for name in ("raw", "corrected", "beta")}
        print(event, len(table), "assets, links that changed at 5%:", counts)
