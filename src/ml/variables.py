"""Variables (con datos hasta t) y etiqueta (lo que pasa después de t)."""
import numpy as np
import pandas as pd

from src.indicators import rsi, sma

HORIZONTE = 5


def variables(cierre: pd.Series) -> pd.DataFrame:
    r = np.log(cierre).diff()
    vol = r.rolling(20).std()
    X = {f"ret_{n}": np.log(cierre / cierre.shift(n)) / (vol * np.sqrt(n)) for n in (1, 5, 21, 63, 252)}
    X["vol_20_100"] = vol / r.rolling(100).std()
    X["rsi_14"] = rsi(cierre, 14) / 100
    X["dist_media_200"] = np.log(cierre / sma(cierre, 200)) / (vol * np.sqrt(200))
    return pd.DataFrame(X)


def etiqueta(exceso: pd.Series, h: int = HORIZONTE) -> pd.Series:
    """1 si el exceso acumulado de las velas t+1..t+h es positivo. NaN si aún no ha ocurrido."""
    futuro = exceso.rolling(h).sum().shift(-h)
    return (futuro > 0).astype(float).where(futuro.notna())
