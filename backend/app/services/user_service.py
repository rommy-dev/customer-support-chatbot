"""Opérations sur les utilisateurs, partagées par les routes et le script de seed."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.domain.state_machine import ConversationState
from app.models import Conversation
from app.models.user import User, UserRole
from app.services.errors import ConflictError, NotFoundError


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


def deactivation_blocker(db: Session, user: User, *, actor: User) -> str | None:
    """Pourquoi ce compte ne peut pas être désactivé maintenant (`None` s'il le peut).

    - son propre compte : il reste ainsi toujours au moins un administrateur actif ;
    - un conseiller : tant qu'il suit des conversations, ses clients seraient bloqués ;
    - un client : tant qu'un conseiller est attendu ou lui répond. Avec l'assistant seul,
      la désactivation est permise (la conversation expirera, RM3).
    """
    if user.id == actor.id:
        return "Votre propre compte"
    if user.role is UserRole.AGENT:
        column, states = Conversation.agent_id, (ConversationState.EN_COURS_AGENT,)
        reason = "Conversations en cours à clôturer"
    elif user.role is UserRole.CLIENT:
        column = Conversation.client_id
        states = (ConversationState.EN_ATTENTE_AGENT, ConversationState.EN_COURS_AGENT)
        reason = "Demande en cours avec un conseiller"
    else:
        return None
    busy = db.scalar(
        select(Conversation.id).where(column == user.id, Conversation.state.in_(states)).limit(1)
    )
    return reason if busy is not None else None


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("Utilisateur introuvable")
    return user


def list_users(db: Session) -> list[User]:
    """Tous les comptes, par ordre alphabétique."""
    return list(db.scalars(select(User).order_by(User.name, User.id)))


def set_active(db: Session, user_id: int, is_active: bool, *, actor: User) -> User:
    """Désactive ou réactive un compte. On ne supprime jamais : le journal garde ses auteurs."""
    user = get_user(db, user_id)
    if not is_active:
        reason = deactivation_blocker(db, user, actor=actor)
        if reason is not None:
            raise ConflictError(f"Désactivation impossible : {reason.lower()}")
        user.is_available = False  # sort de l'affectation automatique (RM2)
    user.is_active = is_active
    db.commit()
    db.refresh(user)
    return user
