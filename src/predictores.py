"""Predictores de volatilidad (ronda 2).

Convenio: r2[t] es el retorno al cuadrado del día t, y h[t] es la varianza que se PREDIJO
para el día t usando datos hasta t-1. Todos los modelos son filtros causales de r2.

Los parámetros se eligen minimizando la QLIKE del pasado, y se reajustan cada enero.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize, minimize_scalar
from scipy.signal import lfilter

ARRANQUE = 252      # velas iniciales usadas solo para dar un valor de partida a los filtros


@dataclass
class Datos:
    r: np.ndarray               # retornos logarítmicos en %
    anios: np.ndarray
    ventanas: tuple             # día, semana y mes en velas de ese mercado
    fina: np.ndarray | None = None   # varianza medida dentro del día (en %²), si existe

    @property
    def r2(self):
        return self.r ** 2


# ------------------------------------------------------------ puntuación
def qlike(y, h):
    """ln(h) + y/h. Menos es mejor. Penaliza más quedarse corto que pasarse."""
    return np.log(h) + y / h


def _pasado(x, relleno):
    """Retrasa una muestra: lo que se sabía ayer."""
    return np.concatenate([[relleno], x[:-1]])


def media_movil(x, n):
    """Media de las últimas n muestras, incluida la actual (con menos al principio)."""
    s = np.concatenate([[0.0], np.cumsum(x)])
    i = np.arange(1, len(x) + 1)
    j = np.maximum(i - n, 0)
    return (s[i] - s[j]) / (i - j)


# ------------------------------------------------------------ filtros
def filtro_garch(r, omega, alfa, gamma, beta):
    """h[t] = omega + (alfa + gamma·[r[t-1]<0])·r2[t-1] + beta·h[t-1]

    Es un filtro IIR de primer orden con polo en beta. Con omega = gamma = 0 y
    alfa = 1 - beta es exactamente la media exponencial.
    """
    h0 = np.mean(r[:ARRANQUE] ** 2)
    entrada = omega + (alfa + gamma * (r < 0)) * r ** 2
    resto, _ = lfilter([1.0], [1.0, -beta], entrada[:-1], zi=[beta * h0])
    return np.maximum(np.concatenate([[h0], resto]), 1e-8)


class Constante:
    def ajustar(self, d, n, h):
        return None

    def predecir(self, d, p, h):
        return np.maximum(_pasado(np.cumsum(d.r2) / np.arange(1, len(d.r) + 1), np.mean(d.r2[:ARRANQUE])), 1e-8)


class Media:
    def __init__(self, n=20):
        self.n = n

    def ajustar(self, d, n, h):
        return None

    def predecir(self, d, p, h):
        return np.maximum(_pasado(media_movil(d.r2, self.n), np.mean(d.r2[:ARRANQUE])), 1e-8)


class EMA:
    """lam=None: el factor de olvido se estima con el pasado."""

    def __init__(self, lam=None):
        self.lam = lam

    def ajustar(self, d, n, h):
        if self.lam:
            return self.lam
        y, v = objetivo(d.r2, h)[:n - h + 1], slice(ARRANQUE, n - h + 1)
        f = lambda l: qlike(y[v], filtro_garch(d.r[:n - h + 1], 0, 1 - l, 0, l)[v]).mean()
        return minimize_scalar(f, bounds=(0.80, 0.998), method="bounded").x

    def predecir(self, d, lam, h):
        return filtro_garch(d.r, 0.0, 1 - lam, 0.0, lam)


class GARCH:
    def __init__(self, asimetrico=False):
        self.asimetrico = asimetrico
        self.previo = None          # solución del año anterior: buen punto de partida y ahorra tiempo

    def ajustar(self, d, n, h):
        r, var = d.r[:n], np.var(d.r[:n])
        v = slice(ARRANQUE, n)

        def coste(p):
            omega, alfa, gamma, beta = p[0] * var, p[1], p[2], p[3]
            exceso = max(alfa + gamma / 2 + beta - 0.9995, 0.0)     # el filtro debe ser estable
            return qlike(r[v] ** 2, filtro_garch(r, omega, alfa, gamma, min(beta, 0.9995))[v]).mean() + 1e3 * exceso
        g = (0.0, 0.4) if self.asimetrico else (0.0, 0.0)
        limites = [(1e-6, 0.5), (0.0, 0.5), g, (0.3, 0.9995)]
        inicios = [(0.02, 0.05, g[1] / 6, 0.90), (0.005, 0.03, g[1] / 10, 0.95), (0.05, 0.10, g[1] / 6, 0.80)]
        if self.previo is not None:
            inicios = [self.previo]
        mejor = min((minimize(coste, x0, method="L-BFGS-B", bounds=limites) for x0 in inicios), key=lambda s: s.fun).x
        self.previo = mejor
        return mejor[0] * var, mejor[1], mejor[2], mejor[3]

    def predecir(self, d, p, h):
        omega, alfa, gamma, beta = p
        uno = filtro_garch(d.r, omega, alfa, gamma, beta)
        if h == 1:
            return uno
        # A varios días vista la predicción vuelve poco a poco a su nivel medio
        phi = min(alfa + gamma / 2 + beta, 0.99999)
        nivel = omega / (1 - phi)
        return np.maximum(nivel + (uno - nivel) * (1 - phi ** h) / (h * (1 - phi)), 1e-8)


class HAR:
    """h = w0 + w1·(media de 1 día) + w2·(semana) + w3·(mes), con pesos no negativos: un FIR de tres tramos."""

    def __init__(self, fina=False):
        self.fina = fina

    def _entradas(self, d):
        x = d.fina if self.fina else d.r2
        cols = [np.ones(len(x))] + [_pasado(media_movil(x, k), np.mean(x[:ARRANQUE])) for k in d.ventanas]
        return np.column_stack(cols)

    def ajustar(self, d, n, h):
        X, y = self._entradas(d)[ARRANQUE:n - h + 1], objetivo(d.r2, h)[ARRANQUE:n - h + 1]
        esc = np.concatenate([[1.0], X[:, 1:].mean(0)]) / y.mean()       # para que todos los pesos ronden 1

        def coste(w):
            v = X @ (w / esc)
            return qlike(y, v).mean(), ((1 / v - y / v ** 2) @ X) / len(y) / esc
        s = minimize(coste, [0.1, 0.2, 0.3, 0.4], jac=True, method="L-BFGS-B", bounds=[(1e-3, 5)] + [(0, 5)] * 3)
        return s.x / esc

    def predecir(self, d, w, h):
        return np.maximum(self._entradas(d) @ w, 1e-8)


class Arboles:
    """LightGBM aprende por cuánto hay que multiplicar la EMA 0,94. Su función de coste (gamma) equivale a la QLIKE."""

    def _entradas(self, d):
        base = filtro_garch(d.r, 0.0, 0.06, 0.0, 0.94)
        ini = np.mean(d.r2[:ARRANQUE])
        cols = {f"media_{k}": np.log(_pasado(media_movil(d.r2, k), ini) / base + 1e-3) for k in (*d.ventanas, 63, 252)}
        cols["ultimo_retorno"] = _pasado(d.r, 0.0) / np.sqrt(base)
        cols["retorno_semana"] = _pasado(media_movil(d.r, d.ventanas[1]), 0.0) / np.sqrt(base)
        if d.fina is not None:
            cols |= {f"fina_{k}": np.log(_pasado(media_movil(d.fina, k), ini) / base + 1e-3) for k in d.ventanas}
        return pd.DataFrame(cols), base

    def ajustar(self, d, n, h):
        from lightgbm import LGBMRegressor
        X, base = self._entradas(d)
        y = np.maximum(objetivo(d.r2, h) / base, 1e-6)
        v = slice(ARRANQUE, n - h + 1)
        return LGBMRegressor(objective="gamma", n_estimators=150, learning_rate=0.03, num_leaves=8, min_child_samples=200,
                             subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=0, n_jobs=1,
                             verbose=-1).fit(X.iloc[v], y[v])

    def predecir(self, d, modelo, h):
        X, base = self._entradas(d)
        return np.maximum(base * modelo.predict(X), 1e-8)


# ------------------------------------------------------------ evaluación año a año
def objetivo(r2, h):
    """Media de r2 en los días t..t+h-1 (NaN al final si faltan días)."""
    if h == 1:
        return r2.copy()
    s = np.concatenate([[0.0], np.cumsum(r2)])
    y = np.full(len(r2), np.nan)
    y[:len(r2) - h + 1] = (s[h:] - s[:-h]) / h
    return y


def modelos(d: Datos) -> dict:
    m = {"Constante": Constante(), "Media de 20": Media(20), "EMA 0,94": EMA(0.94), "EMA ajustada": EMA(),
         "GARCH(1,1)": GARCH(), "GJR-GARCH": GARCH(True), "HAR": HAR()}
    if d.fina is not None:
        m["HAR intradía"] = HAR(True)
    return m | {"LightGBM": Arboles()}


def predecir_por_anios(d: Datos, primer_anio: int, h: int = 1, lista=None):
    """Cada enero se reajusta todo con los años anteriores. Devuelve predicciones, parámetros y cuantiles de error."""
    lista = lista or modelos(d)
    H = {k: np.full(len(d.r), np.nan) for k in lista}
    params, cuantiles = {k: {} for k in lista}, {k: {} for k in lista}
    for a in np.unique(d.anios[d.anios >= primer_anio]):
        n, este = int(np.argmax(d.anios == a)), d.anios == a
        for k, m in lista.items():
            p = m.ajustar(d, n, h)
            todo = m.predecir(d, p, h)
            H[k][este] = todo[este]
            params[k][int(a)] = p
            z = d.r[ARRANQUE:n] / np.sqrt(todo[ARRANQUE:n])     # errores ya conocidos el 1 de enero
            cuantiles[k][int(a)] = np.quantile(z, [0.01, 0.05])
    if "GJR-GARCH" in H:
        partes = ["EMA ajustada", "GJR-GARCH", "HAR intradía" if "HAR intradía" in H else "HAR"]
        H["Combinación"] = np.exp(np.mean([np.log(H[k]) for k in partes], axis=0))
    return H, params, cuantiles


def montar_datos(activo: str, velas: pd.DataFrame, cierre_1h: pd.Series | None = None) -> tuple[Datos, pd.DatetimeIndex]:
    """Convierte velas diarias (y horarias en BTC) en la entrada de los modelos."""
    r = (100 * np.log(velas.close).diff()).dropna()
    fina = None
    if activo == "NDX":                       # Parkinson: varianza a partir del máximo y el mínimo del día
        fina = (100 * np.log(velas.high / velas.low)) ** 2 / (4 * np.log(2))
    if activo == "BTCEUR":                    # suma de los 24 retornos horarios al cuadrado
        rh = 100 * np.log(cierre_1h).diff()
        # Tras un hueco grande el primer "retorno horario" abarcaría muchos días: no vale
        rh = rh[rh.index.to_series().diff() <= pd.Timedelta(hours=6)]
        fina = (rh ** 2).groupby(rh.index.normalize()).sum()
        r = r[r.index >= pd.Timestamp("2016-04-18", tz="UTC")]
    if fina is not None:                      # donde no haya medida fina, el retorno del día al cuadrado
        fina = fina.reindex(r.index).fillna(r ** 2).to_numpy()
    ventanas = (1, 7, 30) if activo == "BTCEUR" else (1, 5, 22)
    return Datos(r.to_numpy(), r.index.year.to_numpy(), ventanas, fina), r.index


def cargar_datos(activo: str) -> tuple[Datos, pd.DatetimeIndex, int]:
    """Datos de desarrollo de un activo y primer año de evaluación (fijado en el protocolo)."""
    from src.data import cargar, cargar_horarias
    velas = cargar({"EURUSD": "BCE_EURUSD"}.get(activo, activo))
    d, fechas = montar_datos(activo, velas, cargar_horarias().close if activo == "BTCEUR" else None)
    return d, fechas, {"EURUSD": 2003, "NDX": 1990, "BTCEUR": 2019}[activo]
