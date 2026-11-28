"""Consultation des commandes (suivi de commande par le client, le bot ou un agent)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Order, User, UserRole
from app.services.errors import NotFoundError


def get_order_for_user(db: Session, order_id: str, user: User) -> Order:
    """Un client ne voit que ses commandes ; une commande d'un autre client est « introuvable »."""
    order = db.get(Order, order_id.strip().upper())
    if order is None or (user.role is UserRole.CLIENT and order.client_id != user.id):
        raise NotFoundError("Commande introuvable")
    return order


def list_orders(
    db: Session, user: User, *, client_id: int | None = None
) -> list[Order]:
    """Les plus récentes d'abord. Le filtre `client_id` est réservé aux agents et à l'admin."""
    query = select(Order)
    if user.role is UserRole.CLIENT:
        query = query.where(Order.client_id == user.id)
    elif client_id is not None:
        query = query.where(Order.client_id == client_id)
    return list(db.scalars(query.order_by(Order.ordered_at.desc())))
