from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator

from app.models.run import TaskStatus as TaskStatusE


class TaskRead(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    node_id: str
    status: str
    attempt_count: int
    output: Optional[Dict[str, Any]] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    last_error: Optional[str] = None

    model_config = {"from_attributes": True}

    @field_validator("status", mode="before")
    @classmethod
    def _ts(cls, v: object) -> str:
        if isinstance(v, TaskStatusE):
            return v.value
        if isinstance(v, str):
            return v
        return str(v)


class RunRead(BaseModel):
    id: uuid.UUID
    workflow_id: uuid.UUID
    status: str
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    total_tokens: int
    error: Optional[str] = None
    tasks: List[TaskRead] = Field(default_factory=list)

    model_config = {"from_attributes": True}

    @field_validator("status", mode="before")
    @classmethod
    def _rs(cls, v: object) -> str:
        from app.models.run import RunStatus as RunStatusE
        if isinstance(v, RunStatusE):
            return v.value
        if isinstance(v, str):
            return v
        return str(v)
