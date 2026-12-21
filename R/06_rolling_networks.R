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


# 2. Before, during and after each event: three windows of 120 days with no day in common.
# "during" starts on the day of the event. For Lehman it stops in March 2009, at the bottom of the
# stock market, and for Covid in August 2020, when the S&P 500 is back to its level before the crash.
# These windows use later data: this part describes, it is not a trading signal.
PERIODS <- c("before", "during", "after")

event_windows <- lapply(EVENTS, function(event) {
  first <- which(returns$Date >= event)[1]
  before <- window_returns(first - 1)
  assets <- names(before)[-1]   # same assets in the three periods
  list(before = before,
       during = window_returns(first + WINDOW - 1, assets),
       after  = window_returns(first + 2 * WINDOW - 1, assets))
})
event_links <- lapply(event_windows, function(windows) lapply(windows, window_links))

# Share of the ordinary dates with a smaller value: near 0 or 1, the event is unusual.
# Rounded, because two equal shares of links can differ at the 16th decimal
rank_in_history <- function(value, history) mean(round(history, 10) < round(value, 10), na.rm = TRUE)

event_table <- list()
for (event in names(EVENTS)) {
  for (type in c("MST", "PMFG")) {
    networks <- lapply(event_links[[event]], function(l) l[l$network == type, ])
    history <- measures[measures$network == type, ]
    for (period in PERIODS) {
      current <- networks[[period]]
      dates <- event_windows[[event]][[period]]$Date
      row <- cbind(
        data.frame(event = event, network = type, period = period, first_day = min(dates), last_day = max(dates),
                   assets = ncol(event_windows[[event]][[period]]) - 1),
        network_measures(current),
        # comparison with the period just before, then with the period before the event
        data.frame(change_rank = NA, links_kept = NA, links_kept_rank = NA, links_kept_from_before = NA))
      if (period != "before") {
        previous <- networks[[match(period, PERIODS) - 1]]
        row$change_rank <- rank_in_history(mean(current$distance) - mean(previous$distance), history$distance_change)
        row$links_kept <- survival(previous, current)
        row$links_kept_rank <- rank_in_history(row$links_kept, history$survival_120)
        row$links_kept_from_before <- survival(networks$before, current)
      }
      event_table[[length(event_table) + 1]] <- row
    }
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

# Networks before, during and after an event. Each asset keeps the same place in the three graphs.
# A thick link is a strong correlation, a dark link did not exist in the period just before.
plot_event <- function(event, type) {
  networks <- lapply(event_links[[event]], function(l) l[l$network == type, ])
  assets <- sort(unique(c(networks$before$from, networks$before$to)))
  classes <- CLASS_COLORS[names(CLASS_COLORS) %in% asset_class(assets)]

  # places computed on the links of the three periods together
  all_links <- unique(do.call(rbind, networks)[, c("from", "to")])
  set.seed(42)
  places <- layout_with_kk(graph_from_data_frame(all_links, directed = FALSE, vertices = assets))

  png(file.path(OUTPUT, paste0(type, "_", event, ".png")), width = 4500, height = 2000, res = 170)
  par(mfrow = c(1, 3), mar = c(1, 1, 4, 1), cex = 1)
  for (period in PERIODS) {
    links <- networks[[period]]
    graph <- graph_from_data_frame(links[, c("from", "to")], directed = FALSE, vertices = assets)
    is_new <- rep(FALSE, nrow(links))
    if (period != "before") {
      is_new <- !link_names(links) %in% link_names(networks[[match(period, PERIODS) - 1]])
    }
    dates <- format(range(event_windows[[event]][[period]]$Date), "%d/%m/%Y")
    title <- sprintf("%s %s %s\n%s - %s, mean distance %.2f", type, period, event, dates[1], dates[2],
                     mean(links$distance))
    plot_network(graph, title, asset_colors(assets), places, if (period == "before") classes,
                 edge_color = ifelse(is_new, "#3a3936", "#c9c8c3"),
                 edge_width = 0.5 + 4 * pmax(1 - links$distance^2 / 2, 0))
    if (period != "before") {
      legend("bottomleft", legend = c("new link", "link kept"), col = c("#3a3936", "#c9c8c3"), lwd = 4, bty = "n")
    }
  }
  dev.off()
}
for (event in names(EVENTS)) for (type in c("MST", "PMFG")) plot_event(event, type)
