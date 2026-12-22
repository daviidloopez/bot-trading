"""La prueba más importante del proyecto: cambiar el FUTURO no puede cambiar el PASADO."""
import numpy as np
import pytest

from src.catalogo import catalogo
from src.simulador import mercado_sintetico


@pytest.mark.parametrize("activo", ["EURUSD", "BTCEUR", "NDX"])
def test_ninguna_estrategia_mira_el_futuro(activo):
    m = mercado_sintetico(T=1600, semilla=3)
    m.nombre = activo
    m.dias_anio = 365 if activo == "BTCEUR" else 252
    antes = catalogo(m)
    corte = 1200
    rng = np.random.default_rng(0)
    m.cierre = m.cierre.copy()
    m.cierre.iloc[corte:] *= np.exp(np.cumsum(rng.normal(0, 0.05, 1600 - corte)))
    despues = catalogo(m)
    for nombre in antes:
        np.testing.assert_allclose(antes[nombre].iloc[:corte], despues[nombre].iloc[:corte],
                                   err_msg=f"{nombre} mira el futuro")
        if "Cambio de mes" not in nombre:      # la del calendario no depende del precio
            assert not np.allclose(antes[nombre].iloc[corte:], despues[nombre].iloc[corte:]), nombre
