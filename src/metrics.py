"""Métricas. Reciben el resultado de `backtest` y los días de mercado por año."""
import numpy as np
import pandas as pd


def curva(r: pd.Series) -> pd.Series:
    """Capital acumulado partiendo de 1 €."""
    return (1 + r).cumprod()


def sharpe(r, dias_anio: int) -> float:
    """Media / desviación, anualizado con raíz de los días (r = retornos por encima de la caja)."""
    r = np.asarray(r, float)
    s = r.std(ddof=1)
    return float(r.mean() / s * np.sqrt(dias_anio)) if s > 1e-12 else 0.0


def caidas(r: pd.Series) -> pd.Series:
    """Caída en cada momento desde el máximo anterior (contando el capital inicial)."""
    c = curva(r)
    return c / c.cummax().clip(lower=1.0) - 1


def operaciones(pos: pd.Series, neto: pd.Series) -> pd.Series:
    """Resultado de cada operación: un tramo seguido con el mismo signo de posición."""
    s = np.sign(pos)
    tramo = (s != s.shift()).cumsum()
    vivo = s != 0
    return (1 + neto[vivo]).groupby(tramo[vivo]).prod() - 1


def resumen(df: pd.DataFrame, dias_anio: int) -> dict:
    anios = len(df) / dias_anio
    exceso, total = df["neto"], df["total"]
    ops = operaciones(df.pos, df.neto)
    c = caidas(total)
    cagr = float(curva(total).iloc[-1] ** (1 / anios) - 1)
    baja = np.sqrt((exceso.clip(upper=0) ** 2).mean()) * np.sqrt(dias_anio)
    # Racha bajo el agua: velas seguidas por debajo del máximo
    bajo = c < 0
    racha = bajo.groupby((~bajo).cumsum()).sum().max()
    ganado, perdido = ops[ops > 0].sum(), -ops[ops < 0].sum()
    return {
        "CAGR": cagr, "vol": float(exceso.std() * np.sqrt(dias_anio)),
        "sharpe": sharpe(exceso, dias_anio),
        "sortino": float(exceso.mean() * dias_anio / baja) if baja > 0 else 0.0,
        "max_caida": float(c.min()), "anios_bajo_agua": float(racha / dias_anio),
        "calmar": float(cagr / -c.min()) if c.min() < 0 else np.nan,
        "n_ops": int(len(ops)), "acierto": float((ops > 0).mean()) if len(ops) else np.nan,
        "profit_factor": float(ganado / perdido) if perdido > 0 else np.nan,
        "exposicion": float(df.pos.abs().mean()),
        "rotacion_anual": float(df.pos.diff().abs().sum() / anios),
        "coste_anual": float(df.costes.sum() / anios),
    }
