"""Gráfico del informe 10. Necesita informes/ronda9.json (scripts/32_mejoras_robot.py)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
AZUL, TINTA, SUAVE = "#257de0", "#191919", "#666666"

if __name__ == "__main__":
    j = json.loads((RAIZ / "informes" / "ronda9.json").read_text(encoding="utf-8"))
    filas = [("Usar el medidor bueno", "riesgo más estable", 100 * j["H1"]["bajada_media"], 100 * j["H1"]["bajo"], 100 * j["H1"]["alto"], 8, "{:+.0f} %"),
             ("Mezclar tres velocidades", "más nota (Sharpe)", j["H2"]["dif"], j["H2"]["dif_bajo"], j["H2"]["dif_alto"], 0.5, "{:+.2f}"),
             ("Añadir oro y bonos", "más nota (Sharpe)", j["H3"]["dif"], j["H3"]["dif_bajo"], j["H3"]["dif_alto"], 0.5, "{:+.2f}")]
    fig, ejes = plt.subplots(3, 1, figsize=(7.2, 4.9), dpi=150)
    for ax, (nombre, que, x, lo, hi, lim, f) in zip(ejes, filas):
        ax.axvline(0, color=TINTA, lw=1.2, zorder=1)
        ax.plot([lo, hi], [0, 0], color=AZUL, lw=3, solid_capstyle="round", zorder=2)
        ax.plot(x, 0, "o", ms=11, color=AZUL, markeredgecolor="white", markeredgewidth=1.8, zorder=3)
        ax.annotate(f.format(x).replace(".", ",").replace("-", "−"), (x, 0), (0, 11), textcoords="offset points", ha="center", fontsize=11, color=TINTA, bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
        ax.text(-1.62 * lim, 0.12, nombre, fontsize=12.5, fontweight="bold", color=TINTA, va="bottom")
        ax.text(-1.62 * lim, -0.12, que, fontsize=11, color=SUAVE, va="top")
        ax.set_xlim(-1.65 * lim, 1.05 * lim)
        ax.set_ylim(-1, 1)
        ax.axis("off")
    ejes[2].text(-0.02, -0.95, "← peor", ha="right", fontsize=11, color=SUAVE)
    ejes[2].text(0.02, -0.95, "mejor →", ha="left", fontsize=11, color=SUAVE)
    fig.text(0.035, 0.965, "Las tres barras tocan el cero", fontsize=17, fontweight="bold", color=TINTA, va="top")
    fig.text(0.035, 0.885, "Cuánto mejora cada cambio y su margen de duda. Si toca la línea, puede ser suerte", fontsize=11.5, color=SUAVE, va="top")
    fig.subplots_adjust(left=0.03, right=0.98, top=0.8, bottom=0.03, hspace=0.05)
    fig.savefig(RAIZ / "informes" / "graficos" / "mejoras_robot.png", facecolor="white")
