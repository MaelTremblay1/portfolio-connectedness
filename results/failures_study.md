# Do large failures spread to the other markets?

**Question:** Lehman was followed by a general fall. Is that what usually happens when a large company or bank fails?

**Answer on these data:** no. Among the 11 US failures of at least 40 billion dollars since 2002, only the two of September 2008 (Lehman and Washington Mutual) were followed by abnormal moves in a large part of the assets. After 20 days the 9 others look like ordinary dates on average, SVB being slightly higher (14% of the assets). *Preliminary results.*

![Assets hit and change of the TCI after each failure](../figures/failures_study.png)

Grey: failures outside the rule, shown for information. TCI: share of the uncertainty of a group of assets that comes from the others.

## How the failures were chosen

All US companies and banks that failed since 2002 with at least 40 billion dollars of assets. The rule is fixed first, because choosing only famous failures would give too much weight to those that had consequences. Wirecard and FTX are smaller or not American, so they are not in the averages.

| Failure | First trading day after the news | Assets (billion USD) | Abnormal after 1 day | After 20 days | S&P 500 after 20 days |
|---|---|---|---|---|---|
| WorldCom | 2002-07-22 | 104 | 21% | 3% | +10% |
| Conseco | 2002-12-18 | 61 | 3% | 0% | +1% |
| Lehman | 2008-09-15 | 691 | 38% | 62% | -28% |
| Washington Mutual | 2008-09-26 | 328 | 0% | 44% | -25% |
| General Motors | 2009-06-01 | 91 | 13% | 0% | 0% |
| CIT | 2009-11-02 | 80 | 4% | 4% | +6% |
| MF Global | 2011-10-31 | 41 | 9% | 2% | -7% |
| Energy Future | 2014-04-29 | 41 | 0% | 4% | +2% |
| PG&E | 2019-01-29 | 71 | 2% | 2% | +6% |
| SVB | 2023-03-10 | 209 | 20% | 14% | +5% |
| First Republic | 2023-05-01 | 229 | 8% | 2% | +1% |
| *Wirecard* | 2020-06-25 | | 4% | 2% | +6% |
| *FTX* | 2022-11-11 | | 10% | 2% | -1% |

"Abnormal" is the share of the assets whose move is larger than on 95% of their ordinary dates. About 5% is expected on any date.

## Is it more than chance?

The average share is compared with the same number of dates drawn at random, 20,000 times.

| Failures | Window | Average share | All dates | Random draws at least as high |
|---|---|---|---|---|
| All 11 | 1 day | 10.7% | 5.1% | 1.4% |
| All 11 | 20 days | 12.6% | 5.3% | 0.7% |
| 9, without September 2008 | 1 day | 8.9% | 5.1% | 6.5% |
| 9, without September 2008 | 20 days | 3.6% | 5.3% | 75% |

**How to read it:** with the 11 failures the effect looks strong, but it comes from September 2008 only. Without it, a failure is followed by no more abnormal moves over 20 days than a random date. There may be a small effect on the first day.

## What makes a failure spread?

These data cannot say. There is only one episode of general spread, so any explanation would fit. Two simple ideas are not enough alone:

- **Size:** First Republic (229 billion) and SVB (209) are the largest after September 2008, and did not spread. The link between size and share of assets hit is not significant (rank correlation 0.51, p = 0.11).
- **A nervous market before:** General Motors and WorldCom failed with a volatility higher than before Lehman, and the 20 days after were ordinary.

## Limits

- **The filing is often expected.** The market can react when the bad news comes, before the filing. If the window can start up to 20 days earlier, WorldCom (41% of the assets, after its accounting fraud was revealed in June 2002) and FTX (32%) are also high. For the others the conclusion does not change.
- **Lehman and Washington Mutual are the same episode**, 9 trading days apart. Their effects cannot be separated.
- **Rescues:** SVB, General Motors and First Republic came with strong public intervention. The result says what happened, not what would have happened without help.
- **Only failures of listed or regulated US firms.** Rescued firms (AIG, Bear Stearns) are not failures here.
- **Different assets:** 29 assets in 2002, 45 in 2008, 50 since 2017. The TCI starts in 2004, so there is none for WorldCom and Conseco.
- The study uses data after each event. It is not a trading signal.

## Sources and files

- Dates and assets: [247wallst.com](https://247wallst.com/investing/2019/01/15/11-largest-bankruptcies-of-all-time/), [davemanuel.com](https://www.davemanuel.com/50-largest-corporate-bankruptcies-us-history.php), [foxbusiness.com](https://www.foxbusiness.com/energy/pge-filed-for-bankruptcy-a-list-of-others-who-did-as-well), and [Wikipedia](https://en.wikipedia.org/wiki/List_of_largest_bank_failures_in_the_United_States) for the banks.
- `failures_study.csv`: all the measures by failure. `failures_study_tests.csv`: the comparison with random dates.

To compute them again: `python failures_study.py` (a few seconds, after `python data_universe.py`).
