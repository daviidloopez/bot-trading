import numpy as np
import pandas as pd
import pytest

from src import metrics
from src.backtest_vec import Mercado, backtest, comprar_y_mantener
from src.simulador import mercado_sintetico


def mercado(precios, coste=0.0, prestamo=0.0):
    idx = pd.date_range("2024-01-01", periods=len(precios), tz="UTC")
    c = pd.Series(precios, index=idx, dtype=float)
    cero = pd.Series(0.0, index=idx)
    dias = pd.Series(1.0, index=idx)
    return Mercado("T", c, c.pct_change().fillna(0), cero, dias, 252, coste, prestamo, 0.0)


def test_ejemplo_a_mano_del_resumen():
    """Ejemplo resuelto a mano: posiciones +1, -1, 0 con retornos +2 %, -1 %, +3 %."""
    m = mercado([100, 102, 102 * 0.99, 102 * 0.99 * 1.03])
    pos = pd.Series([1, -1, 0, 0], index=m.cierre.index, dtype=float)
    np.testing.assert_allclose(backtest(m, pos).neto, [0, 0.02, 0.01, 0], atol=1e-12)


def test_costes_a_mano():
    m = mercado([100, 100, 100, 100], coste=0.001)
    pos = pd.Series([1, -1, -1, 0], index=m.cierre.index, dtype=float)
    # entrar cuesta 1 cambio; darse la vuelta de +1 a -1, dos
    np.testing.assert_allclose(backtest(m, pos).costes, [0, 0.001, 0.002, 0], atol=1e-12)


def test_comprar_y_mantener_reproduce_el_precio():
    m = mercado_sintetico(T=800, semilla=5)
    df = backtest(m, comprar_y_mantener(m))
    assert metrics.curva(df.total).iloc[-1] == pytest.approx(m.cierre.iloc[-1] / m.cierre.iloc[0])


def test_igual_que_un_bucle_vela_a_vela():
    """Validación cruzada: el motor vectorizado contra una simulación escrita paso a paso."""
    m = mercado_sintetico(T=600, semilla=7)
    m.coste, m.prestamo, m.recargo = 0.002, 0.05, 0.01
    senal = pd.Series(np.random.default_rng(1).choice([-1, 0, 0.5, 1], 600), index=m.cierre.index)
    capital, actual, historia = 1.0, 0.0, []
    for t in range(600):
        deseada = senal.iloc[t - 1] if t > 0 else 0.0
        g = deseada * m.exceso.iloc[t] - abs(deseada - actual) * m.coste
        g -= (max(-deseada, 0) * m.prestamo + abs(deseada) * m.recargo) * m.dias.iloc[t] / 365
        actual = deseada
        capital *= 1 + g
        historia.append(capital)
    np.testing.assert_allclose(metrics.curva(backtest(m, senal).total), historia, rtol=1e-10)


def test_sin_retardo_esta_prohibido():
    m = mercado([1, 2, 3])
    with pytest.raises(ValueError):
        backtest(m, comprar_y_mantener(m), retardo=0)


def test_apalancamiento_prohibido():
    m = mercado([1, 2, 3])
    with pytest.raises(ValueError):
        backtest(m, comprar_y_mantener(m) * 2)


def test_mirar_el_futuro_da_resultados_milagrosos():
    """Lookahead a propósito: con la señal de MAÑANA, un paseo aleatorio parece una mina de oro."""
    m = mercado_sintetico(T=2500, semilla=11)
    honesta = backtest(m, np.sign(m.exceso))
    tramposa = backtest(m, np.sign(m.exceso).shift(-1).fillna(0.0))
    assert abs(metrics.sharpe(honesta.neto, 252)) < 1.0
    assert metrics.sharpe(tramposa.neto, 252) > 8


def test_senales_aleatorias_no_ganan_nada():
    m = mercado_sintetico(T=2500, semilla=13)
    rng = np.random.default_rng(0)
    s = [metrics.sharpe(backtest(m, pd.Series(rng.choice([-1.0, 1.0], 2500), index=m.cierre.index)).neto, 252)
         for _ in range(300)]
    assert abs(np.mean(s)) < 4 * np.std(s) / np.sqrt(300) + 0.02


def test_metricas_a_mano():
    r = pd.Series([0.1, -0.5, 0.2])
    np.testing.assert_allclose(metrics.caidas(r), [0, -0.5, -0.4])
    assert metrics.caidas(pd.Series([-0.2, 0.1])).min() == pytest.approx(-0.2)   # cuenta el capital inicial
    pos, neto = pd.Series([1, 1, 0, -1, -1.0]), pd.Series([0.1, 0.1, 0, -0.1, 0])
    np.testing.assert_allclose(metrics.operaciones(pos, neto), [0.21, -0.1])
