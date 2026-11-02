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


def load_prices():
    
    """Return closing prices in USD: one column per asset, one row per date."""
    series = {}
    for file in sorted(FOLDER.glob("*_Daily.csv")):
        name = file.stem.removesuffix("_Daily")
        close = read_close(file)
        if name in CURRENCIES:
            # convert to USD with the last known exchange rate at each date
            fx = read_close(FOLDER / "FX" / f"{CURRENCIES[name]}USD_Daily.csv")
            close = close * fx.reindex(close.index, method="ffill")
        series[name] = close

    prices = pd.concat(series, axis=1).sort_index()
    prices.index.name = "Date"
    # stop at the last date on which every asset traded,
    # then holidays take the last known price
    return prices.loc[:prices.dropna().index[-1]].ffill()


def prepare_data(prices, window=120):
    """Return prices without missing values, returns and the backtest dates."""
    complete_prices = prices.dropna()
    returns = complete_prices.pct_change().iloc[1:]
    dates = returns.index[window - 1:]
    return complete_prices, returns, dates
