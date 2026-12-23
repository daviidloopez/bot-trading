"""Gráfico del informe 7. Necesita haber ejecutado antes scripts/24_cartera_completa.py."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
AZUL, NARANJA, TINTA, SUAVE = "#257de0", "#f47230", "#191919", "#666666"
P, R = "P. Cartera completa", "R. Comprar y mantener"

if __name__ == "__main__":
    d = pd.read_parquet(RAIZ / "data" / "processed" / "ronda6_diario.parquet")[[P, R]]
    c = 1000 * (1 + d).cumprod()
    caida, x = 100 * (c / c.cummax() - 1), c.index.tz_localize(None)
    fig, ax = plt.subplots(2, 1, figsize=(7.2, 7.2), dpi=150, sharex=True, height_ratios=[1.5, 1])
    for k, color, texto, sube in ((R, NARANJA, "Comprar y\nmantener", 1.05), (P, AZUL, "La cartera", 0.93)):
        ax[0].plot(x, c[k], color=color, lw=2)
        ax[0].text(x[-1] + pd.Timedelta(days=90), c[k].iloc[-1] * sube, texto, fontsize=11.5, color=TINTA, va="center", fontweight="bold" if k == P else "normal")
        ax[1].fill_between(x, caida[k], 0, color=color, alpha=0.9 if k == P else 0.55, lw=0)
    ax[0].set_yscale("log")
    ax[0].set_yticks([1000, 2000, 4000], ["1.000 €", "2.000 €", "4.000 €"])
    ax[0].minorticks_off()
    ax[1].set_yticks([0, -10, -20], ["0", "−10 %", "−20 %"])
    ax[0].set_title("Cuánto dinero hay", loc="left", fontsize=13, fontweight="bold", color=TINTA)
    ax[1].set_title("Cuánto se ha perdido desde el mejor momento", loc="left", fontsize=13, fontweight="bold", color=TINTA)
    for a in ax:
        a.tick_params(length=0, labelsize=11, labelcolor=SUAVE)
        a.grid(axis="y", color="#ececec")
        a.set_axisbelow(True)
        a.set_xlim(x[0], x[-1])
        for s in a.spines.values():
            s.set_visible(False)
    fig.text(0.035, 0.975, "Gana algo menos y cae la mitad", fontsize=17, fontweight="bold", color=TINTA, va="top")
    fig.text(0.035, 0.927, "1.000 € en Nasdaq, EURUSD y, desde 2015, Bitcoin. 2001-2024, con comisiones", fontsize=11.5, color=SUAVE, va="top")
    fig.subplots_adjust(left=0.12, right=0.82, top=0.855, bottom=0.05, hspace=0.18)
    fig.savefig(RAIZ / "informes" / "graficos" / "cartera_completa.png", facecolor="white")
