"""Batería de validación: ¿es habilidad o es suerte?

Fórmulas contrastadas con los artículos originales:
  - Sharpe probabilístico y deflactado: Bailey y López de Prado (2014), J. Portfolio Management.
  - Probabilidad de sobreajuste (CSCV): Bailey, Borwein, López de Prado y Zhu, "The Probability
    of Backtest Overfitting".
Los Sharpe de estas fórmulas van POR VELA, sin anualizar.
"""
from itertools import combinations

import numpy as np
from scipy.stats import kurtosis, norm, skew

EULER = 0.5772156649


# ------------------------------------------------ 1) error de medida del Sharpe
def sharpe_vela(r) -> float:
    r = np.asarray(r, float)
    s = r.std(ddof=1)
    return r.mean() / s if s > 1e-12 else 0.0


def psr(sr: float, umbral: float, T: int, asimetria: float, curtosis: float) -> float:
    """Probabilidad de que el Sharpe verdadero supere `umbral`. Curtosis cruda (normal = 3)."""
    var = 1 - asimetria * sr + (curtosis - 1) / 4 * sr ** 2
    return float(norm.cdf((sr - umbral) * np.sqrt(T - 1) / np.sqrt(var)))


def sharpe_maximo_por_suerte(varianza: float, N: float) -> float:
    """Mejor Sharpe esperado al probar N estrategias SIN habilidad alguna."""
    if N <= 1:
        return 0.0
    z = (1 - EULER) * norm.ppf(1 - 1 / N) + EULER * norm.ppf(1 - 1 / (N * np.e))
    return float(np.sqrt(varianza) * z)


def pruebas_efectivas(R: np.ndarray) -> float:
    """Nº de pruebas realmente distintas: dos estrategias casi iguales no cuentan como dos.

    Con los autovalores de la matriz de correlación: (suma)² / suma de cuadrados.
    """
    C = np.corrcoef(R, rowvar=False)
    a = np.linalg.eigvalsh(np.nan_to_num(C, nan=0.0))
    return float(a.sum() ** 2 / (a ** 2).sum())


def dsr(r, sharpes_probados, N: float) -> float:
    """Sharpe deflactado: PSR exigiendo superar al mejor de N intentos sin habilidad."""
    r = np.asarray(r, float)
    sr0 = sharpe_maximo_por_suerte(np.var(sharpes_probados, ddof=1), N)
    return psr(sharpe_vela(r), sr0, len(r), skew(r), kurtosis(r, fisher=False))


# ------------------------------------------------ 2) ¿acierta el momento?
def _sharpes_desplazados(pos: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Sharpe (bruto) de pos·x para TODOS los desplazamientos circulares de pos, con FFT.

    Es una correlación cruzada: la misma operación que busca un código en una señal.
    """
    n = len(x)
    cc = lambda a, b: np.fft.irfft(np.conj(np.fft.rfft(a)) * np.fft.rfft(b), n) / n
    media, cuadrado = cc(pos, x), cc(pos ** 2, x ** 2)
    var = np.maximum(cuadrado - media ** 2, 1e-18) * n / (n - 1)
    return media / np.sqrt(var)


def test_momento(P: np.ndarray, x: np.ndarray, margen: int = 20):
    """Test de permutación por desplazamiento circular.

    Se desliza la secuencia de posiciones a lo largo del tiempo: conserva cuánto y cuántas
    veces opera la estrategia, pero destruye la relación con el mercado. Si el resultado real
    no destaca entre los desplazados, la estrategia NO acierta el momento.

    P: matriz (velas × estrategias) de posiciones ya desfasadas; x: exceso del activo.
    Devuelve (p individual, p corregido por haber probado varias: distribución del máximo).
    """
    P = np.asarray(P, float).reshape(len(x), -1)
    S = np.column_stack([_sharpes_desplazados(P[:, k], x) for k in range(P.shape[1])])
    nulos = S[margen:len(x) - margen]
    mu, sd = nulos.mean(0), nulos.std(0, ddof=1)
    sd = np.where(sd > 1e-9, sd, np.inf)
    z_real, z_nulos = (S[0] - mu) / sd, (nulos - mu) / sd
    n = len(nulos)
    p = (1 + (z_nulos >= z_real).sum(0)) / (n + 1)
    maximos = z_nulos.max(1)
    p_familia = np.array([(1 + (maximos >= z).sum()) / (n + 1) for z in z_real])
    return p, p_familia


# ------------------------------------------------ 3) incertidumbre: bootstrap por bloques
def indices_bootstrap(T: int, B: int, bloque: int, rng) -> np.ndarray:
    """Bootstrap estacionario (Politis y Romano): bloques de longitud aleatoria, media `bloque`.

    Se remuestrean bloques y no días sueltos para conservar las rachas de volatilidad.
    """
    nuevo = rng.random((T, B)) < 1 / bloque
    nuevo[0] = True
    inicio = rng.integers(0, T, (T, B))
    filas = np.arange(T)[:, None]
    ultimo = np.maximum.accumulate(np.where(nuevo, filas, 0), axis=0)   # dónde empezó el bloque
    return (np.take_along_axis(inicio, ultimo, 0) + filas - ultimo) % T


def bootstrap_sharpe(R: np.ndarray, ref: np.ndarray, dias_anio: int, B=1000, bloque=20, semilla=0):
    """Intervalos del 95 % del Sharpe anual de cada columna y de su diferencia con `ref`."""
    rng = np.random.default_rng(semilla)
    idx = indices_bootstrap(len(ref), B, bloque, rng)

    def sh(v):
        w = v[idx]
        return w.mean(0) / w.std(0, ddof=1) * np.sqrt(dias_anio)
    base, salida = sh(ref), []
    for k in range(R.shape[1]):
        s = sh(R[:, k])
        salida.append((*np.nanpercentile(s, [2.5, 97.5]), *np.nanpercentile(s - base, [2.5, 97.5]),
                       float(np.nanmean(s - base <= 0))))
    return np.array(salida)


# ------------------------------------------------ 4) ¿elegir el mejor en el pasado sirve de algo?
def pbo(R: np.ndarray, S: int = 16) -> tuple[float, np.ndarray]:
    """Probabilidad de sobreajuste (CSCV).

    Se parte la historia en S bloques. Con cada mitad posible se elige la mejor configuración
    y se mira en qué puesto queda en la otra mitad. PBO = fracción de veces que la "mejor"
    acaba por debajo de la mediana. Lanzar una moneda da 0,5.
    """
    R = np.asarray(R, float)
    T, N = R.shape
    L = T // S
    bloques = R[:L * S].reshape(S, L, N)
    suma, suma2 = bloques.sum(1), (bloques ** 2).sum(1)
    combis = np.array(list(combinations(range(S), S // 2)))
    dentro = np.zeros((len(combis), S))
    np.put_along_axis(dentro, combis, 1.0, axis=1)
    n = L * S // 2

    def sh(peso):
        m = peso @ suma / n
        return m / np.sqrt(np.maximum(peso @ suma2 / n - m ** 2, 1e-18))
    en, fuera = sh(dentro), sh(1 - dentro)
    mejor = en.argmax(1)
    f = np.arange(len(combis))
    rango = (fuera < fuera[f, mejor][:, None]).sum(1) + 1
    w = rango / (N + 1)
    logit = np.log(w / (1 - w))
    return float((logit <= 0).mean()), logit


# ------------------------------------------------ 5) walk-forward
def walk_forward(R: np.ndarray, anios: np.ndarray, minimo_anios: int = 4):
    """Cada año se usa la configuración que mejor fue en TODOS los años anteriores.

    R: (velas × configuraciones). Devuelve (máscara de velas evaluadas, índice elegido por vela).
    """
    eleccion = np.full(len(R), -1)
    for a in np.unique(anios)[minimo_anios:]:
        pasado = anios < a
        s = R[pasado].std(0, ddof=1)
        sr = np.where(s > 1e-12, R[pasado].mean(0) / np.maximum(s, 1e-12), -np.inf)
        eleccion[anios == a] = int(np.argmax(sr))
    return eleccion >= 0, eleccion


# ------------------------------------------------ 6) comparar predictores (ronda 2)
def diebold_mariano(perdida_ref, perdida_mod, retardos: int | None = None) -> tuple[float, float]:
    """¿Es menor la pérdida del modelo que la de la referencia? Devuelve (estadístico, p bilateral).

    La varianza se calcula con Newey-West: los errores de días seguidos se parecen entre sí.
    """
    d = np.asarray(perdida_ref) - np.asarray(perdida_mod)
    T, u = len(d), d - d.mean()
    L = int(4 * (T / 100) ** (2 / 9)) if retardos is None else retardos
    var = u @ u / T + 2 * sum((1 - k / (L + 1)) * (u[k:] @ u[:-k]) / T for k in range(1, L + 1))
    if var <= 1e-18:
        return 0.0, 1.0
    t = d.mean() / np.sqrt(var / T)
    return float(t), float(2 * norm.sf(abs(t)))


def holm(ps) -> np.ndarray:
    """Corrección de Holm: p ajustados por el nº de comparaciones hechas."""
    ps = np.asarray(ps, float)
    orden = np.argsort(ps)
    aj = np.maximum.accumulate(ps[orden] * (len(ps) - np.arange(len(ps))))
    salida = np.empty(len(ps))
    salida[orden] = np.minimum(aj, 1.0)
    return salida


def kupiec(fallos: int, T: int, p: float) -> float:
    """p-valor de "el nº de fallos del VaR es el prometido"."""
    from scipy.special import xlog1py, xlogy
    from scipy.stats import chi2
    f = fallos / T
    lr = 2 * (xlogy(fallos, f) + xlog1py(T - fallos, -f) - xlogy(fallos, p) - xlog1py(T - fallos, -p))
    return float(chi2.sf(max(lr, 0.0), 1))


def christoffersen(fallo) -> float:
    """p-valor de "un fallo hoy no hace más probable un fallo mañana"."""
    from scipy.special import xlogy
    from scipy.stats import chi2
    x = np.asarray(fallo, int)
    n = np.zeros((2, 2))
    np.add.at(n, (x[:-1], x[1:]), 1)
    p01, p11 = n[0, 1] / max(n[0].sum(), 1), n[1, 1] / max(n[1].sum(), 1)
    p = n[:, 1].sum() / n.sum()
    ll = lambda q, si, no: xlogy(si, q) + xlogy(no, 1 - q)
    lr = 2 * (ll(p01, n[0, 1], n[0, 0]) + ll(p11, n[1, 1], n[1, 0]) - ll(p, n[:, 1].sum(), n[:, 0].sum()))
    return float(chi2.sf(max(lr, 0.0), 1))
