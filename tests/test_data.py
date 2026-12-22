import pandas as pd
import pytest

from src import data


def test_limpieza():
    idx = pd.to_datetime(["2024-01-05", "2024-01-05", "2024-01-06", "2024-01-08"])
    df = pd.DataFrame({"open": [1, 1, 1, 2.0], "high": [2, 2, 2, 1.0], "low": [1, 1, 1, 1.0], "close": [1, 1.5, 1, 2.0]}, index=idx)
    limpio, parte = data.limpiar(df, solo_laborables=True)
    assert parte["duplicados"] == 1 and parte["fin_de_semana"] == 1 and parte["H_o_L_imposibles"] == 1
    assert len(limpio) == 2 and limpio.high.iloc[-1] == 2 and str(limpio.index.tz) == "UTC"


@pytest.mark.skipif(not (data.LIMPIOS / "NDX.parquet").exists(), reason="datos sin descargar")
def test_el_test_esta_bajo_llave(monkeypatch):
    monkeypatch.delenv("ABRIR_TEST", raising=False)
    assert data.cargar("NDX").index.max() < data.INICIO_TEST
    with pytest.raises(PermissionError):
        data.cargar("NDX", incluir_test=True)
