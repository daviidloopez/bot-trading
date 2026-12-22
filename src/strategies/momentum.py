"""Momentum de serie temporal: seguir el signo del retorno de los últimos N días.

Con varios plazos se promedian los votos (como Hurst, Ooi y Pedersen, 2017).
"""
from src.strategies import signo


def momentum(cierre, plazos=(252,)):
    votos = sum(signo(cierre / cierre.shift(n) - 1) for n in plazos) / len(plazos)
    votos.iloc[:max(plazos)] = 0.0       # hasta tener todos los plazos, fuera
    return votos
