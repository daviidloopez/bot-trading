"""Catálogo CERRADO de pruebas: qué estrategia, en qué activo y con qué parámetros "de libro".

Se fijó antes de ver ningún resultado (ver experimentos/protocolo.md).
"""
import pandas as pd

from src.backtest_vec import Mercado
from src.strategies.cambio_mes import cambio_mes
from src.strategies.cruce_medias import cruce_medias
from src.strategies.donchian import donchian
from src.strategies.media_larga import media_larga
from src.strategies.momentum import momentum
from src.strategies.reversion import bollinger, rsi2_con_tendencia, rsi_clasico
from src.strategies.volatilidad import filtro_volatilidad, volatilidad_objetivo


def plazos(m: Mercado):
    """1, 3 y 12 meses en velas de ese mercado (la bolsa cierra los fines de semana; BTC no)."""
    return (30, 91, 365) if m.dias_anio == 365 else (21, 63, 252)


def direccionales(m: Mercado) -> dict[str, pd.Series]:
    c, (p1, p3, p12) = m.cierre, plazos(m)
    return {
        "Cruce medias 50/200": cruce_medias(c, 50, 200),
        "Precio > media 200": media_larga(c, 200),
        "Momentum 12 meses": momentum(c, (p12,)),
        "Momentum 1+3+12 meses": momentum(c, (p1, p3, p12)),
        "Donchian 20/10": donchian(c, 20, 10),
        "Donchian 55/20": donchian(c, 55, 20),
        "RSI 14 (30/70)": rsi_clasico(c),
        "Bollinger 20,2": bollinger(c),
        "RSI 2 con tendencia": rsi2_con_tendencia(c),
    }


def catalogo(m: Mercado) -> dict[str, pd.Series]:
    """Posiciones deseadas de cada prueba. LC = largos y cortos; SL = solo largos."""
    d, v = direccionales(m), dict(dias_anio=m.dias_anio, ventana=m.dias_anio)
    lc = {f"{k} [LC]": s for k, s in d.items()}
    sl = {f"{k} [SL]": s.clip(lower=0) for k, s in d.items()}
    if m.nombre == "EURUSD":                                              # sin tendencia de fondo: largos y cortos
        base = d["Momentum 12 meses"]
        return lc | {"Momentum 12m + filtro volatilidad [LC]": filtro_volatilidad(m.cierre, base, **v),
                     "Momentum 12m + volatilidad objetivo [LC]":
                         volatilidad_objetivo(m.cierre, base, dias_anio=m.dias_anio)}
    gestion = {"Comprado + filtro volatilidad [SL]": filtro_volatilidad(m.cierre, **v),
               "Comprado + volatilidad objetivo [SL]": volatilidad_objetivo(m.cierre, dias_anio=m.dias_anio)}
    if m.nombre == "BTCEUR":                                              # se comparan las dos versiones
        return lc | sl | gestion
    return sl | gestion | {"Cambio de mes [SL]": cambio_mes(m.cierre)}    # muy alcista: solo largos


def inicio_evaluacion(m: Mercado) -> pd.Timestamp:
    """Un año de calentamiento, igual para todas: nadie juega con ventaja."""
    return m.cierre.index[m.dias_anio + 1]
