import networkx as nx
import numpy as np
import pandas as pd

from data_loading import prepare_data
from strategies.eigen_markowitz import window_t


def mst_betweenness(data_window):
    """Return the betweenness centrality of each asset in the minimum spanning tree."""
    # distance between assets: d = sqrt(2 * (1 - correlation))
    distances = np.sqrt(2 * (1 - data_window.corr()).clip(lower=0))
    np.fill_diagonal(distances.values, 0)

    graph = nx.from_pandas_adjacency(distances)
    tree = nx.minimum_spanning_tree(graph, weight="weight")
    return pd.Series(nx.betweenness_centrality(tree, weight="weight", normalized=True))


def peripheral_assets(centrality, excluded_share):
    # remove the most central assets and keep the others
    nb_excluded = int(len(centrality) * excluded_share)
    excluded = centrality.nlargest(nb_excluded).index
    return centrality.index.difference(excluded)


def backtest_betweenness(prices, excluded_share=0.2, rebalancing_step=5, window_type="rolling",
                         amount=100000, window=120):
    """Exclude the most central assets of the MST and split the money equally between the others.

    Return the portfolio value, the amount in each asset and the centrality of each asset
    at each rebalancing.
    """
    prices, returns, dates = prepare_data(prices, window)
    date_prices = prices.loc[dates]

    value = amount
    values = {dates[0]: amount}
    allocations, centralities = {}, {}

    for t in range(len(dates) - 1):
        if t % rebalancing_step == 0:
            data_window = window_t(returns, dates[t], window, window_type)
            centrality = mst_betweenness(data_window)
            kept = peripheral_assets(centrality, excluded_share)

            allocation = pd.Series(0.0, index=prices.columns)
            allocation[kept] = value / len(kept)
            quantities = allocation / date_prices.iloc[t]
            allocations[dates[t]] = allocation
            centralities[dates[t]] = centrality

        # keep the same quantities between two rebalancings
        value = float(quantities @ date_prices.iloc[t + 1])
        values[dates[t + 1]] = value

    allocations = pd.DataFrame.from_dict(allocations, orient="index")
    centralities = pd.DataFrame.from_dict(centralities, orient="index")
    return pd.Series(values, name="amount"), allocations, centralities
