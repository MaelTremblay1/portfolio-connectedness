"""The three crises, asset by asset: who is hit, who sends volatility, and what is traded more?

1. Price change of each asset after Lehman, SVB and Covid (same table as shock_transmission.py,
   with the 50 assets instead of the 10 groups).
2. NET of each asset before, during and after each event, from the TVP-VAR on the volatility.
3. Volume of each asset compared with its own usual volume.

It uses data after the events: it describes the crises, it is not a trading signal.

Run from the project root, after data_universe.py: python asset_study.py
The first run downloads the volumes of 8 ETFs and estimates the TVP-VAR (about 5 minutes).
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from article_metrics.volatility_connectedness import absolute_returns, connectedness_measures, tvpvar_fevd
from data_loading import FOLDER, load_universe_prices
from event_study import EVENTS, EXCLUSION, recent_volatility
from strategies.dynamic_universe import load_growing_prices

CLASSES = {
    "Indices and countries": ["S&P_500", "EuroStoxx50", "SMI", "Japan", "China", "Brazil"],
    "Banks and sectors": ["USFinancials", "USRegionalBanks", "EuropeBanks", "DeutscheBank", "USRealEstate",
                          "USHomebuilders", "GoldMiners"],
    "Stocks": ["Apple", "ExxonMobil", "JohnsonJohnson", "NovoNordisk", "Walmart", "Verizon", "LockheedMartin",
               "NextEra", "LVMH"],
    "Bonds and credit": ["USTreasury1_3Y", "USTreasury20Y", "USInflationLinked", "EurozoneGovBond", "USMunicipal",
                         "USInvestmentGrade", "USHighYield", "EmergingGovBond"],
    "Metals": ["Gold", "Silver", "Copper", "Palladium"],
    "Energy": ["Crude_Oil_Brent", "Natural_Gas"],
    "Agriculture": ["Corn", "Coffee", "Sugar", "Cocoa", "Cotton", "LiveCattle"],
    "Currencies": ["EuroFX", "BritishPound", "JapaneseYen", "SwissFranc"],
    "Crypto-assets": ["Bitcoin", "Ether", "XRP", "Litecoin"],
}
ASSETS = [asset for assets in CLASSES.values() for asset in assets]
DAYS = [1, 5, 10, 20, 40, 60]
WINDOW = 60
PERIODS = ["before", "during", "after"]
# The TVP-VAR needs the same assets at all dates
MODELS = {"29 assets": "2002-01-02", "50 assets": "2017-11-09"}

# Yahoo gives the volume of one futures contract only, which jumps when the contract changes.
# The volume of an ETF on the same asset replaces it, when a large one existed before 2008.
VOLUME_ETFS = {"Crude_Oil_Brent": "USO", "Natural_Gas": "UNG", "Gold": "GLD", "Silver": "SLV",
               "EuroFX": "FXE", "BritishPound": "FXB", "JapaneseYen": "FXY", "SwissFranc": "FXF"}
NO_VOLUME = ["Copper", "Palladium"] + CLASSES["Agriculture"]
# The volume of an index is the sum of its stocks, so its value in dollars has no meaning here
INDICES = ["S&P_500", "EuroStoxx50", "SMI"]
VOLUME_DAYS = [1, 5, 20]


# 1. Prices
def price_changes(prices):
    """Price change of each asset after 1, 5, ... days, and its ratio to the usual move."""
    volatility = recent_volatility(prices.pct_change(fill_method=None).iloc[1:])
    rows = []
    for event, date in EVENTS.items():
        t = prices.index.get_loc(pd.Timestamp(date))
        for days in DAYS:
            change = prices.iloc[t + days - 1] / prices.iloc[t - 1] - 1
            score = change / (volatility.loc[date] * np.sqrt(days))
            rows.append(pd.DataFrame({"event": event, "days": days, "change": change, "score": score}))
    return pd.concat(rows).rename_axis("asset").reset_index()


# 2. Who sends, who receives
def connectedness(name):
    """FEVD matrices of a model, saved because the estimation is slow. Return dates, FEVD and assets."""
    file = FOLDER / "universe_50" / f"fevd_{name.replace(' ', '_')}.npz"
    volatility = absolute_returns(load_universe_prices(MODELS[name]))
    if not file.exists():
        dates, fevd = tvpvar_fevd(volatility, 120)
        np.savez(file, dates=dates.values, fevd=fevd.astype(np.float32))
    saved = np.load(file)
    return pd.DatetimeIndex(saved["dates"]), saved["fevd"], volatility.columns


def net_around_events():
    """Mean NET of each asset before, during and after each event, and its two main senders during it.

    Before: the 60 trading days before the event. During: the 60 days from the event.
    After: the 60 following days.
    """
    nets, senders = [], []
    for name in MODELS:
        dates, fevd, assets = connectedness(name)
        net = connectedness_measures(dates, fevd, assets)["NET"]
        for event, date in EVENTS.items():
            if dates[500 - 120] > pd.Timestamp(date) - pd.Timedelta(days=90):
                continue        # the first 500 days are not used: the model is still learning
            t = dates.get_loc(pd.Timestamp(date))
            for period, start in zip(PERIODS, (t - WINDOW, t, t + WINDOW)):
                nets.append(pd.DataFrame({"model": name, "event": event, "period": period,
                                          "net": net.iloc[start:start + WINDOW].mean()}))
            received = 100 * fevd[t:t + WINDOW].mean(axis=0)
            np.fill_diagonal(received, 0)
            for i, asset in enumerate(assets):
                first, second = np.argsort(received[i])[::-1][:2]
                senders.append({"model": name, "event": event, "asset": asset, "main_sender": assets[first],
                                "sent": received[i, first], "second_sender": assets[second],
                                "sent_by_second": received[i, second]})
    return pd.concat(nets).rename_axis("asset").reset_index(), pd.DataFrame(senders)


# 3. Volumes
def load_volumes(trading_days):
    """Daily volume of each asset, and its value in dollars (prices in local currency for LVMH...)."""
    from data_universe import download

    folder = FOLDER / "universe_50"
    download(VOLUME_ETFS, folder / "volume_etf")
    volumes, values = {}, {}
    for asset in ASSETS:
        if asset in NO_VOLUME:
            continue
        file = (folder / "volume_etf" if asset in VOLUME_ETFS else folder) / f"{asset}_Daily.csv"
        data = pd.read_csv(file, skiprows=[1, 2], index_col=0, parse_dates=True)
        # a volume of 0 is a missing value
        volumes[asset] = data["Volume"].where(data["Volume"] > 0)
        # Yahoo already gives the volume of the crypto-assets in dollars
        values[asset] = volumes[asset] * (1 if asset in CLASSES["Crypto-assets"] else data["Close"])
    return [pd.DataFrame(table).reindex(trading_days) for table in (volumes, values)]


def volume_ratios(volumes):
    """Mean volume from each date over 1, 5 and 20 days, divided by the median volume of the calm period."""
    calm = volumes.shift(31).rolling(220, min_periods=110).median()
    ordinary = pd.Series(True, index=volumes.index)
    for date in EVENTS.values():
        t = volumes.index.get_loc(pd.Timestamp(date))
        ordinary.iloc[max(0, t - EXCLUSION):t + EXCLUSION + 1] = False
    rows = []
    for days in VOLUME_DAYS:
        ratio = volumes.rolling(days, min_periods=max(1, days // 2)).mean().shift(-(days - 1)) / calm
        for event, date in EVENTS.items():
            value = ratio.loc[date]
            rank = (ratio[ordinary] >= value).sum() / ratio[ordinary].count()
            rows.append(pd.DataFrame({"event": event, "days": days, "ratio": value, "p_value": rank.where(value.notna())}))
    return pd.concat(rows).rename_axis("asset").reset_index()


# Figures
def heat_table(ax, colors, texts, limit, names, columns, cmap, title):
    """Colored table with one row per asset. Missing values are hatched, not filled."""
    ax.set_facecolor("#ffffff")
    image = ax.imshow(np.ma.masked_invalid(colors.values.astype(float)), cmap=cmap, vmin=-limit, vmax=limit,
                      aspect="auto")
    for i in range(colors.shape[0]):
        for j in range(colors.shape[1]):
            missing = pd.isna(colors.iat[i, j])
            ax.text(j, i, "–" if missing else texts.iat[i, j], ha="center", va="center", fontsize=8,
                    color="#a3a19b" if missing else "#2b2a27")
    ax.set_xticks(range(len(columns)), columns)
    ax.set_yticks(range(len(names)), [name.replace("_", " ") for name in names], fontsize=9)
    ax.set_xticks(np.arange(len(columns) + 1) - 0.5, minor=True)
    ax.set_yticks(np.arange(len(names) + 1) - 0.5, minor=True)
    ax.grid(which="minor", color="white", linewidth=1.5)
    ax.tick_params(which="both", length=0)
    ax.spines[:].set_visible(False)
    ax.set_title(title, loc="left", fontsize=11)
    return image


def separate_classes(axes, names):
    """Line between the asset classes, with their names on the right."""
    start = 0
    for label, assets in CLASSES.items():
        size = sum(asset in names for asset in assets)
        if size == 0:
            continue
        for ax in axes:
            if start:
                ax.axhline(start - 0.5, color="#55534e", linewidth=1.2)
        axes[-1].text(1.02, start + (size - 1) / 2, label, transform=axes[-1].get_yaxis_transform(),
                      va="center", fontsize=9, color="#55534e")
        start += size


FALL_RISE = LinearSegmentedColormap.from_list("fall_rise", ["#eb6834", "#f4f3f0", "#2a78d6"])


def plot_prices(changes, file):
    fig, axes = plt.subplots(1, 3, figsize=(15, 15), sharey=True, layout="constrained")
    for ax, event in zip(axes, EVENTS):
        table = changes[changes["event"] == event]
        score, change = (table.pivot(index="asset", columns="days", values=value).loc[ASSETS]
                         for value in ("score", "change"))
        # no color without a price: the asset did not exist yet
        image = heat_table(ax, score.where(change.notna()), change.map(lambda x: f"{100 * x:+.0f}%"), 5, ASSETS, DAYS,
                           FALL_RISE, f"{event} ({EVENTS[event]})")
        ax.set_xlabel("Trading days since the event")
    separate_classes(axes, ASSETS)
    fig.colorbar(image, ax=axes, orientation="horizontal", shrink=0.4, aspect=40, extend="both",
                 label="Move divided by the usual move of the asset (orange: unusual fall, blue: unusual rise)")
    fig.suptitle("Price change since the day before the event  (– : no data yet)", x=0.01, ha="left")
    fig.savefig(file, dpi=150, bbox_inches="tight", pad_inches=0.2)


def plot_net(nets, file):
    """NET before, during and after: same 29 assets for the three events, then the 50 assets."""
    fig, axes = plt.subplots(1, 2, figsize=(15, 15), sharey=True, layout="constrained",
                             gridspec_kw={"width_ratios": [9, 6]})
    for ax, (model, table) in zip(axes, nets.groupby("model", sort=False)):
        events = [event for event in EVENTS if event in table["event"].values]
        columns = [(event, period) for event in events for period in PERIODS]
        values = table.pivot(index="asset", columns=["event", "period"], values="net").reindex(ASSETS)[columns]
        image = heat_table(ax, values, values.map(lambda x: f"{x:+.0f}"), 60, ASSETS,
                           [f"{event}\n{period}" for event, period in columns], FALL_RISE.reversed(),
                           f"Model with {model}")
        for j in range(3, len(columns), 3):
            ax.axvline(j - 0.5, color="#55534e", linewidth=1.2)
    separate_classes(axes, ASSETS)
    fig.colorbar(image, ax=axes, orientation="horizontal", shrink=0.45, aspect=40, extend="both",
                 label="NET (orange: sends more volatility than it receives, blue: receives more)")
    fig.suptitle("Who sends and who receives volatility: 60 days before, first 60 days, next 60 days  (– : not in the model)",
                 x=0.01, ha="left")
    fig.savefig(file, dpi=150, bbox_inches="tight", pad_inches=0.2)


def plot_volumes(ratios, file):
    names = [asset for asset in ASSETS if asset not in NO_VOLUME]
    fig, axes = plt.subplots(1, 3, figsize=(12, 13), sharey=True, layout="constrained")
    for ax, event in zip(axes, EVENTS):
        table = ratios[ratios["event"] == event].pivot(index="asset", columns="days", values="ratio").reindex(names)
        image = heat_table(ax, np.log2(table), table.map(lambda x: f"x{x:.1f}"), 2, names, VOLUME_DAYS,
                           LinearSegmentedColormap.from_list("volume", ["#a3a19b", "#f7f6f3", "#4a3aa7"]),
                           f"{event} ({EVENTS[event]})")
        for text in ax.texts:       # white text on the darkest cells
            if text.get_text().startswith("x") and float(text.get_text()[1:]) >= 2.4:
                text.set_color("white")
        ax.set_xlabel("Mean of the first ... trading days")
    separate_classes(axes, names)
    colorbar = fig.colorbar(image, ax=axes, orientation="horizontal", shrink=0.45, aspect=40, extend="both",
                            label="Volume divided by the usual volume of the asset")
    colorbar.set_ticks([-2, -1, 0, 1, 2], labels=["x0.25", "x0.5", "x1", "x2", "x4"])
    fig.suptitle("Volume compared with the usual volume  (– : no reliable volume)", x=0.01, ha="left")
    fig.savefig(file, dpi=150, bbox_inches="tight", pad_inches=0.2)


if __name__ == "__main__":
    prices = load_growing_prices()
    changes = price_changes(prices)
    nets, senders = net_around_events()
    volumes, values = load_volumes(prices.index)
    ratios = volume_ratios(volumes)
    # usual value traded each day over the last year, in millions of dollars
    traded = (values.drop(columns=INDICES).iloc[-250:].median() / 1e6).sort_values(ascending=False)

    results = FOLDER / "results"
    changes.round(4).to_csv(results / "asset_price_changes.csv", index=False)
    nets.round(2).to_csv(results / "asset_net.csv", index=False)
    senders.round(2).to_csv(results / "asset_main_senders.csv", index=False)
    ratios.round(4).to_csv(results / "asset_volume_ratios.csv", index=False)
    traded.round(1).rename("millions_per_day").rename_axis("asset").to_csv(results / "asset_value_traded.csv")
    plot_prices(changes, FOLDER / "figures" / "asset_price_changes.png")
    plot_net(nets, FOLDER / "figures" / "asset_net.png")
    plot_volumes(ratios, FOLDER / "figures" / "asset_volumes.png")
