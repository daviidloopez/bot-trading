"""Pruebas del machine learning semanal: respuestas bien colocadas, nada de futuro y cuentas a mano."""
import numpy as np
import pandas as pd
import pytest

from src.ml import semanal as ml
from src.simulador import mercado_sintetico


def mercado(semilla, nombre, T=900):
    m, rng = mercado_sintetico(T=T, semilla=semilla), np.random.default_rng(semilla)
    m.nombre, m.coste = nombre, 0.001
    v = pd.DataFrame({"close": m.cierre})
    v["open"] = m.cierre.shift().fillna(m.cierre.iloc[0]) * (1 + rng.normal(0, 0.003, T))
    v["high"], v["low"] = v.max(axis=1) * 1.002, v.min(axis=1) * 0.998
    return m, v


@pytest.fixture(scope="module")
def datos():
    return ml.juntar([ml.filas_semanales(*mercado(k, f"M{k}")) for k in range(4)])


def test_la_respuesta_empieza_despues_de_decidir():
    """Se decide el viernes, se entra en la apertura del lunes y se sale en la del lunes siguiente."""
    m, v = mercado(1, "A")
    f = ml.filas_semanales(m, v)
    lunes = v.index[v.index.day_of_week == 0]
    fila = f.iloc[60]
    entra = lunes[lunes.tz_localize(None) > fila.semana - pd.Timedelta(days=1)][0]
    sale = entra + pd.Timedelta(days=7)
    assert fila.ret == pytest.approx(v.open[sale] / v.open[entra] - 1) and fila.sale == sale.tz_localize(None)
    viernes = v.index[v.index < entra][-1]
    assert fila.vol == pytest.approx(np.log(v.close).diff().rolling(20).std()[viernes])


def test_el_futuro_no_cambia_lo_que_ve_el_modelo(datos):
    corto = ml.juntar([ml.filas_semanales(m, v.iloc[:700]) for m, v in (mercado(k, f"M{k}") for k in range(4))])
    n = len(corto)
    pd.testing.assert_frame_equal(datos[ml.VARIABLES + ["ret", "habitual"]].iloc[:n], corto[ml.VARIABLES + ["ret", "habitual"]])


def test_solo_estudia_lo_que_ya_se_sabia(datos, monkeypatch):
    """Si se cambian las respuestas que aún no se conocían el 1 de enero, la predicción es la misma."""
    monkeypatch.setattr(ml, "MODELOS", ["Logística"])
    y = (datos.ret > 0).astype(float).to_numpy()
    anio = int(datos.semana.dt.year.max())
    p = ml.predecir_anio(datos, y, anio)
    otra = y.copy()
    futuro = (datos.sale >= pd.Timestamp(f"{anio}-01-01")).to_numpy()
    otra[futuro] = 1 - otra[futuro]
    q = ml.predecir_anio(datos, otra, anio)
    np.testing.assert_allclose(p.Mezcla, q.Mezcla)
    assert len(p) and p.base.iloc[0] == pytest.approx(y[~futuro].mean())


def test_cartera_a_mano():
    d = pd.DataFrame({"semana": pd.to_datetime(["2024-01-05"] * 2 + ["2024-01-12"] * 2), "mercado": ["A", "B"] * 2, "vol": [1.0, 3.0] * 2,
                      "ret": [0.04, -0.02, 0.01, 0.01], "coste": 0.01})
    # Partes: 3/4 y 1/4. Semana 1: compra A, corto en B. Semana 2: se da la vuelta en A
    r = ml.cartera(d, pd.Series([1.0, -1.0, -1.0, -1.0]))
    assert r.iloc[0] == pytest.approx(0.75 * 0.04 + 0.25 * 0.02 - 0.01 * 1.0)
    assert r.iloc[1] == pytest.approx(-0.75 * 0.01 - 0.25 * 0.01 - 0.01 * 1.5)


def test_detecta_lo_que_es_facil_y_no_lo_que_no_hay(datos):
    rng = np.random.default_rng(0)
    facil = pd.DataFrame({"base": 0.5, "Mezcla": 0.5 + np.sign(datos.ret) * rng.uniform(0.05, 0.15, len(datos))}, index=datos.index)
    y = (datos.ret > 0).astype(float).to_numpy()
    assert ml.predice(datos, y, facil)["p"] < 1e-6 and ml.predice(datos, y, facil)["acierto"] == 1
    azar = pd.DataFrame({"base": 0.5, "Mezcla": rng.uniform(0.4, 0.6, len(datos))}, index=datos.index)
    assert ml.predice(datos, y, azar)["p"] > 0.5


def test_los_ultimos_dias_acaban_el_dia_de_decidir():
    m, v = mercado(1, "A")
    f, dias = ml.filas_semanales(m, v), ml.ultimos_dias(m, v)
    fila = f.iloc[80]
    x = dias[fila.semana]
    r = np.log(v.close).diff()
    viernes = v.index[v.index.tz_localize(None) <= fila.semana][-1]
    assert x.shape == (60, 2) and x[-1, 0] == pytest.approx(r[viernes] / fila.vol)
    assert x[0, 0] == pytest.approx(r[v.index[v.index.get_loc(viernes) - 59]] / fila.vol)
    assert x[-5:, 0].sum() / np.sqrt(5) == pytest.approx(fila.ret_semana)         # cuadra con el dato semanal
