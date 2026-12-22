"""Indicadores técnicos hechos a mano, vistos como filtros digitales CAUSALES.

Todos reciben una serie de cierres y devuelven otra del mismo tamaño. El valor en la
vela t solo usa velas <= t. Mientras el filtro no se ha "llenado" devuelven NaN.
"""
import numpy as np
import pandas as pd


def sma(x: pd.Series, n: int) -> pd.Series:
    """Media móvil simple: filtro FIR con n coeficientes iguales a 1/n."""
    v = x.to_numpy(float)
    acum = np.concatenate([[0.0], np.cumsum(v)])      # suma acumulada: evita el bucle
    y = np.full(len(v), np.nan)
    y[n - 1:] = (acum[n:] - acum[:-n]) / n
    return pd.Series(y, index=x.index)


def ema(x: pd.Series, alfa: float) -> pd.Series:
    """Media exponencial: filtro IIR de primer orden, y[t] = a·x[t] + (1-a)·y[t-1]."""
    v, y = x.to_numpy(float), np.empty(len(x))
    y[0] = v[0]
    for t in range(1, len(v)):
        y[t] = alfa * v[t] + (1 - alfa) * y[t - 1]
    return pd.Series(y, index=x.index)


def desviacion(x: pd.Series, n: int) -> pd.Series:
    """Desviación típica móvil (con n-1 en el denominador)."""
    return x.rolling(n).std()


def rsi(x: pd.Series, n: int) -> pd.Series:
    """RSI de Wilder: 100 · subidas / (subidas + bajadas), suavizadas con una EMA de alfa = 1/n."""
    d = x.diff().fillna(0.0)
    sube, baja = ema(d.clip(lower=0), 1 / n), ema(-d.clip(upper=0), 1 / n)
    y = 100 * sube / (sube + baja).replace(0, np.nan)
    y.iloc[:n] = np.nan
    return y


def maximo_previo(x: pd.Series, n: int) -> pd.Series:
    """Máximo de las n velas ANTERIORES (sin contar la actual): canal de Donchian."""
    return x.shift(1).rolling(n).max()


def minimo_previo(x: pd.Series, n: int) -> pd.Series:
    return x.shift(1).rolling(n).min()


def volatilidad(x: pd.Series, n: int, dias_anio: int) -> pd.Series:
    """Volatilidad anualizada de las últimas n velas."""
    return desviacion(np.log(x).diff(), n) * np.sqrt(dias_anio)
