"""Backtester vectorizado.

La ecuación del proyecto, con costes y financiación:

    neto[t] = pos[t-1]·exceso[t] - coste·|pos[t-1] - pos[t-2]| - prestamo·días[t]·corto

"exceso" es lo que renta el activo POR ENCIMA de tener el dinero en el banco. Así, estar
fuera del mercado renta 0 y comparar estrategias con distinta exposición es justo.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.data import DIAS_ANIO, cargar

# Coste de CADA cambio de posición (comisión + medio spread + slippage), en tanto por uno
COSTES = {"EURUSD": 0.0001, "NDX": 0.0003, "BTCEUR": 0.0040}
# Coste anual extra por mantener la posición (hipótesis declaradas en el protocolo)
PRESTAMO_CORTO = {"EURUSD": 0.0, "NDX": 0.0, "BTCEUR": 0.05}     # pedir BTC prestado
RECARGO = {"EURUSD": 0.005, "NDX": 0.0, "BTCEUR": 0.0}           # margen del bróker en el swap


@dataclass
class Mercado:
    nombre: str
    cierre: pd.Series      # precio con el que se calculan las señales
    exceso: pd.Series      # retorno diario por encima de la caja
    caja: pd.Series        # interés diario del dinero parado
    dias: pd.Series        # días naturales desde la vela anterior
    dias_anio: int
    coste: float
    prestamo: float
    recargo: float


def cargar_mercado(nombre: str, incluir_test: bool = False, fuente: str | None = None) -> Mercado:
    fuente = fuente or {"EURUSD": "BCE_EURUSD"}.get(nombre, nombre)   # el EURUSD de Yahoo tiene errores
    return construir_mercado(nombre, cargar(fuente, incluir_test).close, cargar("TBILL", incluir_test).close, cargar("EURIBOR3M", incluir_test).close)


def construir_mercado(nombre: str, cierre: pd.Series, letras: pd.Series, euribor: pd.Series) -> Mercado:
    """Junta los precios con los tipos de interés (en % anual) y los costes de cada activo."""
    cierre = cierre[cierre.index >= "1985-10-01"]
    dias = cierre.index.to_series().diff().dt.days.fillna(0)
    r = cierre.pct_change().fillna(0.0)

    def interes(serie, retraso):
        """Tipo anual en % -> interés de cada periodo, usando el último dato YA publicado."""
        t = serie.shift(retraso)
        t = t.reindex(cierre.index.union(t.index)).ffill().reindex(cierre.index).bfill()
        return t.shift(1).bfill() / 100 * dias / 365

    dolar, euro = interes(letras, 0), interes(euribor, 1)
    if nombre == "EURUSD":        # tener euros financiados en dólares: diferencia de tipos
        exceso, caja = r + euro - dolar, euro
    elif nombre == "BTCEUR":
        exceso, caja = r - euro, euro
    else:
        exceso, caja = r - dolar, dolar
    return Mercado(nombre, cierre, exceso, caja, dias, DIAS_ANIO[nombre],
                   COSTES[nombre], PRESTAMO_CORTO[nombre], RECARGO[nombre])


def backtest(m: Mercado, posicion: pd.Series, coste: float | None = None, retardo: int = 1,
             desde=None) -> pd.DataFrame:
    """Simula una estrategia. `posicion` es la decidida al cierre; aquí se aplica el shift."""
    if retardo < 1:
        raise ValueError("retardo < 1 sería mirar el futuro")
    if not posicion.index.equals(m.cierre.index):
        raise ValueError("La posición y los precios no tienen las mismas fechas")
    if posicion.abs().max() > 1 + 1e-9 or posicion.isna().any():
        raise ValueError("Posición con apalancamiento o con huecos")
    coste = m.coste if coste is None else coste
    pos = posicion.shift(retardo).fillna(0.0)                       # <- LA línea importante
    if desde is not None:                                           # periodo de calentamiento
        pos = pos.where(pos.index >= desde, 0.0)
    bruto = pos * m.exceso
    costes = pos.diff().abs().fillna(pos.abs()) * coste
    financiacion = (m.prestamo * (-pos).clip(lower=0) + m.recargo * pos.abs()) * m.dias / 365
    neto = bruto - costes - financiacion
    df = pd.DataFrame({"pos": pos, "bruto": bruto, "costes": costes + financiacion,
                       "neto": neto, "total": neto + m.caja})
    return df if desde is None else df[df.index >= desde]


def comprar_y_mantener(m: Mercado) -> pd.Series:
    return pd.Series(1.0, index=m.cierre.index)
