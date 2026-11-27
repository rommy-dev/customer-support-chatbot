"""Opérations sur les utilisateurs, partagées par les routes et le script de seed."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User, UserRole


class EmailAlreadyUsedError(Exception):
    """Levée quand on tente de créer un compte avec un email déjà enregistré."""


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.strip().lower()))


def create_user(
    db: Session,
    *,
    name: str,
    email: str,
    password: str,
    role: UserRole = UserRole.CLIENT,
    is_available: bool = False,
) -> User:
    """Crée un utilisateur avec un mot de passe haché ; l'email est normalisé."""
    if get_user_by_email(db, email) is not None:
        raise EmailAlreadyUsedError(email)

    user = User(
        name=name,
        email=email.strip().lower(),
        password_hash=hash_password(password),
        role=role,
        is_available=is_available,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
