# Strategies from 2002 on a growing universe

The test starts in June 2002 with 29 assets. Each asset enters when it has 120 daily returns, up to 50 assets in May 2018. All prices are in USD, and results are before fees. *Preliminary results.*

![Value of $100,000 invested in June 2002](../figures/growing_universe.png)

## Metrics, June 2002 to November 2026

| Strategy | Return per year | Volatility | Sharpe | Worst loss | Effective assets |
|---|---|---|---|---|---|
| Equal weights (weekly) | 11.6% | 12.0% | 0.98 | -35.5% | 44.8 |
| Betweenness (exclude 20%) | 11.9% | 12.1% | 0.99 | -34.4% | 36.0 |
| Eigenvector (1) | 10.4% | 15.7% | 0.71 | -42.5% | 31.4 |
| Markowitz (lambda = 10) | 10.7% | 10.1% | 1.05 | -27.2% | 6.5 |
| Markowitz (lambda = 20) | 6.7% | 5.7% | 1.17 | -15.7% | 3.5 |
| Eigen-Markowitz (lambda = 10) | 9.5% | 9.3% | 1.03 | -28.1% | 7.3 |
| Eigen-Markowitz (lambda = 20) | 6.1% | 5.4% | 1.11 | -17.0% | 4.1 |

**How to read it:** Markowitz (lambda = 10) earns a little less than equal weights, but varies less and loses less at the worst moment. On average it holds the equivalent of only 6.5 assets.

## What to remember

- **2008 is the worst period for every strategy:** each worst loss ends between October 2008 and March 2009.
- **Crypto-assets raise the returns.** Without them, equal weights fall from 11.6% to 9.6% per year, and Markowitz (lambda = 10) from 10.7% to 8.5%.
- **Markowitz (lambda = 20) is mostly a cautious portfolio:** 46% on average in US Treasuries of 1 to 3 years. Its Sharpe ratio is flattered by a risk-free rate of 0.

## Limits

- The assets were chosen in 2026, and some are known winners, such as Apple and Bitcoin. The returns are therefore too optimistic.
- The differences between strategies have not been tested statistically.
- Futures are not adjusted for contract rolls.

## Files

- [Full metrics](growing_universe.csv), and [the same test without crypto-assets](growing_universe_without_crypto.csv)
- Code: [`strategies/dynamic_universe.py`](../strategies/dynamic_universe.py), run with `python -m strategies.dynamic_universe`
