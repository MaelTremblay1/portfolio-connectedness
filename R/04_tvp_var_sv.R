# TVP-VAR-SV on the weekly realized variance of 5 assets.
# Long run, and exporting the draws can take several GB.

source("R/data_loading.R")
library(bvarsv)

# Copper: hub of the MST and PMFG graphs (best average rank on degree and betweenness)
ASSETS <- c("S&P_500", "EuroStoxx50", "Crude_Oil_Brent", "Gold", "Copper")
TAU <- 50
NREP <- 50000
NBURN <- 5000
EXPORT_FOLDER <- "results_bv"

# Sum of squared returns over 5-day periods
RV_matrix_fn <- function(returns, assets) {
  n <- nrow(returns)
  Y <- matrix(NA, nrow = 0, ncol = length(assets))
  colnames(Y) <- assets

  for (j in seq(1, n, by = 5)) {
    end <- min(j + 4, n)
    row <- sapply(assets, function(name) sum(returns[[name]][j:end]^2))
    Y <- rbind(Y, row)
  }
  rownames(Y) <- NULL
  Y
}

export_bv <- function(bv, export_folder) {
  for (name in names(bv)) {
    elem <- bv[[name]]
    path <- file.path(export_folder, paste0(name, ".csv"))

    if (is.matrix(elem)) {
      # 2D case: direct export
      write.csv(elem, path, row.names = FALSE)
      cat(name, ": 2D matrix exported\n")

    } else if (is.array(elem) && length(dim(elem)) == 3) {
      # 3D case: flatten to long format
      df <- as.data.frame.table(elem)
      colnames(df) <- c("dim1", "dim2", "dim3", "value")
      write.csv(df, path, row.names = FALSE)
      cat(name, ": 3D array flattened and exported\n")

    } else if (is.numeric(elem) && length(elem) == 1) {
      # Scalar case (such as M and p)
      write.csv(data.frame(value = elem), path, row.names = FALSE)
      cat(name, ": scalar exported\n")

    } else {
      cat(name, ": unsupported type, skipped (", class(elem), ")\n")
    }
  }
}

returns_daily <- compute_returns(load_prices())

# a missing asset would silently give a column of zeros
stopifnot(all(ASSETS %in% names(returns_daily)))

RV_matrix <- RV_matrix_fn(returns_daily, ASSETS)
print(dim(RV_matrix))   # 5 columns expected

bv <- bvar.sv.tvp(RV_matrix, p = 1, tau = TAU, nrep = NREP, nburn = NBURN)
str(bv, max.level = 1)

dir.create(EXPORT_FOLDER, showWarnings = FALSE)
export_bv(bv, EXPORT_FOLDER)

# Light file for 05_spillovers.R, which only needs the posterior means
saveRDS(list(Beta = bv$Beta.postmean, H = bv$H.postmean, assets = ASSETS),
        file.path(EXPORT_FOLDER, "postmean.rds"))

cat("\nExport finished. Files in:", normalizePath(EXPORT_FOLDER), "\n")
