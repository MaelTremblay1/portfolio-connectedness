# Portfolio Allocation and Cross-Market Interconnections

Research project (ESILV) on the dependence structure between equity indices
and commodities, and on how it can be used to build portfolios.

- **Python**: allocation strategies based on the eigenvalues and eigenvectors
  of the correlation matrix, compared with benchmark allocations (1/N…).
- **R**: measuring interconnections between commodities: Diebold-Yilmaz
  connectedness (VAR, TVP-VAR, DCC-GARCH), networks (minimum spanning tree,
  PMFG, communities) and a TVP-VAR with stochastic volatility.

## Data

Daily prices for 18 assets (September 2021 – September 2026), via yfinance:

- Equities: S&P 500, CAC 40, MSCI World, Nasdaq-100
- Energy: WTI, Brent, natural gas, heating oil
- Metals: gold, silver, platinum, palladium, copper
- Agriculture: corn, wheat, soybeans, sugar, coffee

## Files

| File | Purpose |
|---|---|
| `data.py` | Downloads the data and creates the `*_Daily.csv` files |
| `portfolio_strategies.py` | Eigenvector-based strategies, backtests and performance metrics |
| `loading_cleaning_data.R` | Connectedness, networks and TVP-VAR-SV |

## Usage

Python:

    pip install yfinance pandas numpy matplotlib cvxpy
    python data.py
    python portfolio_strategies.py

R:

    install.packages(c("dplyr", "purrr", "zoo", "tseries", "vars",
                       "ConnectednessApproach", "igraph", "bvarsv"))
    BiocManager::install(c("graph", "RBGL"))

## Status

Work in progress.
