import matplotlib.pyplot as plt

COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]


def plot_curves(curves, title, benchmark=None, amount=100000):
    """Plot up to 4 curves, with an optional dashed benchmark.

    curves: dictionary {name: portfolio value curve}.
    benchmark: tuple (name, portfolio value curve).
    """
    dollars = lambda x: f"${x:,.0f}"

    fig, ax = plt.subplots(figsize=(11, 6))
    for (name, curve), color in zip(curves.items(), COLORS):
        ax.plot(curve.index, curve, color=color, linewidth=2, label=f"{name}: {dollars(curve.iloc[-1])}")
    if benchmark is not None:
        name, curve = benchmark
        ax.plot(curve.index, curve, color="#898781", linewidth=1.5, linestyle="--",
                label=f"{name}: {dollars(curve.iloc[-1])}")

    ax.yaxis.set_major_formatter(lambda y, _: f"{y:,.0f}")
    ax.axhline(amount, color="#d9d8d4", linewidth=1, zorder=0)
    ax.set_ylabel("Portfolio value ($)")
    ax.set_title(title)
    ax.grid(axis="y", color="#ecebe8")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.autofmt_xdate()
    plt.tight_layout()
    plt.show()
