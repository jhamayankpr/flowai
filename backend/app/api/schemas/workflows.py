from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class WorkflowCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    definition: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("definition")
    @classmethod
    def has_nodes_key(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        if "nodes" not in v or "edges" not in v:
            v = {
                "nodes": v.get("nodes", []),
                "edges": v.get("edges", []),
            }
        if not isinstance(v.get("nodes"), list):
            raise ValueError("definition.nodes must be a list")
        if not isinstance(v.get("edges"), list):
            raise ValueError("definition.edges must be a list")
        return v


class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    definition: Optional[Dict[str, Any]] = None


class WorkflowRead(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    description: Optional[str] = None
    definition: Dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
