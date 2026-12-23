# Strategies from 2002 on a growing universe

The test starts in June 2002 with 29 assets. Each asset enters when it has 120 daily returns, up to 50 assets in May 2018. All prices are in USD, and results are before fees. *Preliminary results.*

![Value of $100,000 invested in June 2002](../figures/growing_universe.png)

## Metrics, June 2002 to November 2026

| Strategy | Return per year | Volatility | Sharpe | Worst loss | Effective assets | Risk on EV1 | Effective bets |
|---|---|---|---|---|---|---|---|
| Equal weights (weekly) | 11.6% | 12.0% | 0.98 | -35.5% | 44.8 | 70% | 2.9 |
| Betweenness (exclude 20%) | 11.9% | 12.1% | 0.99 | -34.4% | 36.0 | 65% | 3.6 |
| Eigenvector (1) | 10.4% | 15.7% | 0.71 | -42.5% | 31.4 | 91% | 1.6 |
| Eigen-diversified | 11.3% | 9.8% | 1.14 | -29.3% | 35.2 | 42% | 4.7 |
| Markowitz (lambda = 10) | 10.7% | 10.1% | 1.05 | -27.2% | 6.5 | 31% | 7.9 |
| Markowitz (lambda = 20) | 6.7% | 5.7% | 1.17 | -15.7% | 3.5 | 33% | 7.3 |
| Eigen-Markowitz (lambda = 10) | 9.5% | 9.3% | 1.03 | -28.1% | 7.3 | 34% | 6.6 |
| Eigen-Markowitz (lambda = 20) | 6.0% | 5.4% | 1.11 | -17.0% | 4.1 | 39% | 5.2 |

**How to read it:** Markowitz (lambda = 10) earns a little less than equal weights, but varies less and loses less at the worst moment. On average it holds the equivalent of only 6.5 assets.

**The two eigenvalue metrics** (`eigen_risk` in `metrics.py`) look at the risk instead of the amounts:

- *Risk on EV1* is the share of the portfolio variance that comes from the first eigenvector, the common movement of the assets.
- *Effective bets* is the number of independent movements that share the risk (Meucci, 2009). Equal weights hold 45 assets, but make only about 3 independent bets.

## Eigen-diversified against equal weights

Each weight is proportional to 1 minus the correlation of the asset with the common movement, so the strategy avoids the first eigenvector instead of buying it.

| Test | Sharpe, Eigen-diversified | Sharpe, equal weights | p-value |
|---|---|---|---|
| Main test, risk-free rate of 0 | 1.14 | 0.98 | 0.022 |
| Risk-free rate of 1.7% | 0.97 | 0.83 | 0.059 |
| Risk-free rate of 3% | 0.83 | 0.73 | 0.12 |
| Without crypto-assets | 1.05 | 0.88 | 0.028 |

- Windows of 60 and 250 days give Sharpe ratios of 1.12 and 1.14.
- Constant weights equal to the average weights of the strategy give 1.08 (p = 0.19 for the difference). Most of the gain therefore comes from holding fewer stocks, and the benefit of adapting the weights over time is not proven. This check uses future data, so it is not a strategy.
- The p-values use the test of Ledoit and Wolf (2008), and are not corrected for the number of strategies compared.

## What to remember

- **2008 is the worst period for every strategy:** each worst loss ends between October 2008 and March 2009.
- **Crypto-assets raise the returns.** Without them, equal weights fall from 11.6% to 9.6% per year, and Markowitz (lambda = 10) from 10.7% to 8.5%.
- **Markowitz (lambda = 20) is mostly a cautious portfolio:** 46% on average in US Treasuries of 1 to 3 years. Its Sharpe ratio is flattered by a risk-free rate of 0.

## Limits

- The assets were chosen in 2026, and some are known winners, such as Apple and Bitcoin. The returns are therefore too optimistic.
- Only Eigen-diversified has been tested statistically here. The rule was designed after seeing the weak results of the eigenvector strategy on the same data.
- The figure does not include Eigen-diversified.
- Futures are not adjusted for contract rolls.

## Files

- [Full metrics](growing_universe.csv), and [the same test without crypto-assets](growing_universe_without_crypto.csv)
- Code: [`strategies/dynamic_universe.py`](../strategies/dynamic_universe.py), run with `python -m strategies.dynamic_universe`
