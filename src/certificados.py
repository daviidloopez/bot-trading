"""Certificados HTTPS: usar también los certificados raíz en los que confía Windows.

Por qué hace falta: algunos antivirus (AVG, Avast...) inspeccionan el tráfico HTTPS
y lo vuelven a firmar con un certificado propio. Windows confía en él, pero Python
trae su propia lista (el paquete `certifi`) y rechaza la conexión.

Qué hacemos: juntar las dos listas en un archivo local (ignorado por Git).
La verificación HTTPS NO se desactiva en ningún momento.
"""
import os
import ssl
import sys
from pathlib import Path

import certifi

RUTA = Path(__file__).resolve().parent.parent / "data" / "raw" / "ca_local.pem"
OID_SERVIDOR = "1.3.6.1.5.5.7.3.1"  # "este certificado vale para identificar servidores web"


def preparar_certificados() -> str:
    """Crea el archivo de certificados y lo anuncia a las librerías de red."""
    pem = Path(certifi.where()).read_text(encoding="utf-8")
    if sys.platform == "win32":
        for cert, codificacion, uso in ssl.enum_certificates("ROOT"):
            if codificacion == "x509_asn" and (uso is True or OID_SERVIDOR in uso):
                pem += "\n" + ssl.DER_cert_to_PEM_cert(cert)
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    RUTA.write_text(pem, encoding="utf-8")
    # Solo afecta a este proceso de Python, no a la configuración del ordenador
    for variable in ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"):
        os.environ[variable] = str(RUTA)
    return str(RUTA)
