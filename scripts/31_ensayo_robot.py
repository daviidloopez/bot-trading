"""Ensayo general del robot: revive 2023 y 2024 día a día, con precios reales, y lo compara con el simulador.

    python scripts/31_ensayo_robot.py

No mide si gana. Mide cuánto se separa lo que haría en directo de lo que dice el simulador, y por qué.
"""
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import data, robot  # noqa: E402
from src.backtest_vec import construir_mercado  # noqa: E402
from src.engine.cartera import interes_euros  # noqa: E402

INICIO, FIN = pd.Timestamp("2023-01-04", tz="UTC"), pd.Timestamp("2024-12-31", tz="UTC")
CASOS = {"A medianoche, como el simulador": (0, 0.0), "Cada mañana a las 9:00": (8, 0.0), "Mañanas, apagado 1 de cada 5 días": (8, 0.2)}


def cargar_todo():
    letras, euribor, velas = data.cargar("TBILL").close, data.cargar("EURIBOR3M").close, {}
    for n in robot.ACTIVOS:
        v = data.cargar({"EURUSD": "BCE_EURUSD"}.get(n, n))
        velas[n] = v if "open" in v else v.assign(open=v.close, high=v.close, low=v.close)
    return letras, euribor, velas, data.cargar_horarias().open


def medidor_del_nasdaq() -> pd.Series:
    """Lo que esperaba el medidor bueno al cerrar cada día para el siguiente, con parámetros ajustados solo con años anteriores (ronda 2)."""
    return np.sqrt(pd.read_parquet(data.LIMPIOS / "prediccion_NDX.parquet")["Combinación"]).shift(-1)


def vivir(caso: str) -> dict:
    """El robot, día a día. Devuelve su cuenta, sus operaciones y la comparación con el simulador."""
    hora, apagado = CASOS[caso]
    letras, euribor, velas, horas = cargar_todo()
    medidores = {"NDX": medidor_del_nasdaq()}
    rng, carpeta = np.random.default_rng(0), Path(tempfile.mkdtemp())
    fechas = pd.date_range(robot.fecha("2022-12-01"), FIN + timedelta(days=1))
    caja = interes_euros(fechas, euribor)

    def precio_btc(momento):
        if not hora:
            return None                                  # a medianoche: la apertura del día, como el simulador
        h = horas[horas.index >= momento]
        return (h.index[0].to_pydatetime(), float(h.iloc[0])) if len(h) else None

    def ver(hoy):
        v = {n: x[x.index < hoy] for n, x in velas.items()}
        return robot.Dia({n: construir_mercado(n, x.close, letras, euribor) for n, x in v.items()}, v, caja, precio_btc, medidores)
    dias = pd.date_range(INICIO, FIN)
    for k, hoy in enumerate(dias):
        if k and k < len(dias) - 1 and rng.random() < apagado:
            continue
        ahora = (hoy + timedelta(hours=hora)).to_pydatetime()
        robot.paso(ver(hoy), ahora, carpeta)
    t = robot.comparar(ver(FIN), carpeta)
    libro = robot.Libro(carpeta)
    sal = {"comparacion": t, "cuenta": libro.leer("cuenta"), "operaciones": libro.leer("operaciones")}
    shutil.rmtree(carpeta)
    return sal


def ensayar(caso: str) -> tuple[str, pd.DataFrame, int]:
    x = vivir(caso)
    return caso, x["comparacion"], len(x["operaciones"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(3) as g:
        for caso, t, n in g.map(ensayar, CASOS):
            ocho = (100 * (t.robot.pct_change(56) - t.simulador.pct_change(56))).dropna().abs()
            print(f"{caso:36} días {len(t)} | operaciones {n} | robot {t.robot.iloc[-1]:.2f} €, simulador {t.simulador.iloc[-1]:.2f} € | diferencia final {t.diferencia_pct.iloc[-1]:+.2f} %, "
                  f"máxima {t.diferencia_pct.abs().max():.2f} % | en 8 semanas: mediana {ocho.median():.2f}, 95 % {ocho.quantile(.95):.2f}")
