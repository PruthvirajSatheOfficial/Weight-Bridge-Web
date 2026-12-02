import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from database import get_db, users

SECRET_KEY = os.getenv("SECRET_KEY")
TOKEN_EXPIRE_MINUTES = int(
    os.getenv("TOKEN_EXPIRE_MINUTES", "480")
)

bearer_scheme = HTTPBearer()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)

    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        310000,
    )

    return (
        base64.urlsafe_b64encode(salt).decode()
        + "."
        + base64.urlsafe_b64encode(derived).decode()
    )


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_part, hash_part = stored_hash.split(".", 1)

        salt = base64.urlsafe_b64decode(salt_part)
        expected = base64.urlsafe_b64decode(hash_part)

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            310000,
        )

        return hmac.compare_digest(actual, expected)

    except (ValueError, TypeError):
        return False


def create_access_token(user_id: int, role: str) -> str:
    payload = {
        "sub": user_id,
        "role": role,
        "exp": int(time.time())
        + TOKEN_EXPIRE_MINUTES * 60,
    }

    encoded = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode()
    ).decode().rstrip("=")

    signature = hmac.new(
        SECRET_KEY.encode(),
        encoded.encode(),
        hashlib.sha256,
    ).hexdigest()

    return f"{encoded}.{signature}"


def decode_access_token(token: str) -> dict:
    try:
        encoded, signature = token.rsplit(".", 1)

        expected_signature = hmac.new(
            SECRET_KEY.encode(),
            encoded.encode(),
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(
            signature,
            expected_signature,
        ):
            raise ValueError("Invalid token signature")

        padded = encoded + "=" * (-len(encoded) % 4)

        payload = json.loads(
            base64.urlsafe_b64decode(padded)
        )

        if payload["exp"] < int(time.time()):
            raise ValueError("Token expired")

        return payload

    except (ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    ),
    connection=Depends(get_db),
):
    payload = decode_access_token(credentials.credentials)

    user = connection.execute(
        select(users).where(users.c.id == payload["sub"])
    ).mappings().first()

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User no longer exists",
        )

    return dict(user)


def require_admin(current_user=Depends(get_current_user)):
    if current_user["role"] != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail="Administrator access required",
        )

    return current_user
