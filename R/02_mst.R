# Minimum spanning tree (MST) of all assets, using Prim's algorithm.

source("R/data_loading.R")
library(igraph)

prim_mst <- function(dist_matrix) {
  n <- nrow(dist_matrix)

  in_tree <- rep(FALSE, n)      # which vertices are already in the MST
  min_dist <- rep(Inf, n)       # cheapest known distance to connect each vertex
  parent   <- rep(NA, n)        # which vertex it connects to

  # start from vertex 1
  min_dist[1] <- 0

  edges <- data.frame(from = integer(0), to = integer(0), weight = numeric(0))

  for (i in 1:n) {
    # pick the vertex NOT yet in tree with smallest min_dist
    u <- which.min(ifelse(in_tree, Inf, min_dist))
    in_tree[u] <- TRUE

    if (!is.na(parent[u])) {
      edges <- rbind(edges, data.frame(from = parent[u], to = u, weight = min_dist[u]))
    }

    # update distances for neighbors of u
    for (v in 1:n) {
      if (!in_tree[v] && dist_matrix[u, v] < min_dist[v]) {
        min_dist[v] <- dist_matrix[u, v]
        parent[v] <- u
      }
    }
  }

  edges
}

returns <- compute_returns(load_prices())
dist_matrix <- distance_matrix(returns)

mst_edges <- prim_mst(dist_matrix)
print(mst_edges)

mst_graph <- graph_from_data_frame(mst_edges, directed = FALSE)
V(mst_graph)$name <- colnames(dist_matrix)[as.numeric(V(mst_graph)$name)]

set.seed(42)   # same communities and same layout at each run
# Louvain reads a large weight as a strong link, so it uses the correlation, not the distance:
# d = sqrt(2 * (1 - rho)), so rho = 1 - d^2 / 2
correlation_weight <- 1 - E(mst_graph)$weight^2 / 2
stopifnot(all(correlation_weight > 0))   # Louvain needs positive weights
communities <- cluster_louvain(mst_graph, weights = correlation_weight)
V(mst_graph)$community <- membership(communities)
print(split(V(mst_graph)$name, V(mst_graph)$community))

mst_layout <- layout_with_kk(mst_graph)

plot_network(mst_graph, "MST by asset class", asset_colors(V(mst_graph)$name), mst_layout, CLASS_COLORS)

community_colors <- hcl.colors(max(V(mst_graph)$community), "Dark 3")[V(mst_graph)$community]
plot_network(mst_graph, "MST by Louvain community", community_colors, mst_layout)
