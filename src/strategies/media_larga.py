"""Precio frente a su media larga (tendencia): la regla de las 200 sesiones."""
from src.indicators import sma
from src.strategies import signo


def media_larga(cierre, n=200):
    return signo(cierre - sma(cierre, n))
