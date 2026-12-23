"""Comprueba el simulador por eventos contra el rápido, con las 43 estrategias ya registradas.

No busca estrategias: comprueba el instrumento.
  A. Sin comisión y ajustando a diario: tienen que dar LO MISMO.
  B. Con comisión y ajustando solo si se desvía un 20 %: tienen que dar CASI lo mismo.
  C. Comprar a la apertura siguiente, en vez de al cierre con el que se decide: ¿cuánto cambia?
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.backtest_vec import backtest, cargar_mercado
from src.catalogo import catalogo, inicio_evaluacion
from src.engine import AnalistaDeTabla, JefeDeRiesgos, cargar_velas, simular
from src.metrics import resumen


PARTES = 2          # cada activo se reparte en dos procesos para tardar menos


def comparar(tarea: tuple[str, int]) -> pd.DataFrame:
    activo, parte = tarea
    m = cargar_mercado(activo)
    velas, desde, filas = cargar_velas(m), inicio_evaluacion(m), []
    gratis = replace(m, coste=0.0)
    # Las aperturas del Nasdaq en Yahoo son falsas antes de 2001; el EURUSD del BCE no tiene
    abre = {"NDX": pd.Timestamp("2001-01-02", tz="UTC"), "BTCEUR": desde}.get(activo)
    for nombre, pos in list(catalogo(m).items())[parte::PARTES]:
        a, b = AnalistaDeTabla(pos), backtest(m, pos, desde=desde)
        exacto = (simular(gratis, a, JefeDeRiesgos(banda=0), ejecucion="cierre", desde=desde).diario.total
                  - backtest(gratis, pos, desde=desde).total).abs().max()
        lento = simular(m, a, ejecucion="cierre", desde=desde).diario
        f = {"activo": activo, "estrategia": nombre, "dif_maxima_A": exacto,
             "sharpe_rapido": resumen(b, m.dias_anio)["sharpe"], "sharpe_eventos": resumen(lento, m.dias_anio)["sharpe"]}
        if abre is not None:
            f["sharpe_cierre_C"] = resumen(simular(m, a, ejecucion="cierre", desde=abre).diario, m.dias_anio)["sharpe"]
            f["sharpe_apertura_C"] = resumen(simular(m, a, velas=velas, desde=abre).diario, m.dias_anio)["sharpe"]
        filas.append(f)
    return pd.DataFrame(filas)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    tareas = [(activo, parte) for activo in ("NDX", "EURUSD", "BTCEUR") for parte in range(PARTES)]
    with ProcessPoolExecutor(min(len(tareas), max(1, os.cpu_count() // 2))) as grupo:
        t = pd.concat(grupo.map(comparar, tareas)).sort_values(["activo", "estrategia"], ignore_index=True)
    t["dif_B"] = t.sharpe_eventos - t.sharpe_rapido
    t["dif_C"] = t.sharpe_apertura_C - t.sharpe_cierre_C
    t.round(6).to_csv("informes/validacion_motor.csv", index=False)
    print(f"{len(t)} estrategias")
    print(f"A. Mayor diferencia en un día cualquiera: {t.dif_maxima_A.max():.1e}")
    print(f"B. Diferencia de Sharpe: mediana {t.dif_B.abs().median():.4f}, máxima {t.dif_B.abs().max():.3f}")
    print(t.loc[t.dif_B.abs().nlargest(6).index, ["activo", "estrategia", "sharpe_rapido", "sharpe_eventos", "dif_B"]].round(3).to_string(index=False))
    print("C. Comprar a la apertura siguiente, cambio de Sharpe:")
    print(t.dropna(subset="dif_C").groupby("activo").dif_C.describe()[["count", "min", "50%", "max"]].round(3).to_string())
    print(t.dropna(subset="dif_C").sort_values("dif_C")[["activo", "estrategia", "sharpe_cierre_C", "sharpe_apertura_C", "dif_C"]].round(3).iloc[[0, 1, 2, -3, -2, -1]].to_string(index=False))
