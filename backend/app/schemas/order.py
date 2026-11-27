"""Schéma Pydantic des commandes (lecture seule : les commandes viennent du seed)."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models.order import OrderStatus


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    client_id: int
    status: OrderStatus
    amount: Decimal
    ordered_at: datetime
    delivered_at: datetime | None
