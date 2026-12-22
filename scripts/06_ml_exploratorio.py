"""Machine learning exploratorio: regresión logística y LightGBM en walk-forward anual.

    python scripts/06_ml_exploratorio.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import metrics, validacion as val  # noqa: E402
from src.backtest_vec import backtest, cargar_mercado, comprar_y_mantener  # noqa: E402
from src.ml.variables import HORIZONTE, etiqueta, variables  # noqa: E402


def modelos():
    from lightgbm import LGBMClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return {"Logística": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.1)),
            "LightGBM": lambda: LGBMClassifier(n_estimators=150, learning_rate=0.03, num_leaves=8, min_child_samples=100,
                                               subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=0,
                                               n_jobs=1, verbose=-1)}


def estudiar(args):
    activo, solo_largos = args
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import KFold, cross_val_predict
    m = cargar_mercado(activo)
    X, y = variables(m.cierre), etiqueta(m.exceso)
    ok = X.notna().all(axis=1) & y.notna()
    X, y = X[ok], y[ok]
    anios, filas = X.index.year.to_numpy(), []
    prueba = np.unique(anios)[4:]
    for nombre, crear in modelos().items():
        prob = pd.Series(np.nan, index=X.index)
        for a in prueba:
            ini = int(np.argmax(anios == a))
            tr = slice(0, ini - HORIZONTE)             # purga: fuera las etiquetas que pisan el año a predecir
            prob[anios == a] = crear().fit(X.iloc[tr], y.iloc[tr]).predict_proba(X[anios == a])[:, 1]
        f = prob.notna()
        s = np.sign(prob[f] - 0.5)
        if solo_largos:
            s = s.clip(lower=0)
        pos = s.reindex(m.cierre.index).fillna(0.0).rolling(HORIZONTE, min_periods=1).mean()
        d = prob[f].index[0]
        e, b = backtest(m, pos, desde=d), backtest(m, comprar_y_mantener(m), desde=d)
        p, _ = val.test_momento(e.pos.to_numpy(), m.exceso[m.exceso.index >= d].to_numpy())
        # La trampa: mezclar pasado y futuro al azar
        azar = cross_val_predict(crear(), X, y, cv=KFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1]
        filas.append({"activo": f"{activo} [{'SL' if solo_largos else 'LC'}]", "modelo": nombre, "desde": str(d.date()),
                      "acierto": ((prob[f] > 0.5) == y[f]).mean(), "siempre_sube": y[f].mean(),
                      "AUC": roc_auc_score(y[f], prob[f]), "AUC_tramposa": roc_auc_score(y, azar),
                      "sharpe": metrics.sharpe(e.neto, m.dias_anio), "sharpe_byh": metrics.sharpe(b.neto, m.dias_anio),
                      "coste_anual": e.costes.sum() / (len(e) / m.dias_anio), "p_momento": p[0]})
    return filas


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(3) as g:
        t = pd.DataFrame([f for r in g.map(estudiar, [("NDX", True), ("EURUSD", False), ("BTCEUR", True)]) for f in r])
    t.round(5).to_csv(RAIZ / "informes" / "ml.csv", index=False)
    print(t.round(3).to_string(index=False))
