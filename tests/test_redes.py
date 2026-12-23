"""Pruebas de las redes. Necesitan torch: .venv-kronos\\Scripts\\python -m pytest tests/test_redes.py"""
import numpy as np
import pytest

pytest.importorskip("torch")
from src.ml import redes  # noqa: E402


def inventados(n_semanas=400, por_semana=10, semilla=0):
    rng, n = np.random.default_rng(semilla), n_semanas * por_semana
    semana = np.repeat(np.datetime64("2004-01-04") + 7 * np.arange(n_semanas), por_semana)
    return {"semanales": rng.normal(size=(n, 12)), "dias": rng.normal(size=(n, 60, 2)), "semana": semana, "sale": semana + np.timedelta64(8, "D")}, rng


def test_separar_respeta_el_orden():
    d, _ = inventados()
    sabe = d["sale"] < np.datetime64("2010-01-01")
    estudia, vigila = redes.separar(d["semana"], d["sale"], sabe)
    assert d["sale"][estudia].max() < d["semana"][vigila].min() and not (estudia & vigila).any()
    assert vigila.sum() / sabe.sum() == pytest.approx(0.15, abs=0.01)


def test_no_usa_respuestas_que_aun_no_se_sabian():
    d, rng = inventados()
    y = rng.integers(0, 2, len(d["semana"])).astype(float)
    otra = np.where(d["sale"] >= np.datetime64("2010-01-01"), 1 - y, y)
    a, b = (redes.predecir_bloque(d, z, 2010, redes.Densa, 0) for z in (y, otra))
    np.testing.assert_array_equal(a[1], b[1])
    assert a[2] == b[2] and (d["semana"][a[0]] >= np.datetime64("2010-01-01")).all()


def test_la_densa_aprende_una_regla_retorcida():
    """Sube si dos datos tienen el mismo signo: ninguno por separado dice nada."""
    d, rng = inventados()
    x = d["semanales"]
    y = (rng.random(len(x)) < 0.5 + 0.35 * np.sign(x[:, 0] * x[:, 1])).astype(float)
    filas, p, _ = redes.predecir_bloque(d, y, 2010, redes.Densa, 0)
    assert ((p > 0.5) == (y[filas] == 1)).mean() > 0.65          # el azar da 0,50 y lo máximo posible es 0,85


def test_la_memoria_aprende_de_lo_que_paso_antes():
    """Sube si los últimos 10 días sumaron en positivo."""
    d, rng = inventados()
    y = (rng.random(len(d["dias"])) < 0.5 + 0.4 * np.sign(d["dias"][:, -10:, 0].sum(1))).astype(float)
    filas, p, _ = redes.predecir_bloque(d, y, 2010, redes.Memoria, 0)
    assert ((p > 0.5) == (y[filas] == 1)).mean() > 0.7
