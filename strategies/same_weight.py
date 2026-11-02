def backtest_same_weight(prices, amount=100000, window=120):
    """Buy the same amount of each asset on the first date, with no rebalancing.

    Return the portfolio value and the amount held in each asset at each date.
    """
    prices = prices.dropna().iloc[window:]
    quantities = (amount / prices.shape[1]) / prices.iloc[0]
    positions = prices * quantities
    return positions.sum(axis=1).rename("amount"), positions
