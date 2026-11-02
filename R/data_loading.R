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

read_close <- function(path) {
  df <- read.csv(path, skip = 3, header = FALSE)
  colnames(df)[1:2] <- c("Date", "Close")
  df <- df[, c("Date", "Close")]
  df$Date <- as.Date(df$Date)
  df[order(df$Date), ]
}

read_asset <- function(path) {
  asset_name <- gsub("_Daily\\.csv$", "", basename(path))
  df <- read_close(path)
  if (asset_name %in% names(CURRENCIES)) {
    # convert to USD with the last known exchange rate at each date
    fx <- read_close(file.path(FOLDER, "FX", paste0(CURRENCIES[[asset_name]], "USD_Daily.csv")))
    position <- findInterval(as.numeric(df$Date), as.numeric(fx$Date))
    position[position == 0] <- NA
    df$Close <- df$Close * fx$Close[position]
  }
  df %>% dplyr::rename(!!asset_name := Close)
}

# Closing prices in USD: one Date column, then one column per asset
load_prices <- function() {
  files <- list.files(FOLDER, pattern = "_Daily\\.csv$", full.names = TRUE)
  prices <- map(files, read_asset) %>%
    reduce(full_join, by = "Date") %>%
    arrange(Date)

  # stop at the last date on which every asset traded,
  # then holidays take the last known price
  prices <- prices[seq_len(max(which(complete.cases(prices)))), ]
  prices[-1] <- lapply(prices[-1], na.locf, na.rm = FALSE)
  na.omit(prices)
}

compute_returns <- function(prices) {
  prices %>%
    mutate(across(-Date, ~ c(NA, diff(log(.))))) %>%
    na.omit()
}

distance_matrix <- function(returns) {
  sqrt(2 * (1 - cor(returns %>% dplyr::select(-Date))))
}
