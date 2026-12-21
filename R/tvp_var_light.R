# Memory-light TVP-VAR connectedness, with the same results as ConnectednessApproach.
#
# ConnectednessApproach::TVPVAR keeps two matrices of size (k^2 p) x (k^2 p) at every date,
# about 86 GB for 46 assets. The Kalman filter only needs the previous one, so only that one
# is kept here.
#
# prior_size: number of first observations used for the prior and the demeaning.
# - NULL (default): the full sample, as in the package. Not free of look-ahead bias.
# - 120: only the first 120 days, so a date after them does not depend on future data.
#   The nlag must then also be chosen without future data.

library(ConnectednessApproach)
library(MASS)

tvpvar_light <- function(x, nlag = 1, kappa1 = 0.99, kappa2 = 0.99, prior_size = NULL) {
  if (is.null(prior_size)) prior_size <- nrow(x)
  prior <- BayesPrior(x = x, size = prior_size, nlag = nlag)
  names_x <- colnames(x)
  dates <- as.character(zoo::index(x))

  x <- zoo::coredata(x)
  x <- sweep(x, 2, colMeans(x[seq_len(prior_size), , drop = FALSE]))
  r <- ncol(x)
  n_obs <- nrow(x)
  m <- nlag * r^2
  k <- nlag * r

  beta_previous <- rep(0, m)
  S_previous <- NULL
  beta_t <- array(0, c(k, k, n_obs))
  Q_t <- array(0, c(r, r, n_obs), dimnames = list(names_x, names_x, dates))

  lagged <- embed(x, nlag + 1)[, -seq_len(r), drop = FALSE]
  y <- x[(nlag + 1):n_obs, , drop = FALSE]

  # regressors of date t: built when needed instead of storing all of them
  regressors <- function(t) {
    F_t <- matrix(0, r, m)
    if (t > nlag) {
      for (lag in seq_len(nlag)) {
        lag_values <- lagged[t - nlag, ((lag - 1) * r + 1):(lag * r)]
        for (eq in seq_len(r)) {
          start <- (lag - 1) * r^2 + (eq - 1) * r
          F_t[eq, (start + 1):(start + r)] <- lag_values
        }
      }
    }
    F_t
  }

  B <- NULL
  progress <- progress::progress_bar$new(total = n_obs)

  for (t in seq_len(n_obs)) {
    if (t == 1) {
      Q_t[, , t] <- prior$Q
    } else {
      if (t <= nlag + 1) {
        shock <- 0.1 * (x[t, ] %*% t(x[t, ]))
      } else {
        residual <- y[t - nlag, ] - lagged[t - nlag, ] %*% t(B[1:r, 1:k, drop = FALSE])
        shock <- t(residual) %*% residual
      }
      Q_t[, , t] <- kappa2 * Q_t[, , t - 1] + (1 - kappa2) * shock
    }

    if (t <= nlag + 1) {
      beta_pred <- prior$bprior
      R <- prior$Vprior
    } else {
      beta_pred <- beta_previous
      R <- S_previous / kappa1
    }
    beta_update <- beta_pred

    if (t >= nlag + 1) {
      F_t <- regressors(t)
      R_F <- R %*% t(F_t)
      gain <- R_F %*% ginv(Q_t[, , t] + F_t %*% R_F)
      beta_update <- beta_pred + gain %*% (x[t, ] - F_t %*% beta_pred)
      S_previous <- R - gain %*% (F_t %*% R)
    }

    # companion matrix
    biga <- matrix(0, r, r * nlag)
    position <- 0
    for (lag in seq_len(nlag)) {
      for (eq in seq_len(r)) {
        biga[eq, ((lag - 1) * r + 1):(lag * r)] <- beta_update[(position + 1):(position + r)]
        position <- position + r
      }
    }
    B <- rbind(biga, cbind(diag(r * (nlag - 1)), matrix(0, r * (nlag - 1), r)))

    # keep the previous coefficients when the system is not stable
    if (t == 1 || max(abs(eigen(B, only.values = TRUE)$values)) <= 1) {
      beta_t[, , t] <- B
      beta_previous <- as.numeric(beta_update)
    } else {
      beta_t[, , t] <- beta_t[, , t - 1]
      beta_previous <- 0.99 * beta_previous
    }
    progress$tick()
  }

  list(B_t = beta_t[seq_len(r), , , drop = FALSE], Q_t = Q_t)
}

# Same output as ConnectednessApproach(x, model = "TVP-VAR", connectedness = "Time", ...)
tvpvar_connectedness <- function(x, nlag = 1, nfore = 10, prior_size = NULL) {
  fit <- tvpvar_light(x, nlag = nlag, prior_size = prior_size)
  TimeConnectedness(Phi = fit$B_t, Sigma = fit$Q_t, nfore = nfore, generalized = TRUE, corrected = FALSE)
}
