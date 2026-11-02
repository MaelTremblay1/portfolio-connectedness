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

communities <- cluster_louvain(mst_graph)
V(mst_graph)$community <- membership(communities)

plot(mst_graph,
     vertex.color = V(mst_graph)$community,
     vertex.size = 10,
     vertex.label.cex = 0.7,
     edge.width = 2,
     layout = layout_with_fr(mst_graph))
