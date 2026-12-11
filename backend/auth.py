"""Password and browser session primitives."""

import hashlib
import hmac
import secrets
import time
from datetime import timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import HTTPException, Request, Response
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from backend.database import Rate, Refresh, now

HASHER = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
DUMMY_HASH = HASHER.hash(secrets.token_hex(24))
REFRESH_DAYS = 7
COOKIE_PATH = "/api/v1/auth"
ISSUER = "sme-distress"
AUDIENCE = "sme-browser"


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def verify_password(password, hashed):
    try:
        return HASHER.verify(hashed, password)
    except VerificationError:
        return False


def access_token(user, config):
    current = now()
    return jwt.encode(
        {
            "sub": user.id,
            "exp": current + timedelta(minutes=10),
            "iat": current,
            "iss": ISSUER,
            "aud": AUDIENCE,
            "jti": secrets.token_hex(16),
        },
        config.jwt_secret,
        algorithm="HS256",
    )


def user_id(token, config):
    try:
        return jwt.decode(
            token,
            config.jwt_secret,
            algorithms=["HS256"],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={"require": ["exp", "iat", "sub", "jti"]},
        )["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Sign in to continue.") from None


def check_origin(request: Request, config):
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "Cross-site browser request blocked.")
    origin = request.headers.get("origin")
    if origin and origin not in config.cors_origins and origin != str(request.base_url).rstrip("/"):
        raise HTTPException(403, "Browser origin is not allowed.")


def issue(db, response: Response, user, config):
    token = secrets.token_urlsafe(48)
    db.add(
        Refresh(user_id=user.id, digest=digest(token), expires=now() + timedelta(days=REFRESH_DAYS))
    )
    response.set_cookie(
        "sme_session",
        token,
        max_age=REFRESH_DAYS * 86400,
        httponly=True,
        secure=config.cookie_secure,
        samesite="strict",
        path=COOKIE_PATH,
    )
    return {"access_token": access_token(user, config), "token_type": "bearer"}


def rate_limit(factory, secret, scope, identity, maximum):
    key = hmac.new(secret.encode(), f"{scope}:{identity}".encode(), "sha256").hexdigest()
    window = int(time.time()) // 60
    with factory.begin() as db:
        insert = postgres_insert if db.bind.dialect.name == "postgresql" else sqlite_insert
        query = insert(Rate).values(key=key, window=window, count=1)
        query = query.on_conflict_do_update(
            index_elements=[Rate.key, Rate.window], set_={"count": Rate.count + 1}
        ).returning(Rate.count)
        count = db.execute(query).scalar_one()
        if count == 1:
            db.execute(delete(Rate).where(Rate.window < window - 60))
    if count > maximum:
        raise HTTPException(
            429, "Too many attempts. Try again in one minute.", headers={"Retry-After": "60"}
        )
