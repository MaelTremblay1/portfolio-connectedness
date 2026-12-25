"""Two strategies that group the assets that move together before choosing the weights.

HRP: Hierarchical Risk Parity (Lopez de Prado, 2016). No expected return, no matrix inversion.
NCO: Nested Clustered Optimization (Lopez de Prado, 2020, "Machine Learning for Asset Managers").
     One Markowitz inside each group, then one Markowitz between the groups.
"""
import numpy as np
from scipy.cluster.hierarchy import fcluster, leaves_list, linkage
from scipy.spatial.distance import pdist, squareform

from strategies.eigen_markowitz import markowitz


def distance_profiles(correlation):
    """Distance of each asset to all the others: 0 = same moves, 1 = opposite moves."""
    return np.sqrt(np.clip((1 - correlation) / 2, 0, None))


def cluster_variance(covariance):
    """Variance of a group in which each asset is weighted by 1 / its variance."""
    weights = 1 / np.diag(covariance)
    weights = weights / weights.sum()
    return weights @ covariance @ weights


def hrp_weights(covariance):
    """HRP weights (long only, sum = 1) from a covariance matrix."""
    volatility = np.sqrt(np.diag(covariance))
    correlation = covariance / np.outer(volatility, volatility)

    # 1. tree of the assets: two assets are close if they are at similar distances from all the others
    tree = linkage(pdist(distance_profiles(correlation)), method="single")
    # 2. order of the leaves: similar assets are next to each other
    order = leaves_list(tree)

    # 3. cut the list in two, give more to the half with the smaller variance, repeat in each half
    weights = np.ones(len(covariance))
    lists = [order]
    while lists:
        items = lists.pop()
        if len(items) == 1:
            continue
        left, right = items[:len(items) // 2], items[len(items) // 2:]
        variance_left = cluster_variance(covariance[np.ix_(left, left)])
        variance_right = cluster_variance(covariance[np.ix_(right, right)])
        share_left = 1 - variance_left / (variance_left + variance_right)
        weights[left] *= share_left
        weights[right] *= 1 - share_left
        lists += [left, right]
    return weights


def silhouettes(distances, labels):
    """For each asset, from -1 to 1: is it closer to its own group than to the nearest other group?"""
    members = labels[:, None] == np.unique(labels)              # assets x groups
    sizes = members.sum(axis=0)
    totals = distances @ members                                # sum of the distances to each group
    own_size = sizes[members.argmax(axis=1)]
    own = totals[members] / np.maximum(own_size - 1, 1)         # the asset itself is not counted
    nearest = np.where(members, np.inf, totals / sizes).min(axis=1)
    return np.where(own_size > 1, (nearest - own) / np.maximum(own, nearest), 0)


def find_clusters(correlation):
    """Group number of each asset. The number of groups has the best silhouettes (mean / deviation).

    The book uses k-means. Ward's method is used instead because it has no random start,
    so the same data always give the same groups.
    """
    distances = pdist(distance_profiles(correlation))
    tree = linkage(distances, method="ward")
    distances = squareform(distances)
    best_labels, best_quality = np.ones(len(correlation), int), -np.inf
    for nb_groups in range(2, len(correlation) // 2 + 1):
        labels = fcluster(tree, nb_groups, criterion="maxclust")
        values = silhouettes(distances, labels)
        quality = values.mean() / values.std()
        if quality > best_quality:
            best_labels, best_quality = labels, quality
    return best_labels


def nco_weights(mu, covariance, risk_aversion):
    """NCO weights (long only, sum = 1). With mu = 0 this is the minimum variance version."""
    volatility = np.sqrt(np.diag(covariance))
    labels = find_clusters(covariance / np.outer(volatility, volatility))

    # one portfolio per group: a row of weights, 0 outside the group
    portfolios = []
    for group in np.unique(labels):
        assets = np.flatnonzero(labels == group)
        weights = np.zeros(len(mu))
        weights[assets] = markowitz(mu[assets], covariance[np.ix_(assets, assets)], risk_aversion)
        portfolios.append(weights)
    portfolios = np.array(portfolios)

    # then the groups are treated as assets
    shares = markowitz(portfolios @ mu, portfolios @ covariance @ portfolios.T, risk_aversion)
    return shares @ portfolios
