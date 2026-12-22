"""Prueba tu propia estrategia.

    python ejemplo.py

1. Cambia la función `mi_estrategia`.
2. Elige el activo: "NDX" (Nasdaq 100), "EURUSD" o "BTCEUR".
3. Ejecuta y mira si se distingue de la suerte.
"""
import sys

import numpy as np

from src.backtest_vec import backtest, cargar_mercado, comprar_y_mantener
from src.catalogo import inicio_evaluacion
from src.indicators import sma
from src.metrics import resumen
from src.validacion import test_momento

ACTIVO = "NDX"


def mi_estrategia(cierre):
    """Recibe los cierres y devuelve la posición deseada: 1 comprado, 0 fuera, -1 corto.

    Solo puede usar datos hasta cada día. El motor aplica la posición al día siguiente.
    """
    return (sma(cierre, 20) > sma(cierre, 100)).astype(float)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    m = cargar_mercado(ACTIVO)
    desde = inicio_evaluacion(m)                     # el primer año es de calentamiento
    posicion = mi_estrategia(m.cierre)
    casos = {"Tu estrategia": backtest(m, posicion, desde=desde),
             "Con el doble de costes": backtest(m, posicion, coste=2 * m.coste, desde=desde),
             "Comprar y mantener": backtest(m, comprar_y_mantener(m), desde=desde)}
    nombre = {"NDX": "Nasdaq 100", "BTCEUR": "Bitcoin en euros"}.get(ACTIVO, ACTIVO)
    print(f"{nombre}, {desde.date()} a {m.cierre.index[-1].date()}")
    print(f"{'':28}{'Sharpe':>9}{'Ganancia anual':>17}{'Caída máxima':>15}")
    for k, df in casos.items():
        r = resumen(df, m.dias_anio)
        print(f"{k:28}{r['sharpe']:>9.2f}{r['CAGR']:>17.1%}{r['max_caida']:>15.1%}")

    p = test_momento(casos["Tu estrategia"].pos.to_numpy(), m.exceso[m.exceso.index >= desde].to_numpy())[0][0]
    print(f"\n¿Acierta el momento o es suerte? p = {p:.2f}")
    print("Por debajo de 0,05 sería llamativo; aquí no se distingue de la suerte." if p >= 0.05 else
          "Llamativo, pero solo si es la PRIMERA idea que pruebas: con 20 intentos, alguno sale así por azar.")
    assert np.isfinite(p)
