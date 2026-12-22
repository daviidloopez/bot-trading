"""Calibración: ¿la batería distingue un mercado sin nada de uno con tendencia real?

    python scripts/02_calibrar_bateria.py

Se fabrican mercados donde CONOCEMOS la respuesta y se cuenta cuántas veces el test de
momento "descubre" algo. Sin tendencia debe saltar ~5 % de las veces (falsas alarmas).
Con tendencia, cuanto más a menudo salte, más sensible es el instrumento.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src.backtest_vec import backtest  # noqa: E402
from src.catalogo import catalogo, inicio_evaluacion  # noqa: E402
from src.simulador import mercado_sintetico  # noqa: E402
from src.validacion import test_momento  # noqa: E402

ESCENARIOS = {   # nombre: (años, deriva, tendencia oculta en Sharpe del que la conociera)
    "Sin nada (paseo aleatorio), 25 años": (25, 0.0, 0.0),
    "Solo sube (deriva), 25 años": (25, 0.6, 0.0),
    "Tendencia moderada, 25 años": (25, 0.0, 1.0),
    "Tendencia fuerte, 25 años": (25, 0.0, 2.0),
    "Tendencia fuerte, 10 años": (10, 0.0, 2.0),
}
N = 200


def lote(args):
    nombre, semillas = args
    anios, deriva, tend = ESCENARIOS[nombre]
    salida = []
    for s in semillas:
        m = mercado_sintetico(T=252 * anios, sharpe_deriva=deriva, tendencia=tend, semilla=s)
        m.nombre = "EURUSD"                        # catálogo de largos y cortos
        d = inicio_evaluacion(m)
        P = np.column_stack([backtest(m, p, desde=d).pos for p in catalogo(m).values()])
        p, pf = test_momento(P, m.exceso[m.exceso.index >= d].to_numpy())
        salida.append((nombre, p.min() < 0.05, pf.min() < 0.05))
    return salida


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    tareas = [(n, range(i, min(i + 20, N))) for n in ESCENARIOS for i in range(0, N, 20)]
    with ProcessPoolExecutor(6) as grupo:
        filas = [f for r in grupo.map(lote, tareas) for f in r]
    t = pd.DataFrame(filas, columns=["Mercado sintético", "Sin corregir", "Corregido"])
    t = t.groupby("Mercado sintético", sort=False).mean()
    t.to_json(RAIZ / "informes" / "calibracion.json", force_ascii=False, indent=1)
    print(f"Fracción de {N} mercados en los que la batería 'descubre' alguna estrategia (p < 0,05)")
    print(t.map("{:.1%}".format).to_string())
