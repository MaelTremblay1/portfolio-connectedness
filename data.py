import yfinance as yf
import pandas as pd
import os # 1. Module used to handle files

indices = {
    # Americas
    'S&P_500': '^GSPC',
    'DowJones': '^DJI',
    'Russell2000': '^RUT',

    # Europe
    'CAC_40': '^FCHI',
    'EuroStoxx50': '^STOXX50E',
    'DAX': '^GDAXI',
    'FTSE100': '^FTSE',
    'IBEX35': '^IBEX',
    'FTSEMIB': 'FTSEMIB.MI',
    'AEX': '^AEX',
    'SMI': '^SSMI'
}
print("Downloading data...")

for name, ticker in indices.items():
    file_name = f"{name}_Daily.csv"

    # 2. Check whether the file already exists
    if os.path.exists(file_name):
        print(f"The file {file_name} already exists. Skipping.")
        continue # Move on to the next iteration of the loop

    # 3. Download the data
    data = yf.download(ticker, period="5y", progress=False)

    # 4. Check that the data was downloaded before saving it
    if not data.empty:
        data.to_csv(file_name)
    else:
        print(f"Could not retrieve the data for {name}.")


# Exchange rates of the assets that are not priced in USD (1 unit of currency = x USD)
# In a subfolder so they are not loaded as assets
currencies = ['EUR', 'GBP', 'CHF']
os.makedirs("FX", exist_ok=True)

for currency in currencies:
    file_name = os.path.join("FX", f"{currency}USD_Daily.csv")

    if os.path.exists(file_name):
        print(f"The file {file_name} already exists. Skipping.")
        continue

    # 6 years to cover the whole history of the CSV files already downloaded
    data = yf.download(f"{currency}USD=X", period="6y", progress=False)

    if not data.empty:
        data.to_csv(file_name)
    else:
        print(f"Could not retrieve the data for {currency}.")


commodities = {
    # Energy
    'Crude_Oil_WTI': 'CL=F',
    'Crude_Oil_Brent': 'BZ=F',
    'Natural_Gas': 'NG=F',
    'Heating_Oil': 'HO=F',
    'RBOBGasoline': 'RB=F',

    # Precious Metals
    'Gold': 'GC=F',
    'Silver': 'SI=F',
    'Platinum': 'PL=F',
    'Palladium': 'PA=F',

    # Agriculture
    'Corn': 'ZC=F',
    'Wheat': 'ZW=F',
    'Soybeans': 'ZS=F',
    'Sugar': 'SB=F',
    'Coffee': 'KC=F',
    'Oats': 'ZO=F',
    'RoughRice': 'ZR=F',
    'SoybeanOil': 'ZL=F',
    'SoybeanMeal': 'ZM=F',
    'KCWheat': 'KE=F',
    'Cotton': 'CT=F',
    'Cocoa': 'CC=F',
    'OrangeJuice': 'OJ=F',

    # Livestock
    'LiveCattle': 'LE=F',
    'LeanHogs': 'HE=F',
    'FeederCattle': 'GF=F',

    # Industrial Metals
    'Copper': 'HG=F',
    'Aluminum': 'ALI=F'
}

print("Downloading data...")

for name, ticker in commodities.items():
    file_name = f"{name}_Daily.csv"

    # 2. Check whether the file already exists
    if os.path.exists(file_name):
        print(f"The file {file_name} already exists. Skipping.")
        continue # Move on to the next iteration of the loop

    # 3. Download the data
    data = yf.download(ticker, period="5y", progress=False)

    # 4. Check that the data was downloaded before saving it
    if not data.empty:
        data.to_csv(file_name)
    else:
        print(f"Could not retrieve the data for {name}.")


bonds_futures = {
    # US Treasury futures
    'US2Y': 'ZT=F',
    'US5Y': 'ZF=F',
    'US10Y': 'ZN=F',
    'US30Y': 'ZB=F',

    # European bonds: no futures on Yahoo, so accumulating ETFs (no dividends paid)
    'EurozoneGovBond': 'XGLE.DE',
    'GermanyGovBond': 'X03G.DE',

    # Currency futures
    'EuroFX': '6E=F',
    'BritishPound': '6B=F',
    'JapaneseYen': '6J=F',
    'SwissFranc': '6S=F',
    'CanadianDollar': '6C=F',

    # Index future
    'Nasdaq100Future': 'NQ=F'
}

print("Downloading data...")

for name, ticker in bonds_futures.items():
    file_name = f"{name}_Daily.csv"

    if os.path.exists(file_name):
        print(f"The file {file_name} already exists. Skipping.")
        continue

    data = yf.download(ticker, period="5y", progress=False)

    if not data.empty:
        data.to_csv(file_name)
    else:
        print(f"Could not retrieve the data for {name}.")


# ==============================================================================
# TO DO ON BLOOMBERG
# Tickers written from memory: to check on the terminal.
# ==============================================================================
#
# BEFORE
#   - Ask Dr. Luu to validate the list, and whether prices (PX_LAST) or versions
#     with dividends are preferred. Apply the same choice everywhere.
#     Note: the DAX already includes dividends.
#   - Check terminal access and download quotas with the school.
#
# ON THE TERMINAL
#   1. Open Excel with the Bloomberg add-in (or Python with blpapi).
#   2. Test a formula with the wizard, for example:
#        =BDH("CAC Index","PX_LAST","01/01/2006","","FX=USD")
#   3. Ask the support desk (press HELP twice):
#        - whether FX=USD correctly converts European indices to USD
#        - how to get futures series adjusted for contract rolls
#   4. Download the longest possible history: it can be cut later.
#   5. Save the data as CSV, without filling holidays.
#   6. Note the empty tickers and the first date of each series.
#
# TICKERS (50)
#   US indices (4)      : SPX Index, INDU Index, RTY Index, NDX Index
#   European indices (8): SX5E Index, CAC Index, DAX Index, UKX Index, IBEX Index,
#                         FTSEMIB Index, AEX Index, SMI Index
#   Energy (5)          : CL1, CO1, NG1, HO1, XB1 Comdty
#   Metals (6)          : GC1, SI1, PL1, PA1, HG1, LA1 Comdty
#   Agriculture (10)    : C 1, W 1, KW1, S 1, BO1, SM1, SB1, KC1, CT1, CC1 Comdty
#   Livestock (3)       : LC1, FC1, LH1 Comdty
#   US bonds (4)        : TU1, FV1, TY1, US1 Comdty
#   European bonds (6)  : DU1, OE1, RX1, OAT1, IK1, G 1 Comdty
#   Currencies (4)      : DXY Curncy, EURUSD Curncy, GBPUSD Curncy, JPYUSD Curncy
#
# AFTER THE DOWNLOAD, RECORD:
#   Folder of the CSV files: [folder].
#   Period downloaded: [start date] to [end date].
#   Prices or dividends included: [PX_LAST / total return].
#   USD conversion done by Bloomberg: [yes / no].
#   Futures adjusted for contract rolls: [yes / no, method].
#   Empty or replaced tickers: [list].
#
# THEN:
#   1. Check each CSV (first date, gaps, extreme moves, negative prices
#      such as WTI in April 2020).
#   2. Choose a common period.
#   3. Adapt data_loading.py and R/data_loading.R to this format.
#   4. Rerun strategy 2a and equal weights, comparing rolling and expanding windows.
# ==============================================================================
