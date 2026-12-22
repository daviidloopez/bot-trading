"""Ronda 3: tendencia en 26 fondos y en 9 divisas (protocolo_ronda3.md).

    python -m src.universo                        (la primera vez, para descargar)
    python scripts/13_tendencia_muchos_mercados.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import kurtosis, norm, skew

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import cartera as c, data, metrics, universo, validacion as val  # noqa: E402

DESDE = pd.Timestamp("2008-06-01", tz="UTC")


def ficha(neto):
    neto = np.asarray(neto)
    s = val.sharpe_vela(neto)
    return {"sharpe": s * 252 ** .5, "prob_mayor_0": val.psr(s, 0.0, len(neto), skew(neto), kurtosis(neto, fisher=False)),
            "vol": neto.std() * 252 ** .5, "exceso_anual": neto.mean() * 252, "max_caida": float(metrics.caidas(pd.Series(neto)).min())}


def fondos():
    p = universo.precios_fondos()
    dias = p.index.to_series().diff().dt.days.fillna(0)
    t = data.cargar("TBILL").close / 100
    caja = t.reindex(p.index.union(t.index)).ffill().reindex(p.index).shift(1).fillna(0) * dias / 365
    x = p.pct_change().fillna(0).sub(caja, axis=0)
    s, tam = c.senal(p), c.tamanos(p)
    S, T = c.solo_fin_de_mes(s), c.solo_fin_de_mes(tam)
    carteras = {"T1 largos y cortos": (S * T, 0.01), "T2 solo largos": (S.clip(lower=0) * T, 0.0), "Referencia (siempre comprado)": (T, 0.0)}
    res = {k: c.simular(w, x, 0.0005, pr, desde=DESDE) for k, (w, pr) in carteras.items()}
    tabla = pd.DataFrame({k: ficha(r.neto) | {"rotacion_anual": r.rotacion.sum() / len(r) * 252, "expos": r.expos.mean()} for k, r in res.items()}).T
    t1, ref = res["T1 largos y cortos"], res["Referencia (siempre comprado)"]
    # R2
    f = p.index >= DESDE
    p_mom, _ = c.test_momento_cartera(S.shift(1).fillna(0).to_numpy()[f], (T.shift(1).fillna(0) * x).to_numpy()[f])
    # R3: regresión de T1 sobre la referencia con errores Newey-West
    alfa = {}
    for k in ("T1 largos y cortos", "T2 solo largos"):
        m = sm.OLS(res[k].neto, sm.add_constant(ref.neto)).fit(cov_type="HAC", cov_kwds={"maxlags": 10})
        alfa[k] = {"alfa_anual": m.params.iloc[0] * 252, "p": m.pvalues.iloc[0], "beta": m.params.iloc[1]}
    # R4
    duro = c.simular(S * T, x, 0.001, 0.02, retardo=2, desde=DESDE)
    s1 = tabla.loc["T1 largos y cortos"]
    criterios = {"R1": bool(s1.prob_mayor_0 > 0.95), "R2": bool(p_mom < 0.05),
                 "R3": bool(alfa["T1 largos y cortos"]["alfa_anual"] > 0 and alfa["T1 largos y cortos"]["p"] < 0.05),
                 "R4": bool(ficha(duro.neto)["sharpe"] > 0)}
    print(f"### 26 fondos, {t1.index[0].date()} a {t1.index[-1].date()} ({len(t1) / 252:.1f} años)")
    print(tabla.round(3).to_string())
    print("p del test de momento:", round(p_mom, 3), "| Sharpe en condiciones duras:", round(ficha(duro.neto)["sharpe"], 2))
    print("alfa:", {k: {a: round(float(b), 4) for a, b in v.items()} for k, v in alfa.items()})
    print("criterios:", criterios, "| APRUEBA:", all(criterios.values()))
    # Informativo: por clase, por mercado y por años
    W = (S * T).shift(1).fillna(0)
    aporte = (W * x)[f]
    clase = {k: aporte[v].sum(axis=1) for k, v in universo.CLASES.items()}
    print("\nT1 antes de costes, por clase (Sharpe):", {k: round(val.sharpe_vela(v) * 252 ** .5, 2) for k, v in clase.items()})
    ind = {k: val.sharpe_vela(aporte[k]) * 252 ** .5 for k in aporte}
    print(f"Por mercado suelto: Sharpe medio {np.mean(list(ind.values())):.2f}, positivos {sum(v > 0 for v in ind.values())} de 26")
    corr = (np.sign(W) * x)[f].corr().to_numpy()
    print("Mercados independientes equivalentes:", round(26 ** 2 / (np.linalg.eigvalsh(corr) ** 2).sum(), 1))
    a = pd.DataFrame({k: (1 + r.neto).groupby(r.index.year).prod() - 1 for k, r in res.items()})
    print("\nPor años (%, por encima de la caja)\n", (a * 100).round(1).T.to_string())
    pd.DataFrame({k: r.neto for k, r in res.items()}).to_parquet(RAIZ / "data" / "processed" / "ronda3_fondos.parquet")
    return {"tabla": tabla.round(5).to_dict("index"), "p_momento": p_mom, "alfa": alfa, "sharpe_duro": ficha(duro.neto)["sharpe"],
            "criterios": criterios, "por_clase": {k: val.sharpe_vela(v) * 252 ** .5 for k, v in clase.items()}, "por_mercado": ind}


def divisas():
    p = universo.precios_divisas()
    x = p.pct_change().fillna(0)
    w = c.solo_fin_de_mes(c.senal(p)) * c.solo_fin_de_mes(c.tamanos(p))
    r = c.simular(w, x, 0.0002, desde=p.index[260])
    a, b = r.neto[r.index < "1991"], r.neto[r.index >= "1991"]
    fa, fb = ficha(a), ficha(b)
    z = (fa["sharpe"] - fb["sharpe"]) / np.sqrt(252 / len(a) + 252 / len(b))
    p_dif = 2 * norm.sf(abs(z))
    ok = fa["prob_mayor_0"] > 0.95 and z > 0 and p_dif < 0.05
    print(f"\n### 9 divisas: {r.index[0].date()} a 1990: Sharpe {fa['sharpe']:.2f} (prob > 0: {fa['prob_mayor_0']:.3f}) | "
          f"1991-2024: Sharpe {fb['sharpe']:.2f} (prob > 0: {fb['prob_mayor_0']:.3f}) | diferencia p = {p_dif:.4f} | SE CONFIRMA: {ok}")
    dec = r.neto.groupby(r.index.year // 10 * 10).apply(lambda v: val.sharpe_vela(v) * 252 ** .5)
    print("Por décadas:", dec.round(2).to_dict())
    r.neto.to_frame().to_parquet(RAIZ / "data" / "processed" / "ronda3_divisas.parquet")
    return {"hasta_1990": fa, "desde_1991": fb, "p_diferencia": p_dif, "confirma": bool(ok), "decadas": {int(k): v for k, v in dec.items()}}


def divisas_con_intereses():
    """Control posterior (no estaba en el protocolo): ¿infla el resultado antiguo no contar los intereses?

    Seis divisas con tipo a 3 meses publicado (OCDE, en FRED). Cada una entra en la cartera
    cuando hay dato de su tipo; se compara la misma cartera contando y sin contar los intereses.
    """
    from concurrent.futures import ThreadPoolExecutor

    from src.certificados import preparar_certificados
    pais = {"CAD": "CA", "AUD": "AU", "NZD": "NZ", "CHF": "CH", "NOK": "NO", "SEK": "SE", "USD": "US"}
    preparar_certificados()

    def tipo(k):
        t = data._con_cache(f"TIPO_{k}", lambda: data._fred(f"IR3TIB01{pais[k]}M156N"), False).close
        t.index = pd.DatetimeIndex(t.index).tz_localize("UTC")
        return t[t.index < data.INICIO_TEST].shift(1)            # dato del mes anterior: ya publicado
    with ThreadPoolExecutor(4) as g:
        tipos = dict(zip(pais, g.map(tipo, pais)))
    p = universo.precios_divisas()[[k for k in pais if k != "USD"]]
    dias = p.index.to_series().diff().dt.days.fillna(0)
    diario = lambda t: t.reindex(p.index.union(t.index)).ffill(limit=70).reindex(p.index).shift(1) / 100 * dias / 365
    dif = pd.DataFrame({k: diario(tipos[k]) - diario(tipos["USD"]) for k in p})
    hay = dif.notna()
    x = p.pct_change().fillna(0)
    w = c.solo_fin_de_mes(c.senal(p)) * c.solo_fin_de_mes(c.tamanos(p)) * hay.shift(-1, fill_value=False)
    ini = hay.sum(axis=1).ge(3).idxmax()
    print(f"\nControl con intereses, desde {ini.date()} (tipos desde: { {k: str(hay[k].idxmax().date()) for k in p} })")
    sal = {}
    for n, e in (("sin intereses", x), ("con intereses", x + dif.fillna(0))):
        r = c.simular(w, e, 0.0002, desde=ini).neto
        sal[n] = {"hasta_1990": ficha(r[r.index < "1991"])["sharpe"], "desde_1991": ficha(r[r.index >= "1991"])["sharpe"]}
        print(f"  {n}: hasta 1990 {sal[n]['hasta_1990']:.2f} | 1991-2024 {sal[n]['desde_1991']:.2f}")
    return sal


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sal = {"fondos": fondos(), "divisas": divisas(), "control_intereses": divisas_con_intereses()}
    (RAIZ / "informes" / "ronda3.json").write_text(json.dumps(sal, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
