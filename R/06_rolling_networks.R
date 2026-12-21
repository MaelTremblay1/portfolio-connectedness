# MST and PMFG on rolling windows, to see how the links between assets change around crashes.
# Each window contains the last 120 returns, so the value at date t uses no future data.

source("R/data_loading.R")
source("R/networks.R")

# "growing": each asset enters as soon as it has prices on a whole window (29 assets in 2002, 50 in 2018).
# "fixed": only the assets that already exist at START. The number of assets never changes,
# so a change in the network cannot come from a new asset.
UNIVERSE <- "growing"
START  <- "2002-01-02"   # with "fixed", 2002-01-02: 29 assets, 2008-01-02: 45, 2017-11-09: 50
WINDOW <- 120            # days in each window, as in the betweenness strategy
STEP   <- 5              # days between two windows
OUTPUT <- file.path("results_networks", paste0(UNIVERSE, "_", substr(START, 1, 4)))

# First trading day affected by each event (Covid: first session after the surge of cases in Italy)
EVENTS <- as.Date(c(WorldCom = "2002-07-22", Lehman = "2008-09-15", Covid = "2020-02-24",
                    FTX = "2022-11-11", SVB = "2023-03-10"))

asset_class <- function(assets) names(CLASS_COLORS)[match(asset_colors(assets), CLASS_COLORS)]

# Links of the two networks in one window: one row per link
window_links <- function(returns) {
  dist_matrix <- distance_matrix(returns)
  assets <- colnames(dist_matrix)

  mst <- prim_mst(dist_matrix)
  pmfg <- edgeMatrix(PMFG(dist_matrix))
  from <- c(mst$from, pmfg["from", ])
  to   <- c(mst$to, pmfg["to", ])

  data.frame(network = rep(c("MST", "PMFG"), c(nrow(mst), ncol(pmfg))),
             # alphabetical order, so that the same link always has the same name
             from = pmin(assets[from], assets[to]),
             to   = pmax(assets[from], assets[to]),
             distance = dist_matrix[cbind(from, to)])
}

links_graph <- function(links) {
  graph <- graph_from_data_frame(links[, c("from", "to")], directed = FALSE)
  # Louvain needs a positive weight that is large for a strong link: the correlation
  E(graph)$weight <- pmax(1 - links$distance^2 / 2, 0.001)
  graph
}

link_names <- function(links) paste(links$from, links$to, sep = " - ")

# Share of the old links that still exist in the new network
survival <- function(old, new) mean(link_names(old) %in% link_names(new))

network_measures <- function(links) {
  graph <- links_graph(links)
  degrees <- igraph::degree(graph)
  data.frame(
    mean_distance = mean(links$distance),     # small when the linked assets move together
    same_class = mean(asset_class(links$from) == asset_class(links$to)),
    communities = max(membership(cluster_louvain(graph))),
    max_degree = max(degrees),
    most_linked = names(which.max(degrees))
  )
}

mean_correlation <- function(returns) {
  correlations <- cor(returns %>% dplyr::select(-Date))
  mean(correlations[upper.tri(correlations)])
}

prices <- load_universe_prices(START, all_assets = UNIVERSE == "growing")
# same formula as compute_returns, but the dates before the first price of an asset stay empty
returns <- prices %>%
  mutate(across(-Date, ~ c(NA, diff(log(.))))) %>%
  slice(-1)

# Returns of the window that ends at row "end", with the assets that have data on the whole window
window_returns <- function(end, assets = NULL) {
  window <- returns[(end - WINDOW + 1):end, ]
  if (!is.null(assets)) window <- window[, c("Date", assets)]
  window[, colSums(is.na(window)) == 0]
}

EVENTS <- EVENTS[sapply(EVENTS, function(d) sum(returns$Date < d) >= WINDOW)]
dir.create(OUTPUT, recursive = TRUE, showWarnings = FALSE)
set.seed(42)   # same communities at each run


# 1. Rolling networks
ends <- seq(WINDOW, nrow(returns), by = STEP)
windows <- lapply(ends, window_returns)
links <- lapply(windows, window_links)
names(links) <- as.character(returns$Date[ends])

LAG <- WINDOW / STEP     # number of steps between two windows with no day in common
measures <- list()
centralities <- list()
for (k in seq_along(ends)) {
  date <- returns$Date[ends[k]]
  correlation <- mean_correlation(windows[[k]])

  # Comparison with the window that stops just before the current one starts, on the same assets:
  # if new assets have entered since, the current network is built again without them
  old <- NULL
  if (k > LAG) {
    old <- links[[k - LAG]]
    old_assets <- names(windows[[k - LAG]])[-1]
    same_assets <- links[[k]]
    if (ncol(windows[[k]]) - 1 > length(old_assets)) {
      same_assets <- window_links(window_returns(ends[k], old_assets))
    }
  }

  for (type in c("MST", "PMFG")) {
    current <- links[[k]][links[[k]]$network == type, ]
    survival_120 <- NA
    distance_change <- NA
    if (!is.null(old)) {
      old_type <- old[old$network == type, ]
      new_type <- same_assets[same_assets$network == type, ]
      survival_120 <- survival(old_type, new_type)
      distance_change <- mean(new_type$distance) - mean(old_type$distance)
    }
    measures[[length(measures) + 1]] <- cbind(
      data.frame(date = date, network = type, assets = ncol(windows[[k]]) - 1, mean_correlation = correlation),
      network_measures(current), survival_120 = survival_120, distance_change = distance_change)

    graph <- links_graph(current)
    centralities[[length(centralities) + 1]] <- data.frame(
      date = date, network = type, asset = V(graph)$name,
      degree = igraph::degree(graph),
      # number of links on the path, whatever their length
      betweenness = igraph::betweenness(graph, weights = NA, normalized = TRUE))
  }
}
measures <- do.call(rbind, measures)
centralities <- do.call(rbind, centralities)

write.csv(bind_rows(links, .id = "date"), file.path(OUTPUT, "links.csv"), row.names = FALSE)
write.csv(measures, file.path(OUTPUT, "measures.csv"), row.names = FALSE)
write.csv(centralities, file.path(OUTPUT, "centralities.csv"), row.names = FALSE)


# 2. Before and after each event: two windows of 120 days with no day in common.
# The "after" window is only known 120 days later: this part describes, it is not a trading signal.
event_links <- lapply(EVENTS, function(event) {
  first <- which(returns$Date >= event)[1]
  before <- window_returns(first - 1)
  # same assets before and after
  list(before = window_links(before),
       after  = window_links(window_returns(first + WINDOW - 1, names(before)[-1])))
})

# Share of the ordinary dates with a smaller value: near 0 or 1, the event is unusual.
# Rounded, because two equal shares of links can differ at the 16th decimal
rank_in_history <- function(value, history) mean(round(history, 10) < round(value, 10), na.rm = TRUE)

event_table <- list()
for (event in names(EVENTS)) {
  for (type in c("MST", "PMFG")) {
    before <- event_links[[event]]$before %>% dplyr::filter(network == type)
    after  <- event_links[[event]]$after %>% dplyr::filter(network == type)
    history <- measures[measures$network == type, ]
    event_table[[length(event_table) + 1]] <- data.frame(
      event = event, network = type, assets = length(union(before$from, before$to)),
      distance_before = mean(before$distance), distance_after = mean(after$distance),
      change_rank = rank_in_history(mean(after$distance) - mean(before$distance), history$distance_change),
      links_kept = survival(before, after),
      links_kept_rank = rank_in_history(survival(before, after), history$survival_120),
      same_class_before = network_measures(before)$same_class,
      same_class_after = network_measures(after)$same_class,
      most_linked_before = network_measures(before)$most_linked,
      most_linked_after = network_measures(after)$most_linked)
  }
}
event_table <- do.call(rbind, event_table)
print(event_table)
write.csv(event_table, file.path(OUTPUT, "events.csv"), row.names = FALSE)


# 3. Figures
NETWORK_COLORS <- c(MST = "#2a78d6", PMFG = "#eb6834")

plot_measure <- function(column, title, legend_position = NULL) {
  plot(range(measures$date), range(measures[[column]], na.rm = TRUE), type = "n",
       xlab = "", ylab = "", main = title, adj = 0, bty = "n", las = 1)
  grid(nx = NA, ny = NULL, col = "#e4e3df", lty = 1)
  abline(v = EVENTS, col = "#8a8984", lty = 2)
  for (type in names(NETWORK_COLORS)) {
    lines(measures$date[measures$network == type], measures[[column]][measures$network == type],
          col = NETWORK_COLORS[type], lwd = 2)
  }
  if (!is.null(legend_position)) {
    legend(legend_position, legend = names(NETWORK_COLORS), col = NETWORK_COLORS, lwd = 2, bty = "n",
           horiz = TRUE)
  }
}

png(file.path(OUTPUT, "rolling_measures.png"), width = 2000, height = 1700, res = 190)
par(mfrow = c(3, 1), mar = c(2.5, 4, 3.5, 1))
plot_measure("mean_distance", "Mean distance of the links (low = assets move together)", "bottomright")
# FTX and SVB are close: their names go on two lines
mtext(names(EVENTS), at = EVENTS, side = 3, line = ifelse(names(EVENTS) == "SVB", 0.7, -0.2),
      cex = 0.65, col = "#52514e")
plot_measure("survival_120", "Share of links kept since the previous separate window (120 days before)")
plot_measure("same_class", "Share of links inside the same asset class")
dev.off()

# Networks before and after an event
plot_event <- function(event, type) {
  graphs <- lapply(event_links[[event]], function(l) links_graph(l[l$network == type, ]))
  classes <- CLASS_COLORS[names(CLASS_COLORS) %in% asset_class(V(graphs$before)$name)]
  png(file.path(OUTPUT, paste0(type, "_", event, ".png")), width = 2800, height = 1400, res = 170)
  par(mfrow = c(1, 2), mar = c(1, 1, 3, 1))
  for (period in names(graphs)) {
    graph <- graphs[[period]]
    set.seed(42)
    plot_network(graph, paste(type, "- 120 days", period, event), asset_colors(V(graph)$name),
                 layout_with_kk(graph, weights = NA), if (period == "before") classes)
  }
  dev.off()
}
for (event in names(EVENTS)) for (type in c("MST", "PMFG")) plot_event(event, type)
