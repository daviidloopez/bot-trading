"""Gráfico del informe 6: cuánto cambia el Sharpe con cada regla frente a no poner límite de pérdidas."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
AZUL, NARANJA, TINTA, SUAVE = "#257de0", "#f47230", "#191919", "#666666"
TEXTOS = {"B. Esperar": "Esperar a una\nseñal nueva", "C. Entrar": "Volver al\ndía siguiente", "D. Recupera": "Volver si se\nrecupera",
          "E. Segundo análisis": "Segundo\nanálisis"}

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    r = json.loads((RAIZ / "informes" / "segundo_analisis.json").read_text(encoding="utf-8"))["reglas"]
    fig, ax = plt.subplots(figsize=(7.2, 5.2), dpi=150)
    ax.axvline(0, color=TINTA, lw=1.2, zorder=1)
    for y, (k, texto) in zip((3, 2, 1, 0), TEXTOS.items()):
        x, seguro = r[k], r[k]["dif_alto"] < 0 or r[k]["dif_bajo"] > 0
        color = NARANJA if seguro else AZUL
        ax.plot([x["dif_bajo"], x["dif_alto"]], [y, y], color=color, lw=2.4, solid_capstyle="round", zorder=2)
        ax.plot(x["dif"], y, "o", ms=11, color=color, markeredgecolor="white", markeredgewidth=2, zorder=3)
        ax.text(x["dif"], y + 0.2, f"{x['dif']:+.2f}".replace("-", "−").replace(".", ","), ha="center", fontsize=12.5, fontweight="bold", color=TINTA,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
        ax.text(0.285, y, f"{x['mercados_mejor_que_A']} de 29", va="center", ha="center", fontsize=12.5, color=TINTA)
    ax.text(0.285, 3.55, "mejora en", ha="center", fontsize=11, color=SUAVE)
    ax.text(-0.006, 3.55, "peor", ha="right", fontsize=11, color=SUAVE)
    ax.text(0.006, 3.55, "mejor", ha="left", fontsize=11, color=SUAVE)
    ax.set_yticks([3, 2, 1, 0], TEXTOS.values(), fontsize=12, color=TINTA)
    ax.set_xticks([-0.1, 0, 0.1, 0.2], ["−0,1", "sin límite", "+0,1", "+0,2"], fontsize=11, color=SUAVE)
    ax.set_xlim(-0.13, 0.322)
    ax.set_ylim(-0.4, 3.8)
    ax.tick_params(length=0)
    ax.grid(axis="x", color="#ececec")
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.text(0.035, 0.965, "¿Ayuda poner un límite de pérdidas?", fontsize=17, fontweight="bold", color=TINTA, va="top")
    fig.text(0.035, 0.895, "Cambio de la nota (Sharpe) frente a no poner límite. 29 mercados, 2001-2024.\nLa línea es el margen de duda: si toca el cero, no se distingue de la suerte",
             fontsize=11.5, color=SUAVE, va="top")
    fig.subplots_adjust(left=0.2, right=0.98, top=0.79, bottom=0.08)
    fig.savefig(RAIZ / "informes" / "graficos" / "segundo_analisis.png", facecolor="white")
