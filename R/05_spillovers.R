# IRF, FEVD and spillovers from the results of 04_tvp_var_sv.R.

EXPORT_FOLDER <- "results_bv"
HORIZON <- 8

IRF <- function(Beta, H_matrix, H) {
  M <- dim(Beta)[1]
  F_all <- Beta[, 2:(M + 1), ]    # the first column is the constant (p = 1)
  n <- dim(Beta)[3]
  arr <- array(NA, dim = c(M, M, H, n))

  for (t in 1:n) {
    Ft <- F_all[, , t]
    P  <- t(chol(H_matrix[, , t]))
    Fh <- diag(M)
    for (h in 1:H) {
      arr[, , h, t] <- Fh %*% P
      Fh <- Fh %*% Ft
    }
  }

  arr
}

FEVD <- function(irf, H_matrix) {
  n <- dim(H_matrix)[3]
  H <- dim(irf)[3]
  M <- dim(H_matrix)[1]
  fevd_array <- array(NA, dim = c(M, M, n))

  for (t in 1:n) {
    sum_num <- matrix(0, nrow = M, ncol = M)
    sum_den <- matrix(0, nrow = M, ncol = M)
    P <- t(chol(H_matrix[, , t]))

    for (h in 1:H) {
      sum_num <- sum_num + (irf[, , h, t] %*% t(P))^2
      sum_den <- sum_den + irf[, , h, t] %*% t(irf[, , h, t])
    }
    num_scaled <- sweep(sum_num, 2, 1 / diag(H_matrix[, , t]), "*")  # * sigma_jj^-1 by column
    fevd_array[, , t] <- sweep(num_scaled, 1, diag(sum_den), "/")    # / denominator by row
  }
  fevd_array
}

VS <- function(fevd_norm) {
  M <- dim(fevd_norm)[1]
  n <- dim(fevd_norm)[3]
  vs <- array(0, dim = c(M, M, n))
  for (t in 1:n) {
    mat <- fevd_norm[, , t]
    vs[, , t] <- t(mat) - mat
    diag(vs[, , t]) <- colSums(mat) - rowSums(mat)
  }
  vs
}

results <- readRDS(file.path(EXPORT_FOLDER, "postmean.rds"))
assets <- results$assets

irf_results <- IRF(results$Beta, results$H, HORIZON)
fevd_results <- FEVD(irf_results, results$H)
# each row sums to 1 at each date (Diebold-Yilmaz, Antonakakis)
fevd_normalised <- array(apply(fevd_results, 3, function(m) m / rowSums(m)), dim(fevd_results))
vs_results <- VS(fevd_normalised)

M <- dim(vs_results)[1]
n <- dim(vs_results)[3]
for (i in 1:M) {
  for (j in 1:M) {
    plot(1:n, vs_results[i, j, ], type = "l",
         xlab = "Weeks", ylab = "Spillover index",
         main = paste(assets[i], "->", assets[j]))
  }
}
