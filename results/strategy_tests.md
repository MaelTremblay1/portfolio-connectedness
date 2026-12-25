# HRP, NCO and the Deflated Sharpe Ratio

Two strategies that group the assets before choosing the weights are added to the reference test ([growing universe](growing_universe.md), June 2002 to November 2026, 29 to 50 assets, weekly rebalancing, before fees). All the strategies are then tested again, counting the number of trials. *Preliminary results.*

![Value of $100,000 invested in June 2002](../figures/strategy_tests.png)

## In short

- **No strategy is proven better than equal weights** once the number of tests is counted.
- **HRP reduces the risk a lot, but mostly by buying short-term bonds:** 70% on average in US Treasuries of 1 to 3 years, for a return of 2.6% per year.
- **NCO does not improve Markowitz here:** Sharpe ratio of 0.99, against 1.05 for the usual Markowitz and 1.03 for Eigen-Markowitz.

## The two strategies

- **HRP** (Hierarchical Risk Parity) orders the assets so that similar ones are neighbours, cuts the list in two, gives more to the less risky half, and repeats in each half. It uses the covariance of the last 120 days and no expected return.
- **NCO** (Nested Clustered Optimization) runs one Markowitz inside each group of similar assets, then one between the groups. Two versions: minimum variance (last 120 days, comparable with HRP) and Markowitz with lambda = 10 (all the data up to t, comparable with Markowitz and Eigen-Markowitz).

These settings were chosen before looking at the results.

## Results

| Strategy | Return per year | Volatility | Worst loss | Sharpe | Sharpe, risk-free rate of 1.7% | US Treasuries 1-3Y | Turnover per year |
|---|---|---|---|---|---|---|---|
| Equal weights (weekly) | 11.6% | 12.0% | -35.5% | 0.98 | 0.83 | 2% | 1.3 |
| Eigen-diversified | 11.3% | 9.8% | -29.3% | 1.14 | 0.97 | 4% | 2.4 |
| Markowitz (lambda = 10) | 10.6% | 10.1% | -27.2% | 1.05 | 0.88 | 12% | 3.5 |
| Eigen-Markowitz (lambda = 10) | 9.5% | 9.3% | -28.1% | 1.03 | 0.84 | 15% | 4.5 |
| **NCO-Markowitz (lambda = 10)** | 8.0% | 8.1% | -24.3% | 0.99 | 0.78 | 20% | 3.9 |
| **HRP** | 2.6% | 2.4% | -10.8% | 1.09 | 0.38 | 70% | 6.3 |
| **NCO (minimum variance)** | 2.2% | 1.8% | -6.0% | 1.21 | 0.28 | 90% | 2.4 |
| Minimum variance | 2.5% | 1.8% | -5.8% | 1.43 | 0.45 | 90% | 1.6 |

The Sharpe ratios of HRP and of the minimum variance portfolios fall sharply with a risk-free rate of 1.7% (an assumed average), because they earn little more than cash.

## Is it luck?

| Strategy | Deflated Sharpe | Deflated Sharpe, risk-free rate of 1.7% | p-value against equal weights | p-value, corrected (Holm) |
|---|---|---|---|---|
| Equal weights (weekly) | 1.00 | 0.97 | | |
| Eigen-diversified | 1.00 | 0.99 | 0.022 | 0.22 |
| Markowitz (lambda = 10) | 1.00 | 0.98 | 0.66 | 1.00 |
| NCO-Markowitz (lambda = 10) | 1.00 | 0.95 | 0.92 | 1.00 |
| HRP | 1.00 | 0.37 | 0.68 | 1.00 |
| NCO (minimum variance) | 1.00 | 0.21 | 0.40 | 1.00 |
| Minimum variance | 1.00 | 0.52 | 0.061 | 0.55 |
| Eigenvector (1) | 0.97 | 0.78 | 0.0002 | 0.002 |

- **Deflated Sharpe Ratio:** the probability that the true Sharpe ratio is above the best one that luck would give after 23 trials (0.33 per year here). Above 0.95 is the usual threshold. It asks "is there anything at all?", not "is it better than equal weights?": equal weights pass it too.
- **p-value against equal weights:** test of Ledoit and Wolf (2008). The Holm correction accounts for the 11 strategies compared. Eigen-diversified goes from 0.022 to 0.22: its lead could be luck. The only significant difference is the eigenvector strategy, which is worse.

## Checks

- The formula gives the numbers of the example of Bailey and Lopez de Prado (threshold 0.1132, result 0.9004).
- HRP gives the same weights as a second version written separately from the article, on four dates. PyPortfolioOpt gives different weights because it groups directly on the distances between assets, where the article compares their full profiles of distances. With that shortcut, HRP has a Sharpe ratio of 1.15 instead of 1.09 and still holds 71% of US Treasuries 1-3Y.
- The strategies tested before give the same Sharpe ratios as before.
- Trading one day later changes little: 1.09 for HRP, 1.23 and 0.99 for the two NCO.
- Without US Treasuries 1-3Y, HRP earns 5.1% per year, with a Sharpe ratio of 1.06 (0.71 with a risk-free rate of 1.7%, against 0.84 for equal weights).
- Grouping with average linkage instead of Ward gives 1.21 and 0.97 for the two NCO.

## Limits

- The 23 trials are those found in the project notes. They are counted as independent although many strategies are similar, and the spread of their Sharpe ratios is measured on the 12 strategies of the table.
- The book groups the assets with k-means. Ward's method is used here because it always gives the same groups. It usually finds only 2 or 3 groups, which leaves little for NCO to exploit.
- The assets were chosen in 2026, fees are not deducted, and futures are not adjusted for contract rolls.

## Files

- [All the metrics, 12 strategies](strategy_tests.csv) and [Sharpe ratio by period](strategy_tests_periods.csv)
- Code: [`strategies/hierarchical.py`](../strategies/hierarchical.py), `deflated_sharpe` in [`metrics.py`](../metrics.py), and [`strategy_tests.py`](../strategy_tests.py), run with `python strategy_tests.py` (about 2 minutes)

## References

- Bailey, D. H. and Lopez de Prado, M. (2014). The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality. *The Journal of Portfolio Management*, 40(5), 94-107.
- Ledoit, O. and Wolf, M. (2008). Robust Performance Hypothesis Testing with the Sharpe Ratio. *Journal of Empirical Finance*, 15(5), 850-859.
- Lopez de Prado, M. (2016). Building Diversified Portfolios that Outperform Out of Sample. *The Journal of Portfolio Management*, 42(4), 59-69.
- Lopez de Prado, M. (2020). *Machine Learning for Asset Managers*. Cambridge University Press.
