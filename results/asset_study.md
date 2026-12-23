# The three crises, asset by asset

**Question:** which assets fall and which rise after Lehman, SVB and Covid, which ones always send volatility to the others, and are some assets traded more than others during a crisis?

**Answer on these data:** in the two crashes almost everything falls, except US Treasuries, the yen and, after 60 days, gold. The S&P 500, the Japan ETF and US financials send volatility in the three crises, and commodities mostly receive it. Volumes double or more in a crash. An unusual volume announces larger moves, but not their direction. *Preliminary results.*

## 1. Where does each asset go?

![Price change of the 50 assets](../figures/asset_price_changes.png)

- **Lehman and Covid look alike:** 39 of the 45 assets that existed in 2008 are down after 20 days in both. The order of the assets, from the largest fall to the largest rise, is also similar (rank correlation 0.63).
- **Up after 20 days in both crashes:** only US Treasuries (1-3 years and 20 years) and the Japanese yen (0% during Covid). Gold is not always a refuge at first: it is down 10% after 20 days of Covid, and up after 60 days.
- **SVB is different:** only 8 of 50 assets are down after 20 days, and 4 of them are banks. Crypto-assets, silver and gold miners rise the most.

## 2. Who sends, who receives?

![NET of each asset before, during and after the events](../figures/asset_net.png)

The NET is what an asset sends minus what it receives. The model needs the same assets at all dates, so there are two versions: 29 assets for the three events, and 50 assets for SVB and Covid. Their levels must not be compared.

Before: the 60 trading days before the event. During: the first 60 days. After: the next 60 days.

- **Always send:** S&P 500, Japan (ETF) and US financials, in the three events and the three periods of the 29-asset model. During the crises, it also holds with weekly volatility and with returns.
- **Always receive:** natural gas, coffee and cocoa, with the same checks.
- **During and after look the same** (rank correlation of 0.90 to 0.99): the roles taken in a crisis stay for months. Part of it comes from the model, which forgets the past slowly.
- **Before is different:** the roles before a crash say little about the roles during it (rank correlation 0.27 for Lehman, 0.12 for Covid with 29 assets).
- **With 50 assets:** high yield, corporate and emerging market bonds also send during both events. All the agricultural products and metals receive.
- **Change of role:** most other assets change from one crisis to another. Short-term Treasuries send during SVB (+51), which was a crisis of interest rates, and receive during Covid (-53).

The main sender of each asset is in `asset_main_senders.csv`. The strongest pairs are close neighbours: euro and Swiss franc, gold and silver, S&P 500 and US financials.

## 3. What is traded more?

![Volume compared with the usual volume](../figures/asset_volumes.png)

- **In a crash, almost everything is traded more.** Over 20 days the median asset has 2.1 times its usual volume after Lehman, 2.7 times during Covid, and 1.2 times after SVB.
- **The most traded assets show where the problem is.** After SVB, the US regional banks ETF has 13 times its usual volume on the first day. After Lehman, credit and real estate ETFs come first.
- **Being traded does not mean sending volatility.** Among 23 US stocks and ETFs, the value traded each day has no link with the NET (rank correlation 0.01 for Covid, -0.07 for SVB). The rise of the volume has none either.
- **In normal times** (median of the last 250 days), Apple trades about 12.7 billion dollars a day, the corporate bond ETF 3.3 and the Japan ETF 0.5. The Japan ETF sends a lot of volatility with a small volume.

## 4. Safe havens and very volatile assets

![Volatility and return in the worst weeks of the S&P 500](../figures/asset_profiles.png)

Three crises are not enough to call an asset a safe haven. Here each asset is measured on the 5% worst weeks of the S&P 500 since 2002 (63 weeks), and on its 6 falls of at least 15%.

| Profile | Rule | Assets |
|---|---|---|
| Safe haven | Rises on average, and more than half of the time, in the worst weeks | US Treasuries 20 years, Japanese yen, US Treasuries 1-3 years |
| Partial haven | Loses less than 1% on average in these weeks, rises in most large falls, less volatile than the S&P 500 | Gold, Swiss franc |
| Very volatile | At least 35% a year (S&P 500: 19%) | XRP, Litecoin, Ether, Bitcoin, natural gas, Deutsche Bank, gold miners, Brent, Brazil, palladium, US homebuilders |

- **A haven is not always safe:** in 2022 the S&P 500 fell 25% because of inflation and interest rates, and 20-year Treasuries fell 29%, the yen 21% and gold 7%.
- **Bitcoin is not a haven:** it loses 6.3% on average in the worst weeks, as much as the S&P 500.
- **Stable over time:** the two Treasuries and the yen are havens in 2002-2013 and in 2014-2026 taken separately. Gold and the Swiss franc change group.

## 5. Does the volume help to choose an asset?

At one date every 20 days, the volume of the last 5 days (compared with its usual level) is ranked against what follows, across the assets.

| Compared with | Rank correlation | t-statistic | At equal past volatility |
|---|---|---|---|
| Return of the next 20 days | 0.00 | -0.3 | 0.00 (t = -0.3) |
| Volatility of the next 20 days | 0.15 | 13.1 | 0.06 (t = 5.6) |

**How to read it:** an unusual volume does not say if the asset will rise or fall. It says that it will move more than usual. It is a signal of risk, not of direction. For example, after Lehman short-term Treasuries (x4.7) and high yield bonds (x3.4) were both heavily traded, but the first rose 1% and the second fell 25%.

## Limits

- "Sends" means "helps to predict", not "causes". A broad index contains many assets, so it is natural that it sends more.
- The Japan ETF is traded in New York, and reacts to US news at US hours. It is not the Tokyo market.
- Three crises only: a role seen three times is a pattern to test, not a rule.
- **Volumes of futures are not used:** Yahoo gives one contract only, and the volume jumps when the contract changes. An ETF replaces it for gold, silver, oil (WTI, not Brent), natural gas and the four currencies. There is no volume for copper, palladium and the six agricultural products.
- No volume in 2008 for the Euro Stoxx 50, European banks, eurozone bonds and crypto-assets.
- In 2008 some ETFs were very recent, so their usual volume was low and the ratio is high (emerging market bonds: 17 times on the first day).
- A high volume does not say if people buy or sell: each trade has a buyer and a seller.
- The volumes of crypto-assets given by Yahoo add many platforms and cannot be checked.
- The profiles use the full history. A strategy would have to compute them again at each date, with the past only. Crypto-assets are measured since 2014 or 2017.
- Parts 1 to 4 use data after the events. They are not trading signals. Part 5 only uses the volume known before.
- In `shock_transmission.md`, "after" means the first 60 days, called "during" here.

## Files

`asset_price_changes.csv`, `asset_net.csv`, `asset_main_senders.csv`, `asset_volume_ratios.csv` (with the share of ordinary dates with a volume at least as high) and `asset_value_traded.csv` (millions per day, in the currency of the asset). `asset_profiles.csv` and `asset_volume_test.csv`: parts 4 and 5.

To compute them again: `python asset_study.py`, then `python asset_profiles.py` (after `python data_universe.py`).
