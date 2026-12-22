"""Cambio de mes: estar dentro la última sesión del mes y las 3 primeras del siguiente.

El calendario de la bolsa se publica con años de antelación, así que saber qué sesión
es la última del mes no es mirar el futuro.
"""
import pandas as pd


def cambio_mes(cierre, antes=1, despues=3):
    mes = cierre.index.tz_localize(None).to_period("M")
    s = pd.Series(1, index=cierre.index)
    desde_inicio = s.groupby(mes).cumsum()                         # 1, 2, 3...
    hasta_fin = s.iloc[::-1].groupby(mes[::-1]).cumsum().iloc[::-1]  # ...3, 2, 1
    dentro = (desde_inicio <= despues) | (hasta_fin <= antes)
    # La posición se decide un día antes de estar dentro
    return dentro.shift(-1, fill_value=False).astype(float)
