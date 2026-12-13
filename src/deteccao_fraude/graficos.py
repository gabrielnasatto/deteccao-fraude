"""Estilo dos gráficos, o mesmo da etapa SQL (scripts/gerar_graficos.py)."""

from pathlib import Path

import matplotlib.pyplot as plt

from deteccao_fraude.config import FIGURAS

AZUL = "#2a78d6"  # destaque
LARANJA = "#f47230"  # segunda série (validado para daltonismo junto com o azul)
CINZA = "#c9c8c0"  # contexto
TINTA = "#0b0b0b"
TINTA_2 = "#52514e"
FUNDO = "#fcfcfb"
GRADE = "#ecebe6"


def aplicar_estilo() -> None:
    plt.rcParams.update(
        {
            "font.family": ["Segoe UI", "DejaVu Sans"],
            "font.size": 11,
            "axes.edgecolor": "#d6d5cf",
            "axes.labelcolor": TINTA_2,
            "xtick.color": TINTA_2,
            "ytick.color": TINTA_2,
            "figure.facecolor": FUNDO,
            "axes.facecolor": FUNDO,
            "savefig.facecolor": FUNDO,
        }
    )


def nova_figura(titulo: str, subtitulo: str, figsize=(9, 4.6)):
    """Figura com título que conta a conclusão e subtítulo que explica o que se vê."""
    fig, ax = plt.subplots(figsize=figsize, dpi=150)
    fig.text(0.06, 0.94, titulo, fontsize=14, fontweight="bold", color=TINTA, ha="left")
    fig.text(0.06, 0.885, subtitulo, fontsize=10.5, color=TINTA_2, ha="left")
    for lado in ["top", "right", "left"]:
        ax.spines[lado].set_visible(False)
    ax.yaxis.grid(True, color=GRADE, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    fig.subplots_adjust(top=0.80, left=0.07, right=0.98, bottom=0.16)
    return fig, ax


def linha_media(ax, valor: float = 5.0, rotulo: str | None = "média 5%") -> None:
    ax.axhline(valor, color=TINTA_2, lw=1, ls=(0, (4, 3)), zorder=3)
    if rotulo:
        ax.text(
            ax.get_xlim()[0] + 0.05,
            valor + 0.25,
            rotulo,
            color=TINTA_2,
            fontsize=9,
            ha="left",
            va="bottom",
            bbox=dict(fc=FUNDO, ec="none", pad=1),
        )


def pct(v: float, casas: int = 1) -> str:
    """Formata percentual no padrão brasileiro: 5.25 -> '5,3%'."""
    return f"{v:.{casas}f}%".replace(".", ",")


def salvar(fig, nome: str, pasta: Path = FIGURAS) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / nome
    fig.savefig(caminho)
    return caminho
