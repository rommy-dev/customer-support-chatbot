"""Dépendances FastAPI partagées par les routes."""

from collections.abc import Iterator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import decode_access_token
from app.models.user import User


def get_db() -> Iterator[Session]:
    """Une session SQLAlchemy par requête, fermée automatiquement à la fin."""
    with SessionLocal() as db:
        yield db


DbSession = Annotated[Session, Depends(get_db)]

# auto_error=False : on renvoie nous-mêmes un 401 (et non un 403) si le header manque.
_bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    """Lit `Authorization: Bearer <jeton>` et renvoie l'utilisateur connecté."""
    if credentials is None:
        raise _unauthorized("Authentification requise")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise _unauthorized("Jeton invalide ou expiré") from None

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise _unauthorized("Utilisateur introuvable ou désactivé")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
