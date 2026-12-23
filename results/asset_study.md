# The three crises, asset by asset

**Question:** which assets fall and which rise after Lehman, SVB and Covid, which ones always send volatility to the others, and are some assets traded more than others during a crisis?

**Answer on these data:** in the two crashes almost everything falls, except US Treasuries, the yen and, after 60 days, gold. The S&P 500, the Japan ETF and US financials send volatility in the three crises, and commodities mostly receive it. Volumes double or more in a crash, but the most traded assets are not the ones that send the most. *Preliminary results.*

## 1. Where does each asset go?

![Price change of the 50 assets](../figures/asset_price_changes.png)

- **Lehman and Covid look alike:** 39 of the 45 assets that existed in 2008 are down after 20 days in both. The order of the assets, from the largest fall to the largest rise, is also similar (rank correlation 0.63).
- **Up after 20 days in both crashes:** only US Treasuries (1-3 years and 20 years) and the Japanese yen (0% during Covid). Gold is not always a refuge at first: it is down 10% after 20 days of Covid, and up after 60 days.
- **SVB is different:** only 8 of 50 assets are down after 20 days, and 4 of them are banks. Crypto-assets, silver and gold miners rise the most.

## 2. Who sends, who receives?

![NET of each asset before and after the events](../figures/asset_net.png)

The NET is what an asset sends minus what it receives. The model needs the same assets at all dates, so there are two versions: 29 assets for the three events, and 50 assets for SVB and Covid. Their levels must not be compared.

- **Always send:** S&P 500, Japan (ETF) and US financials. This holds in the three events, with daily volatility, weekly volatility and returns.
- **Always receive:** natural gas, coffee, cocoa, corn and Novo Nordisk, with the same checks.
- **With 50 assets:** high yield, corporate and emerging market bonds also send in both events. All the agricultural products and metals receive.
- **Change of role:** most other assets change from one crisis to another. Short-term Treasuries send after SVB (+51), which was a crisis of interest rates, and receive during Covid (-53).

The main sender of each asset is in `asset_main_senders.csv`. The strongest pairs are close neighbours: euro and Swiss franc, gold and silver, S&P 500 and US financials.

## 3. What is traded more?

![Volume compared with the usual volume](../figures/asset_volumes.png)

- **In a crash, almost everything is traded more.** Over 20 days the median asset has 2.1 times its usual volume after Lehman, 2.7 times during Covid, and 1.2 times after SVB.
- **The most traded assets show where the problem is.** After SVB, the US regional banks ETF has 13 times its usual volume on the first day. After Lehman, credit and real estate ETFs come first.
- **Being traded does not mean sending volatility.** Among 23 US stocks and ETFs, the value traded each day has no link with the NET (rank correlation 0.01 for Covid, -0.07 for SVB). The rise of the volume has none either.
- **In normal times** (median of the last 250 days), Apple trades about 12.7 billion dollars a day, the corporate bond ETF 3.3 and the Japan ETF 0.5. The Japan ETF sends a lot of volatility with a small volume.

## Limits

- "Sends" means "helps to predict", not "causes". A broad index contains many assets, so it is natural that it sends more.
- The Japan ETF is traded in New York, and reacts to US news at US hours. It is not the Tokyo market.
- Three crises only: a role seen three times is a pattern to test, not a rule.
- **Volumes of futures are not used:** Yahoo gives one contract only, and the volume jumps when the contract changes. An ETF replaces it for gold, silver, oil (WTI, not Brent), natural gas and the four currencies. There is no volume for copper, palladium and the six agricultural products.
- No volume in 2008 for the Euro Stoxx 50, European banks, eurozone bonds and crypto-assets.
- In 2008 some ETFs were very recent, so their usual volume was low and the ratio is high (emerging market bonds: 17 times on the first day).
- A high volume does not say if people buy or sell: each trade has a buyer and a seller.
- The volumes of crypto-assets given by Yahoo add many platforms and cannot be checked.
- The study uses data after each event. It is not a trading signal.

## Files

`asset_price_changes.csv`, `asset_net.csv`, `asset_main_senders.csv`, `asset_volume_ratios.csv` (with the share of ordinary dates with a volume at least as high) and `asset_value_traded.csv` (millions per day, in the currency of the asset).

To compute them again: `python asset_study.py` (after `python data_universe.py`).
