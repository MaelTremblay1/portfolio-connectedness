# Connectedness of all assets: VAR, TVP-VAR and DCC-GARCH.
invisible(r"---(how to save my data.
saveRDS(dca_tvpvar, "results_tvpvar.rds")
to verify my save : 
test <- readRDS("results_tvpvar.rds")
identical(test$TABLE, dca_tvpvar$TABLE)   # doit afficher TRUE

to reuse my result without compute again my data :
library(ConnectednessApproach)
dca_tvpvar <- readRDS("results_tvpvar.rds")

print(dca_tvpvar$TABLE)
PlotTCI(dca_tvpvar)






)---")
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
print(optimal_lag)


dca_var <- ConnectednessApproach(data_zoo,
                                 model = "VAR",
                                 connectedness = "Time",
                                 nlag = optimal_lag,
                                 nfore = 10)

dca_tvpvar <- ConnectednessApproach(data_zoo,
                                    model = "TVP-VAR",
                                    connectedness = "Time",
                                    nlag = 1,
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
