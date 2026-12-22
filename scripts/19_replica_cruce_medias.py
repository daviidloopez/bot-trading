"""Adenda 3 del protocolo: ¿se repite el cruce de medias 50/200 en otros mercados?

    python scripts/19_replica_cruce_medias.py      (después del script 04, que descarga los índices)
"""
import importlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src.strategies.cruce_medias import cruce_medias  # noqa: E402

rep = importlib.import_module("scripts.04_replica_candidata")
CASOS = {"S&P 500 1928-1985 (principal)": dict(nombre="SP500", hasta="1985-12-31"), "S&P 500 desde 1986": dict(nombre="SP500", desde="1985-01-01"),
         "Russell 2000": dict(nombre="RUSSELL2000"), "DAX": dict(nombre="DAX", con_caja=False), "FTSE 100": dict(nombre="FTSE100", con_caja=False),
         "Nikkei 225": dict(nombre="NIKKEI", con_caja=False), "Hang Seng": dict(nombre="HANGSENG", con_caja=False)}


def solo_largos(cierre):
    return cruce_medias(cierre, 50, 200).clip(lower=0)


def tarea(caso):
    return rep.medir(caso, rep.mercado(**CASOS[caso]), estrategia=solo_largos)


def caida_por_azar(caso, n=400):
    """Control posterior: ¿la caída baja por acertar o solo por pasar tiempo fuera?

    Se desliza la misma secuencia de entradas y salidas a momentos al azar: mismo tiempo fuera, sin acierto.
    """
    m = rep.mercado(**CASOS[caso])
    d = rep.inicio_evaluacion(m)
    pos = rep.backtest(m, solo_largos(m.cierre), desde=d).pos.to_numpy()
    x, caja = (v[v.index >= d].to_numpy() for v in (m.exceso, m.caja))
    k = np.random.default_rng(0).integers(250, len(x) - 250, n)
    P = np.column_stack([pos] + [np.roll(pos, i) for i in k])
    C = np.cumprod(1 + P * x[:, None] + caja[:, None], axis=0)
    caida = (C / np.maximum(np.maximum.accumulate(C, axis=0), 1.0) - 1).min(axis=0)
    return {"mercado": caso, "tiempo_dentro": pos.mean(), "caida": caida[0], "caida_tipica_azar": np.median(caida[1:]), "azar_igual_o_mejor": (caida[1:] >= caida[0]).mean()}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(4) as g:
        t = pd.DataFrame(list(g.map(tarea, CASOS))).rename(columns=lambda c: c.replace("_vol", "_cruce"))
    t.round(5).to_csv(RAIZ / "informes" / "replica_cruce.csv", index=False)
    print(t[["mercado", "desde", "sharpe_byh", "sharpe_cruce", "dif", "p", "caida_byh", "caida_cruce", "cagr_byh", "cagr_cruce"]].round(3).to_string(index=False))
    a, b = t.p[0] < 0.05, int((t.dif[1:] > 0).sum())
    print(f"(a) principal p < 0,05: {bool(a)} | (b) mejora el Sharpe en {b} de 6 | se mantiene: {bool(a and b >= 5)}")
    print(f"Reduce la caída máxima en {int((t.caida_cruce > t.caida_byh).sum())} de 7")
    with ProcessPoolExecutor(4) as g:
        z = pd.DataFrame(list(g.map(caida_por_azar, CASOS)))
    z.round(5).to_csv(RAIZ / "informes" / "replica_cruce_azar.csv", index=False)
    print("\nControl: caída máxima frente a entrar y salir al azar el mismo tiempo\n", z.round(2).to_string(index=False))
