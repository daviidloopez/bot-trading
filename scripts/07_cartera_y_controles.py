"""Cartera de los tres activos y dos controles: datos malos y otra fuente para BTC.

    python scripts/07_cartera_y_controles.py
"""
import importlib
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import metrics  # noqa: E402
from src.backtest_vec import backtest, cargar_mercado, comprar_y_mantener  # noqa: E402
from src.catalogo import direccionales, inicio_evaluacion  # noqa: E402

libro = importlib.import_module("scripts.03_estrategias_de_libro")
SOLO_LARGOS = {"NDX", "BTCEUR"}


def cartera():
    byh, tend = {}, {}
    ms = {a: cargar_mercado(a) for a in ("EURUSD", "BTCEUR", "NDX")}
    d = max(inicio_evaluacion(m) for m in ms.values())
    calendario = ms["NDX"].cierre.index
    calendario = calendario[calendario >= d]
    for a, m in ms.items():
        s = direccionales(m)["Momentum 1+3+12 meses"]
        s = s.clip(lower=0) if a in SOLO_LARGOS else s
        for destino, pos in ((byh, comprar_y_mantener(m)), (tend, s)):
            c = metrics.curva(backtest(m, pos, desde=d).neto)
            destino[a] = c.reindex(c.index.union(calendario)).ffill().reindex(calendario).pct_change().fillna(0)
    filas = {}
    for n, r in (("Comprado", pd.DataFrame(byh)), ("Momentum 1+3+12", pd.DataFrame(tend))):
        for c in r:
            filas[f"{n}: {c}"] = r[c]
        filas[f"{n}: CARTERA 1/3"] = r.mean(axis=1)
    print(f"\nCartera, {d.date()} a {calendario[-1].date()} (por encima de la caja)")
    t = pd.DataFrame({k: {"sharpe": metrics.sharpe(v, 252), "vol": v.std() * 252 ** .5, "max_caida": metrics.caidas(v).min()}
                      for k, v in filas.items()}).T
    t.round(4).to_csv(RAIZ / "informes" / "cartera.csv")
    print(t.round(2).to_string())
    print("\nCorrelación entre activos (comprados):\n", pd.DataFrame(byh).corr().round(2).to_string())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cartera()
    ini = pd.Timestamp("2005-01-03", tz="UTC")
    a = libro.evaluar("EURUSD", desde_minimo=ini).set_index("estrategia").sharpe
    b = libro.evaluar("EURUSD", fuente="EURUSD", desde_minimo=ini).set_index("estrategia").sharpe
    t = pd.DataFrame({"BCE (bueno)": a, "Yahoo (malo)": b})
    t.round(4).to_csv(RAIZ / "informes" / "eurusd_datos_malos.csv")
    print("\nControl 1: mismas estrategias desde 2005, datos buenos y malos de EURUSD (Sharpe)\n", t.round(2).to_string())
    ini = pd.Timestamp("2017-04-20", tz="UTC")
    a = libro.evaluar("BTCEUR", desde_minimo=ini).set_index("estrategia").sharpe
    b = libro.evaluar("BTCEUR", fuente="BTC_BITSTAMP", desde_minimo=ini).set_index("estrategia").sharpe
    t = pd.DataFrame({"Yahoo": a, "Bitstamp": b})
    print("\nControl 2: BTC con dos fuentes desde 2017 (Sharpe): diferencia media", round((a - b).abs().mean(), 3),
          "| máxima", round((a - b).abs().max(), 3))
