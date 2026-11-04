# Portfolio strategies on commodities and asset indices

Research project comparing long-only portfolio strategies built from the eigenvectors of the return matrix, on 46 assets. All strategies are compared on the same criteria: annualized return, annualized volatility, Sharpe, Sortino, Calmar, max drawdown and effective number of assets.

## Where to start

Open `analysis.ipynb`. It runs each strategy and compares the results, and its saved outputs can be read without running anything.

## Project structure

| File | Role |
|---|---|
| `data.py` | Downloads the prices from Yahoo Finance as CSV files |
| `data_loading.py` | Loads the CSV files into one table of USD closing prices |
| `metrics.py` | Computes return, volatility, drawdown, Sharpe, Sortino, Calmar and effective number of assets |
| `plots.py` | Plots the portfolio value curves |
| `strategies/same_weight.py` | Equal-weight benchmark, bought once and never rebalanced |
| `strategies/eigen.py` | Daily rebalancing on the eigenvectors of the rolling correlation matrix |
| `strategies/strategy_2a.py` | Weekly rebalancing: first eigenvector plus restricted Markowitz portfolios, allocated by a mean-variance optimiser |
| `strategies/betweenness.py` | Weekly rebalancing: excludes the most central assets of the minimum spanning tree, equal weights on the others |
| `strategies/markowitz.py` | Weekly rebalancing: long-only mean-variance optimisation on all the assets |
| `analysis.ipynb` | Runs the strategies and compares them |
| `R/data_loading.R` | Loads the same USD prices in R |
| `R/01_connectedness.R` | VAR, TVP-VAR and DCC-GARCH connectedness on all assets |
| `R/02_mst.R` | Minimum spanning tree on all assets |
| `R/03_pmfg.R` | Planar maximally filtered graph on all assets |
| `R/04_tvp_var_sv.R` | TVP-VAR-SV on weekly realized variance of 5 selected assets (long run, large output) |
| `R/05_spillovers.R` | IRF, FEVD and spillovers from the TVP-VAR-SV results |

## Running the project

Data files are not stored in this repository.

```bash
pip install -r requirements.txt
python data.py
```

Then run `analysis.ipynb`. `data.py` downloads the last 5 years, so the results will differ slightly depending on the download date.

R scripts run from the project root, for example `source("R/03_pmfg.R")`. They need `dplyr`, `purrr`, `zoo`, `tseries`, `vars`, `ConnectednessApproach`, `igraph` and `bvarsv` from CRAN, and `graph` and `RBGL` from Bioconductor. `R/05_spillovers.R` reads the output of `R/04_tvp_var_sv.R`.

## Assets

- 12 equity exposures: 3 US indices, 8 European indices and a Nasdaq 100 future
- 27 commodity futures
- 2 European government bond ETFs
- 5 currency futures

Government bond futures are not used. The CSV files of the 4 US Treasury futures are kept in `Exclus/`.

## Known limitations

- Returns are not measured on the same basis: most indices exclude dividends, bond ETFs include coupons, and futures exclude interest on uninvested capital.
- Yahoo Finance has no European government bond futures, so accumulating ETFs are used instead.
- Futures series are not adjusted by this project for contract rolls. Some extreme daily moves have not been checked yet.
- The results in `TVP_VAR_SV/` were computed with the US 10-year future. `R/04_tvp_var_sv.R` now uses copper instead, so they must be recomputed.
- Holidays are filled with the last known price.
- The sample covers about 4.5 years, and results are sensitive to the risk-aversion parameter.
- No transaction costs are included.
