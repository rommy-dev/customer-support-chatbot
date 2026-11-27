"""Remplit la base avec les données de démo de Tsenako (boutique fictive).

Lancement depuis backend/ (après `uv run alembic upgrade head`) :

    uv run python -m scripts.seed

Attention : le script VIDE les tables avant de les remplir. Il peut donc être relancé
autant de fois que nécessaire pour revenir à un état de démo propre.
"""

import sys
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import delete, inspect
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, engine, now
from app.models.user import User, UserRole
from app.services.user_service import create_user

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
    days_ago: int  # ancienneté du compte, pour des dates de création réalistes
    is_available: bool = False
    is_active: bool = True


# Adresses fictives : aucun email n'est jamais envoyé par l'application.
DEMO_USERS: tuple[DemoUser, ...] = (
    # Administrateur
    DemoUser("Ny Aina Rommy", "admin@tsenako.mg", UserRole.ADMIN, 60),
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
    DemoUser("Lova Andriamanana", "lova.andriamanana@exemple.mg", UserRole.CLIENT, 9),
    DemoUser("Toky Ravelo", "toky.ravelo@exemple.mg", UserRole.CLIENT, 3),
    DemoUser(
        "Miora Rajaonarison",
        "miora.rajaonarison@exemple.mg",
        UserRole.CLIENT,
        1,
        is_active=False,
    ),
)


def reset(db: Session) -> None:
    """Vide les tables (les tables enfants d'abord quand d'autres modèles existeront)."""
    db.execute(delete(User))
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
        user.created_at = now() - timedelta(days=demo.days_ago)
        user.is_active = demo.is_active
        users.append(user)
    db.commit()
    return users


def seed(db: Session) -> list[User]:
    """Remet la base dans l'état de démo et renvoie les utilisateurs créés."""
    reset(db)
    return seed_users(db)


def _print_accounts(users: list[User]) -> None:
    print(f"{len(users)} utilisateurs créés :\n")
    print(f"  {'Rôle':<7} {'Email':<32} {'Mot de passe':<13} Remarque")
    for user in users:
        if user.role is UserRole.AGENT:
            remark = "disponible" if user.is_available else "indisponible"
        else:
            remark = "" if user.is_active else "compte désactivé"
        password = DEMO_PASSWORDS[user.role]
        print(f"  {user.role.value:<7} {user.email:<32} {password:<13} {remark}")


def main() -> None:
    if not inspect(engine).has_table("users"):
        sys.exit(
            "La table 'users' n'existe pas : lancez d'abord `uv run alembic upgrade head`."
        )
    with SessionLocal() as db:
        users = seed(db)
    _print_accounts(users)


if __name__ == "__main__":
    main()
