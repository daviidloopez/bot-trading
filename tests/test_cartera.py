import numpy as np
import pandas as pd
import pytest

from src import cartera as c


@pytest.fixture(scope="module")
def precios():
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("2010-01-01", periods=1500, tz="UTC")
    return pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, [0.005, 0.01, 0.03], (1500, 3)), 0)), index=idx, columns=list("abc"))


def test_sin_apalancamiento_y_riesgo_repartido(precios):
    t = c.tamanos(precios)
    np.testing.assert_allclose(t.sum(axis=1), 1)
    m = t.iloc[300:].mean()
    assert m.a > m.b > m.c                       # el más tranquilo pesa más
    assert m.a / m.c == pytest.approx(6, rel=0.2)


def test_no_mira_el_futuro(precios):
    otros = precios.copy()
    otros.iloc[1000:] *= np.exp(np.cumsum(np.random.default_rng(1).normal(0, 0.05, (500, 3)), 0))
    for f in (c.senal, c.tamanos, lambda p: c.solo_fin_de_mes(c.senal(p) * c.tamanos(p))):
        np.testing.assert_allclose(f(precios).iloc[:1000], f(otros).iloc[:1000])


def test_solo_cambia_a_fin_de_mes(precios):
    w = c.solo_fin_de_mes(c.senal(precios) * c.tamanos(precios))
    cambia = w.diff().abs().sum(axis=1) > 0
    dias = w.index[cambia]
    siguiente = [w.index[w.index.get_loc(d) + 1] for d in dias]
    assert all(d.month != s.month for d, s in zip(dias, siguiente))


def test_simulacion_igual_que_un_bucle(precios):
    w = c.solo_fin_de_mes(c.senal(precios) * c.tamanos(precios))
    x = precios.pct_change().fillna(0)
    df = c.simular(w, x, 0.001, 0.02)
    W, X, previo, salida = w.to_numpy(), x.to_numpy(), np.zeros(3), []
    for t in range(len(W)):
        hoy = W[t - 1] if t else np.zeros(3)
        dias = (w.index[t] - w.index[t - 1]).days if t else 0
        salida.append(hoy @ X[t] - 0.001 * np.abs(hoy - previo).sum() - 0.02 * np.clip(-hoy, 0, None).sum() * dias / 365)
        previo = hoy
    np.testing.assert_allclose(df.neto, salida, atol=1e-14)


def test_momento_detecta_lo_que_hay_y_lo_que_no():
    rng = np.random.default_rng(2)
    X = rng.normal(size=(1500, 5))
    ruido = np.sign(rng.normal(size=(1500, 5)))
    buena = np.where(rng.random((1500, 5)) < 0.55, np.sign(X), -np.sign(X))
    assert c.test_momento_cartera(ruido, X)[0] > 0.01
    p, nulos = c.test_momento_cartera(buena, X)
    assert p < 0.005
    v = (np.roll(ruido, 50, axis=0) * X).sum(1)
    assert c.test_momento_cartera(ruido, X)[1][30] == pytest.approx(v.mean() / v.std(ddof=1))
