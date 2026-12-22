"""Las 43 pruebas del protocolo, con parámetros de libro y los cinco criterios.

    python scripts/03_estrategias_de_libro.py

Guarda informes/estrategias.csv (todas las métricas) e imprime un resumen.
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
from src.catalogo import catalogo, inicio_evaluacion  # noqa: E402

BYH = "Comprar y mantener"


def evaluar(activo: str, fuente: str | None = None, desde_minimo=None) -> pd.DataFrame:
    m = cargar_mercado(activo, fuente=fuente)
    d, da = inicio_evaluacion(m), m.dias_anio
    if desde_minimo is not None:
        d = max(d, desde_minimo)
    cat = catalogo(m)
    base = backtest(m, comprar_y_mantener(m), desde=d)
    res = {k: backtest(m, p, desde=d) for k, p in cat.items()}
    R = np.column_stack([r.neto for r in res.values()])
    P = np.column_stack([r.pos for r in res.values()])
    x = m.exceso[m.exceso.index >= d].to_numpy()

    p_ind, p_fam = val.test_momento(P, x)
    sh_vela = [val.sharpe_vela(R[:, k]) for k in range(R.shape[1])]
    n_efec = val.pruebas_efectivas(R)
    ic = val.bootstrap_sharpe(R, base.neto.to_numpy(), da)
    partes = np.array_split(np.arange(len(x)), 4)
    s_base = metrics.sharpe(base.neto, da)

    filas = [{"activo": activo, "estrategia": BYH, **metrics.resumen(base, da)}]
    for k, (nombre, r) in enumerate(res.items()):
        duro = backtest(m, cat[nombre], coste=2 * m.coste, retardo=2, desde=d)
        s, s_duro = metrics.sharpe(r.neto, da), metrics.sharpe(duro.neto, da)
        mejores = sum(metrics.sharpe(R[i, k], da) > metrics.sharpe(base.neto.to_numpy()[i], da) for i in partes)
        dsr = val.dsr(R[:, k], sh_vela, len(cat))
        suelo = 0.0 if activo == "EURUSD" else -np.inf
        c = [s > max(s_base, suelo), p_fam[k] < 0.05, dsr > 0.95, s_duro > max(s_base, suelo), mejores >= 3]
        filas.append({"activo": activo, "estrategia": nombre, **metrics.resumen(r, da),
                      "sharpe_ic_bajo": ic[k, 0], "sharpe_ic_alto": ic[k, 1],
                      "dif_ic_bajo": ic[k, 2], "dif_ic_alto": ic[k, 3],
                      "p_momento": p_ind[k], "p_corregido": p_fam[k], "dsr": dsr,
                      "dsr_n_efectivo": val.dsr(R[:, k], sh_vela, n_efec), "n_efectivo": n_efec,
                      "sharpe_duro": s_duro, "subperiodos": mejores,
                      **{f"C{i + 1}": bool(v) for i, v in enumerate(c)}, "aprobada": all(c)})
    t = pd.DataFrame(filas)
    t["desde"], t["hasta"] = str(d.date()), str(m.cierre.index[-1].date())
    return t


def mostrar(t: pd.DataFrame):
    pct, dec = "{:.1%}".format, "{:.2f}".format
    for a, g in t.groupby("activo", sort=False):
        v = g.sort_values("sharpe", ascending=False)
        print(f"\n### {a} ({g.desde.iloc[0]} a {g.hasta.iloc[0]}), pruebas efectivas ≈ {g.n_efectivo.max():.1f}")
        print(pd.DataFrame({
            "estrategia": v.estrategia, "CAGR": v.CAGR.map(pct), "Sharpe": v.sharpe.map(dec), "caída": v.max_caida.map(pct),
            "ops": v.n_ops, "coste/año": v.coste_anual.map(pct), "expos.": v.exposicion.map("{:.0%}".format),
            "p": v.p_momento.map("{:.3f}".format), "p corr.": v.p_corregido.map("{:.3f}".format), "DSR": v.dsr.map(dec),
            "duro": v.sharpe_duro.map(dec), "sub": v.subperiodos,
            "criterios": v[["C1", "C2", "C3", "C4", "C5"]].apply(
                lambda f: "" if f.isna().any() else "".join("✓" if z else "·" for z in f), axis=1)}).to_string(index=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(3) as grupo:
        t = pd.concat(grupo.map(evaluar, ["EURUSD", "BTCEUR", "NDX"]), ignore_index=True)
    t.round(5).to_csv(RAIZ / "informes" / "estrategias.csv", index=False)
    mostrar(t)
    print(f"\nAprobadas: {int(t.aprobada.fillna(False).astype(bool).sum())} de {int(t.aprobada.notna().sum())}")
