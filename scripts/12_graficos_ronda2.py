"""Gráficos de la ronda 2.   python scripts/12_graficos_ronda2.py   (después de los scripts 10 y 11)"""
import importlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
g = importlib.import_module("scripts.08_graficos")      # mismo estilo que la ronda 1
plt = g.plt


def con_margen(ax, valores, t, nombres, color):
    y = np.arange(len(valores))[::-1]
    ee = np.abs(valores / t)
    ax.hlines(y, valores - 1.96 * ee, valores + 1.96 * ee, color=color, alpha=0.4, lw=2.5)
    ax.plot(valores, y, "o", ms=8, color=color, mec="white", mew=1.2)
    ax.axvline(0, color=g.SUAVE, ls=(0, (6, 4)), lw=1.5, zorder=0)
    ax.set_yticks(y, nombres)
    ax.grid(axis="y", visible=False)
    g.decimal(ax.xaxis, 2)


def mejoras():
    t = pd.read_csv(g.INF / "volatilidad.csv")
    t = t[(t.horizonte == 1) & ~t.modelo.isin(["EMA 0,94", "Constante", "Media de 20"])]
    fig, ejes = plt.subplots(1, 3, figsize=(12, 3.4))
    for ax, a in zip(ejes, g.NOMBRES):
        x = t[t.activo == a].sort_values("mejora", ascending=False)
        con_margen(ax, x.mejora, x.t, x.modelo, g.AZUL)
        ax.set_title(g.NOMBRES[a])
        ax.set_xlabel("Mejora frente a la EMA 0,94")
    fig.tight_layout()
    g.guardar(fig, "mejora_predictores")


def replica():
    t = pd.read_csv(g.INF / "volatilidad_replica.csv")
    x = t[t.modelo == "Combinación"].sort_values("mejora", ascending=False)
    nom = {"SP500": "S&P 500", "RUSSELL2000": "Russell 2000", "FTSE100": "FTSE 100", "NIKKEI": "Nikkei 225", "HANGSENG": "Hang Seng"}
    fig, ax = plt.subplots(figsize=(8, 3))
    con_margen(ax, x.mejora, x.t, x.mercado.replace(nom), g.AZUL)
    ax.set_xlabel("Mejora de la Combinación frente a la EMA 0,94 (intervalo del 95 %)")
    ax.set_title("La mejora se repite en los seis mercados de réplica")
    g.guardar(fig, "replica_volatilidad")


def envolvente():
    s = pd.read_parquet(RAIZ / "data" / "processed" / "prediccion_NDX.parquet").loc["2019-07":"2021-06"]
    fig, ax = plt.subplots(figsize=(9.5, 3.8))
    b = 2 * np.sqrt(s["Combinación"])
    ax.fill_between(s.index, -b, b, color=g.AZUL, alpha=0.16, lw=0, label="±2 veces la volatilidad predicha el día antes")
    ax.vlines(s.index, 0, s.r, color=g.TINTA, lw=0.9, label="Movimiento real del día")
    ax.set_title("Nasdaq, julio de 2019 a junio de 2021: no sabemos hacia dónde, pero sí cuánto")
    ax.set_ylabel("Retorno diario (%)")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}".replace("-", "−"))
    ax.legend(loc="lower right")
    g.guardar(fig, "envolvente_nasdaq")


if __name__ == "__main__":
    for f in (mejoras, replica, envolvente):
        f()
