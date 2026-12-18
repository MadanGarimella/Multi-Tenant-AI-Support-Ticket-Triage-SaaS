import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.ticket import TicketPriority, TicketStatus


class AITriageResult(BaseModel):
    priority: TicketPriority
    category: Literal["Billing", "Technical", "Account", "Feature Request"]
    ai_summary: str
    ai_suggested_reply: str


class TicketCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=5)


class TicketUpdate(BaseModel):
    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    assigned_to_id: uuid.UUID | None = None
    category: str | None = None
    ai_suggested_reply: str | None = None


class CommentCreate(BaseModel):
    body: str = Field(..., min_length=1)
    is_internal: bool = False


class CommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ticket_id: uuid.UUID
    tenant_id: uuid.UUID
    author_id: uuid.UUID
    author_name: str | None = None
    author_role: str | None = None
    body: str
    is_internal: bool
    created_at: datetime


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    created_by_id: uuid.UUID
    assigned_to_id: uuid.UUID | None
    title: str
    description: str
    status: TicketStatus
    priority: TicketPriority
    category: str
    ai_summary: str | None
    ai_suggested_reply: str | None
    created_at: datetime
    updated_at: datetime


class TicketDetailResponse(TicketResponse):
    comments: list[CommentResponse] = []
