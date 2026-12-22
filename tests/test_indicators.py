import numpy as np
import pandas as pd
import pytest
from scipy.signal import lfilter

from src import indicators as ind
from src.simulador import mercado_sintetico


@pytest.fixture(scope="module")
def x():
    return mercado_sintetico(T=1500, semilla=1).cierre


def test_sma_es_un_filtro_fir(x):
    y = lfilter(np.ones(20) / 20, [1], x)
    np.testing.assert_allclose(ind.sma(x, 20).iloc[19:], y[19:], rtol=1e-9)
    np.testing.assert_allclose(ind.sma(x, 20).iloc[19:], x.rolling(20).mean().iloc[19:], rtol=1e-9)


def test_ema_es_un_filtro_iir(x):
    a = 0.1
    y, _ = lfilter([a], [1, -(1 - a)], x, zi=[(1 - a) * x.iloc[0]])
    np.testing.assert_allclose(ind.ema(x, a), y, rtol=1e-9)
    np.testing.assert_allclose(ind.ema(x, a), x.ewm(alpha=a, adjust=False).mean(), rtol=1e-9)


def test_rsi_limites():
    sube = pd.Series(np.arange(1, 60.0))
    assert ind.rsi(sube, 14).iloc[-1] == 100
    assert ind.rsi(sube[::-1].reset_index(drop=True), 14).iloc[-1] == 0


def test_canal_no_incluye_la_vela_actual():
    s = pd.Series([1.0, 2, 3, 10])
    assert ind.maximo_previo(s, 3).iloc[-1] == 3
