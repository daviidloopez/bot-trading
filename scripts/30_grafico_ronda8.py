"""Gráfico del informe 9. Necesita informes/redes.json (scripts/28_redes.py)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
AZUL, NARANJA, TINTA, SUAVE = "#257de0", "#f47230", "#191919", "#666666"

if __name__ == "__main__":
    j = json.loads((RAIZ / "informes" / "redes.json").read_text(encoding="utf-8"))["misma_escala"]
    fig, ax = plt.subplots(figsize=(7.2, 5.4), dpi=150)
    ax.axvline(0, color=TINTA, lw=1.2, zorder=1)
    y, marcas = 8.2, []
    for titulo, grupo, color in (("¿Subirá o bajará?", j["sube"], NARANJA), ("¿Se moverá más de lo normal?", j["agitada"], AZUL)):
        ax.text(-3.6, y + 0.75, titulo, fontsize=13.5, fontweight="bold", color=TINTA, va="center", bbox=dict(facecolor="white", edgecolor="none", pad=2))
        for m, v in grupo.items():
            x = 1000 * v["mejora_error"]
            e = 1.96 * abs(x / v["t"])
            ax.plot([x - e, x + e], [y, y], color=color, lw=2.4, solid_capstyle="round", zorder=2)
            ax.plot(x, y, "o", ms=11 if m in ("Clásicos", "Mezcla de redes") else 8, color=color, markeredgecolor="white", markeredgewidth=1.8, zorder=3)
            marcas.append((y, m))
            y -= 0.85
        y -= 1.35
    ax.set_yticks([a for a, _ in marcas], [m for _, m in marcas], fontsize=12, color=TINTA)
    ax.set_xticks([])
    ax.text(-0.25, -0.1, "← peor", ha="right", fontsize=11, color=SUAVE)
    ax.text(0.25, -0.1, "mejor que no saber nada →", ha="left", fontsize=11, color=SUAVE)
    ax.set_xlim(-3.6, 15.5)
    ax.set_ylim(-0.4, 9.5)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.text(0.035, 0.965, "Más complicado no es mejor", fontsize=17, fontweight="bold", color=TINTA, va="top")
    fig.text(0.035, 0.892, "Mejora de cada modelo sobre decir siempre lo mismo, con su margen de duda", fontsize=11.5, color=SUAVE, va="top")
    fig.subplots_adjust(left=0.24, right=0.98, top=0.86, bottom=0.03)
    fig.savefig(RAIZ / "informes" / "graficos" / "redes.png", facecolor="white")
