"""Pruebas de la cartera por eventos: iguala a los otros simuladores y respeta las reglas del dinero."""
import numpy as np
import pandas as pd
import pytest

from src.backtest_vec import Mercado
from src.engine import Analista, AnalistaDeTabla, JefeDeRiesgos, simular
from src.engine.cartera import JefeDeCartera, Monedero, simular_cartera
from src.simulador import mercado_sintetico
from src.strategies.cruce_medias import cruce_medias

HOY = pd.Timestamp("2024-01-02", tz="UTC")


def mercado_y_velas(semilla, T=600, coste=0.0, salto=0.004):
    m, rng = mercado_sintetico(T=T, semilla=semilla), np.random.default_rng(semilla)
    m.coste = coste
    v = pd.DataFrame({"close": m.cierre})
    v["open"] = m.cierre.shift().fillna(m.cierre.iloc[0]) * (1 + rng.normal(0, salto, T))
    v["high"], v["low"] = v.max(axis=1) * 1.002, v.min(axis=1) * 0.998
    return m, v


def opiniones(m, semilla, valores=(-1, 0, 1)):
    return pd.Series(np.random.default_rng(semilla).choice(valores, len(m.cierre)).astype(float), index=m.cierre.index)


# ------------------------------------------------------------ comparación con los otros simuladores
def test_con_un_solo_mercado_es_el_simulador_de_siempre():
    m, v = mercado_y_velas(3, coste=0.001)
    m.caja = pd.Series(0.0001, index=m.cierre.index)
    m.caja.iloc[0] = 0.0
    m.exceso, m.prestamo, m.recargo = m.exceso - 3e-4, 0.05, 0.01                # financiar la posición también cuesta
    a, desde = AnalistaDeTabla(cruce_medias(m.cierre, 5, 20)), m.cierre.index[60]
    jefe = JefeDeCartera(tope=1)
    jefe.MARGEN = np.inf                                                         # el de un solo mercado no recorta los cortos
    uno, varios = simular(m, a, JefeDeRiesgos(), v, desde=desde), simular_cartera({"X": (m, a, v)}, jefe, m.caja, desde=desde)
    np.testing.assert_allclose(varios.diario.capital, uno.diario.capital, rtol=1e-10)
    np.testing.assert_allclose(varios.diario.costes, uno.diario.costes, atol=1e-12)
    assert len(varios.operaciones) == len(uno.operaciones)


def test_igual_que_la_cuenta_directa_con_tres_mercados(monkeypatch):
    """Sin comisiones, ajustando a diario y abriendo al cierre anterior: suma de partes por retornos."""
    monkeypatch.setattr("src.engine.motor.APERTURAS_COPIADAS", 1.1)
    datos = {n: mercado_y_velas(s, salto=0.0) for n, s in (("A", 1), ("B", 2), ("C", 3))}
    pos = {n: opiniones(m, k) for k, (n, (m, _)) in enumerate(datos.items())}
    r = simular_cartera({n: (m, AnalistaDeTabla(pos[n]), v) for n, (m, v) in datos.items()}, JefeDeCartera(banda=0, tope=1),
                        caja=pd.Series(0.0, index=datos["A"][0].cierre.index), desde=datos["A"][0].cierre.index[30])
    from src.engine.piezas import medidor_simple
    inversa = pd.DataFrame({n: [1 / medidor_simple(m.cierre.iloc[:t + 1]) for t in range(600)] for n, (m, _) in datos.items()}, index=pos["A"].index)
    w = inversa.div(inversa.sum(axis=1), axis=0) * pd.DataFrame(pos)
    esperado = (w.shift(1) * pd.DataFrame({n: m.exceso for n, (m, _) in datos.items()})).sum(axis=1).iloc[30:]
    np.testing.assert_allclose(r.diario.total, esperado, atol=1e-12)


# ------------------------------------------------------------ las reglas del dinero
def test_sin_senal_el_dinero_se_guarda():
    """Si un analista dice fuera, los demás reciben lo mismo que antes."""
    jefe = JefeDeCartera(tope=1, medidor=lambda h: h)
    jefe.empezar({"NDX": 252, "BTC": 252, "EUR": 252})
    for n, mueve in (("NDX", 2.0), ("BTC", 4.0), ("EUR", 0.5)):
        jefe.ver(n, mueve)
    partes = jefe.partes()
    assert sum(partes.values()) == pytest.approx(1) and partes["NDX"] == pytest.approx(2 * partes["BTC"])
    con_todos = jefe.decidir("NDX", 1.0, 0.0)[0]
    jefe.decidir("EUR", 0.0, 0.0)
    assert jefe.decidir("NDX", 1.0, 0.0)[0] == con_todos == partes["NDX"]


def test_nunca_se_gasta_mas_de_lo_que_hay():
    datos = {n: mercado_y_velas(s, coste=0.005) for n, s in (("A", 1), ("B", 2), ("C", 3))}
    r = simular_cartera({n: (m, AnalistaDeTabla(opiniones(m, k, (0, 1, 1))), v) for k, (n, (m, v)) in enumerate(datos.items())},
                        JefeDeCartera(banda=0.5, tope=1), caja=pd.Series(0.0, index=datos["A"][0].cierre.index))
    assert r.diario.guardado.min() >= -1e-9 and r.diario.pos.max() > 0.95
    assert r.diario.capital.iloc[-1] == pytest.approx(1000 * (1 + r.diario.total).prod())


def test_ningun_mercado_pasa_del_tope():
    """Con el mercado tranquilo en el 40 %, lo que le sobra se guarda: los demás no reciben más."""
    partes = {}
    for tope in (1, 0.4):
        jefe = JefeDeCartera(tope=tope, medidor=lambda h: h)
        jefe.empezar({"NDX": 252, "BTC": 252, "EUR": 252})
        for n, mueve in (("NDX", 2.0), ("BTC", 4.0), ("EUR", 0.5)):
            jefe.ver(n, mueve)
        partes[tope] = jefe.partes()
    assert partes[1]["EUR"] > 0.7 and partes[0.4]["EUR"] == 0.4
    assert all(partes[0.4][n] == partes[1][n] for n in ("NDX", "BTC")) and sum(partes[0.4].values()) < 1
    jefe.decidir("EUR", -1.0, 0.0)
    assert jefe.decidir("EUR", 1.0, -0.4) == (0.4, "señal")
    with pytest.raises(ValueError):
        JefeDeCartera(tope=0)


def test_a_partes_iguales_no_mira_el_riesgo():
    jefe = JefeDeCartera(por_riesgo=False, medidor=lambda h: h)
    jefe.empezar({"NDX": 252, "BTC": 365, "NUEVO": 252})
    jefe.ver("NDX", 1.0), jefe.ver("BTC", 4.0), jefe.ver("NUEVO", np.inf)        # el nuevo aún no tiene historia
    assert jefe.partes() == {"NDX": 0.4, "BTC": 0.4, "NUEVO": 0.0}
    jefe.ver("NUEVO", 9.0)
    assert jefe.partes() == pytest.approx(dict.fromkeys(("NDX", "BTC", "NUEVO"), 1 / 3))


def test_un_mercado_no_cuenta_hasta_su_entrada():
    datos = {n: mercado_y_velas(s) for n, s in (("A", 1), ("B", 2))}
    fechas = datos["A"][0].cierre.index
    siempre = AnalistaDeTabla(pd.Series(1.0, index=fechas))
    r = simular_cartera({n: (m, siempre, v) for n, (m, v) in datos.items()}, JefeDeCartera(tope=1), pd.Series(0.0, index=fechas),
                        entrada={"B": fechas[300]})
    antes, despues = r.diario.iloc[30:300], r.diario.iloc[302:]
    assert (antes.B == 0).all() and antes.A.min() > 0.95                         # todo para A mientras está sola
    assert (despues.B > 0.1).all() and (despues.A < 0.9).all()


def test_si_un_corto_sale_mal_se_recorta():
    jefe = JefeDeCartera(tope=1, medidor=lambda h: h)
    jefe.empezar({"A": 252, "B": 252})
    jefe.ver("A", 1.0), jefe.ver("B", 1.0)
    assert jefe.decidir("A", -1.0, 0.0) == (-0.5, "señal")
    assert jefe.decidir("A", -1.0, -0.55, ocupado=1.005) is None                 # dentro del margen
    assert jefe.decidir("A", -1.0, -0.55, ocupado=1.05) == (-0.5, "ajuste")      # más dinero del que hay: se recorta
    jefe.decidir("B", 1.0, 0.0)
    assert jefe.decidir("B", 1.0, 0.48, ocupado=1.05) is None                    # este no se ha pasado: no se toca


def test_monedero_con_tope():
    w = Monedero(1000.0, {"A": 0.01, "B": 0.01})
    w.precios.update(A=10.0, B=20.0)
    w.ejecutar("A", 0.7, "señal", HOY)
    w.ejecutar("B", 0.7, "señal", HOY)                                           # no cabe: compra lo que queda
    assert w.efectivo == pytest.approx(0, abs=1e-9) and w.fraccion("A") + w.fraccion("B") == pytest.approx(1)
    w.ejecutar("A", 0.0, "señal", HOY)
    assert w.unidades["A"] == 0 and w.efectivo > 0


# ------------------------------------------------------------ calendarios y futuro
def test_calendarios_distintos():
    """Un mercado cotiza todos los días y el otro solo entre semana: cada orden espera a la apertura del suyo."""
    dias = pd.date_range("2024-01-01", periods=120, tz="UTC")
    rng = np.random.default_rng(5)

    def mercado(idx, nombre, anio):
        c = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(idx)))), index=idx)
        cero = pd.Series(0.0, index=idx)
        v = pd.DataFrame({"open": c.shift().fillna(100) * 1.001, "high": c * 1.05, "low": c * 0.95, "close": c})
        return Mercado(nombre, c, c.pct_change().fillna(0), cero, idx.to_series().diff().dt.days.fillna(0), anio, 0.0, 0.0, 0.0), v
    (m1, v1), (m2, v2) = mercado(dias, "TODOS", 365), mercado(dias[dias.day_of_week < 5], "SEMANA", 252)
    sabado = dias[(dias.day_of_week == 5) & (dias > dias[40])][0]
    p1 = pd.Series((dias >= sabado).astype(float), index=dias)
    p2 = pd.Series((m2.cierre.index >= sabado - pd.Timedelta(days=1)).astype(float), index=m2.cierre.index)      # señal en viernes
    r = simular_cartera({"TODOS": (m1, AnalistaDeTabla(p1), v1), "SEMANA": (m2, AnalistaDeTabla(p2), v2)}, caja=pd.Series(0.0, index=dias))
    o = r.operaciones
    assert o[o.mercado == "TODOS"].fecha.iloc[0] == sabado + pd.Timedelta(days=1)            # domingo
    assert o[o.mercado == "SEMANA"].fecha.iloc[0] == sabado + pd.Timedelta(days=2)           # lunes
    assert (o[o.mercado == "SEMANA"].fecha.dt.day_of_week < 5).all() and len(r.diario) == 120


def test_el_futuro_no_cambia_el_pasado_de_la_cartera():
    def correr(T):
        entrada = {}
        for n, s in (("A", 1), ("B", 2)):
            m, v = mercado_y_velas(s, coste=0.001)
            for campo in ("cierre", "exceso", "caja", "dias"):
                setattr(m, campo, getattr(m, campo).iloc[:T])
            entrada[n] = (m, Analista(lambda h: cruce_medias(h, 5, 20)), v.iloc[:T])
        return simular_cartera(entrada, caja=pd.Series(0.0, index=entrada["A"][0].cierre.index)).diario
    pd.testing.assert_frame_equal(correr(600).iloc[:350], correr(350))
