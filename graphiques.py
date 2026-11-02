import matplotlib.pyplot as plt

COULEURS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]


def tracer_courbes(courbes, titre, reference=None, amount=100000):
    """Trace au maximum 4 courbes, avec une référence optionnelle en pointillés.

    courbes : dictionnaire {nom: courbe de valeur}.
    reference : tuple (nom, courbe de valeur).
    """
    montant = lambda x: f"{x:,.0f} $".replace(",", " ")

    fig, ax = plt.subplots(figsize=(11, 6))
    for (nom, courbe), couleur in zip(courbes.items(), COULEURS):
        ax.plot(courbe.index, courbe, color=couleur, linewidth=2, label=f"{nom} : {montant(courbe.iloc[-1])}")
    if reference is not None:
        nom, courbe = reference
        ax.plot(courbe.index, courbe, color="#898781", linewidth=1.5, linestyle="--",
                label=f"{nom} : {montant(courbe.iloc[-1])}")

    ax.yaxis.set_major_formatter(lambda y, _: f"{y:,.0f}".replace(",", " "))
    ax.axhline(amount, color="#d9d8d4", linewidth=1, zorder=0)
    ax.set_ylabel("Valeur du portefeuille ($)")
    ax.set_title(titre)
    ax.grid(axis="y", color="#ecebe8")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.autofmt_xdate()
    plt.tight_layout()
    plt.show()
