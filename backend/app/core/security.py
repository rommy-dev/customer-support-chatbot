"""Sécurité : hachage des mots de passe (argon2) et jetons d'accès JWT."""

from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

# Jeton confié à Rasa pour le suivi de commande : lecture des commandes, rien d'autre.
ORDERS_SCOPE = "orders:read"
ORDERS_TOKEN_MINUTES = 2

# Configuration recommandée par pwdlib : argon2id
_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return _password_hash.verify(password, hashed)


def create_access_token(user_id: int, role: str) -> str:
    """Jeton signé contenant l'identifiant (`sub`) et le rôle de l'utilisateur."""
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_orders_token(user_id: int) -> str:
    """Jeton de courte durée et de portée limitée (le tracker Rasa le conserve)."""
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "scope": ORDERS_SCOPE,
        "iat": now,
        "exp": now + timedelta(minutes=ORDERS_TOKEN_MINUTES),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str, *, scope: str | None = None) -> dict[str, Any]:
    """Vérifie la signature et l'expiration ; lève `jwt.InvalidTokenError` sinon.

    Un jeton à portée limitée n'est accepté que si la route demande cette `scope`.
    """
    payload = jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "exp"]},
    )
    if payload.get("scope") not in (None, scope):
        raise jwt.InvalidTokenError("Ce jeton n'autorise pas cette action")
    return payload
