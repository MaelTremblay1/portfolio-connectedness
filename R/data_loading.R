# Loads prices and computes returns.
# All scripts must be run from the project root.

library(dplyr)
library(purrr)
library(zoo)

FOLDER <- getwd()

# Quote currency of the assets that are not priced in USD
CURRENCIES <- c(
  CAC_40 = "EUR", EuroStoxx50 = "EUR", DAX = "EUR", IBEX35 = "EUR", FTSEMIB = "EUR", AEX = "EUR",
  EurozoneGovBond = "EUR", GermanyGovBond = "EUR",
  FTSE100 = "GBP", SMI = "CHF"
)

# Asset class of each asset, used to color the network graphs
ASSET_CLASSES <- list(
  Equity = c("S&P_500", "DowJones", "Russell2000", "Nasdaq100Future", "CAC_40", "EuroStoxx50",
             "DAX", "FTSE100", "IBEX35", "FTSEMIB", "AEX", "SMI",
             # 50-asset universe: countries, stocks and sector ETFs
             "Japan", "China", "Brazil", "Apple", "ExxonMobil", "JohnsonJohnson", "NovoNordisk", "Walmart",
             "Verizon", "LockheedMartin", "NextEra", "LVMH", "DeutscheBank", "USFinancials", "USRegionalBanks",
             "EuropeBanks", "USRealEstate", "GoldMiners", "USHomebuilders"),
  Bond = c("EurozoneGovBond", "GermanyGovBond", "USTreasury1_3Y", "USTreasury20Y", "USInflationLinked",
           "USMunicipal", "USInvestmentGrade", "USHighYield", "EmergingGovBond"),
  Currency = c("EuroFX", "BritishPound", "JapaneseYen", "SwissFranc", "CanadianDollar"),
  Crypto = c("Bitcoin", "Ether", "XRP", "Litecoin")
)
CLASS_COLORS <- c(Equity = "#2a78d6", Commodity = "#eb6834", Bond = "#1baf7a", Currency = "#eda100",
                  Crypto = "#8e5bd0")

asset_colors <- function(assets) {
  classes <- rep("Commodity", length(assets))
  for (class_name in names(ASSET_CLASSES)) {
    classes[assets %in% ASSET_CLASSES[[class_name]]] <- class_name
  }
  CLASS_COLORS[classes]
}

plot_network <- function(graph, title, colors, layout, labels = NULL,
                         edge_color = "#b5b4af", edge_width = 1.5) {
  plot(graph,
       layout = layout,
       vertex.color = colors,
       vertex.frame.color = "white",
       vertex.size = 4.5,
       vertex.label.cex = 0.75,
       vertex.label.color = "#0b0b0b",
       vertex.label.family = "sans",
       vertex.label.dist = 1,
       vertex.label.degree = -pi / 2,
       edge.color = edge_color,
       edge.width = edge_width,
       asp = 0,      # use the full width of the figure
       margin = 0,
       main = title)
  if (!is.null(labels)) {
    legend("bottomleft", legend = names(labels), col = labels, pch = 19, pt.cex = 1.5, bty = "n")
  }
}

read_close <- function(path) {
  df <- read.csv(path, skip = 3, header = FALSE)
  colnames(df)[1:2] <- c("Date", "Close")
  df <- df[, c("Date", "Close")]
  df$Date <- as.Date(df$Date)
  df[order(df$Date), ]
}

read_asset <- function(path, folder = FOLDER) {
  asset_name <- gsub("_Daily\\.csv$", "", basename(path))
  df <- read_close(path)
  if (asset_name %in% names(CURRENCIES)) {
    # convert to USD with the last known exchange rate at each date
    fx <- read_close(file.path(folder, "FX", paste0(CURRENCIES[[asset_name]], "USD_Daily.csv")))
    position <- findInterval(as.numeric(df$Date), as.numeric(fx$Date))
    position[position == 0] <- NA
    df$Close <- df$Close * fx$Close[position]
  }
  df %>% dplyr::rename(!!asset_name := Close)
}

# Closing prices in USD: one Date column, then one column per asset
load_prices <- function(folder = FOLDER, start = NULL, excluded = character()) {
  files <- list.files(folder, pattern = "_Daily\\.csv$", full.names = TRUE)
  files <- files[!gsub("_Daily\\.csv$", "", basename(files)) %in% excluded]
  prices <- map(files, read_asset, folder = folder) %>%
    reduce(full_join, by = "Date") %>%
    arrange(Date)

  # stop at the last date on which every asset traded,
  # then holidays take the last known price
  prices <- prices[seq_len(max(which(complete.cases(prices)))), ]
  prices[-1] <- lapply(prices[-1], na.locf, na.rm = FALSE)
  if (!is.null(start)) prices <- prices[prices$Date >= as.Date(start), ]
  na.omit(prices)
}

# Full Yahoo history from May 2014, without the two assets with unusable prices.
# Aluminum: prices frozen in 2018-2019. WTI: negative price on 2020-04-20 (Brent is kept).
load_long_prices <- function() {
  load_prices(file.path(FOLDER, "long_history"), "2014-05-06", c("Aluminum", "Crude_Oil_WTI"))
}

# Prices in USD of the 50-asset universe, built by data_universe.py.
# Only the assets that already have a price at the start date are kept (see data_loading.py),
# unless all_assets = TRUE: the prices are then empty (NA) before the first price of an asset.
load_universe_prices <- function(start = "2017-11-09", all_assets = FALSE) {
  prices <- read.csv(file.path(FOLDER, "universe_50", "prices_usd.csv"), check.names = FALSE)
  prices$Date <- as.Date(prices$Date)
  prices <- prices[prices$Date >= as.Date(start), ]
  if (all_assets) return(prices)
  prices[, !is.na(unlist(prices[1, ]))]
}

compute_returns <- function(prices) {
  prices %>%
    mutate(across(-Date, ~ c(NA, diff(log(.))))) %>%
    na.omit()
}

distance_matrix <- function(returns) {
  sqrt(2 * (1 - cor(returns %>% dplyr::select(-Date))))
}
