"""Panel para ver el robot, como el de un bróker. Es un solo archivo HTML que se abre con doble clic.

    python -m src.panel               rehace el panel con lo último que hay guardado
    python -m src.panel --repeticion  graba antes la repetición de 2023 y 2024 (tarda cerca de un minuto)

Lo actualiza el propio robot cada mañana. Todo se queda en este ordenador, en seguimiento/robot/.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src import data
from src.robot import ACTIVOS, CARPETA, Libro

PLANTILLA = Path(__file__).with_name("panel.html")
VELAS_DIRECTO = 90            # solo lo justo para ver el gráfico: el periodo de test no se enseña entero


def velas(v: pd.DataFrame, desde=None, ultimas: int | None = None) -> list[list]:
    """[día, apertura, máximo, mínimo, cierre, media de 50, media de 200] para el gráfico."""
    d = 5 if v.close.iloc[-1] < 10 else 1
    x = pd.DataFrame({"t": (v.index.tz_localize(None) - pd.Timestamp("1970-01-01")).days, "o": v.open, "h": v.high, "l": v.low, "c": v.close,
                      "r": v.close.rolling(50).mean(), "L": v.close.rolling(200).mean()}).dropna(subset=["c"])
    x = x[x.index >= desde] if desde is not None else x.iloc[-ultimas:]
    return [[int(f[0]), *(None if pd.isna(y) else round(float(y), d) for y in f[1:])] for f in x.itertuples(index=False)]


def operaciones(ops: pd.DataFrame) -> list[dict]:
    """Añade cuánto se tenía antes y después de cada una, para poder explicarla."""
    tiene, sal = dict.fromkeys(ACTIVOS, 0.0), []
    for o in ops.to_dict("records"):
        antes = tiene[o["mercado"]]
        tiene[o["mercado"]] = 0.0 if abs(antes + o["unidades"]) < 1e-7 else antes + o["unidades"]
        sal.append({k: o[k] for k in ("mercado", "ejecutada_utc", "motivo", "unidades", "precio", "euros", "comision")}
                   | {"antes": antes * o["precio"] / 1000, "despues": tiene[o["mercado"]] * o["precio"] / 1000})
    return sal


def serie(cuenta: pd.DataFrame) -> dict:
    if not len(cuenta):
        return {"dias": [], "capital": []}
    return {"dias": [int(x) for x in (pd.to_datetime(cuenta.fecha) - pd.Timestamp("1970-01-01")).dt.days], "capital": [round(float(x), 2) for x in cuenta.capital]}


def medidor() -> list[dict]:
    """La última predicción de cada mercado del medidor de riesgo, si está en marcha."""
    ruta = data.RAIZ / "seguimiento" / "predicciones.csv"
    if not ruta.exists():
        return []
    p = pd.read_csv(ruta).groupby("activo").tail(1).set_index("activo")
    return [{"activo": n, "mueve": float(p.vol_combinacion[n]), "aviso": float(p.aviso_5[n]), "nivel": p.nivel[n]} for n in ACTIVOS if n in p.index]


def escribir(carpeta: Path = CARPETA, precios: dict[str, pd.DataFrame] | None = None, avisos=()) -> Path:
    """Junta la plantilla con los datos. `precios`: velas de cada mercado; si faltan, se usan las del panel anterior."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    libro, guardadas = Libro(carpeta), carpeta / "velas.json"
    v = json.loads(guardadas.read_text(encoding="utf-8")) if guardadas.exists() else {}
    v |= {n: velas(x, ultimas=VELAS_DIRECTO) for n, x in (precios or {}).items()}
    guardadas.write_text(json.dumps(v), encoding="utf-8")
    if set(v) != set(ACTIVOS):
        raise RuntimeError("Faltan precios para el panel: ejecuta antes python -m src.robot")
    e = libro.estado or {}
    dec, ops = libro.leer("decisiones"), libro.leer("operaciones")
    directo = serie(libro.leer("cuenta")) | {
        "velas": v, "ops": operaciones(ops), "decisiones": dec.to_dict("records"), "precios": e.get("precios"), "pendientes": {n: p["fraccion"] for n, p in e.get("pendientes", {}).items()},
        "medidor": medidor(), "avisos": list(avisos), "actualizado": datetime.now().strftime("%d-%m-%Y a las %H:%M")}
    rep = carpeta / "repeticion.json"
    datos = {"directo": directo, "repeticion": json.loads(rep.read_text(encoding="utf-8")) if rep.exists() else None}
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":"), default=float).replace("NaN", "null").replace("</", "<\\/")
    ruta = carpeta / "panel.html"
    nuevo = carpeta / "panel.nuevo"                       # con un cambio de nombre: si está abierto, nunca se lee a medias
    nuevo.write_text(PLANTILLA.read_text(encoding="utf-8").replace("/*DATOS*/null", texto, 1), encoding="utf-8")
    nuevo.replace(ruta)
    return ruta


def grabar_repeticion(carpeta: Path = CARPETA) -> Path:
    """Guarda lo que habría hecho el robot cada mañana de 2023 y 2024."""
    import importlib.util
    e = importlib.util.spec_from_file_location("ensayo", data.RAIZ / "scripts" / "31_ensayo_robot.py")
    ensayo = importlib.util.module_from_spec(e)
    e.loader.exec_module(ensayo)
    libro = ensayo.vivir("Cada mañana a las 9:00")
    cuenta, ops, (*_, precios, _) = libro["cuenta"], libro["operaciones"], ensayo.cargar_todo()
    ndx = precios["NDX"].close[ensayo.INICIO:ensayo.FIN]
    sube = 100 * (ndx.iloc[-1] / precios["NDX"].close[:ensayo.INICIO].iloc[-2] - 1)
    nota = f"Simulación con precios reales y comisiones. El Nasdaq, comprado y sin tocar, subió un {sube:.0f} %: que aquí gane no demuestra nada."
    desde = ensayo.INICIO - pd.Timedelta(days=190)
    rep = serie(cuenta) | {"velas": {n: velas(x, desde=desde) for n, x in precios.items()}, "ops": operaciones(ops), "nota": nota}
    ruta = Path(carpeta) / "repeticion.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(rep, ensure_ascii=False, separators=(",", ":"), default=float), encoding="utf-8")
    return ruta


if __name__ == "__main__":
    if sys.stdout is not None:
        sys.stdout.reconfigure(encoding="utf-8")
    if "--repeticion" in sys.argv:
        print("Repetición grabada:", grabar_repeticion())
    precios = None
    if not (CARPETA / "velas.json").exists():
        from src.certificados import preparar_certificados
        from src.robot import traer
        preparar_certificados()
        precios = traer(datetime.now(timezone.utc))[0].velas
    print("Panel:", escribir(precios=precios))
