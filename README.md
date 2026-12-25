# How market shocks spread, and how to build portfolios that resist them

Research project at ESILV, supervised by Dr. Duc Thi Luu. *Work in progress: the results below are preliminary.*

## The project in 30 seconds

- **The question:** when one market falls, how much do the others follow? And can this information help build better investment portfolios?
- **What I did:** I collected 12 years of daily prices for about 45 financial assets (stock indices, commodities such as oil, gold or wheat, government bonds and currencies). I then measured how strongly they influence each other, drew maps of their links, and tested several investment strategies on past data.
- **What I found so far:** links between markets jump during crises (end of the Swiss franc floor in 2015, Covid in 2020) and take months to calm down. The assets group naturally by type on the network maps. None of the strategies tested is clearly better than a simple one yet.
- **Skills used:** Python and R, data cleaning, econometrics (time-series models), portfolio optimisation, network analysis and backtesting. When the standard R package needed about 86 GB of memory, I rewrote the model so it runs on a laptop, with the same results.

## Main results

### 1. Markets become more linked during crises

![Total connectedness index, 2014-2026](figures/tci_long_history.png)

**What the chart shows:** the line is the *total connectedness index* (TCI). It measures, each day, how much of the risk of an asset comes from the other assets, on a scale from 0 to 100%. A high value means that a shock on one market spreads to many others.

**What to remember:**
- The index jumps during known crises, such as the end of the Swiss franc floor (January 2015) and the Covid crash (March 2020).
- After each shock, it takes several months to come back down.
- The very first months (2014) are not reliable: the model is still learning, which takes about a year and a half.

### 2. Assets group naturally by type

![Minimum spanning tree by asset class](figures/mst_asset_class.png)

**What the chart shows:** each dot is an asset, coloured by type. Two assets are linked when their prices move together, and this map keeps only the strongest links (a *minimum spanning tree*).

**What to remember:** commodities (left), currencies (centre) and stock indices (right) form separate branches. Gold and other metals sit between commodities and currencies, and European government bonds are attached to European stocks. An algorithm that finds groups without knowing the asset types (Louvain) finds almost the same groups.

### 3. No strategy clearly beats the simple ones yet

Each strategy starts with $100,000 and is tested on April 2022 to October 2026, before trading fees.

| Strategy | In plain words | Return per year | Risk (volatility) | Sharpe ratio | Worst loss |
|---|---|---|---|---|---|
| Equal weights | Same amount in every asset | 5.7% | 9.5% | 0.62 | -15.9% |
| Eigenvector | Follows the main common movement of all assets | 8.7% | 10.8% | 0.80 | -15.5% |
| Betweenness | Avoids the 20% most central assets of the network | 6.9% | 9.6% | 0.73 | -14.3% |
| Markowitz | Classic optimisation of return against risk | 8.7% | 10.3% | 0.84 | -9.5% |
| Eigen-Markowitz | Combines the two previous ideas | 5.4% | 9.0% | 0.62 | -11.9% |

**How to read it:** the *Sharpe ratio* is the return earned per unit of risk, so higher is better. The *worst loss* is the largest drop from a peak.

**What to remember:** the differences are small, the test period is short (4.5 years), and they have not been tested statistically yet, so no strategy can be called better. Eigen-Markowitz is the least risky and spreads the money over more assets than Markowitz, but it earns less per unit of risk.

## Key terms

| Term | Meaning |
|---|---|
| Connectedness | How much the risk of one asset comes from shocks on other assets |
| TCI | Total connectedness index: the average connectedness of all assets, from 0 to 100% |
| NET | For one asset, shocks sent to the others minus shocks received. Positive means it mostly transmits shocks |
| TVP-VAR | A statistical model of all assets together, whose parameters change every day. It produces the TCI and the NET |
| Minimum spanning tree (MST) | A map that links all assets using only their strongest links, without loops |
| Eigenvector | A direction in which many assets move together. The first one is the movement of the whole market |
| Markowitz | A method that chooses the weights of a portfolio to get the best return for a given level of risk |
| Backtest | A test of a strategy on past data, using at each date only what was known at that date |
| Sharpe ratio | Return per unit of risk. Higher is better |

## Next steps

- Use a more balanced set of assets, with a similar number of each type, and possibly crypto-assets.
- Draw the network maps on several periods to see which links change during a crisis.
- Measure the role of each asset in the network (how central it is) and compare it with how much it transmits shocks.
- Build a strategy that changes when the market switches from calm to stress, using the TCI as a signal.

<details>
<summary><b>For technical readers: methods, code and limits</b></summary>

### Methods

**Data.** Daily closing prices from Yahoo Finance, converted to USD. Main sample: 46 assets from November 2021 to October 2026 (12 equity exposures, 27 commodity futures, 2 European government bond ETFs, 5 currency futures). Long history: 44 assets from May 2014, without aluminium (frozen prices in 2018-2019) and WTI (negative price on 2020-04-20, Brent is kept).

**Backtests.** Each decision uses only the data available at date t and applies from t+1. Strategies are long only, rebalanced weekly (daily for the eigenvector strategy), with an expanding window of at least 120 days. They are compared on return, volatility, Sharpe, Sortino, Calmar, maximum drawdown and effective number of assets. Transaction costs are reported as raw volumes (traded amount and number of trades), so that any fee level can be applied.

**Connectedness.** Generalized forecast error variance decompositions at a 10-day horizon (Diebold and Yilmaz, 2012), from a TVP-VAR with forgetting factors (Antonakakis, Chatziantoniou and Gabauer, 2020). `R/tvp_var_light.R` reimplements the filter of the `ConnectednessApproach` package, keeping only the latest matrices instead of about 86 GB of history. It gives the same results as the package on a 6-asset test. Its prior can be estimated on the first 120 days only, so that later values do not depend on future data.

**Networks.** Distance between two assets: sqrt(2(1 - correlation)) (Mantegna, 1999). Minimum spanning tree, planar maximally filtered graph (Tumminello et al., 2005) and Louvain communities weighted by correlation.

### Where to start

Both notebooks keep their outputs, so they can be read on GitHub without running anything:

- `analysis.ipynb`: portfolio strategies and their comparison (Python)
- `analysis_R.ipynb`: connectedness and networks (R)

The strategies tested from 2002, with assets that enter over time, are in [results/growing_universe.md](results/growing_universe.md).

HRP, NCO and the Deflated Sharpe Ratio, which counts the number of strategies tried, are in [results/strategy_tests.md](results/strategy_tests.md), with their references.

Which assets the methods point to, and why, is in [results/asset_consensus.md](results/asset_consensus.md).

The event study on the Lehman failure, compared with SVB and Covid, is in [results/event_study.md](results/event_study.md).

How the shocks of these three events spread between assets is in [results/shock_transmission.md](results/shock_transmission.md).

The comparison of the 11 largest US failures since 2002 is in [results/failures_study.md](results/failures_study.md).

The three crises asset by asset (prices, who sends volatility, volumes, safe havens) are in [results/asset_study.md](results/asset_study.md).

Long periods of high volume and what the price does are in [results/volume_episodes.md](results/volume_episodes.md).

What happens before, during and after a high volume is in [results/volume_effects.md](results/volume_effects.md).

### Project structure

| File | Role |
|---|---|
| `data.py` | Downloads 5 years of prices from Yahoo Finance as CSV files |
| `data_long.py` | Downloads the full history from 2014 and checks its quality |
| `data_universe.py` | Downloads the 50-asset universe (from 2002) and builds one table of prices in USD |
| `data_volatility.py` | Downloads implied volatility indices (VIX, VIX3M, OVX, GVZ) |
| `data_loading.py` | Loads the CSV files into one table of USD closing prices |
| `metrics.py` | Computes return, volatility, drawdown, Sharpe, Sortino, Calmar, effective number of assets, two eigenvalue metrics (risk on the first eigenvector, effective number of bets), and the Deflated Sharpe Ratio |
| `plots.py` | Plots the portfolio value curves |
| `event_study.py` | Abnormal returns of each asset after Lehman, SVB and the Covid crash, with a test against ordinary dates |
| `shock_transmission.py` | How the same three shocks spread: order, volatility transmission between groups, and change of the links |
| `failures_study.py` | Event study on all the US failures of at least 40 billion dollars since 2002, compared with random dates |
| `asset_study.py` | Lehman, SVB and Covid for each of the 50 assets: price changes, NET before, during and after, and volume compared with its usual level |
| `asset_profiles.py` | Safe havens and very volatile assets, and test of the volume as a signal |
| `volume_episodes.py` | Long periods of high volume of each asset, and what the price does during and after |
| `volume_effects.py` | How a high volume acts: size of the moves, days after a peak, falls and rises, links between assets |
| `strategies/same_weight.py` | Equal weights, bought once and never rebalanced |
| `strategies/eigen.py` | Daily rebalancing on the eigenvectors of the rolling correlation matrix |
| `strategies/eigen_diversified.py` | Weekly rebalancing: lower weights on the assets that follow the first eigenvector |
| `strategies/eigen_markowitz.py` | Weekly rebalancing on the eigenvectors of the correlation matrix: first eigenvector plus restricted Markowitz portfolios, allocated by a mean-variance optimiser |
| `strategies/betweenness.py` | Weekly rebalancing: excludes the most central assets of the minimum spanning tree, equal weights on the others |
| `strategies/markowitz.py` | Weekly rebalancing: long-only mean-variance optimisation on all assets |
| `strategies/dynamic_universe.py` | Same strategies from 2002 on a growing universe: each asset enters when it has 120 daily returns |
| `strategies/hierarchical.py` | HRP and NCO: group the assets that move together, then choose the weights |
| `strategy_tests.py` | All the strategies on the growing universe, with the Deflated Sharpe Ratio and a test against equal weights |
| `asset_consensus.py` | Assets favoured or avoided by six methods, why, and whether the methods agree |
| `strategies/regime_strategie.py` | Regime-based strategy (calm or stress), in progress, and transaction volumes |
| `R/data_loading.R` | Loads the same USD prices in R |
| `R/01_connectedness.R` | VAR, TVP-VAR and DCC-GARCH connectedness with the `ConnectednessApproach` package |
| `R/tvp_var_light.R` | Memory-light TVP-VAR connectedness |
| `R/02_mst.R` | Minimum spanning tree and Louvain communities |
| `R/03_pmfg.R` | Planar maximally filtered graph |
| `R/networks.R` | Functions that build the MST and the PMFG |
| `R/06_rolling_networks.R` | MST and PMFG on rolling 120-day windows since 2002, and comparison before, during and after five events (WorldCom, Lehman, Covid, FTX, SVB) |
| `R/04_tvp_var_sv.R` | TVP-VAR-SV on weekly realized variance of 5 assets |
| `R/05_spillovers.R` | IRF, FEVD and spillovers from the TVP-VAR-SV results |

### Running the project

Data files and large results are not stored in this repository.

```bash
pip install -r requirements.txt
python data.py        # 5 years of prices
python data_long.py   # optional: full history from 2014
python data_universe.py   # optional: 50-asset universe from 2002
python -m strategies.dynamic_universe   # optional: strategies on this universe, assets enter over time
python strategy_tests.py   # optional: HRP, NCO and Deflated Sharpe Ratio (about 2 minutes)
python asset_consensus.py   # optional: assets favoured by each method, needs `python -m article_metrics.run connectedness`
python event_study.py   # optional: Lehman, SVB and Covid event study
python shock_transmission.py   # optional: how the shocks of the three events spread
python failures_study.py   # optional: the largest US failures since 2002
python asset_study.py   # optional: the three crises asset by asset (about 5 minutes the first time)
python asset_profiles.py   # optional: safe havens, very volatile assets and test of the volume
python volume_episodes.py   # optional: long periods of high volume
python volume_effects.py   # optional: how a high volume acts
```

Then run `analysis.ipynb`. The results differ slightly depending on the download date.

R scripts run from the project root, for example `source("R/03_pmfg.R")`. They need `dplyr`, `purrr`, `zoo`, `tseries`, `vars`, `ConnectednessApproach`, `igraph` and `bvarsv` from CRAN, and `graph` and `RBGL` from Bioconductor.

### Limitations

- The main backtest sample covers about 4.5 years, and the results are sensitive to the risk aversion and to the matrix used for the eigenvectors.
- Returns are not measured on the same basis: most indices exclude dividends, bond ETFs include coupons, and futures exclude interest on uninvested capital.
- Futures are not adjusted for contract rolls, and Yahoo Finance has no European government bond futures, so accumulating ETFs are used instead.
- Holidays are filled with the last known price.
- Fees are reported as raw volumes and are not deducted from the performance.
- The TVP-VAR-SV results were computed with the US 10-year future and must be recomputed with copper.

</details>
