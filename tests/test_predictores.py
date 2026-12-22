import numpy as np
import pytest

from src import predictores as pr
from src import validacion as v


def simular_gjr(T, omega=0.02, alfa=0.03, gamma=0.08, beta=0.91, semilla=0, gl=6):
    """Mercado cuya varianza verdadera conocemos."""
    rng = np.random.default_rng(semilla)
    e = rng.standard_t(gl, T) / np.sqrt(gl / (gl - 2))
    h, r = np.empty(T), np.empty(T)
    h[0] = omega / (1 - alfa - gamma / 2 - beta)
    for t in range(T):
        if t:
            h[t] = omega + (alfa + gamma * (r[t - 1] < 0)) * r[t - 1] ** 2 + beta * h[t - 1]
        r[t] = np.sqrt(h[t]) * e[t]
    return r, h


def datos(T=252 * 8, semilla=0, fina=False):
    r, h = simular_gjr(T, semilla=semilla)
    f = h * np.random.default_rng(9).chisquare(24, T) / 24 if fina else None
    return pr.Datos(r, 2000 + np.arange(T) // 252, (1, 5, 22), f), h


def test_el_filtro_iir_es_la_recursion_del_garch():
    r, _ = simular_gjr(500)
    h = pr.filtro_garch(r, 0.02, 0.03, 0.08, 0.9)
    lento = [np.mean(r[:pr.ARRANQUE] ** 2)]
    for t in range(1, 500):
        lento.append(0.02 + (0.03 + 0.08 * (r[t - 1] < 0)) * r[t - 1] ** 2 + 0.9 * lento[-1])
    np.testing.assert_allclose(h, lento, rtol=1e-10)


def test_garch_recupera_los_parametros_verdaderos():
    r, _ = simular_gjr(20000, semilla=1, gl=30)
    d = pr.Datos(r, np.zeros(20000), (1, 5, 22))
    omega, alfa, gamma, beta = pr.GARCH(True).ajustar(d, 20000, 1)
    assert [alfa, gamma, beta] == pytest.approx([0.03, 0.08, 0.91], abs=0.02)
    assert omega == pytest.approx(0.02, abs=0.01)


def test_qlike_premia_la_verdad_aunque_la_medida_sea_ruidosa():
    r, h = simular_gjr(50000, semilla=2)
    verdad = pr.qlike(r ** 2, h).mean()
    assert all(verdad < pr.qlike(r ** 2, h * k).mean() for k in (0.8, 0.9, 1.1, 1.25))


@pytest.mark.parametrize("h", [1, 21])
def test_ningun_predictor_mira_el_futuro(h):
    """Cambiar los años 7 y 8 no puede cambiar lo predicho hasta el primer día del año 7."""
    d, _ = datos(fina=True)
    antes, _, _ = pr.predecir_por_anios(d, 2005, h)
    corte = 252 * 6
    d.r, d.fina = d.r.copy(), d.fina.copy()
    d.r[corte:] *= 5
    d.fina[corte:] *= 25
    despues, _, _ = pr.predecir_por_anios(d, 2005, h)
    for k in antes:
        np.testing.assert_allclose(antes[k][:corte + 1], despues[k][:corte + 1], err_msg=k)
        assert not np.allclose(antes[k][corte + 1:], despues[k][corte + 1:]), k


def test_objetivo_a_varios_dias():
    np.testing.assert_allclose(pr.objetivo(np.array([1.0, 2, 3, 4]), 2), [1.5, 2.5, 3.5, np.nan])


def test_garch_a_varios_dias_igual_que_sumando():
    d, _ = datos()
    p = (0.02, 0.03, 0.08, 0.91)
    uno, phi = pr.GARCH(True).predecir(d, p, 1)[700], 0.98
    nivel = 0.02 / (1 - phi)
    a_mano = np.mean([nivel + (uno - nivel) * phi ** k for k in range(21)])
    assert pr.GARCH(True).predecir(d, p, 21)[700] == pytest.approx(a_mano, rel=1e-9)


def test_holm_a_mano():
    np.testing.assert_allclose(v.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])


def test_kupiec_y_christoffersen():
    assert v.kupiec(10, 1000, 0.01) == pytest.approx(1.0)
    assert v.kupiec(25, 1000, 0.01) < 0.001
    assert v.kupiec(0, 1000, 0.01) < 0.001
    rng = np.random.default_rng(0)
    assert v.christoffersen(rng.random(5000) < 0.05) > 0.01
    rachas = np.repeat(rng.random(1000) < 0.05, 5)
    assert v.christoffersen(rachas) < 1e-6


def test_diebold_mariano_falsas_alarmas():
    rng = np.random.default_rng(3)
    p = np.array([v.diebold_mariano(*rng.normal(size=(2, 1000)))[1] for _ in range(1000)])
    assert (p < 0.05).mean() == pytest.approx(0.05, abs=0.025)
