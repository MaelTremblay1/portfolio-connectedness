def backtest_same_weight(prix, amount=100000, window=120):
    """Achète le même montant de chaque actif à la première date, sans rééquilibrage.

    Renvoie la valeur du portefeuille et les montants par actif à chaque date.
    """
    prix = prix.dropna().iloc[window:]
    quantites = (amount / prix.shape[1]) / prix.iloc[0]
    positions = prix * quantites
    return positions.sum(axis=1).rename("amount"), positions
