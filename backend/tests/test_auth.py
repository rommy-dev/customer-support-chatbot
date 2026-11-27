"""Tests de l'authentification : inscription, connexion, jetons et accès par rôle."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.api.deps import get_db, require_role
from app.core.config import settings
from app.core.security import decode_access_token
from app.models.user import User, UserRole
from tests.conftest import TEST_PASSWORD, auth_headers

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
ME_URL = "/api/auth/me"
ADMIN_USERS_URL = "/api/admin/users"

NEW_CLIENT = {
    "name": "Alice Rakoto",
    "email": "Alice@Test.com",
    "password": "motdepasse1",
}


# ── Inscription ──────────────────────────────────────────────────────────────


def test_register_creates_client_and_returns_token(client: TestClient) -> None:
    response = client.post(REGISTER_URL, json=NEW_CLIENT)

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "alice@test.com"  # email normalisé
    assert body["user"]["role"] == "client"
    assert "password_hash" not in body["user"]

    payload = decode_access_token(body["access_token"])
    assert payload["sub"] == str(body["user"]["id"])
    assert payload["role"] == "client"


def test_register_ignores_requested_role(client: TestClient) -> None:
    response = client.post(REGISTER_URL, json={**NEW_CLIENT, "role": "admin"})

    assert response.status_code == 201
    assert response.json()["user"]["role"] == "client"


def test_register_rejects_duplicate_email_case_insensitive(client: TestClient) -> None:
    client.post(REGISTER_URL, json=NEW_CLIENT)

    response = client.post(REGISTER_URL, json={**NEW_CLIENT, "email": "ALICE@test.com"})

    assert response.status_code == 409


@pytest.mark.parametrize(
    "overrides",
    [{"password": "court"}, {"email": "pas-un-email"}, {"name": "A"}],
    ids=["mot-de-passe-trop-court", "email-invalide", "nom-trop-court"],
)
def test_register_validates_input(client: TestClient, overrides: dict) -> None:
    response = client.post(REGISTER_URL, json={**NEW_CLIENT, **overrides})

    assert response.status_code == 422


def test_register_stores_creation_date_in_project_timezone(client: TestClient) -> None:
    response = client.post(REGISTER_URL, json=NEW_CLIENT)

    created_at = datetime.fromisoformat(response.json()["user"]["created_at"])
    assert created_at.utcoffset() == timedelta(hours=3)


# ── Connexion ────────────────────────────────────────────────────────────────


def test_login_succeeds_with_valid_credentials(client: TestClient, make_user) -> None:
    user = make_user(UserRole.AGENT)

    response = client.post(
        LOGIN_URL, json={"email": user.email.upper(), "password": TEST_PASSWORD}
    )

    assert response.status_code == 200
    assert response.json()["user"]["role"] == "agent"
    assert decode_access_token(response.json()["access_token"])["role"] == "agent"


def test_login_gives_same_error_for_wrong_password_and_unknown_email(
    client: TestClient, make_user
) -> None:
    user = make_user()

    wrong_password = client.post(
        LOGIN_URL, json={"email": user.email, "password": "mauvais-mdp"}
    )
    unknown_email = client.post(
        LOGIN_URL, json={"email": "inconnu@test.com", "password": TEST_PASSWORD}
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_login_refuses_inactive_account(client: TestClient, make_user, db) -> None:
    user = make_user()
    user.is_active = False
    db.commit()

    response = client.post(
        LOGIN_URL, json={"email": user.email, "password": TEST_PASSWORD}
    )

    assert response.status_code == 403


# ── Jeton et /me ─────────────────────────────────────────────────────────────


def test_me_returns_current_user(client: TestClient, make_user) -> None:
    user = make_user(UserRole.ADMIN)

    response = client.get(ME_URL, headers=auth_headers(user))

    assert response.status_code == 200
    assert response.json()["id"] == user.id
    assert response.json()["role"] == "admin"


def _token(sub: str, *, expires_in: timedelta, secret: str | None = None) -> str:
    payload = {"sub": sub, "role": "client", "exp": datetime.now(UTC) + expires_in}
    return jwt.encode(payload, secret or settings.jwt_secret, algorithm="HS256")


@pytest.mark.parametrize(
    "case",
    [
        "sans-header",
        "jeton-illisible",
        "jeton-expire",
        "mauvaise-signature",
        "utilisateur-inexistant",
    ],
)
def test_me_rejects_missing_or_invalid_token(
    client: TestClient, make_user, case: str
) -> None:
    user_id = str(make_user().id)
    tokens = {
        "jeton-illisible": "n-importe-quoi",
        "jeton-expire": _token(user_id, expires_in=timedelta(minutes=-1)),
        "mauvaise-signature": _token(
            user_id, expires_in=timedelta(hours=1), secret="autre-secret-" * 4
        ),
        "utilisateur-inexistant": _token("9999", expires_in=timedelta(hours=1)),
    }
    headers = {"Authorization": f"Bearer {tokens[case]}"} if case in tokens else {}

    response = client.get(ME_URL, headers=headers)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_rejects_token_of_deactivated_user(
    client: TestClient, make_user, db
) -> None:
    user = make_user()
    headers = auth_headers(user)
    user.is_active = False
    db.commit()

    assert client.get(ME_URL, headers=headers).status_code == 401


# ── Accès par rôle ───────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("role", "expected_status"),
    [(UserRole.CLIENT, 403), (UserRole.AGENT, 403), (UserRole.ADMIN, 201)],
)
def test_only_admin_can_create_accounts(
    client: TestClient, make_user, role: UserRole, expected_status: int
) -> None:
    current_user = make_user(role)
    new_agent = {
        "name": "Nouvel Agent",
        "email": "nouvel.agent@test.com",
        "password": "motdepasse1",
        "role": "agent",
        "is_available": True,
    }

    response = client.post(
        ADMIN_USERS_URL, json=new_agent, headers=auth_headers(current_user)
    )

    assert response.status_code == expected_status
    if expected_status == 201:
        assert response.json()["role"] == "agent"
        assert response.json()["is_available"] is True


def test_admin_route_requires_authentication(client: TestClient) -> None:
    assert client.post(ADMIN_USERS_URL, json={}).status_code == 401


def test_admin_cannot_create_duplicate_email(client: TestClient, make_user) -> None:
    admin = make_user(UserRole.ADMIN)
    existing = make_user(UserRole.AGENT)
    payload = {
        "name": "Doublon",
        "email": existing.email,
        "password": "motdepasse1",
        "role": "agent",
    }

    response = client.post(ADMIN_USERS_URL, json=payload, headers=auth_headers(admin))

    assert response.status_code == 409


@pytest.fixture
def staff_client(db) -> TestClient:
    """Petite application avec une route réservée aux agents et aux admins."""
    staff_app = FastAPI()

    @staff_app.get("/staff")
    def staff_only(
        user: Annotated[User, Depends(require_role(UserRole.AGENT, UserRole.ADMIN))],
    ) -> dict[str, str]:
        return {"role": user.role.value}

    staff_app.dependency_overrides[get_db] = lambda: db
    return TestClient(staff_app)


@pytest.mark.parametrize(
    ("role", "expected_status"),
    [(UserRole.CLIENT, 403), (UserRole.AGENT, 200), (UserRole.ADMIN, 200)],
)
def test_require_role_accepts_several_roles(
    staff_client: TestClient, make_user, role: UserRole, expected_status: int
) -> None:
    response = staff_client.get("/staff", headers=auth_headers(make_user(role)))

    assert response.status_code == expected_status
