import cvxpy as cp
import numpy as np
import pandas as pd

from chargement import preparer_donnees


def eigen_from_cov(sigma):
    # décomposition de la covariance, valeurs propres en ordre décroissant
    vals, vecs = np.linalg.eigh(sigma)
    return vals[::-1], vecs[:, ::-1]


def vecteur_tronque(vecs, i, plancher=0.01):
    # orienter le vecteur, mettre les négatifs à 0, puis normaliser
    v = vecs[:, i]
    if v.sum() < 0:
        v = -v
    v = np.clip(v, 0, None)
    n = len(v)
    if n * plancher > 1:                 # plancher impossible si trop d'actifs
        plancher = 1 / n
    if v.sum() == 0:
        return np.ones(n) / n
    v = v / v.sum()
    # chaque actif reçoit le plancher, le reste est réparti selon le vecteur
    return plancher + (1 - n * plancher) * v


def markowitz(mu, sigma, lambda_risk, plancher=0.0):
    # max wᵀmu - lambda * wᵀΣw  avec  w >= plancher  et  somme des w = 1
    n = len(mu)
    if n == 1:
        return np.array([1.0])
    if n * plancher > 1:                 # plancher impossible si trop d'actifs
        plancher = 0.0
    w = cp.Variable(n)
    prob = cp.Problem(
        cp.Maximize(mu @ w - lambda_risk * cp.quad_form(w, cp.psd_wrap(sigma))),
        [w >= plancher, cp.sum(w) == 1],
    )
    try:
        prob.solve()
    except Exception:
        pass
    if w.value is None:                  # solveur en échec -> équipondéré
        return np.ones(n) / n
    w = np.clip(w.value, 0, None)
    return w / w.sum()


def fenetre_t(rendements, date, window, type_fenetre):
    # données jusqu'à t uniquement (pas de biais d'anticipation)
    historique = rendements.loc[:date]
    if type_fenetre == "croissante":
        return historique                # du début des données jusqu'à t
    return historique.iloc[-window:]     # de t-119 à t


def portefeuilles_valeurs_propres(fenetre, nb_eigen_values, lambda_risk, plancher):
    mu = fenetre.mean().values * 252
    sigma = fenetre.cov().values * 252
    _, vecs = eigen_from_cov(sigma)

    portefeuilles = []
    for i in range(nb_eigen_values):
        if i == 0:
            # valeur propre 1 : facteur marché, avec plancher sur chaque actif
            portefeuilles.append(vecteur_tronque(vecs, 0, plancher))
        else:
            # autres valeurs propres : Markowitz sur les actifs positifs du vecteur d'origine
            v_brut = vecs[:, i] if vecs[:, i].sum() >= 0 else -vecs[:, i]
            actifs = v_brut > 0
            w = np.zeros(len(v_brut))
            w[actifs] = markowitz(mu[actifs], sigma[np.ix_(actifs, actifs)], lambda_risk, plancher)
            portefeuilles.append(w)
    return np.array(portefeuilles)


def poids_valeurs_propres(portefeuilles, fenetre, lambda_risk):
    # rendement / covariance de chaque portefeuille de valeur propre, puis 1er optimiseur
    rend_vp = fenetre.values @ portefeuilles.T
    mu_vp = rend_vp.mean(axis=0) * 252
    sigma_vp = np.atleast_2d(np.cov(rend_vp, rowvar=False)) * 252
    return markowitz(mu_vp, sigma_vp, lambda_risk)


def backtest_2a(prix, nb_eigen_values=5, lambda_risk=10, pas_reequilibrage=5, plancher=0.01,
                type_fenetre="croissante", amount=100000, window=120):
    """Répartit l'argent entre valeur propre 1 et portefeuilles Markowitz par valeur propre.

    Renvoie la valeur du portefeuille, les montants par actif et les poids par valeur propre
    à chaque rééquilibrage.
    """
    prix, rendements, dates = preparer_donnees(prix, window)
    prix_dates = prix.loc[dates].values

    valeur = amount
    valeurs = {dates[0]: amount}
    allocations, poids_vp = {}, {}

    for t in range(len(dates) - 1):
        if t % pas_reequilibrage == 0:
            fenetre = fenetre_t(rendements, dates[t], window, type_fenetre)
            portefeuilles = portefeuilles_valeurs_propres(fenetre, nb_eigen_values, lambda_risk, plancher)
            a = poids_valeurs_propres(portefeuilles, fenetre, lambda_risk)
            alloc = (a * valeur) @ portefeuilles
            quantites = alloc / prix_dates[t]
            allocations[dates[t]] = alloc
            poids_vp[dates[t]] = a

        # entre deux rééquilibrages on garde les mêmes quantités
        valeur = float(quantites @ prix_dates[t + 1])
        valeurs[dates[t + 1]] = valeur

    df_alloc = pd.DataFrame.from_dict(allocations, orient="index", columns=prix.columns)
    df_poids = pd.DataFrame.from_dict(poids_vp, orient="index",
                                      columns=[f"VP{i+1}" for i in range(nb_eigen_values)])
    return pd.Series(valeurs, name="amount"), df_alloc, df_poids
