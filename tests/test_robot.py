"""Pruebas del robot diario: que en directo haga lo mismo que el simulador, y que los frenos funcionen."""
import json
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from src import robot
from src.backtest_vec import construir_mercado
from src.engine import AnalistaDeTabla
from src.engine.cartera import JefeDeCartera, simular_cartera
from src.medidor import previsto_al_cerrar
from src.strategies.cruce_medias import cruce_medias

INICIO = pd.Timestamp("2022-01-04", tz="UTC")          # martes: el día antes hay precio nuevo en los tres mercados


@pytest.fixture(scope="module")
def mundo():
    """Tres mercados inventados con sus calendarios: Bitcoin todos los días, los otros entre semana, y un festivo."""
    rng, dias = np.random.default_rng(4), pd.date_range("2020-06-01", "2022-06-30", tz="UTC")
    letras, euribor = pd.Series(4.0, index=dias), pd.Series(3.0, index=dias[::30])
    velas, mercados = {}, {}
    for n, vol, x0 in (("NDX", 0.015, 15000.0), ("EURUSD", 0.005, 1.1), ("BTCEUR", 0.04, 30000.0)):
        idx = dias if n == "BTCEUR" else dias[(dias.day_of_week < 5) & ~((n == "NDX") & (dias == "2022-02-21"))]
        tendencia = 0.0012 * np.sign(np.sin(np.arange(len(idx)) / 45))
        c = pd.Series(x0 * np.exp(np.cumsum(tendencia + rng.normal(0, vol / 2, len(idx)))), index=idx)
        a = c.shift().fillna(x0) * (1 + rng.normal(0, vol / 5, len(idx))) if n != "EURUSD" else c
        velas[n] = pd.DataFrame({"open": a, "high": np.maximum(a, c) * 1.001, "low": np.minimum(a, c) * 0.999, "close": c})
        mercados[n] = construir_mercado(n, c, letras, euribor)
    return velas, mercados, letras, euribor


def dia(mundo, ahora, precio_btc=lambda m: None, retraso=None):
    """Lo que vería el robot en ese momento: solo días terminados. retraso: {mercado: días que tarda de más en llegar}."""
    velas, _, letras, euribor = mundo
    hoy = robot.fecha(ahora)
    v = {n: x[x.index < hoy - timedelta(days=(retraso or {}).get(n, 0))] for n, x in velas.items()}
    fechas = pd.date_range(robot.fecha("2020-06-01"), hoy)
    from src.engine.cartera import interes_euros
    return robot.Dia({n: construir_mercado(n, x.close, letras, euribor) for n, x in v.items()}, v, interes_euros(fechas, euribor), precio_btc, {"NDX": previsto_al_cerrar("NDX", v["NDX"])})


def vivir(mundo, carpeta, dias, hora=0, saltar=(), **kw):
    for k in range(dias):
        ahora = (INICIO + timedelta(days=k, hours=hora)).to_pydatetime()
        if k not in saltar:
            robot.paso(dia(mundo, ahora, **kw), ahora, carpeta)
    return robot.Libro(carpeta)


def test_en_directo_igual_que_el_simulador(mundo, tmp_path):
    """Encendido cada medianoche, sin perder un día, la cuenta coincide con la del simulador al céntimo."""
    libro = vivir(mundo, tmp_path, 170)
    velas, mercados, _, euribor = mundo
    entrada = {}
    for n, m in mercados.items():
        pos = cruce_medias(m.cierre, 50, 200)
        entrada[n] = (m, AnalistaDeTabla(pos if n == "EURUSD" else pos.clip(lower=0)), velas[n])
    d = dia(mundo, INICIO + timedelta(days=200))
    bueno = previsto_al_cerrar("NDX", velas["NDX"]).reindex(mercados["NDX"].cierre.index)
    s = simular_cartera(entrada, JefeDeCartera(medidores={"NDX": bueno}), caja=d.caja, desde=INICIO)
    cuenta = libro.leer("cuenta").set_index("fecha").capital
    esperado = s.diario.capital.iloc[:len(cuenta)]
    assert len(cuenta) == 169 and list(cuenta.index) == [str(x.date()) for x in esperado.index]
    np.testing.assert_allclose(cuenta, esperado, atol=1e-3)
    ops = libro.leer("operaciones")
    assert set(ops.mercado) == set(robot.ACTIVOS) and {"señal", "ajuste"} <= set(ops.motivo)


def test_repetir_el_mismo_dia_no_cambia_nada(mundo, tmp_path):
    vivir(mundo, tmp_path, 30)
    antes = {f.name: f.read_text(encoding="utf-8") for f in tmp_path.glob("*.csv")}
    e = json.loads((tmp_path / "estado.json").read_text(encoding="utf-8"))
    ahora = (INICIO + timedelta(days=29, hours=5)).to_pydatetime()
    robot.paso(dia(mundo, ahora), ahora, tmp_path)
    assert antes == {f.name: f.read_text(encoding="utf-8") for f in tmp_path.glob("*.csv")}
    despues = json.loads((tmp_path / "estado.json").read_text(encoding="utf-8"))
    assert {k: v for k, v in e.items() if k != "ultima"} == {k: v for k, v in despues.items() if k != "ultima"}


def test_nunca_compra_a_un_precio_anterior_a_la_decision(mundo, tmp_path):
    """Encendido a las 17:00 UTC, la apertura de hoy del Nasdaq y el precio del BCE ya han pasado: esperan al día siguiente."""
    libro = vivir(mundo, tmp_path, 60, hora=17, precio_btc=lambda m: ((m + timedelta(hours=1)).replace(minute=0), 30000.0))
    o = libro.leer("operaciones")
    decide, ejecuta = pd.to_datetime(o.decidida_utc), pd.to_datetime(o.ejecutada_utc)
    assert len(o) >= 3 and (ejecuta >= decide).all()
    assert (ejecuta[o.mercado != "BTCEUR"].dt.date > decide[o.mercado != "BTCEUR"].dt.date).all()
    assert (ejecuta - decide)[o.mercado == "BTCEUR"].max() <= pd.Timedelta(hours=1)


def test_dias_apagado(mundo, tmp_path):
    """Si no se enciende, no se decide, pero la cuenta se pone al día sola al volver."""
    libro = vivir(mundo, tmp_path, 60, saltar=range(20, 31))
    decide = pd.to_datetime(libro.leer("decisiones").decidida_utc)
    apagado = [INICIO.tz_localize(None) + timedelta(days=k) for k in (20, 31)]
    assert not ((decide >= apagado[0]) & (decide < apagado[1])).any()
    assert len(libro.leer("cuenta")) == 59


def test_una_vela_que_llega_tarde_no_se_pierde(mundo, tmp_path):
    """El cierre del Nasdaq llega siempre un día después: se procesan todas y con sus precios."""
    libro = vivir(mundo, tmp_path, 60, retraso={"NDX": 1})
    velas = mundo[0]["NDX"]
    o = libro.leer("operaciones").query("mercado == 'NDX'")
    assert len(o) and all(velas.open[pd.Timestamp(x.ejecutada_utc[:10], tz="UTC")] == pytest.approx(x.precio, abs=1e-4) for x in o.itertuples())
    assert libro.estado["vela"]["NDX"] == str(velas.index[velas.index < INICIO + timedelta(days=58)][-1].date())


def test_un_mercado_falla_varios_dias(mundo, tmp_path):
    """El Nasdaq no se puede descargar durante cinco días. Al volver se procesan todas sus velas y la cuenta acaba igual."""
    cuentas = {}
    for caso, falla in (("bien", ()), ("falla", range(30, 35))):
        for k in range(45):
            ahora = (INICIO + timedelta(days=k)).to_pydatetime()
            d = dia(mundo, ahora)
            if k in falla:
                d.mercados.pop("NDX"), d.velas.pop("NDX")
            _, w, avisos = robot.paso(d, ahora, tmp_path / caso)
            assert bool(avisos) == (k in falla)
            if k == 32:
                assert w.unidades["NDX"] > 0                                     # sigue teniendo lo que tenía
        cuentas[caso] = robot.Libro(tmp_path / caso)
    ndx = [c.leer("operaciones").query("mercado == 'NDX'") for c in cuentas.values()]
    assert len(ndx[0]) == len(ndx[1]) and not pd.to_datetime(ndx[0].ejecutada_utc).between("2022-02-02", "2022-02-08").any()       # nada que ejecutar mientras falla
    assert cuentas["falla"].estado["gastos"] == pytest.approx(cuentas["bien"].estado["gastos"], abs=0.002)
    assert cuentas["falla"].leer("cuenta").capital.iloc[-1] == pytest.approx(cuentas["bien"].leer("cuenta").capital.iloc[-1], abs=0.02)


# ------------------------------------------------------------ frenos
def test_freno_automatico(mundo, tmp_path):
    vivir(mundo, tmp_path, 40)
    e = json.loads((tmp_path / "estado.json").read_text(encoding="utf-8"))
    e["maximo"] = 2000.0                                                         # como si la cuenta hubiera caído a la mitad
    (tmp_path / "estado.json").write_text(json.dumps(e), encoding="utf-8")
    for k in range(40, 47):
        ahora = (INICIO + timedelta(days=k)).to_pydatetime()
        libro, w, avisos = robot.paso(dia(mundo, ahora), ahora, tmp_path)
        assert avisos
    assert (tmp_path / "PAUSA").exists() and not any(w.unidades.values()) and w.efectivo == pytest.approx(w.capital)
    assert (libro.leer("operaciones").motivo == "freno").any()


def test_pausa_a_mano(mundo, tmp_path):
    vivir(mundo, tmp_path, 40)
    n = len(robot.Libro(tmp_path).leer("decisiones"))
    (tmp_path / "PAUSA").write_text("Revisando", encoding="utf-8")
    libro = robot.Libro(tmp_path)
    for k in range(40, 45):
        ahora = (INICIO + timedelta(days=k)).to_pydatetime()
        libro, w, avisos = robot.paso(dia(mundo, ahora), ahora, tmp_path)
    assert len(libro.leer("decisiones")) == n and "En pausa" in avisos[0] and len(libro.leer("cuenta")) == 44


def test_datos_sospechosos():
    c = pd.Series(100 * np.exp(np.cumsum(np.random.default_rng(0).normal(0, 0.01, 300))), index=pd.date_range("2022-01-01", periods=300, tz="UTC"))
    ahora = datetime(2022, 10, 28, 9, tzinfo=timezone.utc)
    assert robot.dato_sospechoso(c, ahora) is None
    assert "días" in robot.dato_sospechoso(c, ahora + timedelta(days=8))
    c.iloc[-1] *= 1.5
    assert "veces lo normal" in robot.dato_sospechoso(c, ahora)


def test_horarios():
    invierno, verano = pd.Timestamp("2026-12-24", tz="UTC"), pd.Timestamp("2026-07-01", tz="UTC")
    assert robot.instante("NDX", invierno).hour == 14 and robot.instante("NDX", verano).hour == 13
    assert robot.instante("EURUSD", invierno).hour == 13 and robot.instante("EURUSD", verano).hour == 12


# ------------------------------------------------------------ el medidor bueno, en el Nasdaq
def test_el_medidor_del_robot_es_el_del_medidor_diario(mundo):
    """La tabla coincide con la predicción de cada mañana, y lo que esperaba un día no cambia al llegar los siguientes."""
    from src import medidor, predictores as pr
    velas = mundo[0]["NDX"]
    p = json.loads((medidor.CARPETA / "parametros.json").read_text(encoding="utf-8"))["NDX"]
    tabla = previsto_al_cerrar("NDX", velas)
    for k in (400, 450, len(velas)):
        d, fechas = pr.montar_datos("NDX", velas.iloc[:k])
        assert tabla[fechas[-1]] == pytest.approx(medidor.predecir_siguiente(d, p)[1], rel=1e-12)


def test_reparte_con_el_medidor_bueno_solo_en_el_nasdaq(mundo, tmp_path):
    libro = vivir(mundo, tmp_path, 40)
    velas, (raiz, raiz_btc) = mundo[0], (252 ** 0.5, 365 ** 0.5)
    from src.engine.piezas import medidor_simple
    hasta = {n: robot.fecha(libro.estado["decidido"][n]) for n in robot.ACTIVOS}
    assert libro.estado["mueve"]["NDX"] / raiz == pytest.approx(previsto_al_cerrar("NDX", velas["NDX"])[hasta["NDX"]])
    for n, r in (("EURUSD", raiz), ("BTCEUR", raiz_btc)):
        assert libro.estado["mueve"][n] / r == pytest.approx(medidor_simple(velas[n].close[:hasta[n]]))
    ultima = libro.leer("decisiones").query("mercado == 'NDX'").iloc[-1]
    assert ultima.movimiento_pct == pytest.approx(libro.estado["mueve"]["NDX"] / raiz, abs=1e-4)


@pytest.mark.parametrize("fallo", ["no está", "vacío", "atrasado"])
def test_sin_medidor_no_usa_otro_a_escondidas(mundo, tmp_path, fallo):
    vivir(mundo, tmp_path, 30)
    ahora = (INICIO + timedelta(days=30)).to_pydatetime()
    d = dia(mundo, ahora)
    tabla = d.medidores.pop("NDX")
    if fallo != "no está":
        d.medidores["NDX"] = tabla * np.nan if fallo == "vacío" else tabla.iloc[:-1]
    antes = robot.Libro(tmp_path)
    libro, _, avisos = robot.paso(d, ahora, tmp_path)
    assert len(avisos) == 1 and "Nasdaq 100: hoy no decide (falta su medidor de riesgo)" in avisos[0]
    assert libro.estado["decidido"]["NDX"] == antes.estado["decidido"]["NDX"] and libro.estado["mueve"]["NDX"] == antes.estado["mueve"]["NDX"]
    assert libro.estado["decidido"]["BTCEUR"] > antes.estado["decidido"]["BTCEUR"]


# ------------------------------------------------------------ fallos de red y apagones
def test_apagon_entre_los_registros_y_el_estado(mundo, tmp_path):
    """Se apuntó el día, pero no dio tiempo a guardar por dónde iba: al repetirlo no se duplica nada."""
    vivir(mundo, tmp_path / "a", 60)
    vivir(mundo, tmp_path / "b", 59)
    viejo = (tmp_path / "b" / "estado.json").read_text(encoding="utf-8")
    for _ in range(2):
        ahora = (INICIO + timedelta(days=59)).to_pydatetime()
        robot.paso(dia(mundo, ahora), ahora, tmp_path / "b")
        repetido, viejo2 = viejo, (tmp_path / "b" / "estado.json").read_text(encoding="utf-8")
        (tmp_path / "b" / "estado.json").write_text(repetido, encoding="utf-8")
    (tmp_path / "b" / "estado.json").write_text(viejo2, encoding="utf-8")
    for f in ("cuenta", "decisiones", "operaciones"):
        pd.testing.assert_frame_equal(robot.Libro(tmp_path / "a").leer(f), robot.Libro(tmp_path / "b").leer(f))


def test_tipo_de_interes_con_la_fuente_caida(tmp_path):
    ahora = datetime.now(timezone.utc)
    s = pd.DataFrame({"close": [2.0, 2.1, 2.2]}, index=pd.date_range("2024-01-01", periods=3))

    def caida():
        raise ConnectionError("sin respuesta")
    with pytest.raises(ConnectionError):
        robot.tipo_de_interes("euribor", caida, False, ahora, tmp_path)          # sin copia no se inventa nada
    bien, aviso = robot.tipo_de_interes("euribor", lambda: s, False, ahora, tmp_path)
    copia, aviso2 = robot.tipo_de_interes("euribor", caida, False, ahora, tmp_path)
    assert aviso is None and "hace 0 días" in aviso2
    pd.testing.assert_series_equal(bien, copia, check_names=False, check_freq=False, check_index_type=False)
    with pytest.raises(ConnectionError):
        robot.tipo_de_interes("euribor", caida, False, ahora + timedelta(days=32), tmp_path)


def test_si_se_cae_queda_escrito_y_se_ve(tmp_path, monkeypatch):
    from src import panel
    vistos = []
    monkeypatch.setattr(robot, "CARPETA", tmp_path)
    monkeypatch.setattr(robot, "ejecutar", lambda: 1 / 0)
    monkeypatch.setattr(panel, "escribir", lambda c, p, a: vistos.append((c, a[0])))
    assert robot.ejecutar_avisando() == 2
    assert vistos[0][0] == tmp_path and "no ha podido decidir" in vistos[0][1]
