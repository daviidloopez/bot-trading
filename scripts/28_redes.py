"""Ronda 8: ¿consigue algo más una red neuronal? Prepara los datos y pone las notas.

    python scripts/28_redes.py preparar
    .venv-kronos\\Scripts\\python scripts/29_entrenar_redes.py calibrar      y luego sin argumentos
    python scripts/28_redes.py calibrar        (notas con respuestas inventadas)
    python scripts/28_redes.py                 (notas con respuestas reales)

Reglas y criterios en experimentos/protocolo_ronda8.md, escritos antes que este archivo.
"""
import importlib.util
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import validacion as val  # noqa: E402
from src.ml import semanal as ml  # noqa: E402

_e = importlib.util.spec_from_file_location("ronda7", RAIZ / "scripts" / "26_machine_learning.py")
r7 = importlib.util.module_from_spec(_e)
sys.modules["ronda7"] = r7
_e.loader.exec_module(r7)
DATOS, CASOS, VECES, M = RAIZ / "data" / "processed", ("azar", "sencilla", "retorcida"), 7, "Mezcla"


def preparar():
    d = r7.preparar()
    dias = {n: ml.ultimos_dias(*r7.ronda5.cargar(n)) for n in r7.ronda5.CLASE}
    x = np.stack([dias[n][s] for n, s in zip(d.mercado, d.semana)]).astype(np.float32)
    assert np.isfinite(x).all()
    respuestas = {f"real_{c}": r7.respuesta(d, c) for c in ("sube", "agitada")}
    for c in CASOS:
        for k in range(VECES):
            respuestas[f"inv_{c}_{k}"] = (r7.inventar(d, *r7.CASOS[c], 200 + k).ret > 0).astype(float).to_numpy()
    np.savez(DATOS / "ronda8.npz", semanales=d[ml.VARIABLES].to_numpy(np.float32), dias=x, semana=d.semana.to_numpy("datetime64[D]"), sale=d.sale.to_numpy("datetime64[D]"), **respuestas)
    print("filas", len(d), "| días", x.shape)


def leer(nombre: str) -> pd.DataFrame:
    p = pd.read_parquet(DATOS / f"ronda8_{nombre}.parquet")
    p[M] = p[["Densa", "Memoria"]].mean(axis=1)
    return p


def calibrar():
    d = pd.read_parquet(r7.TABLA)
    for c in CASOS:
        f = []
        for k in range(VECES):
            e, p = r7.inventar(d, *r7.CASOS[c], 200 + k), leer(f"inv_{c}_{k}")
            y = (e.ret > 0).astype(float).to_numpy()
            r = ml.cartera(e, r7.senal_de(p, M))
            f.append({n: ml.predice(e, y, p, n)["p"] for n in ("Densa", "Memoria", M)} | {"acierto": ml.predice(e, y, p)["acierto"], "p_sharpe": ml.p_sharpe_positivo(r, 1000)})
        f = pd.DataFrame(f)
        print(f"{c:10} H1 aprueba (de {VECES}): densa {(f.Densa < .05).sum()}, memoria {(f.Memoria < .05).sum()}, mezcla {(f[M] < .05).sum()} | aciertos {f.acierto.mean():.1%} | H2 aprueba {(f.p_sharpe < .05).sum()}")


def clasicos(args):
    """Los modelos de la ronda 7. Con `cada_dos`, reentrenados solo en años pares, como las redes."""
    cual, anio, cada_dos = args
    d = pd.read_parquet(r7.TABLA)
    y = r7.respuesta(d, cual)
    if not cada_dos or anio % 2 == 0:
        return ml.predecir_anio(d, y, anio)
    _, modelos = ml.predecir_anio(d, y, anio - 1, devolver_modelos=True)
    f = d[(d.semana.dt.year == anio) & np.isfinite(y)]
    return pd.DataFrame({M: np.mean([m.predict_proba(f[ml.VARIABLES].to_numpy(float))[:, 1] for m in modelos.values()], axis=0)}, index=f.index)


def misma_escala(d, y, modelos: dict) -> dict:
    """Mejora de cada modelo sobre la MISMA referencia: la frecuencia vista, actualizada cada año."""
    filas = next(iter(modelos.values())).index
    anio, semana = d.semana.dt.year[filas], d.semana[filas].to_numpy()
    vista = pd.Series({a: np.nanmean(y[(d.sale < f"{a}-01-01").to_numpy()]) for a in r7.ANIOS})
    ref, sal = pd.Series(ml.error(anio.map(vista), y[filas])).groupby(semana).mean(), {}
    for n, p in modelos.items():
        e = pd.Series(ml.error(p, y[filas])).groupby(semana).mean()
        sal[n] = {"mejora_error": float((ref - e).mean()), "t": val.diebold_mariano(ref, e)[0]}
    return sal


def principal():
    d = pd.read_parquet(r7.TABLA)
    with ProcessPoolExecutor(min(7, os.cpu_count() - 1)) as g:
        partes = {(c, dos): pd.concat(g.map(clasicos, [(c, a, dos) for a in r7.ANIOS])) for c, dos in (("sube", False), ("agitada", False), ("agitada", True))}
    viejo = partes["agitada", False]
    y, ya, p, pa = r7.respuesta(d, "sube"), r7.respuesta(d, "agitada"), leer("real_sube"), leer("real_agitada")
    assert p.index.equals(pd.read_parquet(DATOS / "ronda7_predicciones.parquet").index) and pa.index.equals(viejo.index)
    R = {n: ml.cartera(d, r7.senal_de(p, n)) for n in ("Densa", "Memoria", M)}
    semana = d.semana[pa.index].to_numpy()
    e = pd.DataFrame({"clasicos": ml.error(viejo[M], ya[pa.index]), "redes": ml.error(pa[M], ya[pa.index]),
                      "juntos": ml.error((viejo[M] + pa[M]) / 2, ya[pa.index]),
                      "clasicos_cada_dos": ml.error(partes["agitada", True][M], ya[pa.index])}).groupby(semana).mean()

    def una_cola(a, b):
        t, dos = val.diebold_mariano(e[a], e[b])
        return {"mejora_error": float((e[a] - e[b]).mean()), "t": t, "p": dos / 2 if t > 0 else 1 - dos / 2}
    doble = ml.sharpe(ml.cartera(d, r7.senal_de(p, M), 2.0))
    x = val.bootstrap_sharpe(R[M].to_numpy()[:, None], np.random.default_rng(0).normal(size=len(R[M])), 52, B=4000, bloque=8)[0]
    h = {"H1": ml.predice(d, y, p), "H2": {"p": ml.p_sharpe_positivo(R[M]), "sharpe": ml.sharpe(R[M]), "bajo": x[0], "alto": x[1], "sharpe_costes_dobles": doble},
         "H3": una_cola("clasicos", "redes")}
    for k, q in zip(h, val.holm([h[k]["p"] for k in h])):
        h[k]["p_holm"], h[k]["aprueba"] = float(q), bool(q < 0.05 and (k != "H2" or doble > 0))
    sal = {"hipotesis": h, "direccion": {n: ml.predice(d, y, p, n) | {"sharpe": ml.sharpe(R[n])} for n in R},
           "agitacion": {n: ml.predice(d, ya, pa, n) for n in ("Densa", "Memoria", M)} | {"Clásicos (ronda 7)": ml.predice(d, ya, viejo, M)},
           "informativo_juntar_todo": una_cola("clasicos", "juntos"), "informativo_clasicos_cada_dos_anios": una_cola("clasicos_cada_dos", "redes"),
           "misma_escala": {c: misma_escala(d, yy, {"Clásicos": partes[c, False][M], "Red densa": q.Densa, "Red con memoria": q.Memoria, "Mezcla de redes": q[M]})
                            for c, yy, q in (("sube", y, p), ("agitada", ya, pa))}}
    (RAIZ / "informes" / "redes.json").write_text(json.dumps(sal, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(json.dumps(h, ensure_ascii=False, indent=1, default=float))
    print(pd.DataFrame(sal["direccion"]).T.round(4).to_string(), "\n", pd.DataFrame(sal["agitacion"]).T.round(4).to_string(), "\n", sal["informativo_juntar_todo"], "\n", sal["informativo_clasicos_cada_dos_anios"], "\n", sal["misma_escala"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"preparar": preparar, "calibrar": calibrar}.get(sys.argv[-1], principal)()
