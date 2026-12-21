"""Download the universe of 50 assets and build one table of prices in USD.

The raw Yahoo files and the final table (prices_usd.csv) go in a separate folder:
the 46-asset sample and the long history are not changed.
"""
import os
from pathlib import Path

import pandas as pd
import yfinance as yf

from data_loading import read_close

FOLDER = Path(__file__).resolve().parent / "universe_50"
OLD_FOLDER = Path(__file__).resolve().parent / "long_history"
START = "2002-01-01"

ASSETS = {
    # Commodities
    'Crude_Oil_Brent': 'BZ=F', 'Natural_Gas': 'NG=F', 'Gold': 'GC=F', 'Silver': 'SI=F', 'Copper': 'HG=F',
    'Palladium': 'PA=F', 'Corn': 'ZC=F', 'Coffee': 'KC=F', 'Sugar': 'SB=F', 'Cocoa': 'CC=F', 'Cotton': 'CT=F',
    'LiveCattle': 'LE=F',
    # Stocks
    'Apple': 'AAPL', 'ExxonMobil': 'XOM', 'JohnsonJohnson': 'JNJ', 'NovoNordisk': 'NVO', 'Walmart': 'WMT',
    'Verizon': 'VZ', 'LockheedMartin': 'LMT', 'NextEra': 'NEE', 'LVMH': 'MC.PA', 'DeutscheBank': 'DBK.DE',
    # Bonds and credit
    'USTreasury1_3Y': 'SHY', 'USTreasury20Y': 'TLT', 'USInflationLinked': 'TIP', 'USMunicipal': 'MUB',
    'USInvestmentGrade': 'LQD', 'USHighYield': 'HYG', 'EmergingGovBond': 'EMB', 'EurozoneGovBond': 'XGLE.DE',
    # Equity indices and countries
    'S&P_500': '^GSPC', 'EuroStoxx50': '^STOXX50E', 'SMI': '^SSMI', 'Japan': 'EWJ', 'China': 'FXI', 'Brazil': 'EWZ',
    # Sector ETFs
    'USFinancials': 'XLF', 'USRegionalBanks': 'KRE', 'EuropeBanks': 'EXV1.DE', 'USRealEstate': 'VNQ',
    'GoldMiners': 'GDX', 'USHomebuilders': 'ITB',
    # Currency futures
    'EuroFX': '6E=F', 'BritishPound': '6B=F', 'JapaneseYen': '6J=F', 'SwissFranc': '6S=F',
    # Crypto-assets
    'Bitcoin': 'BTC-USD', 'Ether': 'ETH-USD', 'XRP': 'XRP-USD', 'Litecoin': 'LTC-USD',
}
FX = {'EURUSD': 'EURUSD=X', 'CHFUSD': 'CHFUSD=X'}

# Assets quoted in euros or Swiss francs
CURRENCIES = {
    'LVMH': 'EUR', 'DeutscheBank': 'EUR', 'EurozoneGovBond': 'EUR', 'EuroStoxx50': 'EUR', 'EuropeBanks': 'EUR',
    'SMI': 'CHF',
}
# Currency futures (already in USD), used when the spot rate is missing or wrong
FUTURES = {'EUR': 'EuroFX', 'CHF': 'SwissFranc'}

# Futures quoted in US cents
CENTS = ['Corn', 'Coffee', 'Sugar', 'Cotton', 'LiveCattle']

# Yahoo has gaps of up to 64 days in the palladium prices between 2005 and February 2010
FIRST_VALID = {'Palladium': '2010-03-01'}


def download(tickers, folder):
    os.makedirs(folder, exist_ok=True)
    today = pd.Timestamp.today().strftime("%Y-%m-%d")     # excluded: the day may not be over
    for name, ticker in tickers.items():
        file_name = folder / f"{name}_Daily.csv"
        if file_name.exists():
            continue
        data = yf.download(ticker, start="1990-01-01", end=today, progress=False)
        if len(data) < 250:
            print(f"Could not retrieve the data for {name}.")
        else:
            data.to_csv(file_name)


def usd_rate(currency):
    """Value of one unit of the currency in USD.

    Spot rate from Yahoo. The future replaces it before 2003, when there is no spot rate,
    and on the days when the two differ by more than 5% (wrong spot rates in 2008).
    """
    spot = read_close(FOLDER / "FX" / f"{currency}USD_Daily.csv").dropna()
    future = read_close(FOLDER / f"{FUTURES[currency]}_Daily.csv").dropna()
    dates = spot.index.union(future.index)
    spot, future = spot.reindex(dates), future.reindex(dates).ffill()
    wrong = (spot / future - 1).abs() > 0.05
    return spot.mask(wrong).fillna(future)


def build_prices():
    """Return the prices in USD on the trading days of the S&P 500, one column per asset.

    An asset has no value before its first price. Holidays take the last known price.
    """
    series = {}
    for name in ASSETS:
        file_name = FOLDER / f"{name}_Daily.csv"
        if not file_name.exists():
            file_name = OLD_FOLDER / f"{name}_Daily.csv"     # Yahoo no longer gives daily cocoa prices
        close = read_close(file_name).dropna()
        if name in CURRENCIES:
            close = close * usd_rate(CURRENCIES[name]).reindex(close.index, method="ffill")
        if name in CENTS:
            close = close / 100
        series[name] = close.loc[FIRST_VALID.get(name, START):]

    last_date = min(close.index[-1] for close in series.values())
    trading_days = series['S&P_500'].index
    prices = pd.concat(series, axis=1, sort=True).ffill()
    prices.index.name = "Date"
    return prices.loc[prices.index.isin(trading_days) & (prices.index <= last_date)]


if __name__ == "__main__":
    download(ASSETS, FOLDER)
    download(FX, FOLDER / "FX")
    prices = build_prices()
    prices.to_csv(FOLDER / "prices_usd.csv")
    print(f"{prices.shape[1]} assets, from {prices.index[0].date()} to {prices.index[-1].date()}")
    print(prices.apply(pd.Series.first_valid_index).dt.date.sort_values().to_string())
