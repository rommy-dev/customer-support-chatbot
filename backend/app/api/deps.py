"""Dépendances FastAPI partagées par les routes."""

from collections.abc import Callable, Iterator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import ORDERS_SCOPE, decode_access_token
from app.models.user import User, UserRole


def get_db() -> Iterator[Session]:
    """Une session SQLAlchemy par requête, fermée automatiquement à la fin."""
    with SessionLocal() as db:
        yield db


DbSession = Annotated[Session, Depends(get_db)]


def get_session_factory() -> Callable[[], Session]:
    """Fabrique de sessions pour le WebSocket : une session par message reçu."""
    return SessionLocal


# auto_error=False : on renvoie nous-mêmes un 401 (et non un 403) si le header manque.
_bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


def _user_from_token(
    db: Session,
    credentials: HTTPAuthorizationCredentials | None,
    *,
    scope: str | None = None,
) -> User:
    if credentials is None:
        raise _unauthorized("Authentification requise")
    try:
        payload = decode_access_token(credentials.credentials, scope=scope)
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise _unauthorized("Jeton invalide ou expiré") from None

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise _unauthorized("Utilisateur introuvable ou désactivé")
    return user


def get_current_user(db: DbSession, credentials: Credentials) -> User:
    """Lit `Authorization: Bearer <jeton>` et renvoie l'utilisateur connecté."""
    return _user_from_token(db, credentials)


def get_order_reader(db: DbSession, credentials: Credentials) -> User:
    """Comme `get_current_user`, mais accepte aussi le jeton « commandes » de Rasa."""
    return _user_from_token(db, credentials, scope=ORDERS_SCOPE)


CurrentUser = Annotated[User, Depends(get_current_user)]
OrderReader = Annotated[User, Depends(get_order_reader)]


def require_role(*roles: UserRole) -> Callable[[User], User]:
    """Fabrique une dépendance qui n'autorise que les rôles donnés (403 sinon).

    Exemple : `admin: Annotated[User, Depends(require_role(UserRole.ADMIN))]`
    """
    allowed = set(roles)

    def _check_role(current_user: CurrentUser) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Accès refusé pour ce rôle",
            )
        return current_user

    return _check_role


AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
ClientUser = Annotated[User, Depends(require_role(UserRole.CLIENT))]
AgentUser = Annotated[User, Depends(require_role(UserRole.AGENT))]
# Personnel du service client : agents et administrateurs.
StaffUser = Annotated[User, Depends(require_role(UserRole.AGENT, UserRole.ADMIN))]
