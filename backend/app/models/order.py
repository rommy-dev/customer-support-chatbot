"""Modèle Order : commandes fictives des clients, consultées par le formulaire Rasa de suivi."""

import re
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.core.database import Base, TZDateTime, now, str_enum
from app.models.user import User

ORDER_ID_PATTERN = re.compile(
    r"^CMD-\d{5}$"
)  # même format que la regex `order_id` de Rasa


class OrderStatus(StrEnum):
    EN_PREPARATION = "en_preparation"
    EXPEDIEE = "expediee"
    LIVREE = "livree"
    ANNULEE = "annulee"


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (CheckConstraint("amount >= 0", name="amount_positive"),)

    id: Mapped[str] = mapped_column(String(9), primary_key=True)  # ex. CMD-10234
    client_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[OrderStatus] = mapped_column(
        str_enum(OrderStatus, "order_status"), default=OrderStatus.EN_PREPARATION
    )
    # Montant en ariary (MGA) ; Numeric évite les erreurs d'arrondi des flottants.
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    ordered_at: Mapped[datetime] = mapped_column(TZDateTime(), default=now)
    delivered_at: Mapped[datetime | None] = mapped_column(TZDateTime())

    client: Mapped[User] = relationship()

    @validates("id")
    def _validate_id(self, _key: str, value: str) -> str:
        if not ORDER_ID_PATTERN.match(value):
            raise ValueError(
                f"Identifiant de commande invalide : {value!r} (attendu CMD-12345)"
            )
        return value

    def __repr__(self) -> str:
        return f"<Order id={self.id} status={self.status}>"
