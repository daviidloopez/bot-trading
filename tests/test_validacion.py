import numpy as np
import pytest

from src import validacion as v


def test_ejemplo_numerico_del_articulo_dsr():
    """Bailey y López de Prado (2014): Sharpe anual 2,5; N=100; T=1250; varianza 1/2; asimetría -3; curtosis 10."""
    sr0 = v.sharpe_maximo_por_suerte(0.5 / 250, 100)
    d = v.psr(2.5 / np.sqrt(250), sr0, 1250, -3, 10)
    assert d == pytest.approx(0.90, abs=0.005)                    # "only a 90% chance"
    sr0 = v.sharpe_maximo_por_suerte(0.5 / 250, 46)
    assert v.psr(2.5 / np.sqrt(250), sr0, 1250, -3, 10) == pytest.approx(0.9505, abs=0.0005)


def test_maximo_por_suerte_coincide_con_la_simulacion():
    sim = np.random.default_rng(0).normal(0, 1, (20000, 50)).max(1).mean()
    assert v.sharpe_maximo_por_suerte(1.0, 50) == pytest.approx(sim, rel=0.02)


def test_pruebas_efectivas():
    x = np.random.default_rng(0).normal(size=(5000, 1))
    assert v.pruebas_efectivas(np.random.default_rng(1).normal(size=(5000, 10))) == pytest.approx(10, rel=0.03)
    assert v.pruebas_efectivas(np.hstack([x, x * 2, x * 3])) == pytest.approx(1, rel=0.01)


def test_desplazamientos_fft_igual_que_a_mano():
    rng = np.random.default_rng(0)
    pos, x = rng.choice([-1.0, 0, 1], 200), rng.normal(size=200)
    s = v._sharpes_desplazados(pos, x)
    for k in (0, 1, 57):
        assert s[k] == pytest.approx(v.sharpe_vela(np.roll(pos, k) * x), rel=1e-9)


def test_momento_distingue_informacion_de_ruido():
    rng = np.random.default_rng(2)
    x = rng.normal(size=3000)
    ruido = rng.choice([-1.0, 1], 3000)
    informada = np.where(rng.random(3000) < 0.56, np.sign(x), -np.sign(x))
    p, pf = v.test_momento(np.column_stack([ruido, informada]), x)
    assert p[0] > 0.01 and p[1] < 0.001 and pf[1] < 0.01
    assert (pf >= p - 1e-12).all()


def test_estar_siempre_comprado_no_es_acertar_el_momento():
    x = np.random.default_rng(3).normal(0.1, 1, 2000)      # mercado que sube mucho
    p, _ = v.test_momento(np.ones(2000), x)
    assert p[0] > 0.05


def test_pbo():
    rng = np.random.default_rng(4)
    ruido = np.mean([v.pbo(rng.normal(size=(1600, 20)), S=10)[0] for _ in range(30)])
    assert ruido == pytest.approx(0.5, abs=0.12)           # sin habilidad: como una moneda
    buena = rng.normal(size=(1600, 20))
    buena[:, 3] += 0.2                                     # una config. de verdad mejor
    assert v.pbo(buena, S=10)[0] < 0.05


def test_bootstrap_bloques():
    idx = v.indices_bootstrap(500, 200, 20, np.random.default_rng(0))
    assert idx.min() >= 0 and idx.max() < 500
    seguidos = (np.diff(idx, axis=0) % 500 == 1).mean()
    assert seguidos == pytest.approx(0.95, abs=0.01)       # 1 - 1/20
    r = np.random.default_rng(1).normal(0.05, 1, 2500)
    ic = v.bootstrap_sharpe(r[:, None], r * 0.5, 252, B=300)[0]
    assert ic[0] < v.sharpe_vela(r) * np.sqrt(252) < ic[1]
    assert abs(ic[2]) < 1e-9 and abs(ic[3]) < 1e-9          # mismo Sharpe: diferencia nula


def test_walk_forward_solo_usa_el_pasado():
    rng = np.random.default_rng(5)
    anios = np.repeat(np.arange(2000, 2010), 100)
    R = rng.normal(size=(1000, 5))
    _, e1 = v.walk_forward(R, anios)
    R2 = R.copy()
    R2[anios >= 2008] = rng.normal(size=(200, 5)) + 5
    _, e2 = v.walk_forward(R2, anios)
    assert (e1[anios <= 2008] == e2[anios <= 2008]).all()
