"""Pruebas del simulador por eventos: ejemplos a mano, comparación con el rápido y que no pueda mirar el futuro."""
import numpy as np
import pandas as pd
import pytest

from src import metrics
from src.backtest_vec import backtest
from src.engine import (Analista, AnalistaDeTabla, Broker, Contable, JefeDeRiesgos, Operacion, Orden, SegundoAnalisis, Vela,
                        medidor_simple, simular)
from src.simulador import mercado_sintetico
from src.strategies.cruce_medias import cruce_medias

HOY = pd.Timestamp("2022-01-24", tz="UTC")


def mercado_con_velas(T=600, semilla=3, coste=0.0):
    """Mercado simulado con aperturas, máximos y mínimos coherentes."""
    m, rng = mercado_sintetico(T=T, semilla=semilla), np.random.default_rng(semilla)
    m.coste = coste
    v = pd.DataFrame({"close": m.cierre})
    v["open"] = m.cierre.shift().fillna(m.cierre.iloc[0]) * (1 + rng.normal(0, 0.004, T))
    v["high"] = v[["open", "close"]].max(axis=1) * (1 + abs(rng.normal(0, 0.004, T)))
    v["low"] = v[["open", "close"]].min(axis=1) * (1 - abs(rng.normal(0, 0.004, T)))
    return m, v


def comprado(capital=1000.0, precio=100.0, unidades=10.0):
    c = Contable(capital)
    c.apuntar(Operacion(HOY, "señal", unidades, precio, 0.0))
    return c


# ------------------------------------------------------------ ejemplos a mano
def test_dia_real_con_stop():
    """Nasdaq, 24-01-2022: cae un 4,94 % y cierra en +0,49 %. Con 1.000 € y stop del 2 % quedan 979,71 €."""
    c = comprado()
    salta = Broker(0.0003).vigilar_stop(98.0, Vela(HOY, 98.08, 100.65, 95.06, 100.49), c)
    assert salta and c.unidades == 0 and c.capital(100.49) == pytest.approx(979.71, abs=0.005)


def test_si_abre_por_debajo_del_stop_se_vende_peor():
    c = comprado()
    assert Broker(0.0).vigilar_stop(98.0, Vela(HOY, 95.0, 99.0, 94.0, 98.5), c)
    assert c.capital(98.5) == pytest.approx(950.0)


def test_stop_en_corto():
    c = comprado(unidades=-10.0)
    assert not Broker(0.0).vigilar_stop(102.0, Vela(HOY, 100.0, 101.9, 97.0, 98.0), c)
    assert Broker(0.0).vigilar_stop(102.0, Vela(HOY, 100.0, 103.0, 97.0, 98.0), c)
    assert c.capital(98.0) == pytest.approx(980.0)


@pytest.mark.parametrize("fraccion", [1.0, 0.4, -0.7, 0.0])
@pytest.mark.parametrize("unidades", [0.0, 6.0, -5.0])
def test_la_comision_sale_del_mismo_dinero(fraccion, unidades):
    c = Contable(1000.0)
    if unidades:
        c.apuntar(Operacion(HOY, "señal", unidades, 100.0, 0.0))
    movido = c.unidades
    Broker(0.01).ejecutar(Orden(fraccion, "señal"), 100.0, HOY, c)
    assert c.fraccion(100.0) == pytest.approx(fraccion)                          # queda justo lo pedido
    assert c.capital(100.0) == pytest.approx(1000 - 0.01 * abs(c.unidades - movido) * 100)
    assert c.efectivo >= -1e-9                                                   # nunca pide prestado


def test_precio_medio():
    c = comprado(unidades=2.0)
    for unidades, precio, medio in [(2.0, 110.0, 105.0), (-1.0, 120.0, 105.0), (-5.0, 90.0, 90.0)]:
        c.apuntar(Operacion(HOY, "ajuste", unidades, precio, 0.0))
        assert c.precio_medio == pytest.approx(medio)
    c.apuntar(Operacion(HOY, "señal", 2.0, 95.0, 0.0))
    assert np.isnan(c.precio_medio) and c.unidades == 0


# ------------------------------------------------------------ jefe de riesgos
def test_medidor_simple_igual_que_la_cuenta_a_mano():
    cierre = mercado_sintetico(T=300, semilla=2).cierre
    r2 = (100 * np.log(cierre).diff().dropna().to_numpy()) ** 2
    h = r2[:20].mean()
    for x in r2[20:]:
        h = 0.94 * h + 0.06 * x
    assert medidor_simple(cierre) == pytest.approx(np.sqrt(h))


def test_cantidades_de_la_guia():
    """10 € al día por cada 1.000: Nasdaq ±1,87 % -> 535 €; Bitcoin ±3,90 % -> 256 €; EURUSD ±0,36 % -> tope, 1.000 €."""
    for mueve, euros in [(1.8703, 535), (3.9019, 256), (0.3603, 1000)]:
        orden = JefeDeRiesgos(objetivo=1.0, medidor=lambda h: mueve).decidir(1.0, None, 0.0)
        assert round(1000 * orden.fraccion) == euros


def test_mira_cada_dia_pero_solo_toca_si_cambia_bastante():
    mueve = {"hoy": 2.0}
    jefe = JefeDeRiesgos(objetivo=1.0, banda=0.2, medidor=lambda h: mueve["hoy"])
    assert jefe.decidir(1.0, None, 0.0) == Orden(0.5, "señal")
    mueve["hoy"] = 2.2
    assert jefe.decidir(1.0, None, 0.5) is None                                  # de 0,50 a 0,45: no llega al 20 %
    mueve["hoy"] = 4.0
    assert jefe.decidir(1.0, None, 0.5) == Orden(0.25, "ajuste")
    assert jefe.decidir(0.0, None, 0.25) == Orden(0.0, "señal")                  # si cambia la opinión, siempre


def saltado(tras_stop, sentido=1.0):
    """Jefe de riesgos al que le acaba de saltar el stop a un precio de 98 (o 102 en corto)."""
    jefe = JefeDeRiesgos(stop=0.02, tras_stop=tras_stop)
    jefe.decidir(sentido, None, 0.0)
    jefe.ha_saltado_el_stop(Operacion(HOY, "stop", -10.0 * sentido, 100 - 2 * sentido, 0.0))
    return jefe


def test_tras_un_stop_entrar_al_dia_siguiente():
    assert saltado("entrar").decidir(1.0, None, 0.0) == Orden(1.0, "reentrada")


def test_tras_un_stop_volver_si_recupera():
    jefe = saltado("recupera")
    assert jefe.decidir(1.0, pd.Series([99.0]), 0.0) is None                     # el mismo día no cuenta
    assert jefe.decidir(1.0, pd.Series([97.0]), 0.0) is None                     # sigue por debajo de 98
    assert jefe.decidir(1.0, pd.Series([98.5]), 0.0) == Orden(1.0, "reentrada")
    corto = saltado("recupera", sentido=-1.0)
    assert corto.decidir(-1.0, pd.Series([101.0]), 0.0) is None
    assert corto.decidir(-1.0, pd.Series([103.0]), 0.0) is None                  # en corto es al revés
    assert corto.decidir(-1.0, pd.Series([101.0]), 0.0) == Orden(-1.0, "reentrada")


def analizar(cierres, mueve, sentido=1.0, **kw):
    """Respuestas del segundo análisis, día a día, con un medidor de mentira."""
    a = SegundoAnalisis(medidor=lambda h: mueve[len(h) - 1], **kw)
    a.empezar(sentido)
    return [a.responder(pd.Series(cierres[:k + 1])) for k in range(len(cierres))]


def test_segundo_analisis_exige_las_dos_cosas():
    # Vende y el cierre es 100; baja a 90. Con movimientos del 2 %, hace falta un +4 % desde 90: 93,6
    assert analizar([100, 90, 93, 94], [2.5, 2.5, 2, 2]) == ["esperar"] * 3 + ["entrar"]
    assert analizar([100, 90, 97, 97], [2.5, 2.5, 2.5, 2.5])[-1] == "esperar"    # recuperado, pero no se calma
    assert analizar([100, 90, 91, 91], [2.5, 2.5, 1.5, 1.5])[-1] == "esperar"    # calmado, pero no se recupera
    # En corto, recuperarse es bajar desde el cierre más alto
    assert analizar([100, 110, 107, 105], [2.5, 2.5, 2, 2], sentido=-1.0) == ["esperar"] * 3 + ["entrar"]


def test_segundo_analisis_se_rinde():
    r = analizar([100.0] * 8, [2.0] * 8, paciencia=5)
    assert r == ["esperar"] * 6 + ["fallo"] * 2


def test_segundo_analisis_dentro_del_jefe():
    mueve = {"hoy": 2.5}
    medidor = lambda h: mueve["hoy"]
    jefe = JefeDeRiesgos(stop_movimientos=5, medidor=medidor, tras_stop=SegundoAnalisis(medidor=medidor))
    jefe.decidir(1.0, pd.Series([100.0]), 0.0)
    assert jefe.precio_stop(comprado()) == pytest.approx(87.5)                   # 5 movimientos de 2,5 %
    jefe.ha_saltado_el_stop(Operacion(HOY, "stop", -10.0, 87.5, 0.0))
    assert jefe.decidir(1.0, pd.Series([86.0]), 0.0) is None
    mueve["hoy"] = 2.0
    assert jefe.decidir(1.0, pd.Series([88.0]), 0.0) is None
    assert jefe.decidir(1.0, pd.Series([90.0]), 0.0) == Orden(1.0, "reentrada")
    assert jefe.precio_stop(comprado(precio=90.0)) == pytest.approx(81.0)        # el límite nuevo usa el medidor de hoy


def test_tras_un_stop_espera_a_que_cambie_la_opinion():
    jefe = saltado("esperar")
    assert jefe.decidir(1.0, None, 0.0) is None
    assert jefe.decidir(0.0, None, 0.0) is None
    assert jefe.decidir(1.0, None, 0.0) == Orden(1.0, "señal")


# ------------------------------------------------------------ comparación con el simulador rápido
@pytest.mark.parametrize("opciones", [[0, 1], [-1, 0, 0.5, 1]])
def test_igual_que_el_rapido_sin_comisiones(opciones):
    """Sin comisión y ajustando a diario tienen que coincidir, también con cortos, intereses y recargos."""
    m = mercado_sintetico(T=600, semilla=7)
    rng = np.random.default_rng(1)
    m.prestamo, m.recargo = 0.05, 0.01
    m.caja = pd.Series(0.0001, index=m.cierre.index)
    m.exceso = m.exceso - rng.uniform(0, 2e-4, 600)
    m.exceso.iloc[0] = m.caja.iloc[0] = 0.0                                      # el primer día no hay noche anterior
    pos = pd.Series(rng.choice(opciones, 600).astype(float), index=m.cierre.index)
    lento, rapido = simular(m, AnalistaDeTabla(pos), JefeDeRiesgos(banda=0), ejecucion="cierre").diario, backtest(m, pos)
    for col in ("pos", "costes", "neto", "total"):
        np.testing.assert_allclose(lento[col], rapido[col], atol=1e-12, err_msg=col)


def test_casi_igual_que_el_rapido_con_comisiones():
    m = mercado_sintetico(T=2000, semilla=4)
    m.coste = 0.002
    pos = cruce_medias(m.cierre, 10, 40).clip(lower=0)
    desde = m.cierre.index[100]
    lento, rapido = simular(m, AnalistaDeTabla(pos), ejecucion="cierre", desde=desde).diario, backtest(m, pos, desde=desde)
    assert lento.index.equals(rapido.index)
    np.testing.assert_allclose(lento.total, rapido.total, atol=1e-4)
    assert metrics.sharpe(lento.neto, 252) == pytest.approx(metrics.sharpe(rapido.neto, 252), abs=0.005)


# ------------------------------------------------------------ no se puede mirar el futuro
@pytest.mark.parametrize("tras_stop", ["esperar", "entrar", "recupera", SegundoAnalisis(calma=0.02, recuperacion=0.5)])
def test_el_futuro_no_cambia_el_pasado(tras_stop):
    """Con la mitad de la historia sale lo mismo que en la primera mitad de la simulación entera."""
    m, v = mercado_con_velas(coste=0.001)
    corta = mercado_con_velas(coste=0.001)[0]
    for campo in ("cierre", "exceso", "caja", "dias"):
        setattr(corta, campo, getattr(corta, campo).iloc[:400])
    analista, jefe = Analista(lambda h: cruce_medias(h, 5, 20)), JefeDeRiesgos(objetivo=1.0, stop=0.03, tras_stop=tras_stop)
    entera, mitad = simular(m, analista, jefe, v), simular(corta, analista, jefe, v.iloc[:400])
    pd.testing.assert_frame_equal(entera.diario.iloc[:400], mitad.diario)
    todo = {"señal", "ajuste", "stop"} | (set() if tras_stop == "esperar" else {"reentrada"})
    assert set(entera.operaciones.motivo) == todo                                # la prueba pasa por todo


def test_dia_a_dia_igual_que_la_tabla():
    m, v = mercado_con_velas(coste=0.001)
    tabla = simular(m, AnalistaDeTabla(cruce_medias(m.cierre, 5, 20)), velas=v)
    pd.testing.assert_frame_equal(simular(m, Analista(lambda h: cruce_medias(h, 5, 20)), velas=v).diario, tabla.diario)


def test_una_estrategia_que_espia_no_puede():
    m, v = mercado_con_velas(T=50)
    with pytest.raises(ValueError, match="Opinión no válida"):
        simular(m, Analista(lambda h: np.sign(h.shift(-1) - h)), velas=v)


def test_se_compra_a_la_apertura_siguiente():
    m, v = mercado_con_velas(T=30)
    pos = pd.Series(0.0, index=m.cierre.index)
    pos.iloc[9:] = 1.0
    r = simular(m, AnalistaDeTabla(pos), velas=v)
    assert len(r.operaciones) == 1 and r.operaciones.fecha[0] == m.cierre.index[10]
    assert r.operaciones.precio[0] == v.open.iloc[10]
    assert r.diario.capital.iloc[-1] == pytest.approx(1000 * v.close.iloc[-1] / v.open.iloc[10])


# ------------------------------------------------------------ datos que no sirven
def test_rechaza_aperturas_falsas_o_ausentes():
    m, v = mercado_con_velas(T=60)
    analista = AnalistaDeTabla(pd.Series(1.0, index=m.cierre.index))
    with pytest.raises(ValueError, match="Faltan"):
        simular(m, analista)
    falsas = v.assign(open=v.close.shift().fillna(v.open))
    with pytest.raises(ValueError, match="no son de fiar"):
        simular(m, analista, velas=falsas)
