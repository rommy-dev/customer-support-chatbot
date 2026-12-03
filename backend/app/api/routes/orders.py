"""Routes des commandes : suivi par le client (ses commandes) ou par le service client."""

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, DbSession, OrderReader
from app.models import Order
from app.schemas.order import OrderRead
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=list[OrderRead])
def list_orders(
    db: DbSession,
    user: CurrentUser,
    client_id: int | None = Query(
        None, description="Filtre réservé aux agents et à l'admin"
    ),
) -> list[Order]:
    return order_service.list_orders(db, user, client_id=client_id)


@router.get("/{order_id}", response_model=OrderRead)
def get_order(order_id: str, db: DbSession, user: OrderReader) -> Order:
    return order_service.get_order_for_user(db, order_id, user)
