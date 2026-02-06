"""
Logging en JSON a archivo local para revisar requests, respuestas y llamadas a ePayco.
Salida: logs/epayco.json (una línea JSON por evento).
"""
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_FILE = LOG_DIR / "epayco.json"


class JsonFormatter(logging.Formatter):
    """Formatea cada registro como una línea JSON."""

    def format(self, record: logging.LogRecord) -> str:
        log_obj = {
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Incluir atributos extra en la raíz del JSON para fácil revisión
        if hasattr(record, "extra_data") and isinstance(record.extra_data, dict):
            for k, v in record.extra_data.items():
                try:
                    log_obj[k] = v
                except (TypeError, ValueError):
                    log_obj[k] = str(v)
        # Atributos estándar útiles
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_obj, ensure_ascii=False)


def setup_logging() -> logging.Logger:
    """Configura el logger raíz y devuelve el logger de la app."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    handler.setFormatter(JsonFormatter())

    root = logging.getLogger("epayco")
    root.setLevel(logging.DEBUG)
    root.handlers.clear()
    root.addHandler(handler)

    return root


def log_event(
    logger: logging.Logger,
    level: int,
    message: str,
    *,
    extra_data: dict | None = None,
    **kwargs: object,
) -> None:
    """Escribe un evento con datos extra en JSON (extra_data y kwargs se fusionan)."""
    data = dict(extra_data or {})
    data.update(kwargs)
    logger.log(level, message, extra={"extra_data": data})
