"""Ronda 7: ¿puede un ordenador aprender a acertar la dirección de la semana siguiente?

    python scripts/26_machine_learning.py calibrar azar sencilla retorcida 14     (respuestas inventadas)
    python scripts/26_machine_learning.py              (respuestas reales)

Reglas y criterios en experimentos/protocolo_ronda7.md, escritos antes que este archivo.
"""
import importlib.util
import json
import os
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):       # un hilo por proceso: el reparto lo hace el script
    os.environ.setdefault(v, "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import norm  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import validacion as val  # noqa: E402
from src.ml import semanal as ml  # noqa: E402

_e = importlib.util.spec_from_file_location("ronda5", RAIZ / "scripts" / "21_segundo_analisis.py")
ronda5 = importlib.util.module_from_spec(_e)
_e.loader.exec_module(ronda5)

warnings.filterwarnings("ignore", message="X does not have valid feature names")
ANIOS, TABLA = range(2008, 2025), RAIZ / "data" / "processed" / "ronda7_tabla.parquet"


def preparar():
    d = ml.juntar([ml.filas_semanales(*ronda5.cargar(n)) for n in ronda5.CLASE])
    d.to_parquet(TABLA)
    return d


def respuesta(d: pd.DataFrame, cual: str) -> np.ndarray:
    if cual == "agitada":                                # ¿se moverá más que la mediana de sus 156 semanas anteriores?
        return np.where(d.habitual.notna(), (d.ret.abs() > d.habitual).astype(float), np.nan)
    return (d.ret > 0).astype(float).to_numpy()


def inventar(d: pd.DataFrame, tipo: str, ventaja: float, semilla: int) -> pd.DataFrame:
    """Mismo tamaño de movimiento, signo al azar. Las monedas caen en parte juntas. `ventaja` esconde una regla.

    sencilla: seguir la tendencia de tres meses. retorcida: depende de dos datos a la vez; por separado no dicen nada.
    """
    rng = np.random.default_rng(semilla)
    regla = np.sign(d.ret_mes * d.agitacion if tipo == "retorcida" else d.ret_trimestre)
    comun = d.semana.map(dict(zip(d.semana.unique(), rng.normal(size=d.semana.nunique()))))
    z = np.sqrt(0.3) * comun + np.sqrt(0.7) * rng.normal(size=len(d))
    return d.assign(ret=d.ret.abs() * np.where(z < norm.ppf(0.5 + ventaja * regla), 1.0, -1.0))


def anio_real(args):
    cual, anio = args
    d = pd.read_parquet(TABLA)
    y = respuesta(d, cual)
    p, modelos = ml.predecir_anio(d, y, anio, devolver_modelos=True)
    # ¿Qué datos usa? Se desordena uno cada vez y se mira cuánto empeora la mezcla
    X, rng = d.loc[p.index, ml.VARIABLES].to_numpy(float), np.random.default_rng(anio)
    base, falta = ml.error(p.Mezcla, y[p.index]).mean(), {}
    for k, v in enumerate(ml.VARIABLES):
        Z = X.copy()
        Z[:, k] = rng.permutation(Z[:, k])
        falta[v] = ml.error(np.mean([m.predict_proba(Z)[:, 1] for m in modelos.values()], axis=0), y[p.index]).mean() - base
    return cual, p, pd.Series(falta, name=anio) * len(p)


def universo_inventado(args):
    tipo, ventaja, semilla = args
    d = inventar(pd.read_parquet(TABLA), tipo, ventaja, semilla)
    y = respuesta(d, "sube")
    p = pd.concat([ml.predecir_anio(d, y, a, semilla, rapido=True) for a in ANIOS])
    r = ml.cartera(d, senal_de(p, "Mezcla"))
    return {"tipo": tipo, "ventaja": ventaja, "p_sharpe": ml.p_sharpe_positivo(r, 1000), "sharpe": ml.sharpe(r)} | ml.predice(d, y, p) | {
        f"p {m}": ml.predice(d, y, p, m)["p"] for m in ml.MODELOS}


def senal_de(p: pd.DataFrame, modelo: str) -> pd.Series:
    return pd.Series(np.where(p[modelo] > p.base, 1.0, -1.0), index=p.index)


CASOS = {"azar": ("sencilla", 0.0), "sencilla": ("sencilla", 0.04), "retorcida": ("retorcida", 0.04), "retorcida-fuerte": ("retorcida", 0.08)}


def calibrar(g, cuales, veces=14):
    f = pd.DataFrame(g.map(universo_inventado, [(*CASOS[c], 100 + s) for s in range(veces) for c in cuales]))
    for (tipo, v), t in f.groupby(["tipo", "ventaja"]):
        print(f"\nRegla {tipo}, acertar el {50 + 100 * v:.0f} % ({len(t)} veces)")
        print(f"  H1, predice: la mezcla aprueba {(t.p < 0.05).sum()};", ", ".join(f"{m} {(t[f'p {m}'] < 0.05).sum()}" for m in ml.MODELOS), f"| acierto medio {t.acierto.mean():.1%}")
        print(f"  H2, gana: aprueba {(t.p_sharpe < 0.05).sum()} | Sharpe medio {t.sharpe.mean():.2f}")


def trampa(d: pd.DataFrame) -> dict:
    """La misma pregunta a tres meses, examinada bien y mal."""
    from lightgbm import LGBMClassifier
    from sklearn.model_selection import KFold, cross_val_predict
    d = d.sort_values(["mercado", "semana"], ignore_index=True)
    r = d.groupby("mercado").ret.transform(lambda x: x.rolling(13).sum().shift(-12))
    fin = d.groupby("mercado").sale.shift(-12)
    d, y = d[r.notna()], (r[r.notna()] > 0).astype(int).to_numpy()
    fin, X = fin[r.notna()], d[ml.VARIABLES].to_numpy(float)

    def crear():                                         # un modelo con más capacidad: es el que mejor aprovecha la trampa
        return LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=63, min_child_samples=20, random_state=0, n_jobs=6, verbose=-1)
    mal = cross_val_predict(crear(), X, y, cv=KFold(5, shuffle=True, random_state=0)) == y
    bien, siempre = [], []
    for a in ANIOS:
        corte = pd.Timestamp(f"{a}-01-01")
        sabe, toca = (fin < corte).to_numpy(), (d.semana.dt.year == a).to_numpy()
        bien.append(crear().fit(X[sabe], y[sabe]).predict(X[toca]) == y[toca])
        siempre.append(y[toca] == 1)
    return {"al_azar": float(mal.mean()), "en_orden": float(np.concatenate(bien).mean()), "siempre_sube": float(np.concatenate(siempre).mean())}


def principal(g):
    d = pd.read_parquet(TABLA)
    todo = list(g.map(anio_real, [(c, a) for c in ("sube", "agitada") for a in ANIOS]))
    P = {c: pd.concat([p for cc, p, _ in todo if cc == c]) for c in ("sube", "agitada")}
    usa = {c: (pd.DataFrame([f for cc, _, f in todo if cc == c]).sum() / len(P[c])).sort_values(ascending=False) for c in P}
    p, y, M = P["sube"], respuesta(d, "sube"), "Mezcla"
    f = d.loc[p.index]
    sal = {"filas": len(d), "mercados": int(d.mercado.nunique()), "filas_examen": len(p), "semanas_examen": int(f.semana.nunique()), "sube_de_verdad": float(y[p.index].mean())}
    sal["modelos"] = {}
    R = {}
    for m in (*ml.MODELOS, M):
        R[m] = ml.cartera(d, senal_de(p, m))
        sal["modelos"][m] = ml.predice(d, y, p, m) | {"sharpe": ml.sharpe(R[m]), "sharpe_sin_costes": ml.sharpe(ml.cartera(d, senal_de(p, m), 0.0))}
    R["Regla de 12 meses"] = ml.cartera(d, np.sign(f.ret_anio).replace(0.0, 1.0))
    R["Siempre comprado"] = ml.cartera(d, pd.Series(1.0, index=p.index))
    s = pd.DataFrame(R)
    doble = ml.cartera(d, senal_de(p, M), 2.0)
    x = val.bootstrap_sharpe(s[[M]].to_numpy(), s["Regla de 12 meses"].to_numpy(), 52, B=4000, bloque=8)[0]
    h = {"H1": {"p": sal["modelos"][M]["p"], "mejora_error": sal["modelos"][M]["mejora_error"]},
         "H2": {"p": ml.p_sharpe_positivo(s[M]), "sharpe": ml.sharpe(s[M]), "bajo": x[0], "alto": x[1], "sharpe_costes_dobles": ml.sharpe(doble)},
         "H3": {"p": x[4], "dif": ml.sharpe(s[M]) - ml.sharpe(s["Regla de 12 meses"]), "bajo": x[2], "alto": x[3]}}
    for k, q in zip(h, val.holm([h[k]["p"] for k in h])):
        h[k]["p_holm"], h[k]["aprueba"] = float(q), bool(q < 0.05 and (k != "H2" or h[k]["sharpe_costes_dobles"] > 0))
    sal["hipotesis"], sal["sharpe_reglas"] = h, {k: ml.sharpe(s[k]) for k in ("Regla de 12 meses", "Siempre comprado")}
    ya = respuesta(d, "agitada")
    sal["control_agitacion"] = {m: ml.predice(d, ya, P["agitada"], m) for m in (*ml.MODELOS, M)} | {"frecuencia": float(ya[P["agitada"].index].mean())}
    sal["que_usa"] = {c: u.to_dict() for c, u in usa.items()}
    sal["trampa"] = trampa(d)
    por_anio = pd.DataFrame({"acierto": ((p[M] > p.base) == (y[p.index] == 1)).groupby(f.semana.dt.year).mean(), "neto": s[M].groupby(s.index.year).sum()})
    sal["por_anio"] = por_anio.to_dict("index")
    (RAIZ / "informes" / "machine_learning.json").write_text(json.dumps(sal, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    s.round(7).to_csv(RAIZ / "informes" / "machine_learning_semanal.csv")
    P["sube"].to_parquet(RAIZ / "data" / "processed" / "ronda7_predicciones.parquet")
    print({k: sal[k] for k in ("filas", "mercados", "filas_examen", "semanas_examen", "sube_de_verdad")})
    print(json.dumps(h, ensure_ascii=False, indent=1, default=float))
    print(pd.DataFrame(sal["modelos"]).T.round(4).to_string(), "\n", sal["sharpe_reglas"])
    print("CONTROL, semana agitada:\n", pd.DataFrame({k: v for k, v in sal["control_agitacion"].items() if k != "frecuencia"}).T.round(4).to_string(), sal["control_agitacion"]["frecuencia"])
    print("Qué usa (empeora x 1000):", {c: (1000 * u).round(2).head(4).to_dict() for c, u in usa.items()})
    print("Trampa:", sal["trampa"])
    print(por_anio.round(3).T.to_string())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = preparar()
    print(len(d), "filas,", d.mercado.nunique(), "mercados, de", d.semana.min().date(), "a", d.semana.max().date())
    with ProcessPoolExecutor(min(7, os.cpu_count() - 1)) as g:
        calibrar(g, sys.argv[2:-1] or list(CASOS), int(sys.argv[-1]) if sys.argv[-1].isdigit() else 14) if "calibrar" in sys.argv else principal(g)
