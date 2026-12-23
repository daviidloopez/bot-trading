"""Pruebas del panel: que lo que enseña sea lo que hay en los registros."""
import json
import re
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pytest

from src import panel, robot


def velas_inventadas(n=400, x0=100.0):
    i = pd.date_range("2024-01-01", periods=n, tz="UTC")
    c = pd.Series(x0 * np.exp(np.cumsum(np.random.default_rng(0).normal(0, 0.01, n))), index=i)
    return pd.DataFrame({"open": c.shift().fillna(x0), "high": c * 1.02, "low": c * 0.98, "close": c})


@pytest.fixture
def precios():
    return {"NDX": velas_inventadas(x0=20000.0), "EURUSD": velas_inventadas(x0=1.1), "BTCEUR": velas_inventadas(x0=50000.0)}


def leer(ruta):
    """Los datos que van dentro del HTML."""
    linea = re.search(r"^const D = (.*);$", ruta.read_text(encoding="utf-8"), re.M).group(1)
    return json.loads(linea.replace("<\\/", "</"))


def test_panel_de_una_cuenta_sin_empezar(tmp_path, precios):
    d = leer(panel.escribir(tmp_path, precios))
    assert d["directo"]["dias"] == [] and d["directo"]["ops"] == [] and d["repeticion"] is None
    v = d["directo"]["velas"]["NDX"]
    assert len(v) == panel.VELAS_DIRECTO                                         # no enseña el periodo de test entero
    x = precios["NDX"]
    assert v[-1][4] == pytest.approx(x.close.iloc[-1], abs=0.05) and v[-1][6] == pytest.approx(x.close.iloc[-200:].mean(), abs=0.05)


def test_panel_con_movimientos(tmp_path, precios):
    libro = robot.Libro(tmp_path)
    libro.estado = {"precios": {n: 1.0 for n in robot.ACTIVOS}, "pendientes": {"NDX": {"fraccion": 0.3, "motivo": "señal", "decidida": "x"}}}
    op = {"mercado": "EURUSD", "decidida_utc": "2025-01-02T08:00", "ejecutada_utc": "2025-01-02T13:10", "motivo": "señal", "precio": 1.0, "comision": 0.04}
    libro.filas["operaciones"] = [op | {"unidades": -400.0, "euros": -400.0}, op | {"unidades": 400.0, "euros": 400.0, "ejecutada_utc": "2025-01-09T13:10"}]
    libro.filas["cuenta"] = [{"fecha": "2025-01-02", "capital": 999.96}, {"fecha": "2025-01-03", "capital": 1003.2}]
    libro.guardar()
    d = leer(panel.escribir(tmp_path, precios, ["Un aviso con </script> dentro"]))["directo"]
    assert d["capital"] == [999.96, 1003.2] and d["dias"][1] - d["dias"][0] == 1 and d["pendientes"] == {"NDX": 0.3}
    assert [(o["antes"], o["despues"]) for o in d["ops"]] == [(0.0, -0.4), (-0.4, 0.0)]
    assert d["avisos"] == ["Un aviso con </script> dentro"]


def test_si_falta_un_mercado_usa_las_velas_de_ayer(tmp_path, precios):
    with pytest.raises(RuntimeError, match="Faltan precios"):
        panel.escribir(tmp_path / "vacia", {"NDX": precios["NDX"]})
    panel.escribir(tmp_path, precios)
    d = leer(panel.escribir(tmp_path, {"NDX": precios["NDX"].iloc[:-1]}))["directo"]["velas"]
    assert set(d) == set(robot.ACTIVOS) and d["NDX"][-1][0] == d["BTCEUR"][-1][0] - 1


@pytest.mark.parametrize("mercado, zona", [("NDX", "America/New_York"), ("EURUSD", "Europe/Berlin")])
def test_el_horario_que_enseña_es_el_del_robot(mercado, zona):
    x = robot.instante(mercado, pd.Timestamp("2026-12-24", tz="UTC")).astimezone(ZoneInfo(zona))
    assert f'enZona(d, {x.hour}, {x.minute}, "{zona}")' in panel.PLANTILLA.read_text(encoding="utf-8")
