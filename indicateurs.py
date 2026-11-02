import numpy as np


def indicateurs(valeur, nom, poids, taux_sans_risque=0.0):
    """Affiche et renvoie les indicateurs d'une courbe de valeur.

    poids : DataFrame avec une colonne par actif et une ligne par date.
    taux_sans_risque : taux annuel.
    """
    dollars = lambda x: f"{x:,.0f} $".replace(",", " ")
    rend = valeur.pct_change().dropna()

    # rendement annualisé : sur la durée réelle en années (calendrier)
    nb_annees = (valeur.index[-1] - valeur.index[0]).days / 365.25
    rendement_annualise = (valeur.iloc[-1] / valeur.iloc[0]) ** (1 / nb_annees) - 1

    # volatilité annualisée des rendements journaliers
    volatilite = rend.std() * np.sqrt(252)

    # max drawdown : plus forte baisse depuis un plus haut
    drawdown = valeur / valeur.cummax() - 1
    date_creux = drawdown.idxmin()
    date_pic = valeur.loc[:date_creux].idxmax()

    # rendements au-dessus du taux sans risque (annuel)
    exces = rend - taux_sans_risque / 252

    # Sharpe : rendement excédentaire par unité de volatilité
    sharpe = exces.mean() / exces.std() * np.sqrt(252)

    # Sortino : comme le Sharpe, mais seules les baisses comptent comme du risque
    volatilite_baisse = np.sqrt((exces.clip(upper=0) ** 2).mean())
    sortino = exces.mean() / volatilite_baisse * np.sqrt(252)

    # Calmar : rendement annualisé rapporté à la perte maximale
    calmar = rendement_annualise / abs(drawdown.min())

    # nombre effectif d'actifs : 1 / somme des poids au carré, en moyenne sur les dates
    poids = poids.div(poids.sum(axis=1), axis=0)
    nb_effectif = (1 / (poids ** 2).sum(axis=1)).mean()

    print(f"--- {nom} ---")
    print(f"Valeur finale         : {dollars(valeur.iloc[-1])}")
    print(f"Rendement annualisé   : {rendement_annualise:.2%}")
    print(f"Volatilité annualisée : {volatilite:.2%}")
    print(f"Max drawdown          : {drawdown.min():.2%}")
    print(f"   pic   : {dollars(valeur[date_pic])} le {date_pic.date()}")
    print(f"   creux : {dollars(valeur[date_creux])} le {date_creux.date()}")
    print(f"Sharpe                : {sharpe:.2f}")
    print(f"Sortino               : {sortino:.2f}")
    print(f"Calmar                : {calmar:.2f}")
    print(f"Nb effectif d'actifs  : {nb_effectif:.1f} sur {poids.shape[1]}")

    return {
        "Valeur finale": valeur.iloc[-1],
        "Rendement annualisé": rendement_annualise,
        "Volatilité annualisée": volatilite,
        "Max drawdown": drawdown.min(),
        "Sharpe": sharpe,
        "Sortino": sortino,
        "Calmar": calmar,
        "Nb effectif d'actifs": nb_effectif,
    }
