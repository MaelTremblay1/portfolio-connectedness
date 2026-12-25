# Which assets do the methods point to?

Before turning a method into a strategy, this study asks where it sends the money, and why. If several methods point to the same assets, that group is a candidate for the portfolio. June 2002 to November 2026, 29 to 50 assets, one measure every 20 trading days, using only the data known at each date. *Preliminary results.*

![Mean score of each asset for each method](../figures/asset_consensus.png)

## In short

- **The methods agree on what to avoid more than on what to buy.** Four methods or more avoid the S&P 500, US financials, US regional banks, European banks, the Euro Stoxx 50 and US homebuilders.
- **Five assets are favoured by four methods or more:** live cattle, US Treasuries 1-3Y, US municipal bonds, euro area government bonds and natural gas. With methods that have nothing in common, there would be about one.
- **What they share is a weak link with the common movement of the markets**, not a high return.
- The group protects in bad months, but earns less in normal ones.

## Why each method chooses its assets

Rank correlation between the score of an asset and its characteristics, from -1 to 1:

| Method | Volatility | Correlation with the common movement | Past return |
|---|---|---|---|
| HRP | **-0.86** | -0.34 | -0.43 |
| NCO (minimum variance) | -0.28 | -0.21 | -0.17 |
| NCO-Markowitz | -0.07 | -0.31 | **0.32** |
| Eigen-diversified | -0.09 | **-1.00** (by construction) | 0.05 |
| Network (not central) | 0.21 | -0.24 | 0.14 |
| Volatility (receives) | 0.15 | **-0.43** | 0.21 |

HRP looks for calm assets. NCO-Markowitz looks for past winners. The three others look for assets that are far from the market. The Deflated Sharpe Ratio is not in the table: it judges a strategy and does not choose assets.

## Does the group hold with the past only?

At each date, an asset is *favoured* (or *avoided*) if at least 4 of the 6 methods put it in their top (or bottom) third. Mean change over the next 20 trading days, 286 dates since January 2004:

| | Favoured | Others | Avoided | S&P 500 |
|---|---|---|---|---|
| All the dates | 0.6% | 0.9% | 0.8% | 0.8% |
| The 29 worst dates for the S&P 500 | -2.0% | -3.9% | -9.0% | -7.9% |
| After Lehman (3 assets favoured) | -15% | -19% | -21% | -28% |
| After the Covid peak (5 assets favoured) | -7% | -25% | -36% | -29% |

- In the 29 worst dates, the favoured group did better than the avoided group every time, and better than the others 3 times out of 4.
- **The Lehman result is weak.** The group had only live cattle, the Swiss SMI and the British pound, and fell 15%.

## Limits

- **The six methods are not six independent opinions.** Most use the same 120 days of correlations. The chance level assumes independence, so the agreement is less surprising than it looks.
- The S&P 500 is almost always in the avoided group, so its bad months are bad for that group by definition.
- Live cattle prices are unreliable in May 2005 and January 2006, and natural gas futures are not adjusted for contract rolls. Both can look unrelated to the market partly because of this.
- NCO (minimum variance) gives almost nothing to most assets, so its ranking beyond the first few is not informative.
- The thresholds (a third, 4 methods) were chosen before the results, and other values were not tested.

## Files

- [Scores, votes and characteristics of the 50 assets](asset_consensus.csv), [why](asset_consensus_why.csv), [similarity between the methods](asset_consensus_links.csv), [group at each date and what it does next](asset_consensus_check.csv)
- Code: [`asset_consensus.py`](../asset_consensus.py), less than 1 minute. It needs the volatility connectedness of `article_metrics`.
