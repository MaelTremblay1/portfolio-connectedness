"""Download the implied volatility indices, which may be used to detect the market regime."""
import os

import yfinance as yf

volatility_indices = {
    'VIX': '^VIX',      # S&P 500, 30 days
    'VIX3M': '^VIX3M',  # S&P 500, 3 months
    'OVX': '^OVX',      # crude oil (WTI)
    'GVZ': '^GVZ',      # gold
}

# In a subfolder so they are not loaded as assets
os.makedirs("Volatility", exist_ok=True)

print("Downloading data...")

for name, ticker in volatility_indices.items():
    file_name = os.path.join("Volatility", f"{name}_Daily.csv")

    if os.path.exists(file_name):
        print(f"The file {file_name} already exists. Skipping.")
        continue

    # 6 years, as for the exchange rates, to cover the whole history of the assets
    data = yf.download(ticker, period="6y", progress=False)

    if not data.empty:
        data.to_csv(file_name)
    else:
        print(f"Could not retrieve the data for {name}.")
