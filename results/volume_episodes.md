# Long periods of high volume

**Question:** when an asset is traded much more than usual for a long time, what does its price do?

**Answer on these data:** a long period of high volume shows where something important is happening, but it does not say if the price will rise or fall. Before Lehman, it pointed to the banks and to housing more than a year early. Before Covid and SVB, it showed nothing. *Preliminary results.*

A period starts when the average volume of 20 days reaches 2 times the usual volume, and ends when it falls below 1.5 times. The usual volume is the median of the 250 days before. Only periods of at least 60 trading days are kept: 165 periods, on 34 of the 42 assets with a usable volume.

## 1. When does it happen?

![Long periods of high volume of each asset](../figures/volume_episodes_timeline.png)

- **2007 and early 2008 stand out:** on 21 April 2008, 12 of 34 assets were in a long period of high volume (35%). The average since 2002 is 5%, and the highest since mid-2009 is 17%.
- **The day before Covid (21 February 2020): 1 asset of 42. The day before SVB: none.**
- The price rose in 59% of the periods and fell in the others.

## 2. Four examples

![Price and volume for four assets](../figures/volume_episodes_cases.png)

| Asset | High volume | Price over the period |
|---|---|---|
| US financials | March 2007 to April 2008, up to 12 times the usual volume | -21% |
| US homebuilders | April 2007 to May 2008, up to 6 times | -52% |
| US regional banks | March to August 2023, up to 6 times | -12%, and the fall came before |
| Bitcoin | January 2017 to June 2018, up to 15 times | +562%, with a peak in December 2017 |

For US financials, the signal is known on 30 May 2007. From the next day to the last day before Lehman, they lost 42%, and the S&P 500 lost 18%. These four cases were chosen because they are clear: part 3 uses all of them.

## 3. Is it a signal?

The signal is the 60th day of the period. What follows is measured from the next day, over 120 days.

| After the signal | After | Same assets on ordinary dates | t-statistic |
|---|---|---|---|
| Price higher 120 days later | 65% | 60% | not tested |
| Volatility, compared with usual | 1.13 | 1.04 | 1.5 |
| Fall of at least 20% at some point | 22% | 15% | 1.3 |

- **No direction:** the price continues in the same direction as during the first 60 days in 50% of the cases, like a coin toss.
- **A little more risk, but not proven:** volatility and large falls are more frequent, but the difference is not significant (t below 2).
- The conclusion on returns is the same with other thresholds (1.75 or 2.5 times) and other lengths (40 or 90 days).

## Limits

- Lehman is only one case. A warning seen once is not a rule.
- In 2007 many ETFs were recent and their volume was growing fast. This makes the ratio higher, and most of the assets flagged in 2007 and 2008 are ETFs. The S&P 500 index itself had no long period.
- The usual volume moves with time: after a year of high volume, high becomes usual, and the period ends even if the volume stays high.
- Signals of the same quarter count as one observation in the t-statistics, because assets move together. Average returns are pulled up by a few very large rises of crypto-assets.
- A high volume does not say if people buy or sell. Volumes of crypto-assets cannot be checked.
- Brent uses the volume of an ETF on WTI oil.

## Files

`volume_episodes.csv` (the 165 periods) and `volume_episodes_test.csv`. To compute them again: `python volume_episodes.py`, after `python asset_study.py`.
