"""Erreurs métier levées par les services, traduites en réponses HTTP dans app/main.py.

Les services ne connaissent pas FastAPI : ils sont réutilisés par le WebSocket,
les abonnés du bus et le script de seed.
"""


class ServiceError(Exception):
    """Base des erreurs métier ; `message` est renvoyé tel quel au client (en français)."""

    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(ServiceError):
    status_code = 404


class ForbiddenError(ServiceError):
    status_code = 403


class ConflictError(ServiceError):
    """Action incompatible avec l'état actuel (ex. escalade déjà prise en charge)."""

    status_code = 409
