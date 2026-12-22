"""Reversión a la media: comprar lo que ha caído "demasiado" y vender lo que ha subido "demasiado"."""
from src.indicators import desviacion, rsi, sma
from src.strategies import con_memoria


def rsi_clasico(cierre, n=14, bajo=30, alto=70):
    """Entra en los extremos del RSI y sale al volver al centro (50)."""
    r = rsi(cierre, n)
    return con_memoria(r < bajo, r > alto, r > 50, r < 50)


def bollinger(cierre, n=20, k=2.0):
    """Entra a k desviaciones de la media y sale al volver a la media."""
    media, sigma = sma(cierre, n), desviacion(cierre, n)
    return con_memoria(cierre < media - k * sigma, cierre > media + k * sigma, cierre > media, cierre < media)


def rsi2_con_tendencia(cierre, umbral=10):
    """RSI de 2 velas a favor de la tendencia larga (regla popularizada por L. Connors)."""
    r, larga, corta = rsi(cierre, 2), sma(cierre, 200), sma(cierre, 5)
    return con_memoria((cierre > larga) & (r < umbral), (cierre < larga) & (r > 100 - umbral),
                       cierre > corta, cierre < corta)
