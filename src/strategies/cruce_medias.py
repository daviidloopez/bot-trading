"""Cruce de medias (tendencia): largo si la media rápida está por encima de la lenta."""
from src.indicators import sma
from src.strategies import signo


def cruce_medias(cierre, rapida=50, lenta=200):
    return signo(sma(cierre, rapida) - sma(cierre, lenta))
