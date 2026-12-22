"""Calibración de la ronda 2: ¿la comparación acierta cuando sabemos la respuesta?

    python scripts/09_calibrar_predictores.py

Se simulan mercados con volatilidad verdadera conocida (25 años) y se mira:
  a) con dos predictores igual de buenos, ¿cuántas veces dice que uno es mejor? (debe ser ~5 %)
  b) con asimetría real entre subidas y bajadas, ¿detecta que el GJR mejora a la EMA 0,94?
  c) ¿cuánto pierde cada modelo frente a conocer la volatilidad verdadera?
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import predictores as pr, validacion as val  # noqa: E402
from tests.test_predictores import simular_gjr  # noqa: E402

N, ANIOS = 120, 25


def uno(s):
    T = 252 * ANIOS
    r, h = simular_gjr(T, semilla=5000 + s)
    d = pr.Datos(r, 2000 + np.arange(T) // 252, (1, 5, 22))
    lista = {"EMA 0,94": pr.EMA(0.94), "EMA ajustada": pr.EMA(), "GARCH(1,1)": pr.GARCH(), "GJR-GARCH": pr.GARCH(True), "HAR": pr.HAR()}
    H, _, _ = pr.predecir_por_anios(d, 2004, 1, lista)
    H.pop("Combinación", None)
    f = d.anios >= 2004
    q = {k: pr.qlike(r[f] ** 2, x[f]) for k, x in H.items()}
    rng = np.random.default_rng(s)
    a, b = (h[f] * np.exp(rng.normal(0, 0.2, f.sum())) for _ in range(2))      # dos predictores igual de malos
    empate = val.diebold_mariano(pr.qlike(r[f] ** 2, a), pr.qlike(r[f] ** 2, b))[1] < 0.05
    verdad = pr.qlike(r[f] ** 2, h[f]).mean()
    detecta = {}
    for k in q:
        t, p = val.diebold_mariano(q["EMA 0,94"], q[k])
        detecta[k] = bool(t > 0 and p < 0.05)
    return empate, detecta, {k: x.mean() - verdad for k, x in q.items()}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(4) as g:
        res = list(g.map(uno, range(N), chunksize=5))
    sal = {"falsas_alarmas": float(np.mean([x[0] for x in res])),
           "detecta_mejora": {k: float(np.mean([x[1][k] for x in res])) for k in res[0][1]},
           "perdida_frente_a_la_verdad": {k: float(np.mean([x[2][k] for x in res])) for k in res[0][2]}}
    (RAIZ / "informes" / "calibracion_ronda2.json").write_text(json.dumps(sal, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(sal, ensure_ascii=False, indent=1))
