import cvxpy as cp
import numpy as np
import pandas as pd

from chargement import preparer_donnees


def eigen_t(mat_cor, date):
    # valeurs et vecteurs propres de la corrélation, en ordre décroissant
    eigen_values, eigen_vectors = np.linalg.eigh(mat_cor.loc[date])
    return eigen_values[::-1], eigen_vectors[:, ::-1]


def weight_t(eigen_vectors, i):
    # portefeuille long-only le plus proche du vecteur propre i
    v = eigen_vectors[:, i]
    if v.sum() < 0:
        v = -v
    v = v / np.abs(v).sum()

    w = cp.Variable(len(v))
    prob = cp.Problem(cp.Minimize(cp.sum_squares(w - v)), [w >= 0, cp.sum(w) == 1])
    prob.solve()
    return w.value


def eigen_strategy(valeur, mat_cor, date, nb_eigen_values):
    eigen_values, eigen_vectors = eigen_t(mat_cor, date)
    lambdas = eigen_values[:nb_eigen_values]
    proportions = lambdas / lambdas.sum()      # lambda_i / somme des lambda utilisés

    alloc = 0
    for i in range(nb_eigen_values):
        alloc = alloc + weight_t(eigen_vectors, i) * valeur * proportions[i]
    return alloc


def backtest_eigen(prix, nb_eigen_values, amount=100000, window=120):
    """Rééquilibre chaque jour selon les vecteurs propres de la corrélation glissante.

    Renvoie la valeur du portefeuille et les montants par actif à chaque rééquilibrage.
    """
    prix, rendements, dates = preparer_donnees(prix, window)
    mat_cor = rendements.rolling(window).corr()
    prix_dates = prix.loc[dates].values

    valeur = amount
    valeurs = {dates[0]: amount}
    allocations = {}

    for t in range(len(dates) - 1):
        # 1. répartition de la valeur actuelle du portefeuille
        alloc = eigen_strategy(valeur, mat_cor, dates[t], nb_eigen_values)
        allocations[dates[t]] = alloc

        # 2. quantités achetées au prix de t, valorisées au prix de t+1
        quantites = alloc / prix_dates[t]
        valeur = float(quantites @ prix_dates[t + 1])
        valeurs[dates[t + 1]] = valeur

    df_alloc = pd.DataFrame.from_dict(allocations, orient="index", columns=prix.columns)
    df_alloc.index.name = "Date"
    return pd.Series(valeurs, name="amount"), df_alloc
