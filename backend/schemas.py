"""API identity, company and assessment payloads."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from backend.finance import Input


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=12, max_length=128)


class Registration(Credentials):
    name: str = Field(min_length=1, max_length=120)


class AccountUpdate(Input):
    name: str = Field(min_length=1, max_length=120)


class CompanyInput(Input):
    name: str = Field(min_length=1, max_length=160)
    industry: str = Field(min_length=1, max_length=100)
    country: str = Field(pattern=r"^[A-Z]{2}$")
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    size: Literal["micro", "small", "medium", "other"] = "small"


class CompanyPatch(Input):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    industry: str | None = Field(default=None, min_length=1, max_length=100)
    country: str | None = Field(default=None, pattern=r"^[A-Z]{2}$")
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    size: Literal["micro", "small", "medium", "other"] | None = None


class AssessmentRequest(Input):
    statement_id: str = Field(min_length=36, max_length=36)
    model_version: str | None = Field(default=None, max_length=120)
