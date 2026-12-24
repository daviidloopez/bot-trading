"""Robot diario con dinero FICTICIO (reglas en experimentos/protocolo_robot.md).

    python -m src.robot               decide lo de hoy y actualiza seguimiento/robot/hoy.md
    python -m src.robot --ensayo      lo mismo en seguimiento/robot/ensayo, sin tocar la cuenta
    python -m src.robot --comparar    pasa el simulador por las mismas fechas y mide la diferencia

No hay bróker, ni cuenta, ni claves: solo apunta qué haría. Usa las mismas piezas que el simulador (JefeDeCartera y Monedero).
Cada orden se ejecuta al primer precio que exista DESPUÉS de haberla decidido.
"""
import json
import logging
import sys
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from src import data
from src.backtest_vec import COSTES, Mercado, construir_mercado
from src.engine.cartera import JefeDeCartera, Monedero, interes_euros
from src.engine.piezas import medidor_simple
from src.strategies.cruce_medias import cruce_medias

CARPETA = data.RAIZ / "seguimiento" / "robot"
ACTIVOS = {"NDX": "Nasdaq 100", "EURUSD": "EURUSD", "BTCEUR": "Bitcoin en euros"}
MEDIDOR_BUENO = {"NDX"}                # estos se reparten con la Combinación; los demás, con el medidor sencillo (ronda 10)
CAPITAL, FRENO, DATO_VIEJO, SALTO, TIPO_VIEJO = 1000.0, 0.15, 5, 12.0, 30
log = logging.getLogger("robot")


def fecha(x) -> pd.Timestamp:
    """El día de un momento, a medianoche UTC. Acepta textos, datetime y Timestamp."""
    x = pd.Timestamp(x)
    return pd.Timestamp((x if x.tz is None else x.tz_convert("UTC")).strftime("%Y-%m-%d"), tz="UTC")


def senal(nombre: str, cierre: pd.Series) -> float:
    """Cruce 50/200: comprado (1), fuera (0) y, solo en EURUSD, en corto (-1)."""
    x = float(cruce_medias(cierre, 50, 200).iloc[-1])
    return x if nombre == "EURUSD" else max(x, 0.0)


@dataclass
class Dia:
    """Lo que sabe el robot en un momento dado. `velas` solo tiene días terminados."""
    mercados: dict[str, Mercado]
    velas: dict[str, pd.DataFrame]
    caja: pd.Series                                      # interés de cada día del dinero guardado
    precio_btc: object                                   # función: momento -> (instante, precio) de la primera hora posterior, o None
    medidores: dict[str, pd.Series] = field(default_factory=dict)      # día -> movimiento esperado para el siguiente, en los de MEDIDOR_BUENO


# ------------------------------------------------------------ cuándo se ejecuta una orden
def instante(nombre: str, dia: pd.Timestamp) -> datetime:
    """Momento en que sale el precio al que se ejecuta una orden ese día."""
    if nombre == "NDX":
        return datetime.combine(dia.date(), time(9, 30), ZoneInfo("America/New_York")).astimezone(timezone.utc)
    if nombre == "EURUSD":
        return datetime.combine(dia.date(), time(14, 10), ZoneInfo("Europe/Berlin")).astimezone(timezone.utc)
    return dia.to_pydatetime()                           # Bitcoin, si no hay velas horarias: la medianoche


def ejecucion(nombre: str, orden: dict, dia: pd.Timestamp, vela: pd.Series, d: Dia) -> tuple[datetime, float] | None:
    """(instante, precio) si la orden se ejecuta en esa vela; None si se decidió demasiado tarde para ella."""
    decidida = datetime.fromisoformat(orden["decidida"])
    if nombre == "BTCEUR" and (hora := d.precio_btc(decidida)) is not None:
        return hora if hora[0].date() == dia.date() else None
    cuando = instante(nombre, dia)
    return (cuando, float(vela.open)) if cuando >= decidida else None


# ------------------------------------------------------------ el libro
class Libro:
    """Los tres registros que solo crecen y el estado para seguir mañana donde se dejó."""

    CLAVES = {"decisiones": ["mercado", "datos_hasta"], "operaciones": ["mercado", "ejecutada_utc"], "cuenta": ["fecha"]}

    def __init__(self, carpeta: Path = CARPETA):
        self.carpeta = Path(carpeta)
        self.carpeta.mkdir(parents=True, exist_ok=True)
        ruta = self.carpeta / "estado.json"
        self.estado = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None
        self.filas = {"decisiones": [], "operaciones": [], "cuenta": []}

    def leer(self, cual: str) -> pd.DataFrame:
        ruta = self.carpeta / f"{cual}.csv"
        return pd.read_csv(ruta) if ruta.exists() else pd.DataFrame()

    def guardar(self):
        """Primero los registros y al final el estado, con un cambio de nombre: un apagón a medias no lo corrompe.

        Si el apagón llega justo entre los dos, al repetir el día no se apunta dos veces lo que ya estaba.
        """
        for cual, filas in self.filas.items():
            if filas and len(previas := self.leer(cual)):
                claves = self.CLAVES[cual]
                ya = set(previas[claves].astype(str).itertuples(index=False, name=None))
                filas = [f for f in filas if tuple(str(f[c]) for c in claves) not in ya]
            if filas:
                ruta = self.carpeta / f"{cual}.csv"
                pd.DataFrame(filas).to_csv(ruta, mode="a", index=False, header=not ruta.exists(), lineterminator="\n")
        self.filas = {k: [] for k in self.filas}
        nuevo = self.carpeta / "estado.nuevo"
        nuevo.write_text(json.dumps(self.estado, ensure_ascii=False, indent=1), encoding="utf-8")
        nuevo.replace(self.carpeta / "estado.json")


# ------------------------------------------------------------ el robot
def procesar_velas(libro: Libro, w: Monedero, d: Dia, hasta: pd.Timestamp):
    """Pasa las velas que cada mercado tenga sin procesar: noche, órdenes pendientes y cierre, igual que el simulador.

    Cada mercado lleva su cuenta. Si una vela llega tarde, se procesa cuando llega, con sus precios de entonces.
    """
    e = libro.estado
    while True:
        lote = {}
        for n, v in d.velas.items():
            nuevas = v.index[(v.index > fecha(e["vela"][n])) & (v.index <= hasta)]
            if len(nuevas):
                lote[n] = nuevas[0]
        if not lote:
            return
        for n, dia in lote.items():                                              # 1. la noche
            m, valor = d.mercados[n], w.valor(n)
            k = m.cierre.index.get_loc(dia)
            financiacion = m.exceso.iloc[k] - (m.cierre.iloc[k] / m.cierre.iloc[k - 1] - 1)
            recargo = (m.recargo + (m.prestamo if valor < 0 else 0.0)) * m.dias.iloc[k] / 365 * abs(valor)
            w.efectivo += financiacion * valor - recargo
            w.gastos += recargo
        listas = []
        for n, dia in lote.items():                                              # 2. las órdenes
            vela, orden = d.velas[n].loc[dia], e["pendientes"].get(n)
            hecho = ejecucion(n, orden, dia, vela, d) if orden else None
            w.precios[n] = hecho[1] if hecho else float(vela.open)
            if hecho:
                listas.append((n, e["pendientes"].pop(n), hecho[0]))
        for n, orden, cuando in sorted(listas, key=lambda o: abs(o[1]["fraccion"]) - abs(w.fraccion(o[0]))):     # antes, las que liberan dinero
            w.ejecutar(n, orden["fraccion"], orden["motivo"], cuando)
            while w.operaciones:
                op = w.operaciones.pop()
                libro.filas["operaciones"].append({
                    "mercado": n, "decidida_utc": orden["decidida"][:16], "ejecutada_utc": cuando.isoformat()[:16], "motivo": op["motivo"], "unidades": round(op["unidades"], 8),
                    "precio": round(op["precio"], 5), "euros": round(op["unidades"] * op["precio"], 2), "comision": round(op["comision"], 4)})
        for n, dia in lote.items():                                              # 3. el cierre
            w.precios[n], e["vela"][n] = float(d.velas[n].loc[dia].close), str(dia.date())


def ponerse_al_dia(libro: Libro, w: Monedero, d: Dia, hasta: pd.Timestamp):
    """Recorre los días terminados desde la última vez y apunta cómo queda la cuenta en cada uno."""
    e = libro.estado
    for dia in pd.date_range(fecha(e["al_dia"]) + timedelta(days=1), hasta):
        w.efectivo += float(d.caja.get(dia, 0.0)) * w.capital
        procesar_velas(libro, w, d, dia)
        e["maximo"], e["al_dia"] = max(e["maximo"], w.capital), str(dia.date())
        libro.filas["cuenta"].append({"fecha": e["al_dia"], "capital": round(w.capital, 4), "dia_pct": round(100 * (w.capital / e["cerrado"][0] - 1), 4),
                                      "gastos": round(w.gastos - e["cerrado"][1], 4), **{n: round(w.fraccion(n), 5) for n in ACTIVOS},
                                      "guardado": round(1 - sum(abs(w.fraccion(n)) for n in ACTIVOS), 5)})
        e["cerrado"] = [w.capital, w.gastos]
    procesar_velas(libro, w, d, hasta)                                           # velas que llegaron tarde, en un segundo intento del mismo día


def dato_sospechoso(cierre: pd.Series, ahora: datetime) -> str | None:
    if (viejo := (ahora - cierre.index[-1].to_pydatetime()).days) > DATO_VIEJO:
        return f"el último dato es de hace {viejo} días"
    salto, normal = 100 * abs(np.log(cierre.iloc[-1] / cierre.iloc[-2])), medidor_simple(cierre.iloc[:-1])
    if salto > SALTO * normal:
        return f"se ha movido un {salto:.1f} % en un día, {salto / normal:.0f} veces lo normal"
    return None


def sin_medidor(n: str, d: Dia) -> str | None:
    """El robot no cambia de medidor por su cuenta: si el que toca no está, ese mercado no decide."""
    if n not in MEDIDOR_BUENO:
        return None
    ultimo = d.mercados[n].cierre.index[-1]
    if n in d.medidores and ultimo in d.medidores[n].index and np.isfinite(x := d.medidores[n][ultimo]) and x > 0:
        return None
    return "falta su medidor de riesgo"


def decidir(libro: Libro, w: Monedero, d: Dia, ahora: datetime) -> list[str]:
    """Una decisión por mercado con datos nuevos. Devuelve los avisos."""
    e, avisos = libro.estado, []
    jefe = JefeDeCartera(medidores=d.medidores)
    dias_anio = {n: 365 if n == "BTCEUR" else 252 for n in ACTIVOS}
    jefe.empezar(dias_anio)
    jefe._opinion.update(e["opiniones"])
    jefe._mueve.update(e["mueve"])                       # si hoy falta un mercado, su parte sigue reservada
    malos = {}
    for n in ACTIVOS:
        if n not in d.mercados:
            malos[n] = "no hay datos"
        elif aviso := dato_sospechoso(d.mercados[n].cierre, ahora) or sin_medidor(n, d):
            malos[n] = aviso
    for n, m in d.mercados.items():
        if n not in malos:
            jefe.ver(n, m.cierre)
    e["mueve"] = {n: x for n, x in jefe._mueve.items() if np.isfinite(x)}
    ocupado = sum(abs(w.fraccion(n)) for n in ACTIVOS)
    for n in ACTIVOS:
        if n in malos:
            avisos.append(f"{ACTIVOS[n]}: hoy no decide ({malos[n]})")
            continue
        cierre = d.mercados[n].cierre
        hasta = str(cierre.index[-1].date())
        if e["decidido"].get(n) == hasta:                                        # sin datos nuevos, la decisión anterior sigue en pie
            continue
        opinion, actual = senal(n, cierre), w.fraccion(n)
        orden = jefe.decidir(n, opinion, actual, ocupado)
        if orden is None:
            e["pendientes"].pop(n, None)
        else:
            e["pendientes"][n] = {"fraccion": orden[0], "motivo": orden[1], "decidida": ahora.isoformat()}
        e["opiniones"][n], e["decidido"][n] = opinion, hasta
        libro.filas["decisiones"].append({"decidida_utc": ahora.isoformat()[:16], "mercado": n, "datos_hasta": hasta, "cierre": round(float(cierre.iloc[-1]), 5), "opinion": opinion,
                                          "movimiento_pct": round(float(jefe._mueve[n] / np.sqrt(dias_anio[n])), 4), "parte_actual": round(actual, 5),
                                          "parte_deseada": round(orden[0], 5) if orden else round(actual, 5), "accion": orden[1] if orden else "nada"})
    return avisos


def frenar(libro: Libro, w: Monedero, ahora: datetime) -> str | None:
    """Freno automático: si la cuenta cae demasiado, vende todo y se pausa."""
    e = libro.estado
    caida = 1 - w.capital / e["maximo"]
    if caida < FRENO:
        return None
    e["pendientes"] = {n: {"fraccion": 0.0, "motivo": "freno", "decidida": ahora.isoformat()} for n in ACTIVOS if w.unidades[n]}
    texto = f"Freno: la cuenta ha caído un {caida:.1%} desde su máximo. Se vende todo y se para hasta que se revise."
    (libro.carpeta / "PAUSA").write_text(texto + "\nPara reanudar, borra este archivo.\n", encoding="utf-8")
    return texto


def paso(d: Dia, ahora: datetime, carpeta: Path = CARPETA) -> tuple[Libro, Monedero, list[str]]:
    """Un día del robot, de principio a fin. Repetirlo el mismo día no cambia nada."""
    libro = Libro(carpeta)
    ayer = fecha(ahora) - timedelta(days=1)
    if libro.estado is None:
        libro.estado = {"inicio": ahora.isoformat(), "al_dia": str(ayer.date()), "maximo": CAPITAL, "efectivo": CAPITAL, "gastos": 0.0, "unidades": dict.fromkeys(ACTIVOS, 0.0),
                        "precios": {n: float(d.mercados[n].cierre.iloc[-1]) if n in d.mercados else 1.0 for n in ACTIVOS}, "pendientes": {}, "opiniones": {}, "decidido": {}, "mueve": {},
                        "vela": {n: str(d.mercados[n].cierre.index[-1].date()) if n in d.mercados else str(ayer.date()) for n in ACTIVOS}, "cerrado": [CAPITAL, 0.0]}
    e = libro.estado
    w = Monedero(e["efectivo"], {n: COSTES[n] for n in ACTIVOS})
    w.unidades.update(e["unidades"])
    w.precios.update(e["precios"])
    w.gastos = e["gastos"]
    ponerse_al_dia(libro, w, d, ayer)
    avisos = []
    if (libro.carpeta / "PAUSA").exists():
        avisos.append("En pausa: no se decide nada. " + (libro.carpeta / "PAUSA").read_text(encoding="utf-8").split("\n")[0])
    elif aviso := frenar(libro, w, ahora):
        avisos.append(aviso)
    else:
        avisos += decidir(libro, w, d, ahora)
    e.update(efectivo=w.efectivo, unidades=dict(w.unidades), precios=dict(w.precios), gastos=w.gastos, ultima=ahora.isoformat())
    libro.guardar()
    return libro, w, avisos


# ------------------------------------------------------------ datos de verdad
def tipo_de_interes(nombre: str, pedir, laborables: bool, ahora: datetime, carpeta: Path) -> tuple[pd.Series, str | None]:
    """Un tipo de interés, o el último que se guardó si la fuente no responde. Cambian poco: con uno de hace días basta."""
    copia = Path(carpeta) / f"tipo_{nombre}.csv"
    try:
        s = data.limpiar(pedir(), laborables)[0].close
        copia.parent.mkdir(parents=True, exist_ok=True)
        s.iloc[-900:].to_csv(copia, lineterminator="\n")
        return s, None
    except Exception as e:                               # noqa: BLE001
        if not copia.exists() or (dias := max(0, (ahora - datetime.fromtimestamp(copia.stat().st_mtime, timezone.utc)).days)) > TIPO_VIEJO:
            raise
        log.warning("%s: se usa la copia de hace %d días (%s)", nombre, dias, str(e)[:120])
        return pd.read_csv(copia, index_col=0, parse_dates=True).close, f"El tipo de interés ({nombre}) no se ha podido descargar: se usa el de hace {dias} {'día' if dias == 1 else 'días'}"


def traer(ahora: datetime, carpeta: Path = CARPETA) -> tuple[Dia, list[str]]:
    from src.medidor import _insistir, previsto_al_cerrar, velas_al_dia
    avisos, velas = [], {}
    letras, a1 = tipo_de_interes("letras", lambda: _insistir(lambda: data._yahoo("^IRX")), True, ahora, carpeta)
    euribor, a2 = tipo_de_interes("euribor", lambda: _insistir(lambda: data._fred("IR3TIB01EZM156N")), False, ahora, carpeta)
    for a in filter(None, (a1, a2)):                     # no impide decidir: solo se apunta
        log.info(a)
    for n in ACTIVOS:
        try:                                             # si falla un mercado, los demás siguen
            v = velas_al_dia(n)
            velas[n] = v if "open" in v else v.assign(open=v.close, high=v.close, low=v.close)
        except Exception as e:                           # noqa: BLE001
            log.exception("%s: sin datos", n)
            avisos.append(f"{ACTIVOS[n]}: {str(e)[:120]}")
    mercados = {n: construir_mercado(n, v.close, letras, euribor) for n, v in velas.items()}
    fechas = pd.date_range(fecha(ahora) - timedelta(days=400), fecha(ahora))
    horas = _insistir(_horas_bitstamp)

    def precio_btc(momento: datetime):
        h = horas[horas.index >= momento]
        return (h.index[0].to_pydatetime(), float(h.iloc[0])) if len(h) and momento >= horas.index[0] else None
    medidores = {}
    for n in MEDIDOR_BUENO & set(velas):
        try:
            medidores[n] = previsto_al_cerrar(n, velas[n])
        except Exception:                                # noqa: BLE001  (decidir() verá que falta y avisará)
            log.exception("%s: sin medidor de riesgo", n)
    return Dia(mercados, velas, interes_euros(fechas, euribor), precio_btc, medidores), avisos


def _horas_bitstamp(dias=40) -> pd.Series:
    """Precio de apertura de cada hora de Bitcoin en Bitstamp."""
    import ccxt
    ex = ccxt.bitstamp({"enableRateLimit": True, "requests_trust_env": True})
    v = ex.fetch_ohlcv("BTC/EUR", "1h", since=ex.milliseconds() - dias * 86_400_000, limit=1000)
    return pd.Series({pd.Timestamp(x[0], unit="ms", tz="UTC"): float(x[1]) for x in v}).sort_index()


# ------------------------------------------------------------ para leer
def _n(x, d=2):
    return f"{x:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "−")


def escribir_hoy(libro: Libro, w: Monedero, avisos: list[str], ahora: datetime):
    e, dec, ops = libro.estado, libro.leer("decisiones"), libro.leer("operaciones")
    dice = {1.0: "comprar", 0.0: "fuera", -1.0: "apostar a que baja"}
    L = ["# El robot, hoy", "", f"*Actualizado el {ahora.astimezone().strftime('%d-%m-%Y a las %H:%M')}. **Dinero ficticio.** No es una recomendación de inversión.*", "",
         f"**La cuenta: {_n(w.capital)} €** (empezó con {_n(CAPITAL, 0)} € el {pd.Timestamp(e['inicio']).strftime('%d-%m-%Y')}). Con los cierres del {pd.Timestamp(e['al_dia']).strftime('%d-%m-%Y')}.", "",
         "| Mercado | El analista dice | Tiene ahora | Orden pendiente |", "|---|---|---|---|"]
    for n, nombre in ACTIVOS.items():
        p = e["pendientes"].get(n)
        L.append(f"| {nombre} | {dice.get(e['opiniones'].get(n), '—')} | {_n(w.valor(n))} € ({_n(100 * w.fraccion(n), 0)} %) | {('llegar al ' + _n(100 * p['fraccion'], 0) + ' % de la cuenta') if p else 'ninguna'} |")
    L += [f"| Guardado | | {_n(w.capital - sum(abs(w.valor(n)) for n in ACTIVOS))} € | |", "", "*Un número negativo es una apuesta a que baja.*"]
    if len(ops):
        L += ["", "## Últimas operaciones", "", "| Mercado | Cuándo (UTC) | Euros | Precio | Comisión |", "|---|---|---|---|---|"]
        L += [f"| {ACTIVOS[o.mercado]} | {o.ejecutada_utc.replace('T', ' ')} | {_n(o.euros)} | {_n(o.precio, 4 if o.mercado == 'EURUSD' else 0)} | {_n(o.comision)} € |" for o in ops.tail(6).itertuples()]
    dias = dec.decidida_utc.str[:10].nunique() if len(dec) else 0
    L += ["", f"Lleva {dias} {'día' if dias == 1 else 'días'} decidiendo. La revisión es a las 8 semanas. Antes, si gana o pierde no dice nada, y después, casi tampoco."]
    if avisos:
        L += ["", "## Avisos", ""] + [f"- {a}" for a in avisos]
    (libro.carpeta / "hoy.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def comparar(d: Dia, carpeta: Path = CARPETA) -> pd.DataFrame:
    """El simulador, por las mismas fechas que ha vivido el robot."""
    from src.engine import AnalistaDeTabla
    from src.engine.cartera import simular_cartera
    cuenta = Libro(carpeta).leer("cuenta")
    inicio = pd.Timestamp(cuenta.fecha.iloc[0], tz="UTC")
    entrada = {}
    for n, m in d.mercados.items():
        pos = cruce_medias(m.cierre, 50, 200)
        entrada[n] = (m, AnalistaDeTabla(pos if n == "EURUSD" else pos.clip(lower=0)), d.velas[n][["open", "high", "low", "close"]].reindex(m.cierre.index))
    jefe = JefeDeCartera(medidores={n: t.reindex(d.mercados[n].cierre.index) for n, t in d.medidores.items()})
    s = simular_cartera(entrada, jefe, caja=d.caja, capital=CAPITAL, desde=inicio).diario
    t = pd.DataFrame({"robot": cuenta.set_index(pd.to_datetime(cuenta.fecha, utc=True)).capital, "simulador": s.capital}).dropna()
    return t.assign(diferencia_pct=100 * (t.robot / t.simulador - 1))


def ejecutar() -> int:
    ensayo = "--ensayo" in sys.argv
    carpeta = CARPETA / "ensayo" if ensayo else CARPETA
    carpeta.mkdir(parents=True, exist_ok=True)
    if ensayo:                                           # cada ensayo empieza de cero, sin tocar la cuenta de verdad
        for f in ("estado.json", "decisiones.csv", "operaciones.csv", "cuenta.csv", "PAUSA"):
            (carpeta / f).unlink(missing_ok=True)
    logging.basicConfig(filename=carpeta / "robot.log", level=logging.INFO, encoding="utf-8", format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    estado = Libro(carpeta).estado
    if estado and "--comparar" not in sys.argv and estado["ultima"][:10] == datetime.now(timezone.utc).strftime("%Y-%m-%d") and not estado.get("repetir"):
        return 0                                         # hoy ya ha pasado y no le faltaba nada
    from src.certificados import preparar_certificados
    preparar_certificados()
    d, faltan = traer(datetime.now(timezone.utc), carpeta)
    if "--comparar" in sys.argv:
        print(comparar(d, carpeta).round(3).to_string())
        return 0
    ahora = datetime.now(timezone.utc)                   # la decisión es de ahora, no de cuando empezó la descarga
    libro, w, avisos = paso(d, ahora, carpeta)
    # Si falta un mercado o la vela de ayer (festivo o retraso de la fuente), el siguiente intento del día lo vuelve a mirar
    ayer = fecha(ahora) - timedelta(days=1)
    libro.estado["repetir"] = bool(faltan) or any(libro.estado["vela"][n] < str(ayer.date()) for n in ACTIVOS if n == "BTCEUR" or ayer.day_of_week < 5)
    libro.guardar()
    escribir_hoy(libro, w, faltan + avisos, ahora)
    try:                                                 # el panel es solo para mirar: si falla, el robot sigue
        from src import panel
        panel.escribir(carpeta, d.velas, faltan + avisos)
    except Exception:                                    # noqa: BLE001
        log.exception("No se ha podido rehacer el panel")
    log.info("Cuenta %.2f | pendientes %s | avisos %s", w.capital, {n: round(p["fraccion"], 3) for n, p in libro.estado["pendientes"].items()}, faltan + avisos)
    return 1 if faltan or avisos else 0


def ejecutar_avisando() -> int:
    """Si algo inesperado lo tumba, queda escrito en robot.log y se ve en el panel. Una hora después lo vuelve a intentar."""
    try:
        return ejecutar()
    except Exception as e:                               # noqa: BLE001
        carpeta = CARPETA / "ensayo" if "--ensayo" in sys.argv else CARPETA
        log.exception("El robot se ha parado")
        try:
            from src import panel
            panel.escribir(carpeta, None, [f"Hoy todavía no ha podido decidir ({str(e)[:120]}). Lo intenta cada hora hasta las 22:45."])
        except Exception:                                # noqa: BLE001
            log.exception("Tampoco se ha podido avisar en el panel")
        return 2


if __name__ == "__main__":
    if sys.stdout is not None:                           # con pythonw no hay consola
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(ejecutar_avisando())
