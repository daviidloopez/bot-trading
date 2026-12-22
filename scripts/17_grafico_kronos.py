"""Gráfico de la ronda 4.   python scripts/17_grafico_kronos.py   (después del script 16)"""
import importlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
g = importlib.import_module("scripts.08_graficos")
plt = g.plt

if __name__ == "__main__":
    H = np.sqrt(pd.read_parquet(RAIZ / "data" / "processed" / "kronos_comparacion.parquet").loc["2024-07-01":].drop(columns=["_ret", "_ret_kronos", "_factor"]))
    fig, ax = plt.subplots(figsize=(9.5, 3.9))
    ax.bar(H.index, H.real, 1.0, color="#d9d9d9", label="Volatilidad real del día")
    ax.plot(H["HAR"], color=g.AZUL, label="HAR (4 números)")
    ax.plot(H["Kronos ×30"], color=g.NARANJA, label="Kronos (24,7 millones de números)")
    ax.set_title("Bitcoin, julio a diciembre de 2024: volatilidad predicha cada día para las 24 h siguientes")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f} %")
    ax.set_ylim(0)
    ax.legend(loc="upper center", bbox_to_anchor=(0.47, 1.0))
    ax.grid(axis="x", visible=False)
    g.guardar(fig, "kronos_frente_a_har")
