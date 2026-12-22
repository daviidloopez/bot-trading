"""Descarga los pesos oficiales de Kronos en versiones fijas y comprueba su huella digital.

    python -m src.ml.descargar_kronos

El código oficial se clona aparte (licencia MIT):
    git clone https://github.com/shiyu-coder/Kronos externo/Kronos
    git -C externo/Kronos checkout 67b630e67f6a18c9e9be918d9b4337c960db1e9a
"""
import hashlib
import sys
from pathlib import Path

import requests

from src.certificados import preparar_certificados

DESTINO = Path(__file__).resolve().parent.parent.parent / "externo" / "modelos"
MODELOS = {
    "Kronos-small": ("901c26c1332695a2a8f243eb2f37243a37bea320", "b082dfcbd8e8c142a725c8bbb99781802f38fec81210e13479effb32b3c3e020"),
    "Kronos-Tokenizer-base": ("0e0117387f39004a9016484a186a908917e22426", "59d85f6af76a2c3b8240ea06cb21db4213b4eeca053f246b23e29cf832fc6bee"),
}


def huella(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest() if ruta.exists() else ""


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    preparar_certificados()
    for nombre, (version, sha) in MODELOS.items():
        carpeta = DESTINO / nombre
        carpeta.mkdir(parents=True, exist_ok=True)
        for archivo in ("config.json", "model.safetensors"):
            ruta = carpeta / archivo
            if ruta.exists() and (archivo == "config.json" or huella(ruta) == sha):
                continue
            r = requests.get(f"https://huggingface.co/NeoQuasar/{nombre}/resolve/{version}/{archivo}", timeout=60)
            r.raise_for_status()
            ruta.write_bytes(r.content)
        if huella(carpeta / "model.safetensors") != sha:
            raise SystemExit(f"{nombre}: la huella no coincide. No lo uses.")
        print(nombre, "correcto")
