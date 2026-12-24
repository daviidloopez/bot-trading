"""Ronda 10: ¿el medidor bueno mantiene el riesgo más estable también en otras bolsas?

    python scripts/34_medidor_en_bolsas.py     (después de los scripts 04, 10 y 32)

Reglas y criterios en experimentos/protocolo_ronda10.md, escritos antes que este archivo.
"""
import importlib.util
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import data, predictores as pr  # noqa: E402

_e = importlib.util.spec_from_file_location("ronda9", RAIZ / "scripts" / "32_mejoras_robot.py")
r9 = importlib.util.module_from_spec(_e)
_e.loader.exec_module(r9)

BOLSAS = ["SP500", "RUSSELL2000", "DAX", "FTSE100", "NIKKEI", "HANGSENG"]
REF, BUENO = "EMA 0,94", "Combinación"


def predecir(nombre: str) -> pd.DataFrame:
    """Retorno de cada día y lo que esperaba cada medidor. Mismos datos, años y modelos que la réplica de la ronda 2."""
    c = data.cargar(nombre)
    c = c[c.index >= "1985-01-01"]
    con_rango = (c.high > c.low).groupby(c.index.year).mean()
    primer = int(con_rango[con_rango >= 0.99].index[0])
    c = c[c.index.year >= primer]
    r = (100 * np.log(c.close).diff()).dropna()
    fina = ((100 * np.log(c.high / c.low)) ** 2 / (4 * np.log(2))).reindex(r.index)
    d = pr.Datos(r.to_numpy(), r.index.year.to_numpy(), (1, 5, 22), fina.to_numpy())
    lista = {k: m for k, m in pr.modelos(d).items() if k in (REF, "EMA ajustada", "GJR-GARCH", "HAR intradía")}
    H, _, _ = pr.predecir_por_anios(d, primer + 4, 1, lista)
    t = pd.DataFrame({"r": r.to_numpy(), REF: H[REF], BUENO: H[BUENO]}, index=r.index)
    return t[d.anios >= primer + 4]


def reparto_del_robot() -> dict:
    """Cuánto cambiaría la parte del Nasdaq si solo él usara el medidor bueno (tres mercados, desde 2019)."""
    s = {a: pd.read_parquet(data.LIMPIOS / f"prediccion_{a}.parquet") for a in r9.TRES}
    mueve = {m: pd.DataFrame({a: np.sqrt(x[m if a == "NDX" else REF] * data.DIAS_ANIO[a]) for a, x in s.items()}).dropna() for m in (REF, BUENO)}
    parte = {m: (1 / x).div((1 / x).sum(axis=1), axis=0).clip(upper=0.4).NDX for m, x in mueve.items()}
    dif = (parte[BUENO] - parte[REF]).abs()
    return {"dias": len(dif), "parte_media_sencillo": float(parte[REF].mean()), "parte_media_bueno": float(parte[BUENO].mean()), "cambio_medio": float(dif.mean()), "cambio_maximo": float(dif.max())}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(6) as g:
        t = dict(zip(BOLSAS, g.map(predecir, BOLSAS)))
    E, C = (pd.DataFrame({n: r9.inestabilidad_mensual(x.r, x[m]) for n, x in t.items()}) for m in (REF, BUENO))
    sal = r9.prueba_h1(E, C)
    for n, x in t.items():
        objetivo = float(np.sqrt(x[REF]).median())
        c = {m: r9.coste_anual(np.sqrt(x[m]), objetivo, 0.0003, 252) for m in (REF, BUENO)}
        sal["por_mercado"][n] |= {"desde": str(x.index[0].date()), "dias": len(x), "coste_sencillo": c[REF], "coste_bueno": c[BUENO]}
    pm = sal["por_mercado"].values()
    sal["mejoran"], sal["costes_bien"] = sum(x["bajada"] > 0 for x in pm), all(x["coste_bueno"] - x["coste_sencillo"] < 0.10 for x in pm)
    sal["aprueba"] = bool(sal["p"] < 0.05 and sal["mejoran"] >= 5 and sal["costes_bien"])
    sal["por_epocas"] = {k: r9.prueba_h1(E[f], C[f]) for k, f in (("hasta 2009", E.index < "2010-01"), ("desde 2010", E.index >= "2010-01"))}
    sal["reparto_del_robot"] = reparto_del_robot()
    (RAIZ / "informes" / "ronda10.json").write_text(json.dumps(sal, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    pd.concat(t).to_parquet(data.LIMPIOS / "ronda10_predicciones.parquet")
    print(json.dumps({k: v for k, v in sal.items() if k not in ("por_mercado", "por_epocas")}, ensure_ascii=False, indent=1, default=float))
    print(pd.DataFrame(sal["por_mercado"]).T.to_string())
    print({k: {a: round(v[a], 3) for a in ("bajada_media", "bajo", "alto", "p")} for k, v in sal["por_epocas"].items()})
