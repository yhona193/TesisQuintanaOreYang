"""estilo.py — Estilo común de las figuras, para que todas se lean como una sola serie."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

SUPERFICIE = "#FBFBF8"
TINTA = "#141414"
SECUNDARIO = "#4A5568"
TENUE = "#8d8d8d"
REJILLA = "#e3e3e6"

AZUL = "#2a78d6"
NARANJA = "#eb6834"
VERDE = "#1baf7a"
GRIS = "#9aa0a6"
MORADO = "#7a5cc4"
SERIE = [AZUL, NARANJA, VERDE, MORADO, GRIS]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 12,
    "figure.facecolor": SUPERFICIE, "axes.facecolor": SUPERFICIE,
    "savefig.facecolor": SUPERFICIE,
    "text.color": TINTA, "axes.labelcolor": SECUNDARIO,
    "xtick.color": TENUE, "ytick.color": TENUE,
    "axes.edgecolor": REJILLA, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": REJILLA, "grid.linewidth": 0.9,
    "axes.axisbelow": True, "legend.frameon": False,
})

MILES = FuncFormatter(lambda x, _: f"{int(x):,}")


def titular(ax, titulo, subtitulo=None):
    ax.set_title(titulo, fontsize=14, color=TINTA, fontweight="bold", loc="left", pad=14)
    if subtitulo:
        ax.text(0, -0.19, subtitulo, transform=ax.transAxes, fontsize=10.5, color=SECUNDARIO)


def guardar(fig, destino):
    fig.savefig(destino, dpi=165, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)
    return destino
