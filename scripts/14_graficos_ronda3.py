"""Gráficos de la ronda 3.   python scripts/14_graficos_ronda3.py   (después del script 13)"""
import importlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
g = importlib.import_module("scripts.08_graficos")
plt = g.plt


def fondos():
    r = pd.read_parquet(RAIZ / "data" / "processed" / "ronda3_fondos.parquet")
    fig, ax = plt.subplots(figsize=(9, 3.9))
    for k, color, n in (("Referencia (siempre comprado)", g.GRIS, "Siempre comprado"), ("T1 largos y cortos", g.AZUL, "Tendencia, largos y cortos")):
        ax.plot(100 * (1 + r[k]).cumprod(), color=color, label=n)
    ax.set_title("26 mercados a la vez: 100 $ por encima de lo que daría el banco, después de costes")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f} $")
    ax.legend(loc="upper left")
    g.guardar(fig, "tendencia_26_mercados")


def divisas():
    d = json.loads((g.INF / "ronda3.json").read_text(encoding="utf-8"))["divisas"]["decadas"]
    nombres = [f"{k}-{min(int(k) + 9, 2024)}".replace("1970-", "1972-") for k in d]
    v = np.array(list(d.values()))
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.bar(nombres, v, 0.45, color=g.AZUL)
    for i, x in enumerate(v):
        ax.text(i, x + (0.05 if x > 0 else -0.05), f"{x:.2f}".replace(".", ",").replace("-", "−"), ha="center", va="bottom" if x > 0 else "top", fontsize=9)
    ax.axhline(0, color=g.SUAVE, lw=1)
    ax.set_ylim(-0.65, 1.35)
    ax.set_ylabel("Sharpe anual")
    ax.set_title("Seguir la tendencia en 9 divisas: la ventaja se fue apagando")
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_locator(plt.MultipleLocator(0.5))
    g.decimal(ax.yaxis)
    g.guardar(fig, "declive_divisas")


if __name__ == "__main__":
    fondos()
    divisas()
