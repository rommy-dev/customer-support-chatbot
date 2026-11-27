"""Routes d'authentification : inscription, connexion, profil courant."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.core.security import create_access_token, verify_password
from app.models.user import User, UserRole
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserRead
from app.services.user_service import (
    EmailAlreadyUsedError,
    create_user,
    get_user_by_email,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _token_response(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id, user.role.value),
        user=UserRead.model_validate(user),
    )


@router.post(
    "/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED
)
def register(data: RegisterRequest, db: DbSession) -> TokenResponse:
    """Inscription publique, réservée aux clients. Le client est connecté directement."""
    try:
        user = create_user(
            db,
            name=data.name,
            email=data.email,
            password=data.password,
            role=UserRole.CLIENT,  # forcé : agents et admins sont créés par un admin
        )
    except EmailAlreadyUsedError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Cet email est déjà utilisé"
        ) from None
    return _token_response(user)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: DbSession) -> TokenResponse:
    user = get_user_by_email(db, data.email)
    # Même message que l'email existe ou non : on ne révèle pas les comptes existants.
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Email ou mot de passe incorrect"
        )
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Compte désactivé")
    return _token_response(user)


@router.get("/me", response_model=UserRead)
def me(current_user: CurrentUser) -> User:
    return current_user
