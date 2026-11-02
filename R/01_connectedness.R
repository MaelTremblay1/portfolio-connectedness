# Connectedness of all assets: VAR, TVP-VAR and DCC-GARCH.

source("R/data_loading.R")
library(tseries)
library(vars)
library(ConnectednessApproach)

returns <- compute_returns(load_prices())

# Stationarity test (all p-values should ideally be < 0.05)
adf_pvalues <- sapply(returns %>% dplyr::select(-Date), function(x) adf.test(x)$p.value)
print(adf_pvalues)

data_zoo <- zoo(returns %>% dplyr::select(-Date), order.by = returns$Date)

# Lag selection
lag_select <- VARselect(data_zoo, lag.max = 10, type = "const")
print(lag_select$selection)
optimal_lag <- lag_select$selection[["AIC(n)"]]

dca_var <- ConnectednessApproach(data_zoo,
                                 model = "VAR",
                                 connectedness = "Time",
                                 nlag = optimal_lag,
                                 nfore = 10)

dca_tvpvar <- ConnectednessApproach(data_zoo,
                                    model = "TVP-VAR",
                                    connectedness = "Time",
                                    nlag = optimal_lag,
                                    nfore = 10)

dca_dcc_garch <- ConnectednessApproach(data_zoo,
                                       model = "DCC-GARCH",
                                       connectedness = "Time",
                                       nlag = optimal_lag,
                                       nfore = 10)

print(dca_var$TABLE)
print(dca_tvpvar$TABLE)
print(dca_dcc_garch$TABLE)

PlotTCI(dca_var)
PlotTCI(dca_tvpvar)
PlotTCI(dca_dcc_garch)
