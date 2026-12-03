"""Masque les jetons dans les journaux d'uvicorn.

Le navigateur passe son JWT dans l'URL du WebSocket (`/ws?token=…`), et uvicorn écrit
cette URL complète dans ses journaux (« WebSocket /ws?token=eyJ… [accepted] »). Toute
personne qui lit les journaux pourrait réutiliser le jeton : on le remplace par `***`.
"""

import logging
import re

TOKEN_PATTERN = re.compile(r"(token=)[^&\s\"']+")
UVICORN_LOGGERS = ("uvicorn.access", "uvicorn.error")


def redact(text: str) -> str:
    return TOKEN_PATTERN.sub(r"\1***", text)


class RedactTokenFilter(logging.Filter):
    """Réécrit le message et ses arguments avant leur mise en forme."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(
                redact(arg) if isinstance(arg, str) else arg for arg in record.args
            )
        return True


def install_token_redaction() -> None:
    """Ajoute le filtre aux journaux d'uvicorn (une seule fois par logger)."""
    for name in UVICORN_LOGGERS:
        logger = logging.getLogger(name)
        if not any(isinstance(f, RedactTokenFilter) for f in logger.filters):
            logger.addFilter(RedactTokenFilter())
