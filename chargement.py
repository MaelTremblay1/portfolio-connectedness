from pathlib import Path

import pandas as pd

DOSSIER = Path(__file__).resolve().parent

# Devise de cotation des actifs qui ne sont pas en USD
DEVISES = {
    'CAC_40': 'EUR', 'EuroStoxx50': 'EUR', 'DAX': 'EUR', 'IBEX35': 'EUR', 'FTSEMIB': 'EUR', 'AEX': 'EUR',
    'EurozoneGovBond': 'EUR', 'GermanyGovBond': 'EUR',
    'FTSE100': 'GBP', 'SMI': 'CHF',
}


def lire_close(fichier):
    return pd.read_csv(fichier, skiprows=[1, 2], index_col=0, parse_dates=True)["Close"]


def charger_prix():
    """Renvoie les prix de clôture en USD : une colonne par actif, une ligne par date."""
    series = {}
    for fichier in sorted(DOSSIER.glob("*_Daily.csv")):
        nom = fichier.stem.removesuffix("_Daily")
        close = lire_close(fichier)
        if nom in DEVISES:
            # conversion en USD avec le dernier taux connu à chaque date
            fx = lire_close(DOSSIER / "FX" / f"{DEVISES[nom]}USD_Daily.csv")
            close = close * fx.reindex(close.index, method="ffill")
        series[nom] = close

    prix = pd.concat(series, axis=1).sort_index()
    prix.index.name = "Date"
    # on coupe à la dernière date où tous les actifs ont coté,
    # puis les jours fériés reprennent le dernier prix connu
    return prix.loc[:prix.dropna().index[-1]].ffill()


def preparer_donnees(prix, window=120):
    """Renvoie les prix sans valeurs manquantes, les rendements et les dates du backtest."""
    prix_complets = prix.dropna()
    rendements = prix_complets.pct_change().iloc[1:]
    dates = rendements.index[window - 1:]
    return prix_complets, rendements, dates
