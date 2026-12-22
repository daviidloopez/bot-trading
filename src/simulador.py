"""Mercados sintéticos: generadores de señal conocida para CALIBRAR la batería.

Como inyectar un tono conocido en un analizador de espectro antes de fiarse de él.
"""
import numpy as np
import pandas as pd

from src.backtest_vec import Mercado


def mercado_sintetico(T=5000, vol_anual=0.2, sharpe_deriva=0.0, tendencia=0.0, vida_media=60,
                      rachas_vol=True, semilla=0) -> Mercado:
    """Paseo aleatorio con colas gruesas y, si se pide, una tendencia oculta y persistente.

    tendencia: Sharpe anual que ganaría quien conociera la tendencia oculta (0 = no hay nada).
    """
    rng = np.random.default_rng(semilla)
    ruido = rng.standard_t(5, T) / np.sqrt(5 / 3)
    if rachas_vol:                                  # la volatilidad va por rachas (AR(1) en log)
        h, e = np.zeros(T), rng.normal(0, 0.1, T)
        for t in range(1, T):
            h[t] = 0.98 * h[t - 1] + e[t]
        ruido *= np.exp(h - h.var())
    # Tendencia oculta: +1 / -1 que cambia al azar cada `vida_media` velas de media
    estado = np.where(np.cumsum(rng.random(T) < 1 / vida_media) % 2 == 0, 1.0, -1.0)
    s = vol_anual / np.sqrt(252)
    r = s * (ruido + sharpe_deriva / np.sqrt(252) + tendencia / np.sqrt(252) * estado)
    idx = pd.bdate_range("2000-01-03", periods=T, tz="UTC")
    r = pd.Series(np.maximum(r, -0.5), index=idx)
    cero = pd.Series(0.0, index=idx)
    dias = idx.to_series().diff().dt.days.fillna(0)
    return Mercado("SINTETICO", 100 * (1 + r).cumprod(), r, cero, dias, 252, 0.0, 0.0, 0.0)
