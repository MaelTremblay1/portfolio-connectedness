# Functions that build the two networks from a distance matrix.
# MST: minimum spanning tree, n - 1 links. PMFG: planar maximally filtered graph, 3(n - 2) links.

library(igraph)
library(graph)
library(RBGL)

# MST with Prim's algorithm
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
