import yfinance as yf
import pandas as pd
import os # 1. Importer le module pour gérer les fichiers

indices = {
    # Americas
    'S&P_500': '^GSPC',
    'DowJones': '^DJI',
    'Russell2000': '^RUT',

    # Europe
    'CAC_40': '^FCHI',
    'EuroStoxx50': '^STOXX50E',
    'DAX': '^GDAXI',
    'FTSE100': '^FTSE',
    'IBEX35': '^IBEX',
    'FTSEMIB': 'FTSEMIB.MI',
    'AEX': '^AEX',
    'SMI': '^SSMI'
}
#s&p500, CAC 40
print("Téléchargement des données en cours...")

for nom, ticker in indices.items():
    nom_fichier = f"{nom}_Daily.csv"
    
    # 2. Vérifier si le fichier existe déjà
    if os.path.exists(nom_fichier):
        print(f"Le fichier {nom_fichier} existe déjà. Passage au suivant.")
        continue # Passe à l'itération suivante de la boucle
    
    # 3. Télécharger les données
    data = yf.download(ticker, period="5y", progress=False)
    
    # 4. Vérifier que les données ont bien été téléchargées avant d'enregistrer
    if not data.empty:
        # On extrait la colonne Close et on sauvegarde ce DataFrame spécifique
        data.to_csv(nom_fichier)
    else:
        print(f"Impossible de récupérer les données pour {nom}.")


# Taux de change des actifs qui ne sont pas en USD (1 unité de devise = x USD)
# Dans un sous-dossier pour ne pas être chargés comme des actifs
devises = ['EUR', 'GBP', 'CHF']
os.makedirs("FX", exist_ok=True)

for devise in devises:
    nom_fichier = os.path.join("FX", f"{devise}USD_Daily.csv")

    if os.path.exists(nom_fichier):
        print(f"Le fichier {nom_fichier} existe déjà. Passage au suivant.")
        continue

    # 6 ans pour couvrir tout l'historique des CSV déjà téléchargés
    data = yf.download(f"{devise}USD=X", period="6y", progress=False)

    if not data.empty:
        data.to_csv(nom_fichier)
    else:
        print(f"Impossible de récupérer les données pour {devise}.")


commodities = {
    # Energy
    'Crude_Oil_WTI': 'CL=F',
    'Crude_Oil_Brent': 'BZ=F',
    'Natural_Gas': 'NG=F',
    'Heating_Oil': 'HO=F',
    'RBOBGasoline': 'RB=F',

    # Precious Metals
    'Gold': 'GC=F',
    'Silver': 'SI=F',
    'Platinum': 'PL=F',
    'Palladium': 'PA=F',
    
    # Agriculture
    'Corn': 'ZC=F',
    'Wheat': 'ZW=F',
    'Soybeans': 'ZS=F',
    'Sugar': 'SB=F',
    'Coffee': 'KC=F',
    'Oats': 'ZO=F',
    'RoughRice': 'ZR=F',
    'SoybeanOil': 'ZL=F',
    'SoybeanMeal': 'ZM=F',
    'KCWheat': 'KE=F',
    'Cotton': 'CT=F',
    'Cocoa': 'CC=F',
    'OrangeJuice': 'OJ=F',

    # Livestock
    'LiveCattle': 'LE=F',
    'LeanHogs': 'HE=F',
    'FeederCattle': 'GF=F',

    # Industrial Metals
    'Copper': 'HG=F',
    'Aluminum': 'ALI=F'
}

print("Téléchargement des données en cours...")

for nom, ticker in commodities.items():
    nom_fichier = f"{nom}_Daily.csv"
    
    # 2. Vérifier si le fichier existe déjà
    if os.path.exists(nom_fichier):
        print(f"Le fichier {nom_fichier} existe déjà. Passage au suivant.")
        continue # Passe à l'itération suivante de la boucle
    
    # 3. Télécharger les données
    data = yf.download(ticker, period="5y", progress=False)
    
    # 4. Vérifier que les données ont bien été téléchargées avant d'enregistrer
    if not data.empty:
        # On extrait la colonne Close et on sauvegarde ce DataFrame spécifique
        data.to_csv(nom_fichier)
    else:
        print(f"Impossible de récupérer les données pour {nom}.")


obligations_futures = {
    # US Treasury futures
    'US2Y': 'ZT=F',
    'US5Y': 'ZF=F',
    'US10Y': 'ZN=F',
    'US30Y': 'ZB=F',

    # Obligations européennes : pas de futures sur Yahoo, donc ETF capitalisants (aucun dividende versé)
    'EurozoneGovBond': 'XGLE.DE',
    'GermanyGovBond': 'X03G.DE',

    # Futures de devises
    'EuroFX': '6E=F',
    'BritishPound': '6B=F',
    'JapaneseYen': '6J=F',
    'SwissFranc': '6S=F',
    'CanadianDollar': '6C=F',

    # Futures sur indice
    'Nasdaq100Future': 'NQ=F'
}

print("Téléchargement des données en cours...")

for nom, ticker in obligations_futures.items():
    nom_fichier = f"{nom}_Daily.csv"

    if os.path.exists(nom_fichier):
        print(f"Le fichier {nom_fichier} existe déjà. Passage au suivant.")
        continue

    data = yf.download(ticker, period="5y", progress=False)

    if not data.empty:
        data.to_csv(nom_fichier)
    else:
        print(f"Impossible de récupérer les données pour {nom}.")


# ==============================================================================
# À FAIRE SUR BLOOMBERG
# Tickers écrits de mémoire : à vérifier sur le terminal.
# ==============================================================================
#
# AVANT
#   - Demander à M. Luu de valider la liste, et s'il préfère les prix (PX_LAST)
#     ou les versions avec dividendes. Appliquer le même choix partout.
#     Attention : le DAX inclut déjà les dividendes.
#   - Vérifier avec l'école l'accès au terminal et les quotas de téléchargement.
#
# SUR LE TERMINAL
#   1. Ouvrir Excel avec le module Bloomberg (ou Python avec blpapi).
#   2. Tester une formule avec l'assistant, par exemple :
#        =BDH("CAC Index","PX_LAST","01/01/2006","","FX=USD")
#   3. Demander au support (touche HELP deux fois) :
#        - si FX=USD convertit bien les indices européens en USD
#        - comment obtenir des séries de futures ajustées au changement de contrat
#   4. Télécharger le plus long historique possible : on peut couper ensuite.
#   5. Enregistrer les données en CSV, sans remplir les jours fériés.
#   6. Noter les tickers vides et la première date de chaque série.
#
# TICKERS (50)
#   Indices US (4)         : SPX Index, INDU Index, RTY Index, NDX Index
#   Indices Europe (8)     : SX5E Index, CAC Index, DAX Index, UKX Index, IBEX Index,
#                            FTSEMIB Index, AEX Index, SMI Index
#   Énergie (5)            : CL1, CO1, NG1, HO1, XB1 Comdty
#   Métaux (6)             : GC1, SI1, PL1, PA1, HG1, LA1 Comdty
#   Agriculture (10)       : C 1, W 1, KW1, S 1, BO1, SM1, SB1, KC1, CT1, CC1 Comdty
#   Bétail (3)             : LC1, FC1, LH1 Comdty
#   Obligations US (4)     : TU1, FV1, TY1, US1 Comdty
#   Obligations Europe (6) : DU1, OE1, RX1, OAT1, IK1, G 1 Comdty
#   Devises (4)            : DXY Curncy, EURUSD Curncy, GBPUSD Curncy, JPYUSD Curncy
#
# PROMPT À ME RENVOYER APRÈS LE TÉLÉCHARGEMENT (compléter les [...]) :
#
#   J'ai récupéré mes données Bloomberg. Les CSV sont dans [dossier].
#   Période téléchargée : [date de début] à [date de fin].
#   Prix ou dividendes inclus : [PX_LAST / total return].
#   Conversion en USD faite par Bloomberg : [oui / non].
#   Futures ajustés au changement de contrat : [oui / non, méthode].
#   Tickers vides ou remplacés : [liste].
#   Peux-tu :
#   1. vérifier chaque CSV (première date, trous, variations extrêmes, prix négatifs
#      comme le WTI en avril 2020) ;
#   2. me proposer une période commune ;
#   3. adapter le chargement dans portfolio_strategies.py à ce format ;
#   4. relancer la stratégie 2a et les poids égaux, en comparant fenêtre glissante
#      et fenêtre croissante ?
# ==============================================================================
