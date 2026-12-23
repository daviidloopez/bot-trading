"""Machine learning con muchos mercados: una fila por mercado y semana.

Se decide con el último cierre de la semana, se entra en la primera apertura de la siguiente y se sale una semana después.
Reglas en experimentos/protocolo_ronda7.md.
"""
import numpy as np
import pandas as pd

from src import validacion as val
from src.backtest_vec import Mercado
from src.indicators import rsi, sma

VARIABLES = ["ret_semana", "ret_mes", "ret_trimestre", "ret_anio", "agitacion", "dist_media_200", "rsi", "dist_maximo", "recorrido",
             "conjunto_mes", "conjunto_agitacion", "frente_al_conjunto"]
MODELOS = ["Logística", "Bosque", "LightGBM"]


# ------------------------------------------------------------ los datos
def variables_diarias(v: pd.DataFrame) -> pd.DataFrame:
    """Lo que se sabe al cierre de cada día, medido en movimientos típicos de ese mercado."""
    c, r = v.close, np.log(v.close).diff()
    vol = r.rolling(20).std()
    x = {f"ret_{n}": np.log(c / c.shift(d)) / (vol * np.sqrt(d)) for n, d in (("semana", 5), ("mes", 21), ("trimestre", 63), ("anio", 252))}
    x["agitacion"] = np.log(vol / r.rolling(100).std())
    x["dist_media_200"] = np.log(c / sma(c, 200)) / (vol * np.sqrt(200))
    x["rsi"] = rsi(c, 14) / 100
    x["dist_maximo"] = np.log(c / c.rolling(252).max()) / (vol * np.sqrt(252))
    x["recorrido"] = np.log(np.sqrt((np.log(v.high / v.low) ** 2).rolling(5).mean()).replace(0.0, np.nan) / vol)
    x["vol"] = vol
    return pd.DataFrame(x).replace([np.inf, -np.inf], np.nan)


def filas_semanales(m: Mercado, velas: pd.DataFrame) -> pd.DataFrame:
    """Una fila por semana: variables al último cierre, y rentabilidad entre las dos aperturas de lunes siguientes."""
    v = velas[velas.index.day_of_week < 5] if m.dias_anio == 365 else velas                # Bitcoin, solo de lunes a viernes
    semana = pd.Series(v.index.tz_localize(None).to_period("W-SUN"), index=v.index)
    ultimo, primero = ~semana.duplicated(keep="last"), ~semana.duplicated(keep="first")
    x = variables_diarias(v)[ultimo.to_numpy()]
    abre, dia = v.open[primero.to_numpy()].to_numpy(float), v.index[primero.to_numpy()]
    caja = m.caja.cumsum().reindex(dia).to_numpy(float)
    n = len(x)
    ret, sale = np.full(n, np.nan), np.full(n, np.datetime64("NaT", "ns"))
    ret[:n - 2] = abre[2:] / abre[1:-1] - 1 - (caja[2:] - caja[1:-1])
    sale[:n - 2] = dia[2:].tz_localize(None).to_numpy()
    habitual = pd.Series(np.abs(ret)).shift(2).rolling(156, min_periods=52).median().to_numpy()        # solo semanas ya terminadas
    x = x.assign(mercado=m.nombre, coste=m.coste, ret=ret, sale=pd.to_datetime(sale), habitual=habitual)
    x["semana"] = semana[ultimo.to_numpy()].dt.end_time.dt.normalize().to_numpy()
    return x.reset_index(drop=True)


def juntar(filas: list[pd.DataFrame]) -> pd.DataFrame:
    """Une los mercados y añade lo que hace el conjunto esa misma semana."""
    d = pd.concat(filas, ignore_index=True).dropna(subset=["ret_anio", "agitacion", "dist_media_200", "dist_maximo", "ret"])
    g = d.groupby("semana")
    d["conjunto_mes"], d["conjunto_agitacion"] = g.ret_mes.transform("mean"), g.agitacion.transform("mean")
    d["frente_al_conjunto"] = d.ret_mes - d.conjunto_mes
    d = d.dropna(subset=VARIABLES)
    return d.sort_values(["semana", "mercado"], ignore_index=True)


def ultimos_dias(m: Mercado, velas: pd.DataFrame, dias: int = 60) -> dict[pd.Timestamp, np.ndarray]:
    """Para cada semana, sus últimos días uno a uno: rentabilidad y recorrido, en movimientos típicos. Lo usa la red con memoria."""
    v = velas[velas.index.day_of_week < 5] if m.dias_anio == 365 else velas
    r, rango = np.log(v.close).diff(), np.log(v.high / v.low)
    vol = r.rolling(20).std().to_numpy()
    x = np.column_stack([r.to_numpy(), rango.to_numpy()])
    semana = pd.Series(v.index.tz_localize(None).to_period("W-SUN"), index=v.index)
    ultimo = np.flatnonzero(~semana.duplicated(keep="last").to_numpy())
    return {semana.iloc[t].end_time.normalize(): x[t - dias + 1:t + 1] / vol[t] for t in ultimo if t > dias}


# ------------------------------------------------------------ los modelos
def crear(nombre: str, semilla: int = 0, rapido: bool = False):
    """rapido: bosque calculado con LightGBM, unas 10 veces más rápido y muy parecido (correlación 0,93-0,95). Solo para calibrar."""
    if nombre == "Logística":
        import warnings

        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        warnings.filterwarnings("ignore", message="'C' was deprecated")      # scikit-learn 1.10 lo llama alpha = 1 / C
        return make_pipeline(StandardScaler(), LogisticRegression(C=0.01))
    if nombre == "Bosque" and rapido:
        from lightgbm import LGBMClassifier
        return LGBMClassifier(boosting_type="rf", n_estimators=200, max_depth=5, num_leaves=32, min_child_samples=200, min_child_weight=0,
                              feature_fraction_bynode=4 / 12, bagging_fraction=0.632, bagging_freq=1, random_state=semilla, n_jobs=1, verbose=-1)
    if nombre == "Bosque":
        from sklearn.ensemble import RandomForestClassifier
        return RandomForestClassifier(200, max_depth=5, min_samples_leaf=200, max_features=4, random_state=semilla, n_jobs=1)
    from lightgbm import LGBMClassifier
    return LGBMClassifier(n_estimators=200, learning_rate=0.02, num_leaves=8, min_child_samples=300, subsample=0.7, subsample_freq=1,
                          colsample_bytree=0.6, reg_lambda=5.0, random_state=semilla, n_jobs=1, verbose=-1)


def predecir_anio(d: pd.DataFrame, y: np.ndarray, anio: int, semilla: int = 0, devolver_modelos: bool = False, rapido: bool = False):
    """Entrena con lo que ya se conocía el 1 de enero y predice ese año. Devuelve índice, probabilidades y frecuencia vista."""
    corte = pd.Timestamp(f"{anio}-01-01")
    sabe = ((d.sale < corte) & np.isfinite(y)).to_numpy()
    toca = ((d.semana.dt.year == anio) & (d.semana >= corte) & np.isfinite(y)).to_numpy()
    X = d[VARIABLES].to_numpy(float)
    modelos = {n: crear(n, semilla, rapido).fit(X[sabe], y[sabe]) for n in MODELOS}
    p = pd.DataFrame({n: m.predict_proba(X[toca])[:, 1] for n, m in modelos.items()}, index=d.index[toca])
    p["Mezcla"], p["base"] = p[MODELOS].mean(axis=1), y[sabe].mean()
    return (p, modelos) if devolver_modelos else p


# ------------------------------------------------------------ las notas
def error(p, y) -> np.ndarray:
    """Log-loss de cada fila: castiga mucho estar muy seguro y equivocarse."""
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    return -np.where(np.asarray(y) == 1, np.log(p), np.log(1 - p))


def predice(d: pd.DataFrame, y: np.ndarray, p: pd.DataFrame, modelo: str = "Mezcla") -> dict:
    """¿Tiene menos error que decir siempre la frecuencia vista? p a una cola, sobre medias semanales."""
    s, yy = d.semana[p.index], y[p.index]
    e = pd.DataFrame({"ref": error(p.base, yy), "mod": error(p[modelo], yy)}).groupby(s.to_numpy()).mean()
    t, dos_colas = val.diebold_mariano(e.ref, e["mod"])
    from sklearn.metrics import roc_auc_score
    return {"mejora_error": float((e.ref - e["mod"]).mean()), "t": t, "p": dos_colas / 2 if t > 0 else 1 - dos_colas / 2,
            "acierto": float(((p[modelo] > p.base) == (yy == 1)).mean()), "AUC": float(roc_auc_score(yy, p[modelo]))}


def cartera(d: pd.DataFrame, senal: pd.Series, coste: float = 1.0) -> pd.Series:
    """Rentabilidad neta de cada semana. `senal` es +1 o -1 por fila; el dinero va en proporción inversa a la volatilidad."""
    f = d.loc[senal.index]
    w = senal / f.vol
    w = w / w.abs().groupby(f.semana).transform("sum")
    W = w.set_axis(pd.MultiIndex.from_arrays([f.semana, f.mercado])).unstack().fillna(0.0)
    c = f.groupby("mercado").coste.first().reindex(W.columns)
    bruto = (w * f.ret).groupby(f.semana).sum()
    return bruto - coste * (W.diff().abs().fillna(W.abs()) * c).sum(axis=1)


def p_sharpe_positivo(r: pd.Series, B=4000, bloque=8, semilla=0) -> float:
    x = r.to_numpy(float)
    m = x[val.indices_bootstrap(len(x), B, bloque, np.random.default_rng(semilla))].mean(0)
    return float((m <= 0).mean())


def sharpe(r) -> float:
    return val.sharpe_vela(r) * 52 ** 0.5
