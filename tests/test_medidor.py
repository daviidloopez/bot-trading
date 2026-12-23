from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from src import medidor as md
from src import predictores as pr
from tests.test_predictores import simular_gjr

UTC = timezone.utc
P = {"modelos": {"EMA ajustada": [0.96], "GJR-GARCH": [0.02, 0.03, 0.08, 0.91], "HAR": [0.1, 0.2, 0.4, 0.3]},
     "umbral_1": -2.6, "umbral_5": -1.7, "vol_percentiles": [0.8, 1.2, 2.0]}


def datos(n=900):
    r, h = simular_gjr(n)
    return pr.Datos(r, np.full(n, 2020), (1, 5, 22), h * np.random.default_rng(1).chisquare(24, n) / 24)


def test_en_vivo_da_lo_mismo_que_en_el_backtest():
    """La predicción hecha el día t con los datos de ese día debe coincidir con la del cálculo en bloque."""
    d = datos()
    H = [pr.EMA().predecir(d, 0.96, 1), pr.GARCH(True).predecir(d, P["modelos"]["GJR-GARCH"], 1), pr.HAR(True).predecir(d, np.array(P["modelos"]["HAR"]), 1)]
    bloque = np.sqrt(np.exp(np.mean(np.log(H), axis=0)))
    ref = np.sqrt(pr.EMA(0.94).predecir(d, 0.94, 1))
    for t in (400, 555, 899):
        ema, comb = md.predecir_siguiente(pr.Datos(d.r[:t], d.anios[:t], d.ventanas, d.fina[:t]), P)
        assert comb == pytest.approx(bloque[t], rel=1e-9) and ema == pytest.approx(ref[t], rel=1e-9)


@pytest.mark.parametrize("activo,ultimo,ahora,vale", [
    ("NDX", "2026-12-21", (2026, 12, 22, 7, 30), True), ("NDX", "2026-12-21", (2026, 12, 22, 14, 31), False),
    ("NDX", "2026-12-18", (2026, 12, 21, 7, 30), True),            # del viernes al lunes
    ("NDX", "2026-12-18", (2026, 12, 22, 7, 30), False),           # dato atrasado: no cuenta
    ("EURUSD", "2026-12-21", (2026, 12, 22, 13, 1), False), ("BTCEUR", "2026-12-18", (2026, 12, 19, 7, 30), True),
    ("BTCEUR", "2026-12-18", (2026, 12, 19, 12, 1), False)])
def test_solo_cuenta_si_se_hace_a_tiempo(activo, ultimo, ahora, vale):
    assert (datetime(*ahora, tzinfo=UTC) < md.limite(activo, pd.Timestamp(ultimo, tz="UTC"))) == vale


def fila(ultimo="2026-12-21", activo="NDX", comb=1.0, a_tiempo="si"):
    return dict(creado_utc="2026-12-22 07:30", activo=activo, ultimo_dato=ultimo, cierre=100.0, vol_ema=1.1, vol_combinacion=comb,
                aviso_5=-1.7, aviso_1=-2.6, nivel="normal", a_tiempo=a_tiempo)


def test_el_registro_solo_crece(tmp_path):
    assert md.apuntar(fila(), tmp_path)
    antes = (tmp_path / "predicciones.csv").read_bytes()
    assert not md.apuntar(fila(comb=9.0), tmp_path)                # misma sesión: no se toca
    assert (tmp_path / "predicciones.csv").read_bytes() == antes
    assert md.apuntar(fila("2026-12-22"), tmp_path)
    assert (tmp_path / "predicciones.csv").read_bytes().startswith(antes)
    assert len(md.leer_predicciones(tmp_path)) == 2


def test_resultados_usan_la_sesion_siguiente_y_solo_las_que_cuentan(tmp_path):
    for f in (fila("2026-12-18"), fila("2026-12-21", a_tiempo="no"), fila("2026-12-22")):
        md.apuntar(f, tmp_path)
    c = pd.Series([100, 98, 99, 101.0], index=pd.to_datetime(["2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23"], utc=True))
    r = md.resultados(md.leer_predicciones(tmp_path), {"NDX": c})
    assert r.sesion.tolist() == ["2026-12-21", "2026-12-23"]
    np.testing.assert_allclose(r.movimiento, [-2, 100 * (101 / 99 - 1)])
    assert r.fallo_5.tolist() == [True, False]
    md.escribir_hoy(md.leer_predicciones(tmp_path), r, ["prueba"], datetime(2026, 12, 23, tzinfo=UTC), tmp_path)
    assert "| Nasdaq 100 | 2 | 1 | 0,1 |" in (tmp_path / "hoy.md").read_text(encoding="utf-8")


def test_con_pausa_no_hace_nada(tmp_path, monkeypatch):
    monkeypatch.setattr(md, "CARPETA", tmp_path)
    monkeypatch.setattr(md, "datos_al_dia", lambda a: pytest.fail("no debería descargar nada"))
    (tmp_path / "PAUSA").touch()
    assert md.ejecutar() == 0 and not (tmp_path / "predicciones.csv").exists()


def _horas(dia, ultima):
    i = pd.date_range(f"{dia} 09:30", f"{dia} {ultima}", freq="h", tz="America/New_York")
    c = np.linspace(100, 105, len(i))
    return pd.DataFrame({"open": c - 1, "high": c + 2, "low": c - 2, "close": c}, index=i)


def _diario(*dias, vacio=None):
    """Velas diarias como las da Yahoo. vacio: día con el cierre sin publicar."""
    v = pd.DataFrame({"open": 99.0, "high": 101.0, "low": 98.0, "close": 100.0}, index=pd.to_datetime(list(dias)))
    if vacio:
        v.loc[vacio, "close"] = np.nan
    return v


@pytest.mark.parametrize("diario", [_diario("2026-12-17", "2026-12-18", "2026-12-21", "2026-12-22", vacio="2026-12-22"),        # cierre vacío
                                    _diario("2026-12-17", "2026-12-18", "2026-12-21"),                                          # falta la última
                                    _diario("2026-12-17", "2026-12-18", "2026-12-21", "2026-12-23")])                           # falta una de en medio
@pytest.mark.parametrize("ultima,completa", [("15:30", True), ("12:30", False)])                                                # y media sesión
def test_una_sesion_que_falta_se_completa_si_llego_al_final(diario, ultima, completa):
    antes = diario.copy()
    r = md.completar_sesiones(diario, lambda: _horas("2026-12-22", ultima), hoy="2026-12-23")
    if completa:
        assert r.loc["2026-12-22"].tolist() == [99.0, 107.0, 98.0, 105.0]
    else:
        assert "2026-12-22" not in r.index or np.isnan(r.close["2026-12-22"])
    assert (r.close.drop("2026-12-22", errors="ignore") == 100).all() and r.index.is_monotonic_increasing
    pd.testing.assert_frame_equal(diario, antes)                                      # no toca los datos de entrada


def test_si_no_falta_nada_no_se_piden_horas():
    v = _diario("2026-12-18", "2026-12-21", "2026-12-22")
    assert md.completar_sesiones(v, lambda: pytest.fail("no hacía falta"), hoy="2026-12-23") is v


def test_un_festivo_no_se_inventa():
    v = _diario("2026-12-23", "2026-12-24")                                           # el 25 no hay ni velas horarias
    r = md.completar_sesiones(v, lambda: _horas("2026-12-23", "15:30"), hoy="2026-12-28")
    assert len(r) == 2


def test_hecho_hoy(tmp_path):
    ahora = datetime(2026, 12, 22, 9, tzinfo=UTC)
    for a in ("NDX", "EURUSD"):
        md.apuntar(fila(activo=a), tmp_path)
    assert not md.hecho_hoy(md.leer_predicciones(tmp_path), ahora)
    md.apuntar(fila(activo="BTCEUR"), tmp_path)
    assert md.hecho_hoy(md.leer_predicciones(tmp_path), ahora)
    assert not md.hecho_hoy(md.leer_predicciones(tmp_path), datetime(2026, 12, 23, 9, tzinfo=UTC))
