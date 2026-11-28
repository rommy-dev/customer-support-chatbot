"""Les jetons passés dans l'URL du WebSocket n'apparaissent pas dans les journaux."""

import logging

from app.core.log_redaction import (
    RedactTokenFilter,
    install_token_redaction,
    redact,
)


def test_redact_masque_le_jeton_et_garde_le_reste():
    assert redact("/ws?token=eyJabc.def-ghi&x=1") == "/ws?token=***&x=1"
    assert redact("/api/orders") == "/api/orders"


def test_filtre_reecrit_les_arguments_du_message():
    record = logging.LogRecord(
        "uvicorn.error",
        logging.INFO,
        __file__,
        0,
        '%s - "WebSocket %s" [accepted]',
        ("172.18.0.5:45212", "/ws?token=eyJsecret"),
        None,
    )
    assert RedactTokenFilter().filter(record)
    assert "eyJsecret" not in record.getMessage()
    assert "/ws?token=***" in record.getMessage()


def test_journal_uvicorn_masque_le_jeton(caplog):
    install_token_redaction()
    install_token_redaction()  # idempotent
    logger = logging.getLogger("uvicorn.access")
    assert sum(isinstance(f, RedactTokenFilter) for f in logger.filters) == 1

    with caplog.at_level(logging.INFO, logger="uvicorn.access"):
        logger.info('%s - "WebSocket %s" %d', "10.0.0.2:1", "/ws?token=eyJsecret", 403)
    assert "eyJsecret" not in caplog.text
    assert "token=***" in caplog.text
