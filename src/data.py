"""Datos: descarga, limpieza, validación y carga.

Uso desde la terminal (descarga todo y guarda en data/processed):
    python -m src.data            (usa lo ya descargado)
    python -m src.data --forzar   (vuelve a descargar)

Uso desde otro script:
    from src.data import cargar
    df = cargar("NDX")        # columnas: open high low close volume

EL TEST ESTÁ BAJO LLAVE: `cargar` corta los datos en INICIO_TEST. Para abrirlo hay
que definir a propósito la variable de entorno ABRIR_TEST, y solo se hace una vez.
"""
import io
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
CRUDOS = RAIZ / "data" / "raw"
LIMPIOS = RAIZ / "data" / "processed"

INICIO_TEST = pd.Timestamp("2025-01-01", tz="UTC")   # los 2 últimos años: no se miran
FRASE_LLAVE = "abrir-una-sola-vez"

# nombre interno -> símbolo en Yahoo
YAHOO = {"EURUSD": "EURUSD=X", "NDX": "^NDX", "BTCEUR": "BTC-EUR", "QQQ": "QQQ", "TBILL": "^IRX"}
ACTIVOS = ["EURUSD", "BTCEUR", "NDX"]
DIAS_ANIO = {"EURUSD": 252, "NDX": 252, "QQQ": 252, "BTCEUR": 365}  # BTC cotiza todos los días


# ---------------------------------------------------------------- descargas
def _yahoo(simbolo: str) -> pd.DataFrame:
    import yfinance as yf
    df = yf.download(simbolo, period="max", interval="1d", progress=False,
                     auto_adjust=False, multi_level_index=False)
    if df.empty:
        raise RuntimeError(f"Yahoo no ha devuelto datos de {simbolo}")
    return df.rename(columns=lambda c: c.lower().replace(" ", "_"))


def _exchange(nombre: str, desde: str) -> pd.DataFrame:
    """Velas diarias de BTC/EUR de un exchange real, pidiéndolas por páginas."""
    import ccxt
    ex = getattr(ccxt, nombre)({"enableRateLimit": True, "requests_trust_env": True})
    t, filas = ex.parse8601(desde + "T00:00:00Z"), []
    while t < ex.milliseconds():
        pagina = ex.fetch_ohlcv("BTC/EUR", "1d", since=t, limit=1000)
        if not pagina:
            t += 200 * 86_400_000        # aún no cotizaba: avanzar
            continue
        filas += pagina
        t = max(t, pagina[-1][0]) + 86_400_000
    df = pd.DataFrame(filas, columns=["t", "open", "high", "low", "close", "volume"])
    df.index = pd.to_datetime(df.pop("t"), unit="ms")
    return df


def _horarias(desde: str = "2016-04-16") -> pd.DataFrame:
    """Velas de 1 hora de BTC/EUR en Bitstamp, SOLO hasta el inicio del test. Por tramos en paralelo."""
    import ccxt
    cortes = pd.date_range(desde, INICIO_TEST.tz_localize(None), periods=7)

    def tramo(k):
        ex = ccxt.bitstamp({"enableRateLimit": True, "requests_trust_env": True})
        t, fin, filas = int(cortes[k].timestamp() * 1000), int(cortes[k + 1].timestamp() * 1000), []
        while t < fin:
            pagina = ex.fetch_ohlcv("BTC/EUR", "1h", since=t, limit=1000)
            pagina = [v for v in pagina if t <= v[0] < fin]
            filas += pagina
            t = pagina[-1][0] + 3_600_000 if pagina else t + 1000 * 3_600_000
        return filas
    with ThreadPoolExecutor(6) as grupo:
        filas = [f for r in grupo.map(tramo, range(6)) for f in r]
    df = pd.DataFrame(filas, columns=["t", "open", "high", "low", "close", "volume"])
    df.index = pd.to_datetime(df.pop("t"), unit="ms", utc=True)
    return df[~df.index.duplicated()].sort_index()


def cargar_horarias() -> pd.DataFrame:
    """Velas horarias de BTC (descarga la primera vez)."""
    ruta = CRUDOS / "BTC_1H.parquet"
    if not ruta.exists():
        from src.certificados import preparar_certificados
        preparar_certificados()
    df = _con_cache("BTC_1H", _horarias, False)
    return df[df.index < INICIO_TEST]


def _bce(serie: str) -> pd.DataFrame:
    """Serie estadística del Banco Central Europeo (API pública, sin clave)."""
    import requests
    grupo, clave = serie.split(".", 1)
    r = requests.get(f"https://data-api.ecb.europa.eu/service/data/{grupo}/{clave}",
                     params={"format": "csvdata"}, timeout=25)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), usecols=["TIME_PERIOD", "OBS_VALUE"])
    df.index = pd.to_datetime(df.pop("TIME_PERIOD"))
    return df.rename(columns={"OBS_VALUE": "close"}).dropna()


def _fred(serie: str) -> pd.DataFrame:
    """Serie de la Reserva Federal de San Luis (CSV público, sin clave)."""
    import requests
    r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": serie}, timeout=25)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), na_values=".")
    df.index = pd.to_datetime(df.pop(df.columns[0]))
    return df.set_axis(["close"], axis=1).dropna()


def _con_cache(nombre: str, funcion, forzar: bool) -> pd.DataFrame:
    """Si ya se descargó, se lee del disco. Así un fallo de red no obliga a repetirlo todo."""
    ruta = CRUDOS / f"{nombre}.parquet"
    if ruta.exists() and not forzar:
        return pd.read_parquet(ruta)
    df = funcion()
    df.to_parquet(ruta)
    return df


# ---------------------------------------------------------------- limpieza
def limpiar(df: pd.DataFrame, solo_laborables: bool) -> tuple[pd.DataFrame, dict]:
    """Ordena, quita duplicados, pone UTC y arregla velas imposibles. Devuelve también un parte."""
    df = df.copy()
    df.index = pd.DatetimeIndex(df.index).tz_localize("UTC") if df.index.tz is None else df.index.tz_convert("UTC")
    df.index = df.index.normalize()
    df.index.name = "fecha"
    parte = {"filas_crudas": len(df), "duplicados": int(df.index.duplicated().sum())}
    df = df[~df.index.duplicated(keep="last")].sort_index()
    # La vela de hoy no ha terminado: su "cierre" todavía no existe
    df = df[df.index < pd.Timestamp.now(tz="UTC").normalize()]
    if solo_laborables:
        finde = df.index.day_of_week >= 5
        parte["fin_de_semana"] = int(finde.sum())
        df = df[~finde]
    if "open" in df.columns:
        ohlc = ["open", "high", "low", "close"]
        malas = df[ohlc].isna().any(axis=1) | (df[ohlc] <= 0).any(axis=1)
        parte["vacias_o_no_positivas"] = int(malas.sum())
        df = df[~malas]
        techo, suelo = df[["open", "close"]].max(axis=1), df[["open", "close"]].min(axis=1)
        parte["H_o_L_imposibles"] = int(((df.high < techo) | (df.low > suelo)).sum())
        df["high"], df["low"] = df[ohlc].max(axis=1), df[ohlc].min(axis=1)
    parte["filas_limpias"] = len(df)
    parte["desde"], parte["hasta"] = str(df.index[0].date()), str(df.index[-1].date())
    parte["mayor_hueco_dias"] = int(df.index.to_series().diff().dt.days.max())
    return df, parte


def descargar_todo(forzar: bool = False) -> dict:
    from src.certificados import preparar_certificados
    preparar_certificados()
    CRUDOS.mkdir(parents=True, exist_ok=True)
    LIMPIOS.mkdir(parents=True, exist_ok=True)
    tareas = {
        "BTC_BITSTAMP": lambda: _exchange("bitstamp", "2016-01-01"),
        "BTC_BINANCE": lambda: _exchange("binance", "2020-01-01"),
        "BCE_EURUSD": lambda: _bce("EXR.D.USD.EUR.SP00.A"),
        "EURIBOR3M": lambda: _fred("IR3TIB01EZM156N"),
    }

    def tanda_yahoo():      # en serie: yfinance no lleva bien varias descargas a la vez
        salida = {}
        for nombre, simbolo in YAHOO.items():
            salida[nombre] = _con_cache(nombre, lambda: _yahoo(simbolo), forzar)
            time.sleep(0.2)
        return salida

    with ThreadPoolExecutor(5) as grupo:
        f_yahoo = grupo.submit(tanda_yahoo)
        otros = {n: grupo.submit(_con_cache, n, f, forzar) for n, f in tareas.items()}
        crudos = f_yahoo.result() | {n: f.result() for n, f in otros.items()}

    partes = {}
    for nombre, df in crudos.items():
        limpio, partes[nombre] = limpiar(df, solo_laborables=not nombre.startswith(("BTC", "EURIBOR")))
        limpio.to_parquet(LIMPIOS / f"{nombre}.parquet")
    return partes


# ---------------------------------------------------------------- carga
def cargar(nombre: str, incluir_test: bool = False) -> pd.DataFrame:
    """Lee los datos limpios. Sin permiso explícito, corta antes de INICIO_TEST."""
    ruta = LIMPIOS / f"{nombre}.parquet"
    if not ruta.exists():
        raise FileNotFoundError(f"Falta {ruta.name}. Ejecuta antes: python -m src.data")
    df = pd.read_parquet(ruta)
    if incluir_test:
        if os.environ.get("ABRIR_TEST") != FRASE_LLAVE:
            raise PermissionError("El periodo de test está bajo llave (ver experimentos/protocolo.md).")
        return df
    return df[df.index < INICIO_TEST]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(pd.DataFrame(descargar_todo("--forzar" in sys.argv)).T.to_string())
