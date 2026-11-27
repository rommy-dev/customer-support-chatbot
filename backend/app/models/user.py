"""Modèle User : clients, agents et administrateurs dans une seule table."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, utcnow


class UserRole(StrEnum):
    CLIENT = "client"
    AGENT = "agent"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            name="user_role",
            native_enum=False,  # stocké en VARCHAR + contrainte CHECK (portable SQLite)
            create_constraint=True,
            values_callable=lambda roles: [role.value for role in roles],
            length=20,
        ),
        default=UserRole.CLIENT,
    )
    # Disponibilité d'un agent pour recevoir une escalade (RM2). Sans effet pour les autres rôles.
    is_available: Mapped[bool] = mapped_column(Boolean, default=False)
    # Un compte désactivé ne peut plus se connecter.
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r} role={self.role}>"
