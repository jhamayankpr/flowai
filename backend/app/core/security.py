import hashlib
from typing import Any, Dict, Optional

from cryptography.fernet import Fernet, InvalidToken
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def decode_nextauth_jwt(token: str) -> Optional[Dict[str, Any]]:
    import json

    settings = get_settings()
    for secret in [settings.nextauth_secret]:
        for alg in ("HS256", "RS256"):
            try:
                return jwt.decode(
                    token,
                    secret,
                    algorithms=[alg],
                    options={"verify_aud": False, "verify_iss": False},
                )
            except JWTError:
                continue
    return None


def get_subject_from_jwt(token: str) -> Optional[str]:
    payload = decode_nextauth_jwt(token)
    if not payload:
        return None
    return str(payload.get("sub") or payload.get("id") or "")


async def get_or_create_user_from_jwt(
    session: AsyncSession, claims: Dict[str, Any]
) -> User:
    sub = str(claims.get("sub") or claims.get("id") or "")
    email = str(claims.get("email") or claims.get("preferred_username") or "")
    name = str(claims.get("name") or email or "User")
    picture = str(claims.get("picture") or "")

    result = await session.execute(select(User).where(User.github_id == sub))
    user = result.scalar_one_or_none()
    if user:
        if email and user.email != email:
            user.email = email
        if name and user.name != name:
            user.name = name
        if picture and user.avatar_url != picture:
            user.avatar_url = picture
        await session.commit()
        await session.refresh(user)
        return user

    user = User(
        github_id=sub,
        email=email or f"{sub}@users.noreply.github.com",
        name=name,
        avatar_url=picture or None,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


def fernet() -> Optional[Fernet]:
    s = get_settings()
    if not s.flowai_encryption_key:
        return None
    key = s.flowai_encryption_key.encode("utf-8")
    try:
        return Fernet(key)
    except (ValueError, TypeError):
        return None


def encrypt_secret(plain: str) -> str:
    f = fernet()
    if f is not None:
        return f.encrypt(plain.encode("utf-8")).decode("utf-8")
    digest = hashlib.sha256(plain.encode("utf-8")).hexdigest()
    return f"plain:{digest}:{plain}"


def decrypt_api_key_stored(s: str) -> str:
    f = fernet()
    if s.startswith("plain:"):
        parts = s.split(":", 2)
        return parts[2] if len(parts) == 3 else ""
    if f is None:
        return s
    try:
        return f.decrypt(s.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return ""
