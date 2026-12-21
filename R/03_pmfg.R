# Planar maximally filtered graph (PMFG) of all assets.

source("R/data_loading.R")
source("R/networks.R")

returns <- compute_returns(load_prices())
dist_matrix <- distance_matrix(returns)

g <- PMFG(dist_matrix)
print(g)

ig <- graph_from_graphnel(g)

set.seed(42)   # same layout at each run
plot_network(ig, "PMFG by asset class", asset_colors(V(ig)$name), layout_with_kk(ig), CLASS_COLORS)
