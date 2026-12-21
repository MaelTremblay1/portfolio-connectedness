"""Download the full Yahoo Finance history in a separate folder, then check its quality.

The current 5-year CSV files are not changed.
"""
import os
from pathlib import Path

import pandas as pd
import yfinance as yf

FOLDER = Path("long_history")
START = "2014-05-06"     # first date on which all the assets exist

ASSETS = {
    'S&P_500': '^GSPC', 'DowJones': '^DJI', 'Russell2000': '^RUT', 'Nasdaq100Future': 'NQ=F',
    'CAC_40': '^FCHI', 'EuroStoxx50': '^STOXX50E', 'DAX': '^GDAXI', 'FTSE100': '^FTSE',
    'IBEX35': '^IBEX', 'FTSEMIB': 'FTSEMIB.MI', 'AEX': '^AEX', 'SMI': '^SSMI',
    'Crude_Oil_WTI': 'CL=F', 'Crude_Oil_Brent': 'BZ=F', 'Natural_Gas': 'NG=F', 'Heating_Oil': 'HO=F',
    'RBOBGasoline': 'RB=F', 'Gold': 'GC=F', 'Silver': 'SI=F', 'Platinum': 'PL=F', 'Palladium': 'PA=F',
    'Corn': 'ZC=F', 'Wheat': 'ZW=F', 'Soybeans': 'ZS=F', 'Sugar': 'SB=F', 'Coffee': 'KC=F', 'Oats': 'ZO=F',
    'RoughRice': 'ZR=F', 'SoybeanOil': 'ZL=F', 'SoybeanMeal': 'ZM=F', 'KCWheat': 'KE=F', 'Cotton': 'CT=F',
    'Cocoa': 'CC=F', 'OrangeJuice': 'OJ=F', 'LiveCattle': 'LE=F', 'LeanHogs': 'HE=F', 'FeederCattle': 'GF=F',
    'Copper': 'HG=F', 'Aluminum': 'ALI=F', 'EurozoneGovBond': 'XGLE.DE', 'GermanyGovBond': 'X03G.DE',
    'EuroFX': '6E=F', 'BritishPound': '6B=F', 'JapaneseYen': '6J=F', 'SwissFranc': '6S=F',
    'CanadianDollar': '6C=F',
}
FX = {'EURUSD': 'EURUSD=X', 'GBPUSD': 'GBPUSD=X', 'CHFUSD': 'CHFUSD=X'}
SIGNALS = {'VIX': '^VIX', 'VIX3M': '^VIX3M', 'OVX': '^OVX', 'GVZ': '^GVZ', 'HYG': 'HYG', 'LQD': 'LQD'}


def download(tickers, folder):
    os.makedirs(folder, exist_ok=True)
    for name, ticker in tickers.items():
        file_name = folder / f"{name}_Daily.csv"
        if file_name.exists():
            continue
        data = yf.download(ticker, period="max", progress=False)
        if data.empty:
            print(f"Could not retrieve the data for {name}.")
        else:
            data.to_csv(file_name)


def longest_flat_run(close):
    same = close.diff().eq(0)
    return int((same.groupby((~same).cumsum()).cumsum()).max())


def check_asset(name, folder, start=START):
    data = pd.read_csv(folder / f"{name}_Daily.csv", skiprows=[1, 2], index_col=0, parse_dates=True).sort_index()
    data = data.loc[start:]
    close = data["Close"].dropna()
    returns = close.pct_change().dropna()
    usable = returns[(close.shift(1).reindex(returns.index) > 0)]
    worst = usable.abs().idxmax()
    return {
        "asset": name,
        "first": close.index[0].date(),
        "last": close.index[-1].date(),
        "obs": len(close),
        "missing_close": int(data["Close"].isna().sum()),
        "duplicates": int(close.index.duplicated().sum()),
        "max_gap_days": int(close.index.to_series().diff().dt.days.max()),
        "non_positive": int((close <= 0).sum()),
        "flat_share": round(float((returns == 0).mean()), 3),
        "longest_flat": longest_flat_run(close),
        "moves_over_15pct": int((usable.abs() > 0.15).sum()),
        "worst_move": round(float(usable[worst]), 3),
        "worst_date": worst.date(),
        "zero_volume_share": round(float((data["Volume"].fillna(0) == 0).mean()), 3),
    }


if __name__ == "__main__":
    download(ASSETS, FOLDER)
    download(FX, FOLDER / "FX")
    download(SIGNALS, FOLDER / "Signals")

    report = pd.DataFrame([check_asset(name, FOLDER) for name in ASSETS])
    report.to_csv(FOLDER / "quality_report.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_rows", 100)
    print(report.sort_values("flat_share", ascending=False).to_string(index=False))
