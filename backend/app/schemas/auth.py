"""Schémas Pydantic des routes d'authentification."""

from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.user import UserRead


class _Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        # « Alice@Mail.com » et « alice@mail.com » désignent le même compte.
        return value.strip().lower()


class RegisterRequest(_Credentials):
    name: str = Field(min_length=2, max_length=100)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        return value.strip()


class LoginRequest(_Credentials):
    pass


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserRead
