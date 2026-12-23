# How does a high volume act?

**Question:** what happens before, during and after a high volume? This page describes, it does not look for a signal to buy or sell.

**Answer on these data:** a high volume goes with larger moves, up or down. It jumps in one day and fades over several weeks, and prices stay more agitated for a few days. Most assets are traded more when they fall than when they rise. *Preliminary results.*

The volume of the day is divided by the usual volume of the asset (median of the 250 days before). The move is divided by its usual standard deviation. This makes 42 assets comparable, on 216,870 days since 2002.

![Four effects of a high volume](../figures/volume_effects.png)

## 1. The same day: larger moves, no direction

| Volume / usual | Size of the move | Days up | Very large moves (above 2 standard deviations) |
|---|---|---|---|
| 0.5 to 1 | 0.54 | 53% | 1% |
| 1.5 to 2 | 1.00 | 50% | 11% |
| 3 to 5 | 1.40 | 50% | 23% |
| Above 5 | 1.50 | 51% | 24% |

From a quiet day to a day above 3 times the usual volume, the move is almost 3 times larger. The result is the same in 2002-2013 and 2014-2026.

## 2. Before and after a peak

A peak is a day with 3 times the usual volume, and none in the 20 days before: 1,657 peaks.

| Day | -5 | -1 | 0 | +1 | +5 | +20 |
|---|---|---|---|---|---|---|
| Volume, peak on a fall | 1.14 | 1.46 | 3.60 | 1.88 | 1.32 | 1.16 |
| Volume, peak on a rise | 1.06 | 1.37 | 3.63 | 1.79 | 1.23 | 1.16 |
| Size of the move, peak on a fall | 0.78 | 1.04 | 2.08 | 1.18 | 0.92 | 0.80 |
| Size of the move, peak on a rise | 0.73 | 0.89 | 1.73 | 0.92 | 0.78 | 0.80 |

Half of the jump or more disappears the next day, but the volume is still 16% above its usual level after 20 days. After a fall, prices stay agitated longer than after a rise.

## 3. Falls and rises

- **38 of 42 assets are traded more on their large falls than on their large rises.** The difference is largest for European banks, emerging market bonds and Novo Nordisk, and very small for about ten assets.
- **The yen, XRP and Litecoin do the opposite.** The yen is a safe haven, and crypto-assets attract buyers when they rise.
- **On the large falls of the S&P 500, risky and safe assets are both traded more:** high yield bonds 2.1 times, US financials 2.0, short-term Treasuries 1.9, yen 1.8. The first two fall, the last two rise on average.

## 4. Links between assets

Assets are a little more correlated when everything is traded more (rank correlation 0.24 on 299 periods of 20 days). At equal size of moves, nothing remains (-0.01). The links follow the volatility, not the volume itself.

## Limits

- **The volume does not cause the move.** News makes people trade and moves the price at the same time. These data cannot separate the two.
- A high volume does not say if people buy or sell: each trade has a buyer and a seller.
- Days and assets are not independent: many peaks come from the same crises.
- The volumes of crypto-assets cannot be checked. Gold, silver, oil, natural gas and currencies use the volume of an ETF, and Brent uses an ETF on WTI oil. Eight assets have no usable volume.

## Files

`volume_effects_classes.csv`, `volume_effects_around_peaks.csv`, `volume_effects_falls_and_rises.csv`, `volume_effects_links.csv`. To compute them again: `python volume_effects.py`, after `python asset_study.py`.
