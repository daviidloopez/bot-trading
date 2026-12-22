"""Gestión por volatilidad: decidir CUÁNTO estar expuesto, no hacia dónde."""
import pandas as pd

from src.indicators import volatilidad


def filtro_volatilidad(cierre, base=None, n=20, ventana=252, percentil=0.8, dias_anio=252):
    """Mantiene `base` (por defecto, comprado) salvo si la volatilidad está en su 20 % más alto."""
    base = pd.Series(1.0, index=cierre.index) if base is None else base
    v = volatilidad(cierre, n, dias_anio)
    return base * (v <= v.rolling(ventana).quantile(percentil)).astype(float)


def volatilidad_objetivo(cierre, base=None, n=20, dias_anio=252, escalon=0.1):
    """Exposición = objetivo / volatilidad actual, con tope 1 (sin apalancamiento).

    El objetivo es la mediana histórica HASTA esa vela (causal). La exposición se
    redondea a escalones del 10 % para no pagar costes por ajustes minúsculos.
    """
    base = pd.Series(1.0, index=cierre.index) if base is None else base
    v = volatilidad(cierre, n, dias_anio)
    objetivo = v.expanding(min_periods=126).median()
    tam = (objetivo / v).clip(upper=1.0)
    return base * ((tam / escalon).round() * escalon).fillna(0.0)
