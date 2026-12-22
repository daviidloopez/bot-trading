"""Cartera de tendencia en muchos mercados a la vez (ronda 3).

Todo son tablas (días × mercados). Las decisiones se toman al cierre del último día de cada
mes y se aplican desde el día siguiente.
"""
import numpy as np
import pandas as pd

from src.predictores import filtro_garch


def senal(precios: pd.DataFrame, plazos=(21, 63, 252)) -> pd.DataFrame:
    """Media de los signos del retorno a 1, 3 y 12 meses: entre -1 y 1."""
    votos = sum(np.sign(precios / precios.shift(n) - 1) for n in plazos) / len(plazos)
    votos.iloc[:max(plazos)] = 0.0
    return votos


def tamanos(precios: pd.DataFrame) -> pd.DataFrame:
    """Reparto inverso a la volatilidad (EMA 0,94). Cada fila suma 1."""
    r = 100 * np.log(precios).diff().fillna(0.0)
    # filtro_garch da en t lo predicho con datos hasta t-1; se añade una fila para usar también el dato de t
    vol = {}
    for c in r:
        x = np.append(r[c].to_numpy(), 0.0)
        vol[c] = np.sqrt(filtro_garch(x, 0.0, 0.06, 0.0, 0.94)[1:])
    inv = 1 / pd.DataFrame(vol, index=precios.index)
    return inv.div(inv.sum(axis=1), axis=0)


def solo_fin_de_mes(tabla: pd.DataFrame) -> pd.DataFrame:
    """Congela la decisión del último día de cada mes hasta el mes siguiente."""
    mes = tabla.index.tz_localize(None).to_period("M")
    ultimo = np.append(mes[1:] != mes[:-1], False)       # el último dato no se sabe si cierra mes: no se usa
    return tabla.where(pd.Series(ultimo, index=tabla.index), np.nan).ffill().fillna(0.0)


def simular(pesos: pd.DataFrame, exceso: pd.DataFrame, coste: float, prestamo=0.0, retardo=1, desde=None) -> pd.DataFrame:
    """Resultado diario de la cartera. `pesos` son los decididos al cierre."""
    if retardo < 1:
        raise ValueError("retardo < 1 sería mirar el futuro")
    if pesos.abs().sum(axis=1).max() > 1 + 1e-9:
        raise ValueError("Cartera con apalancamiento")
    w = pesos.shift(retardo).fillna(0.0)
    if desde is not None:
        w = w.where(pd.Series(w.index >= desde, index=w.index), 0.0)
    bruto = (w * exceso).sum(axis=1)
    rota = w.diff().abs().sum(axis=1)
    dias = w.index.to_series().diff().dt.days.fillna(0)
    corto = (-w).clip(lower=0).sum(axis=1)
    df = pd.DataFrame({"bruto": bruto, "neto": bruto - coste * rota - prestamo * corto * dias / 365, "rotacion": rota,
                       "expos": w.abs().sum(axis=1)})
    return df if desde is None else df[df.index >= desde]


def test_momento_cartera(S: np.ndarray, X: np.ndarray, margen=20) -> tuple[float, np.ndarray]:
    """Desliza a la vez las señales S de todos los mercados sobre X (exceso × tamaño)."""
    n = len(X)
    def sh(v):
        return v.mean() / v.std(ddof=1)
    real = sh((S * X).sum(1))
    doble = np.vstack([S, S])
    # S desplazada k: fila t usa la señal de t-k (circular)
    nulos = np.array([sh(np.einsum("ij,ij->i", doble[n - k:2 * n - k], X)) for k in range(margen, n - margen)])
    return (1 + (nulos >= real).sum()) / (len(nulos) + 1), nulos
