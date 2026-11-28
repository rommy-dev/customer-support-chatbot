"""Remplit la base avec les données de démo de Tsenako (boutique fictive).

Lancement depuis backend/ (après `uv run alembic upgrade head`) :

    uv run python -m scripts.seed

Option `--if-empty` : ne fait rien si la base contient déjà des conversations (écrites
au dernier commit du seed : un seed interrompu est donc relancé). C'est ce
que lance le conteneur Docker du backend à chaque démarrage, pour remplir la base au
premier lancement sans effacer les données des lancements suivants.

Attention : le script VIDE les tables avant de les remplir. Il peut donc être relancé
autant de fois que nécessaire pour revenir à un état de démo propre. Chaque table reçoit
au moins 10 enregistrements (exigence du cahier des charges).
"""

import sys
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import delete, func, inspect, select
from sqlalchemy.orm import Session

from app.core.database import Base, SessionLocal, engine
from app.models import (
    Conversation,
    ConversationEvent,
    Escalation,
    Message,
    Order,
    OrderStatus,
    User,
    UserRole,
)
from app.services.user_service import create_user
from scripts.demo_conversations import build_demo_conversations
from scripts.timeline import ago

# Mots de passe des comptes de démo (fictifs, repris dans le README).
DEMO_PASSWORDS: dict[UserRole, str] = {
    UserRole.ADMIN: "Admin2026!",
    UserRole.AGENT: "Agent2026!",
    UserRole.CLIENT: "Client2026!",
}


@dataclass(frozen=True)
class DemoUser:
    name: str
    email: str
    role: UserRole
    days_ago: float  # ancienneté du compte, en jours de démo (voir scripts/timeline.py)
    is_available: bool = False
    is_active: bool = True


# Adresses fictives : aucun email n'est jamais envoyé par l'application.
DEMO_USERS: tuple[DemoUser, ...] = (
    # Administrateurs
    DemoUser("Ny Aina Rommy", "admin-rom@tsenako.mg", UserRole.ADMIN, 60),
    DemoUser("Suzanno", "admin-suz@tsenako.mg", UserRole.ADMIN, 59),
    # Agents : 3 disponibles, 1 indisponible (pour montrer l'affectation RM2)
    DemoUser("Fanja Rakotomalala", "fanja@tsenako.mg", UserRole.AGENT, 45, True),
    DemoUser("Tiana Randria", "tiana@tsenako.mg", UserRole.AGENT, 40, True),
    DemoUser("Voahirana Razafy", "voahirana@tsenako.mg", UserRole.AGENT, 30, True),
    DemoUser("Mamy Rasolofo", "mamy@tsenako.mg", UserRole.AGENT, 20, False),
    # Clients (le dernier est désactivé, pour montrer le refus de connexion)
    DemoUser("Rova Rakoto", "rova.rakoto@exemple.mg", UserRole.CLIENT, 28),
    DemoUser("Nirina Rabe", "nirina.rabe@exemple.mg", UserRole.CLIENT, 25),
    DemoUser("Haja Ranaivo", "haja.ranaivo@exemple.mg", UserRole.CLIENT, 21),
    DemoUser("Soa Rasoanaivo", "soa.rasoanaivo@exemple.mg", UserRole.CLIENT, 14),
    DemoUser("Lova Andriamanana", "lova.andriamanana@exemple.mg", UserRole.CLIENT, 24),
    DemoUser("Toky Ravelo", "toky.ravelo@exemple.mg", UserRole.CLIENT, 26),
    DemoUser(
        "Miora Rajaonarison",
        "miora.rajaonarison@exemple.mg",
        UserRole.CLIENT,
        35,
        is_active=False,
    ),
)


@dataclass(frozen=True)
class DemoOrder:
    id: str
    client: str  # début de l'email du client
    status: OrderStatus
    amount: int  # en ariary
    days_ago: float
    delivered_days_ago: float | None = None


DEMO_ORDERS: tuple[DemoOrder, ...] = (
    DemoOrder("CMD-10002", "rova", OrderStatus.LIVREE, 89_000, 20, 17),
    DemoOrder("CMD-10004", "haja", OrderStatus.LIVREE, 35_000, 10, 7),
    DemoOrder("CMD-10007", "rova", OrderStatus.EXPEDIEE, 152_000, 3),
    DemoOrder("CMD-10009", "miora", OrderStatus.LIVREE, 64_500, 30, 20),
    DemoOrder("CMD-10011", "nirina", OrderStatus.LIVREE, 45_000, 11, 9),
    DemoOrder("CMD-10015", "soa", OrderStatus.LIVREE, 27_900, 4, 0.5),
    DemoOrder("CMD-10019", "nirina", OrderStatus.EN_PREPARATION, 210_000, 1),
    DemoOrder("CMD-10023", "haja", OrderStatus.EXPEDIEE, 18_500, 4),
    DemoOrder("CMD-10027", "soa", OrderStatus.ANNULEE, 99_000, 13),
    DemoOrder("CMD-10031", "lova", OrderStatus.LIVREE, 74_000, 17, 14),
    DemoOrder("CMD-10036", "lova", OrderStatus.EXPEDIEE, 129_000, 8),
    DemoOrder("CMD-10040", "toky", OrderStatus.EN_PREPARATION, 12_000, 0.3),
    DemoOrder("CMD-10042", "toky", OrderStatus.LIVREE, 56_000, 22, 18),
    DemoOrder("CMD-10045", "rova", OrderStatus.EN_PREPARATION, 8_500, 0.4),
    DemoOrder("CMD-10048", "haja", OrderStatus.ANNULEE, 345_000, 6),
    # Commande de l'exemple de la landing page (« où en est ma commande » → CMD-10234).
    DemoOrder("CMD-10234", "rova", OrderStatus.EXPEDIEE, 95_000, 2),
)

# Ordre de suppression : les tables enfants d'abord (clés étrangères).
TABLES_TO_RESET = (ConversationEvent, Escalation, Message, Conversation, Order, User)


@dataclass(frozen=True)
class SeedResult:
    users: list[User]
    orders: list[Order]
    conversations: list[Conversation]


def reset(db: Session) -> None:
    for model in TABLES_TO_RESET:
        db.execute(delete(model))
    db.commit()


def seed_users(db: Session) -> list[User]:
    users: list[User] = []
    for demo in DEMO_USERS:
        user = create_user(
            db,
            name=demo.name,
            email=demo.email,
            password=DEMO_PASSWORDS[demo.role],
            role=demo.role,
            is_available=demo.is_available,
        )
        user.created_at = ago(demo.days_ago)
        user.is_active = demo.is_active
        users.append(user)
    db.commit()
    return users


def user_finder(users: list[User]) -> Callable[[str], User]:
    """`find("rova")` → le compte dont l'email commence par « rova »."""
    by_key = {user.email.split("@")[0].split(".")[0]: user for user in users}
    return lambda key: by_key[key]


def seed_orders(db: Session, find: Callable[[str], User]) -> list[Order]:
    orders = [
        Order(
            id=demo.id,
            client_id=find(demo.client).id,
            status=demo.status,
            amount=Decimal(demo.amount),
            ordered_at=ago(demo.days_ago),
            delivered_at=(
                ago(demo.delivered_days_ago)
                if demo.delivered_days_ago is not None
                else None
            ),
        )
        for demo in DEMO_ORDERS
    ]
    db.add_all(orders)
    db.commit()
    return orders


def seed(db: Session) -> SeedResult:
    """Remet la base dans l'état de démo et renvoie les données créées."""
    reset(db)
    users = seed_users(db)
    find = user_finder(users)
    orders = seed_orders(db, find)
    conversations = build_demo_conversations(db, find)
    db.commit()
    return SeedResult(users=users, orders=orders, conversations=conversations)


def count_rows(db: Session) -> dict[str, int]:
    return {
        table.name: db.scalar(select(func.count()).select_from(table))
        for table in Base.metadata.sorted_tables
    }


def _print_summary(db: Session, result: SeedResult) -> None:
    print("Enregistrements par table :")
    for table, count in count_rows(db).items():
        print(f"  {table:<20} {count:>4}")

    print(f"\n{len(result.users)} comptes de démo :\n")
    print(f"  {'Rôle':<7} {'Email':<32} {'Mot de passe':<13} Remarque")
    for user in result.users:
        if user.role is UserRole.AGENT:
            remark = "disponible" if user.is_available else "indisponible"
        else:
            remark = "" if user.is_active else "compte désactivé"
        password = DEMO_PASSWORDS[user.role]
        print(f"  {user.role.value:<7} {user.email:<32} {password:<13} {remark}")


def main() -> None:
    missing = [
        table.name
        for table in Base.metadata.sorted_tables
        if not inspect(engine).has_table(table.name)
    ]
    if missing:
        sys.exit(
            f"Tables absentes ({', '.join(missing)}) : "
            "lancez d'abord `uv run alembic upgrade head`."
        )
    with SessionLocal() as db:
        if "--if-empty" in sys.argv[1:] and db.scalar(
            select(func.count(Conversation.id))
        ):
            print("Base déjà remplie : seed ignoré (--if-empty).")
            return
        result = seed(db)
        _print_summary(db, result)


if __name__ == "__main__":
    main()
