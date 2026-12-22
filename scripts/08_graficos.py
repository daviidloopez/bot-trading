"""Estadística de los retornos y gráficos de los informes.

    python scripts/08_graficos.py      (después de los scripts 02 a 07)
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import signal, stats  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from src import metrics  # noqa: E402
from src.backtest_vec import backtest, cargar_mercado, comprar_y_mantener  # noqa: E402
from src.catalogo import inicio_evaluacion  # noqa: E402
from src.strategies.volatilidad import volatilidad_objetivo  # noqa: E402

INF, SAL = RAIZ / "informes", RAIZ / "informes" / "graficos"
AZUL, NARANJA, GRIS, TINTA, SUAVE = "#257de0", "#f47230", "#8a8a8a", "#191919", "#666666"
NOMBRES = {"EURUSD": "EURUSD", "BTCEUR": "Bitcoin en euros", "NDX": "Nasdaq 100"}
plt.rcParams.update({
    "figure.dpi": 130, "savefig.bbox": "tight", "savefig.facecolor": "white", "font.family": "Segoe UI", "font.size": 10,
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#d0d0d0", "axes.grid": True, "grid.color": "#ececec",
    "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.titlelocation": "left", "axes.titlesize": 11, "axes.titleweight": "semibold",
    "axes.labelcolor": SUAVE, "xtick.color": SUAVE, "ytick.color": SUAVE, "text.color": TINTA, "lines.linewidth": 1.8,
    "legend.frameon": False, "xtick.major.size": 0, "ytick.major.size": 0})


def guardar(fig, nombre):
    fig.savefig(SAL / f"{nombre}.png")
    plt.close(fig)


def decimal(eje, n=1):
    eje.set_major_formatter(lambda v, _: f"{v:.{n}f}".replace(".", ",").replace("-", "−"))


def estadistica():
    from statsmodels.stats.diagnostic import acorr_ljungbox
    from statsmodels.tsa.stattools import adfuller
    filas = {}
    fig, ejes = plt.subplots(1, 3, figsize=(10, 3.3), sharey=True)
    fig2, ejes2 = plt.subplots(1, 3, figsize=(10, 3), sharey=True)
    for ax, ax2, a in zip(ejes, ejes2, NOMBRES):
        m = cargar_mercado(a)
        c = m.cierre
        r = np.log(c).diff().dropna()
        z = ((r - r.mean()) / r.std()).to_numpy()
        ac = lambda x, k: np.corrcoef(x[:-k], x[k:])[0, 1]
        filas[a] = {
            "velas": len(r), "vol_anual": r.std() * np.sqrt(m.dias_anio), "asimetria": stats.skew(r), "curtosis": stats.kurtosis(r, fisher=False),
            "dias_mas_de_4_sigmas": int((np.abs(z) > 4).sum()), "esperados_si_normal": len(z) * 2 * stats.norm.sf(4),
            "autocorr_retorno": ac(r.to_numpy(), 1), "autocorr_abs": ac(np.abs(r.to_numpy()), 1),
            "p_ljungbox_abs": acorr_ljungbox(np.abs(r), lags=[20]).lb_pvalue.iloc[0],
            "p_adf_precio": adfuller(np.log(c), maxlag=10, autolag=None)[1], "p_adf_retorno": adfuller(r, maxlag=10, autolag=None)[1]}
        bordes = np.linspace(-14, 14, 113)
        h, _ = np.histogram(z, bordes, density=True)
        x = (bordes[1:] + bordes[:-1]) / 2
        ax.bar(x, np.where(h > 0, h, np.nan), 0.21, color=AZUL, label="Datos reales")
        g = np.linspace(-5.2, 5.2, 200)
        ax.plot(g, stats.norm.pdf(g), color=NARANJA, label="Campana normal")
        ax.set(yscale="log", ylim=(3e-6, 1.5), title=NOMBRES[a], xlabel="Desviaciones típicas", xlim=(-14, 14))
        k = np.arange(1, 41)
        ax2.plot(k, [ac(r.to_numpy(), i) for i in k], color=AZUL, label="Retornos (¿hacia dónde?)")
        ax2.plot(k, [ac(np.abs(r.to_numpy()), i) for i in k], color=NARANJA, label="Tamaño del movimiento (¿cuánto?)")
        ax2.axhspan(-2 / len(r) ** .5, 2 / len(r) ** .5, color="#e6e6e6", lw=0)
        ax2.set(title=NOMBRES[a], xlabel="Desfase (velas)")
        decimal(ax2.yaxis)
    ejes[0].set_ylabel("Densidad (escala log)")
    ejes2[0].set_ylabel("Autocorrelación")
    ejes[0].legend(loc="upper left", fontsize=8, bbox_to_anchor=(-0.02, 1.0))
    ejes2[0].legend(loc="upper right", fontsize=8)
    guardar(fig, "colas_gruesas")
    guardar(fig2, "autocorrelacion")
    t = pd.DataFrame(filas)
    t.to_csv(INF / "estadistica_retornos.csv")
    print(t.map("{:.4g}".format).to_string())


def filtros():
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.4))
    N, alfa = 20, 2 / 21
    for num, den, color, nombre in ((np.ones(N) / N, [1], AZUL, "SMA de 20 (FIR)"), ([alfa], [1, alfa - 1], NARANJA, "EMA equivalente (IIR)")):
        w, h = signal.freqz(num, den, worN=np.linspace(1e-4, np.pi, 4000))
        a.plot(w / (2 * np.pi), 20 * np.log10(np.maximum(np.abs(h), 1e-4)), color=color, label=nombre)
        b.plot(np.arange(60), signal.lfilter(num, den, np.ones(60)), color=color, label=nombre)
    a.set(ylim=(-50, 3), xlabel="Frecuencia (ciclos por vela)", ylabel="Ganancia (dB)", title="Respuesta en frecuencia: filtros paso bajo")
    b.set(xlabel="Velas desde el salto", title="Respuesta a un escalón: toda media llega tarde", ylim=(0, 1.05))
    decimal(b.yaxis)
    a.xaxis.set_major_formatter(lambda v, _: f"{v:.1f}".replace(".", ","))
    b.legend(loc="lower right")
    guardar(fig, "filtros")


def candidata():
    m = cargar_mercado("NDX")
    d = inicio_evaluacion(m)
    fig, (a, b) = plt.subplots(2, 1, figsize=(9, 5.6), sharex=True, height_ratios=[2, 1.2])
    for p, color, n in ((comprar_y_mantener(m), GRIS, "Comprar y mantener"), (volatilidad_objetivo(m.cierre), AZUL, "Volatilidad objetivo")):
        r = backtest(m, p, desde=d).total
        a.plot(metrics.curva(r), color=color, label=n)
        b.plot(metrics.caidas(r) * 100, color=color)
    a.set(yscale="log", title="Capital partiendo de 1 $ (escala logarítmica)")
    a.yaxis.set_major_formatter(lambda v, _: f"{v:g} $")
    b.set_title("Caída desde el máximo anterior (%)")
    b.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}".replace("-", "−"))
    a.legend(loc="upper left")
    guardar(fig, "candidata_nasdaq")


def sharpes():
    t = pd.read_csv(INF / "estrategias.csv")
    fig, ejes = plt.subplots(1, 3, figsize=(13, 5.6))
    for ax, a in zip(ejes, NOMBRES):
        g = t[t.activo == a]
        base = g[g.estrategia == "Comprar y mantener"].sharpe.iloc[0]
        g = g[g.estrategia != "Comprar y mantener"].sort_values("sharpe")
        y = np.arange(len(g))
        ax.hlines(y, g.sharpe_ic_bajo, g.sharpe_ic_alto, color=AZUL, alpha=0.35, lw=2)
        ax.plot(g.sharpe, y, "o", ms=7, color=AZUL, mec="white", mew=1.2)
        ax.axvline(base, color=SUAVE, ls=(0, (6, 4)), lw=1.5, zorder=0)
        ax.set_yticks(y, g.estrategia.str.replace("Comprado + ", "").str.replace("Momentum 12m + ", "Mom. 12m + "), fontsize=8)
        ax.set_title(f"{NOMBRES[a]}\ncomprar y mantener = {base:.2f}".replace(".", ",").replace("-", "−"))
        ax.set_xlabel("Sharpe anual e intervalo del 95 %")
        ax.grid(axis="y", visible=False)
        ax.xaxis.set_major_locator(plt.MultipleLocator(1.0 if a == "BTCEUR" else 0.5))
        decimal(ax.xaxis)
    fig.tight_layout()
    guardar(fig, "sharpe_43_pruebas")


def replica():
    t = pd.read_csv(INF / "replica.csv").iloc[[0, 1, 2, 3, 4, 5, 6]]
    nd = pd.read_csv(INF / "replica.csv").iloc[[9]].assign(mercado="Nasdaq (donde se eligió)")
    t = pd.concat([nd, t]).replace({"RUSSELL2000": "Russell 2000", "FTSE100": "FTSE 100", "NIKKEI": "Nikkei 225", "HANGSENG": "Hang Seng"})
    fig, ax = plt.subplots(figsize=(8.5, 3.8))
    y = np.arange(len(t))[::-1]
    col = [NARANJA] + [AZUL] * (len(t) - 1)
    ax.hlines(y, t.dif_bajo, t.dif_alto, color=col, alpha=0.4, lw=2.5)
    ax.scatter(t.dif, y, s=70, color=col, edgecolor="white", zorder=3)
    ax.axvline(0, color=SUAVE, ls=(0, (6, 4)), lw=1.5, zorder=0)
    ax.set_yticks(y, t.mercado)
    ax.set_xlabel("Mejora del Sharpe frente a comprar y mantener (intervalo del 95 %)")
    ax.set_title("La ventaja aparece donde se eligió y casi desaparece fuera")
    ax.grid(axis="y", visible=False)
    decimal(ax.xaxis, 2)
    guardar(fig, "replica")


def datos_malos():
    t = pd.read_csv(INF / "eurusd_datos_malos.csv", index_col=0).iloc[::-1]
    t.index = t.index.str.replace(" [LC]", "", regex=False)
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    y = np.arange(len(t))
    ax.hlines(y, t.iloc[:, 0], t.iloc[:, 1], color="#d0d0d0", lw=2, zorder=1)
    ax.scatter(t.iloc[:, 0], y, s=60, color=AZUL, edgecolor="white", label="Tipo oficial del BCE", zorder=3)
    ax.scatter(t.iloc[:, 1], y, s=60, color=NARANJA, edgecolor="white", label="Yahoo (con errores)", zorder=3)
    ax.axvline(0, color=SUAVE, ls=(0, (6, 4)), lw=1.5, zorder=0)
    ax.set_yticks(y, t.index)
    ax.set(xlabel="Sharpe anual, EURUSD 2005-2024")
    ax.set_title("Los datos malos fabrican reversión a la media", pad=26)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 0.985), ncol=2, borderaxespad=0.1)
    ax.grid(axis="y", visible=False)
    decimal(ax.xaxis)
    guardar(fig, "datos_malos")


def calibracion():
    t = pd.DataFrame(json.loads((INF / "calibracion.json").read_text(encoding="utf-8"))).iloc[::-1] * 100
    fig, ax = plt.subplots(figsize=(8.5, 3.8))
    y = np.arange(len(t))
    ax.barh(y + 0.19, t["Sin corregir"], 0.34, color=NARANJA, label="Sin corregir por nº de pruebas")
    ax.barh(y - 0.19, t["Corregido"], 0.34, color=AZUL, label="Corregido")
    for i, (u, v) in enumerate(zip(t["Sin corregir"], t["Corregido"])):
        ax.text(u + 1, i + 0.19, f"{u:.1f} %".replace(".", ","), va="center", fontsize=9)
        ax.text(v + 1, i - 0.19, f"{v:.1f} %".replace(".", ","), va="center", fontsize=9)
    ax.set_yticks(y, t.index)
    ax.set_xlabel("Mercados simulados en los que se «descubre» alguna estrategia (%)")
    ax.set_title("Calibración de la batería con mercados de respuesta conocida", pad=26)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 0.985), ncol=2, borderaxespad=0.1)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, 108)
    guardar(fig, "calibracion")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    SAL.mkdir(parents=True, exist_ok=True)
    estadistica()
    for f in (filtros, candidata, sharpes, replica, datos_malos, calibracion):
        f()
    print("Gráficos en", SAL.relative_to(RAIZ))
