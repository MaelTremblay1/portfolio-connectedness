# Planar maximally filtered graph (PMFG) of all assets.

source("R/data_loading.R")
library(igraph)
library(graph)
library(RBGL)

PMFG <- function(dist_matrix) {
  names <- colnames(dist_matrix)
  n <- nrow(dist_matrix)

  # 1. all pairs (i < j) with their distance
  idx <- which(upper.tri(dist_matrix), arr.ind = TRUE)   # 2-column matrix: row, col
  pairs <- data.frame(i = idx[, 1],
                      j = idx[, 2],
                      d = dist_matrix[idx])

  # 2. sort by increasing distance (order keeps the rows together)
  pairs <- pairs[order(pairs$d), ]

  # 3. empty graph
  g <- new("graphNEL", nodes = names, edgemode = "undirected")
  nb <- 0

  # 4. add each edge if the graph stays planar
  for (k in seq_len(nrow(pairs))) {
    a <- names[pairs$i[k]]
    b <- names[pairs$j[k]]
    g2 <- addEdge(a, b, g, weights = pairs$d[k])
    if (boyerMyrvoldPlanarityTest(g2)) {
      g <- g2
      nb <- nb + 1
    }
    if (nb == 3 * (n - 2)) break
  }
  g
}

returns <- compute_returns(load_prices())
dist_matrix <- distance_matrix(returns)

g <- PMFG(dist_matrix)
print(g)

ig <- graph_from_graphnel(g)

set.seed(42)   # same layout at each run
plot_network(ig, "PMFG by asset class", asset_colors(V(ig)$name), layout_with_kk(ig), CLASS_COLORS)
