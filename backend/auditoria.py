import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Request

CARPETA_LOGS = Path(__file__).parent / "logs"
CARPETA_LOGS.mkdir(exist_ok=True)

logger = logging.getLogger("seguridad")
logger.setLevel(logging.INFO)
logger.propagate = False
if not logger.handlers:
    manejador = logging.FileHandler(CARPETA_LOGS / "security.log", encoding="utf-8")
    manejador.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(manejador)


def registrar(evento: str, request: Request | None = None, **datos):
    entrada = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event": evento,
    }
    if request and request.client:
        entrada["ip"] = request.client.host
    entrada.update(datos)
    logger.info(json.dumps(entrada, ensure_ascii=False))
