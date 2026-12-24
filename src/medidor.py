"""Medidor diario de riesgo (reglas en experimentos/protocolo_medidor.md).

    python -m src.medidor              hace la predicción de hoy y actualiza seguimiento/hoy.md
    python -m src.medidor --congelar   calcula y guarda los parámetros (solo con datos hasta 2024)

No opera ni usa dinero. Lo ejecuta cada mañana el Programador de tareas de Windows.
"""
import json
import logging
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from src import data, predictores as pr

CARPETA = data.RAIZ / "seguimiento"
ACTIVOS = {"NDX": "Nasdaq 100", "EURUSD": "EURUSD", "BTCEUR": "Bitcoin en euros"}
COLUMNAS = ["creado_utc", "activo", "ultimo_dato", "cierre", "vol_ema", "vol_combinacion", "aviso_5", "aviso_1", "nivel", "a_tiempo"]
# Hora UTC límite, en la sesión que se predice, para que la predicción cuente
LIMITE = {"NDX": (14, 30), "EURUSD": (13, 0), "BTCEUR": (12, 0)}
log = logging.getLogger("medidor")


# ------------------------------------------------------------ parámetros congelados
def _modelos(d: pr.Datos) -> dict:
    return {"EMA ajustada": pr.EMA(), "GJR-GARCH": pr.GARCH(True), "HAR": pr.HAR(d.fina is not None)}


def congelar() -> dict:
    """Ajusta los modelos con todo el periodo de desarrollo y guarda los umbrales de riesgo."""
    sal = {}
    for a in ACTIVOS:
        d, fechas, _ = pr.cargar_datos(a)
        n = len(d.r)
        # Umbrales: de las predicciones año a año de la ronda 2, hechas siempre con datos anteriores
        s = pd.read_parquet(data.LIMPIOS / f"prediccion_{a}.parquet")
        z = s.r / np.sqrt(s["Combinación"])
        sal[a] = {"datos_hasta": str(fechas[-1].date()),
                  "modelos": {k: np.atleast_1d(m.ajustar(d, n, 1)).astype(float).tolist() for k, m in _modelos(d).items()},
                  "umbral_1": float(z.quantile(0.01)), "umbral_5": float(z.quantile(0.05)),
                  "vol_percentiles": np.sqrt(s["Combinación"]).quantile([0.25, 0.75, 0.95]).tolist()}
    CARPETA.mkdir(exist_ok=True)
    (CARPETA / "parametros.json").write_text(json.dumps(sal, ensure_ascii=False, indent=1), encoding="utf-8")
    return sal


def _con_un_dia_mas(d: pr.Datos, p: dict) -> tuple[pr.Datos, np.ndarray]:
    """Lo que esperaba la Combinación (en %) para cada día y, en la última posición, para la sesión que viene."""
    # Se añade una fila vacía: el filtro da en ella lo predicho con todo lo anterior
    x = pr.Datos(np.append(d.r, 0.0), np.append(d.anios, d.anios[-1]), d.ventanas,
                 None if d.fina is None else np.append(d.fina, 0.0))
    m = p["modelos"]
    partes = [pr.EMA().predecir(x, m["EMA ajustada"][0], 1), pr.GARCH(True).predecir(x, m["GJR-GARCH"], 1),
              pr.HAR(d.fina is not None).predecir(x, np.array(m["HAR"]), 1)]
    return x, np.exp(np.mean(np.log(partes), axis=0) / 2)


def predecir_siguiente(d: pr.Datos, p: dict) -> tuple[float, float]:
    """Volatilidad (en %) esperada para la sesión que sigue al último dato: (EMA 0,94, Combinación)."""
    x, comb = _con_un_dia_mas(d, p)
    return float(np.sqrt(pr.EMA(0.94).predecir(x, 0.94, 1)[-1])), float(comb[-1])


def previsto_al_cerrar(activo: str, velas: pd.DataFrame, p: dict | None = None) -> pd.Series:
    """Tabla para el robot: día -> movimiento típico (en %) que esperaba la Combinación, al cerrar ese día, para el siguiente."""
    p = p or json.loads((CARPETA / "parametros.json").read_text(encoding="utf-8"))[activo]
    d, fechas = pr.montar_datos(activo, velas)
    return pd.Series(_con_un_dia_mas(d, p)[1][1:], index=fechas)


# ------------------------------------------------------------ datos al día
def _insistir(funcion, intentos=3, espera=20):
    for k in range(intentos):
        try:
            return funcion()
        except Exception as e:                       # noqa: BLE001  (red caída, web saturada...)
            log.warning("Intento %d fallido: %s", k + 1, str(e)[:150])
            if k == intentos - 1:
                raise
            time.sleep(espera)


def _horas_recientes(dias=45) -> pd.Series:
    """Solo las últimas semanas: el modelo HAR mira 30 días atrás."""
    import ccxt
    ex = ccxt.bitstamp({"enableRateLimit": True, "requests_trust_env": True})
    t, filas = ex.milliseconds() - dias * 86_400_000, []
    while True:
        pagina = [v for v in ex.fetch_ohlcv("BTC/EUR", "1h", since=t, limit=1000) if v[0] >= t]
        if not pagina:
            break
        filas += pagina
        t = pagina[-1][0] + 3_600_000
        if len(pagina) < 500:
            break
    s = pd.Series({pd.Timestamp(v[0], unit="ms", tz="UTC"): v[4] for v in filas}, dtype=float)
    return s[s.index < pd.Timestamp.now(tz="UTC").normalize()]     # solo días completos


def completar_sesiones(velas: pd.DataFrame, pedir_horas, hoy=None) -> pd.DataFrame:
    """Yahoo publica a veces una sesión reciente del Nasdaq con el cierre vacío, o se la salta entera, durante horas.

    Si falta alguna de los últimos cinco días, se reconstruye con sus velas horarias (el cierre difiere del oficial
    un 0,01 % de mediana). Solo si la sesión llegó hasta el final: las de hoy y las de media jornada no se tocan.
    """
    hoy = pd.Timestamp.now(tz="UTC").tz_localize(None).normalize() if hoy is None else pd.Timestamp(hoy)
    dias = pd.DatetimeIndex(velas.index).tz_localize(None).normalize()
    buenas = set(dias[velas.close.notna().to_numpy()])
    faltan = [d for d in pd.bdate_range(hoy - timedelta(days=5), hoy - timedelta(days=1)) if d not in buenas]
    if not faltan:
        return velas
    h = pedir_horas().dropna(subset=["close"])
    h.index = h.index.tz_convert("America/New_York")
    velas = velas.set_axis(dias)
    for d in faltan:
        x = h[h.index.date == d.date()]
        if len(x) and x.index[-1].hour >= 15:            # si no hay velas, era festivo
            for c, v in (("open", x.open.iloc[0]), ("high", x.high.max()), ("low", x.low.min()), ("close", x.close.iloc[-1])):
                velas.loc[d, c] = float(v)
            log.info("Sesión del %s completada con velas horarias: cierre %.2f", d.date(), x.close.iloc[-1])
    return velas.sort_index()


def _yahoo_ndx() -> pd.DataFrame:
    import yfinance as yf

    def horas():
        h = yf.download("^NDX", period="10d", interval="1h", progress=False, auto_adjust=False, multi_level_index=False)
        return h.rename(columns=str.lower)
    return completar_sesiones(data._yahoo("^NDX"), horas)


def velas_al_dia(activo: str) -> pd.DataFrame:
    """Velas de días ya terminados. Si la fuente ha cambiado el pasado que ya conocíamos, no se fía y da error."""
    fuente = {"NDX": _yahoo_ndx, "BTCEUR": lambda: data._yahoo("BTC-EUR"),
              "EURUSD": lambda: data._bce("EXR.D.USD.EUR.SP00.A")}[activo]
    velas, _ = data.limpiar(_insistir(fuente), solo_laborables=activo != "BTCEUR")
    # Control: el pasado que ya conocíamos no debería haber cambiado
    guardado = data.cargar({"EURUSD": "BCE_EURUSD"}.get(activo, activo)).close.iloc[-500:]
    cambio = (velas.close.reindex(guardado.index) / guardado - 1).abs()
    if cambio.isna().any() or cambio.max() > 0.005:
        raise RuntimeError(f"{activo}: la fuente ha cambiado datos antiguos (hasta {cambio.max():.2%}); no se usa")
    return velas


def datos_al_dia(activo: str) -> tuple[pr.Datos, pd.DatetimeIndex, pd.Series]:
    velas, horas = velas_al_dia(activo), None
    if activo == "BTCEUR":
        horas = pd.concat([data.cargar_horarias().close, _insistir(_horas_recientes)]).sort_index()
        horas = horas[~horas.index.duplicated(keep="last")]
    d, fechas = pr.montar_datos(activo, velas, horas)
    return d, fechas, velas.close


# ------------------------------------------------------------ registro
def limite(activo: str, ultimo: pd.Timestamp) -> datetime:
    """Momento a partir del cual la predicción de la sesión siguiente ya no cuenta."""
    dia = ultimo + timedelta(days=1)
    while activo != "BTCEUR" and dia.weekday() >= 5:
        dia += timedelta(days=1)
    h, m = LIMITE[activo]
    return dia.to_pydatetime().replace(hour=h, minute=m)


def leer_predicciones(carpeta: Path = CARPETA) -> pd.DataFrame:
    ruta = carpeta / "predicciones.csv"
    if not ruta.exists():
        return pd.DataFrame(columns=COLUMNAS)
    return pd.read_csv(ruta, dtype={"ultimo_dato": str, "a_tiempo": str})


def apuntar(fila: dict, carpeta: Path = CARPETA) -> bool:
    """Añade una fila al final. Si esa sesión ya tenía predicción, no hace nada: nunca se reescribe."""
    previas = leer_predicciones(carpeta)
    if ((previas.activo == fila["activo"]) & (previas.ultimo_dato == fila["ultimo_dato"])).any():
        return False
    ruta = carpeta / "predicciones.csv"
    nueva = not ruta.exists()
    with ruta.open("a", encoding="utf-8", newline="") as f:
        pd.DataFrame([fila])[COLUMNAS].to_csv(f, index=False, header=nueva, lineterminator="\n")
    return True


def hecho_hoy(pred: pd.DataFrame, ahora: datetime) -> bool:
    """¿Están ya las tres predicciones a tiempo de hoy? La tarea se lanza cada hora y así no repite trabajo."""
    hoy = pred[(pred.a_tiempo == "si") & pred.creado_utc.astype(str).str.startswith(ahora.strftime("%Y-%m-%d"))]
    return set(hoy.activo) == set(ACTIVOS)


def pct(x: float) -> float:
    """De retorno logarítmico en % a porcentaje normal."""
    return 100 * (np.exp(x / 100) - 1)


def hacer_fila(activo: str, d: pr.Datos, fechas, cierre: pd.Series, p: dict, ahora: datetime) -> dict:
    ema, comb = predecir_siguiente(d, p)
    tramo = int(np.searchsorted(p["vol_percentiles"], comb))
    return {"creado_utc": ahora.strftime("%Y-%m-%d %H:%M"), "activo": activo, "ultimo_dato": str(fechas[-1].date()),
            "cierre": round(float(cierre.iloc[-1]), 5), "vol_ema": round(ema, 4), "vol_combinacion": round(comb, 4),
            "aviso_5": round(pct(p["umbral_5"] * comb), 3), "aviso_1": round(pct(p["umbral_1"] * comb), 3),
            "nivel": ["tranquilo", "normal", "agitado", "muy agitado"][tramo],
            "a_tiempo": "si" if ahora < limite(activo, fechas[-1]) else "no"}


def resultados(pred: pd.DataFrame, cierres: dict[str, pd.Series]) -> pd.DataFrame:
    """Empareja cada predicción a tiempo con lo que pasó en la primera sesión posterior."""
    filas = []
    for _, f in pred[pred.a_tiempo == "si"].iterrows():
        c = cierres.get(f.activo)
        if c is None:
            continue
        ult = pd.Timestamp(f.ultimo_dato, tz="UTC")
        despues = c[c.index > ult]
        if len(despues) and ult in c.index:
            r = 100 * np.log(despues.iloc[0] / c[ult])
            filas.append({"activo": f.activo, "sesion": str(despues.index[0].date()), "movimiento": pct(r), "aviso_5": f.aviso_5,
                          "fallo_5": pct(r) < f.aviso_5, "qlike_ema": pr.qlike(r ** 2, f.vol_ema ** 2), "qlike_comb": pr.qlike(r ** 2, f.vol_combinacion ** 2)})
    return pd.DataFrame(filas)


def escribir_hoy(pred: pd.DataFrame, res: pd.DataFrame, avisos: list[str], ahora: datetime, carpeta: Path = CARPETA):
    n = lambda x, d=1: f"{x:.{d}f}".replace(".", ",").replace("-", "−")
    L = ["# Medidor de riesgo", "", f"*Actualizado el {ahora.astimezone().strftime('%d-%m-%Y a las %H:%M')}. No es una recomendación de inversión.*", "",
         "## Próxima sesión", "", "| Activo | Movimiento típico | Solo 1 de cada 20 días cae más de | Solo 1 de cada 100 | Mercado | Con datos hasta |", "|---|---|---|---|---|---|"]
    for a, nombre in ACTIVOS.items():
        x = pred[pred.activo == a]
        if len(x):
            f = x.iloc[-1]
            dec = 2 if a == "EURUSD" else 1
            L.append(f"| {nombre} | ±{n(f.vol_combinacion, dec)} % | {n(-f.aviso_5, dec)} % | {n(-f.aviso_1, dec)} % | {f.nivel} | {f.ultimo_dato} |")
    L += ["", "*El medidor dice cuánto puede moverse, no hacia dónde.*", "", "## Cómo va acertando", ""]
    if len(res):
        L += ["| Activo | Sesiones comprobadas | Avisos del 5 % fallados | Se esperaban |", "|---|---|---|---|"]
        for a, nombre in ACTIVOS.items():
            x = res[res.activo == a]
            if len(x):
                L.append(f"| {nombre} | {len(x)} | {int(x.fallo_5.sum())} | {n(0.05 * len(x))} |")
        L += ["", "Según el protocolo, la primera revisión es a las 60 sesiones y el análisis principal a las 250. Antes, estos números no dicen nada."]
    else:
        L.append("Todavía no hay sesiones comprobadas.")
    if avisos:
        L += ["", "## Avisos", ""] + [f"- {a}" for a in avisos]
    (carpeta / "hoy.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def ejecutar() -> int:
    CARPETA.mkdir(exist_ok=True)
    logging.basicConfig(filename=CARPETA / "medidor.log", level=logging.INFO, encoding="utf-8", format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    if (CARPETA / "PAUSA").exists():
        log.info("En pausa: no se hace nada")
        return 0
    if hecho_hoy(leer_predicciones(), datetime.now(timezone.utc)):
        return 0
    from src.certificados import preparar_certificados
    preparar_certificados()
    parametros = json.loads((CARPETA / "parametros.json").read_text(encoding="utf-8"))
    avisos, cierres = [], {}
    for a in ACTIVOS:
        try:                                         # si falla un activo, los demás siguen
            d, fechas, cierres[a] = datos_al_dia(a)
            fila = hacer_fila(a, d, fechas, cierres[a], parametros[a], datetime.now(timezone.utc))
            nueva = apuntar(fila)
            log.info("%s: %s (datos hasta %s, a tiempo: %s)", a, "apuntada" if nueva else "ya estaba", fila["ultimo_dato"], fila["a_tiempo"])
        except Exception as e:                       # noqa: BLE001
            log.exception("%s: sin predicción", a)
            avisos.append(f"{ACTIVOS[a]}: hoy no hay predicción ({str(e)[:120]})")
    pred = leer_predicciones()
    escribir_hoy(pred, resultados(pred, cierres), avisos, datetime.now(timezone.utc))
    return 1 if avisos else 0


if __name__ == "__main__":
    if sys.stdout is not None:                       # con pythonw no hay consola
        sys.stdout.reconfigure(encoding="utf-8")
    if "--congelar" in sys.argv:
        for a, p in congelar().items():
            print(a, {k: v if not isinstance(v, dict) else {m: np.round(x, 4).tolist() for m, x in v.items()} for k, v in p.items()})
    else:
        sys.exit(ejecutar())
