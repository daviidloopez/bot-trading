"""Gráficos del informe 8. Necesita informes/machine_learning.json (scripts/26_machine_learning.py)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
AZUL, NARANJA, GRIS, TINTA, SUAVE = "#257de0", "#f47230", "#9a9a9a", "#191919", "#666666"


def limpiar(ax):
    ax.tick_params(length=0)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)


def titulos(fig, titulo, sub):
    fig.text(0.035, 0.965, titulo, fontsize=17, fontweight="bold", color=TINTA, va="top")
    fig.text(0.035, 0.892, sub, fontsize=11.5, color=SUAVE, va="top")


def trampa(t):
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=150)
    filas = [("Semanas al azar\n(mal hecho)", t["al_azar"], NARANJA), ("Años nuevos, en orden\n(bien hecho)", t["en_orden"], AZUL), ("Decir siempre\n«sube»", t["siempre_sube"], GRIS)]
    for y, (n, v, c) in zip((2, 1, 0), filas):
        ax.barh(y, 100 * v, 0.6, color=c)
        ax.text(100 * v + 1.2, y, f"{100 * v:.0f} %", va="center", fontsize=15, fontweight="bold", color=TINTA)
    ax.axvline(50, color=TINTA, lw=1.2, ls=(0, (4, 3)))
    ax.text(50, 2.52, "moneda al aire", ha="center", fontsize=11, color=SUAVE, bbox=dict(facecolor="white", edgecolor="none", pad=2))
    ax.set_yticks([2, 1, 0], [f[0] for f in filas], fontsize=12, color=TINTA)
    ax.set_xticks([])
    ax.set_xlim(0, 80)
    ax.set_ylim(-0.45, 2.75)
    limpiar(ax)
    titulos(fig, "El mismo modelo, dos exámenes", "Aciertos al decir si un mercado subirá en los tres meses siguientes. 29 mercados")
    fig.subplots_adjust(left=0.31, right=0.98, top=0.82, bottom=0.03)
    fig.savefig(RAIZ / "informes" / "graficos" / "ml_dos_examenes.png", facecolor="white")


def cuanto_no_donde(j):
    fig, ax = plt.subplots(figsize=(7.2, 5.4), dpi=150)
    ax.axvline(0, color=TINTA, lw=1.2, zorder=1)
    y, marcas = 8.2, []
    for titulo, grupo, color in (("¿Subirá o bajará?", j["modelos"], NARANJA), ("¿Se moverá más de lo normal?", j["control_agitacion"], AZUL)):
        ax.text(-7.6, y + 0.75, titulo, fontsize=13.5, fontweight="bold", color=TINTA, va="center", bbox=dict(facecolor="white", edgecolor="none", pad=2))
        for m in ("Logística", "Bosque", "LightGBM", "Mezcla"):
            x, t = 1000 * grupo[m]["mejora_error"], grupo[m]["t"]
            e = 1.96 * abs(x / t)
            ax.plot([x - e, x + e], [y, y], color=color, lw=2.4, solid_capstyle="round", zorder=2)
            ax.plot(x, y, "o", ms=11 if m == "Mezcla" else 8, color=color, markeredgecolor="white", markeredgewidth=1.8, zorder=3)
            marcas.append((y, m))
            y -= 0.85
        y -= 1.35
    ax.set_yticks([a for a, _ in marcas], [m for _, m in marcas], fontsize=12, color=TINTA)
    ax.set_xticks([])
    ax.text(-0.35, -0.1, "← peor que no saber nada", ha="right", fontsize=11, color=SUAVE)
    ax.text(0.35, -0.1, "mejor →", ha="left", fontsize=11, color=SUAVE)
    ax.set_xlim(-7.6, 16)
    ax.set_ylim(-0.4, 9.5)
    limpiar(ax)
    titulos(fig, "Sabe cuánto, pero no hacia dónde", "Mejora de cada modelo sobre decir siempre lo mismo, con su margen de duda")
    fig.subplots_adjust(left=0.15, right=0.98, top=0.86, bottom=0.03)
    fig.savefig(RAIZ / "informes" / "graficos" / "ml_cuanto_no_donde.png", facecolor="white")


if __name__ == "__main__":
    datos = json.loads((RAIZ / "informes" / "machine_learning.json").read_text(encoding="utf-8"))
    trampa(datos["trampa"])
    cuanto_no_donde(datos)
