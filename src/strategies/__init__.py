"""Estrategias. Todas con la misma interfaz:

    posicion = funcion(cierre, **parametros)

`cierre` es la serie de precios y `posicion` la exposición deseada en [-1, 1] decidida
AL CIERRE de cada vela con datos hasta esa vela. El motor se encarga del desfase.
"""
import numpy as np
import pandas as pd


def signo(x: pd.Series) -> pd.Series:
    """+1 si positivo, -1 si negativo, 0 si aún no hay datos."""
    return pd.Series(np.sign(x.to_numpy(float)), index=x.index).fillna(0.0)


def con_memoria(entra_largo, entra_corto, sale_largo, sale_corto) -> pd.Series:
    """Máquina de estados: mantiene la posición hasta que salta la condición de salida."""
    el, ec, sl, sc = (np.asarray(s, bool) for s in (entra_largo, entra_corto, sale_largo, sale_corto))
    pos, estado = np.zeros(len(el)), 0
    for t in range(len(el)):
        if (estado == 1 and sl[t]) or (estado == -1 and sc[t]):
            estado = 0
        if estado == 0:
            estado = 1 if el[t] else (-1 if ec[t] else 0)
        pos[t] = estado
    return pd.Series(pos, index=entra_largo.index)
