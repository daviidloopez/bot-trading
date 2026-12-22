"""Ruptura del canal de Donchian (Tortugas), calculada con cierres.

Entra al superar el máximo de N velas; sale al perder el mínimo de M velas.
"""
from src.indicators import maximo_previo, minimo_previo
from src.strategies import con_memoria


def donchian(cierre, entrada=20, salida=10):
    return con_memoria(cierre > maximo_previo(cierre, entrada), cierre < minimo_previo(cierre, entrada),
                       cierre < minimo_previo(cierre, salida), cierre > maximo_previo(cierre, salida))
