from __future__ import annotations

import uuid
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.security import encrypt_secret
from app.db.database import get_session
from app.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


class UserRead(BaseModel):
    id: uuid.UUID
    email: str
    name: str
    github_id: str
    avatar_url: Optional[str] = None

    model_config = {"from_attributes": True}


@router.get("/me", response_model=UserRead)
async def me(user: User = Depends(get_current_user)) -> User:
    return user


class ToolKeyUpdate(BaseModel):
    tavily: Optional[str] = None
    openai: Optional[str] = None


@router.put("/me/tool-keys", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def update_tool_keys(
    body: ToolKeyUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Response:
    creds: Dict[str, Any] = user.tool_credentials or {}
    if body.tavily is not None:
        creds["tavily"] = encrypt_secret(body.tavily) if body.tavily else ""
    if body.openai is not None:
        creds["openai"] = encrypt_secret(body.openai) if body.openai else ""
    user.tool_credentials = creds
    session.add(user)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
