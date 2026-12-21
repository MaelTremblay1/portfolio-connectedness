from pathlib import Path

import pandas as pd

FOLDER = Path(__file__).resolve().parent

# Quote currency of the assets that are not priced in USD
CURRENCIES = {
    'CAC_40': 'EUR', 'EuroStoxx50': 'EUR', 'DAX': 'EUR', 'IBEX35': 'EUR', 'FTSEMIB': 'EUR', 'AEX': 'EUR',
    'EurozoneGovBond': 'EUR', 'GermanyGovBond': 'EUR',
    'FTSE100': 'GBP', 'SMI': 'CHF',
}


def read_close(file):
    return pd.read_csv(file, skiprows=[1, 2], index_col=0, parse_dates=True)["Close"]


def load_prices(folder=FOLDER, start=None, excluded=()):
    """Return closing prices in USD: one column per asset, one row per date."""
    series = {}
    for file in sorted(Path(folder).glob("*_Daily.csv")):
        name = file.stem.removesuffix("_Daily")
        if name in excluded:
            continue
        close = read_close(file)
        if name in CURRENCIES:
            # convert to USD with the last known exchange rate at each date
            fx = read_close(Path(folder) / "FX" / f"{CURRENCIES[name]}USD_Daily.csv")
            close = close * fx.reindex(close.index, method="ffill")
        series[name] = close

    prices = pd.concat(series, axis=1).sort_index()
    prices.index.name = "Date"
    # stop at the last date on which every asset traded,
    # then holidays take the last known price
    prices = prices.loc[:prices.dropna().index[-1]].ffill()
    return prices.loc[start:].dropna() if start else prices


def load_long_prices():
    """Return the full Yahoo history from May 2014, without the two assets with unusable prices.

    Aluminum: prices frozen in 2018-2019. WTI: negative price on 2020-04-20 (Brent is kept).
    """
    return load_prices(FOLDER / "long_history", "2014-05-06", ("Aluminum", "Crude_Oil_WTI"))


def load_universe_prices(start="2017-11-09"):
    """Return the prices in USD of the 50-asset universe (built by data_universe.py).

    Only the assets that already have a price at the start date are kept:
    2002-01-02: 29 assets, 2008-01-02: 45 assets (before Lehman), 2017-11-09: 50 assets (with crypto).
    """
    prices = pd.read_csv(FOLDER / "universe_50" / "prices_usd.csv", index_col=0, parse_dates=True).loc[start:]
    return prices.loc[:, prices.iloc[0].notna()]


def prepare_data(prices, window=120):
    """Return prices without missing values, returns and the backtest dates."""
    complete_prices = prices.dropna()
    returns = complete_prices.pct_change().iloc[1:]
    dates = returns.index[window - 1:]
    return complete_prices, returns, dates
