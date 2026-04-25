from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_nextauth_jwt, get_or_create_user_from_jwt
from app.db.database import get_session
from app.models import User

security = HTTPBearer(auto_error=False)


async def get_bearer_token(
    cred: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> str:
    if not cred or not cred.scheme.lower() == "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated"
        )
    return cred.credentials


async def get_current_user(
    session: AsyncSession = Depends(get_session),
    token: str = Depends(get_bearer_token),
) -> User:
    claims = decode_nextauth_jwt(token)
    if not claims:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        )
    return await get_or_create_user_from_jwt(session, claims)
