import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import ai_rate_limit, get_current_user, require_roles
from app.core.database import get_db
from app.models.ticket import TicketPriority, TicketStatus
from app.models.user import User, UserRole
from app.schemas.ticket import (
    CommentCreate,
    CommentResponse,
    TicketCreate,
    TicketDetailResponse,
    TicketResponse,
    TicketUpdate,
)
from app.services.ticket_service import TicketService

router = APIRouter(prefix="/tickets", tags=["Tickets"])


def _serialize_ticket_detail(ticket) -> TicketDetailResponse:
    comments = [
        CommentResponse(
            id=c.id,
            ticket_id=c.ticket_id,
            tenant_id=c.tenant_id,
            author_id=c.author_id,
            author_name=c.author.full_name if c.author else None,
            author_role=c.author.role.value if c.author else None,
            body=c.body,
            is_internal=c.is_internal,
            created_at=c.created_at,
        )
        for c in ticket.comments
    ]
    return TicketDetailResponse(
        id=ticket.id,
        tenant_id=ticket.tenant_id,
        created_by_id=ticket.created_by_id,
        assigned_to_id=ticket.assigned_to_id,
        title=ticket.title,
        description=ticket.description,
        status=ticket.status,
        priority=ticket.priority,
        category=ticket.category,
        ai_summary=ticket.ai_summary,
        ai_suggested_reply=ticket.ai_suggested_reply,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        comments=comments,
    )


@router.post(
    "",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(ai_rate_limit)],
)
async def create_ticket(
    payload: TicketCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TicketService(db)
    return await service.create_ticket(current_user, payload)


@router.get("", response_model=list[TicketResponse])
async def list_tickets(
    status_filter: TicketStatus | None = Query(default=None, alias="status"),
    priority_filter: TicketPriority | None = Query(default=None, alias="priority"),
    search: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TicketService(db)
    return await service.list_tickets(
        current_user,
        status_filter=status_filter,
        priority_filter=priority_filter,
        search=search,
    )


@router.get("/{ticket_id}", response_model=TicketDetailResponse)
async def get_ticket(
    ticket_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TicketService(db)
    ticket = await service.get_ticket(current_user, ticket_id)
    if current_user.role == UserRole.CUSTOMER:
        ticket.comments = [c for c in ticket.comments if not c.is_internal]
    return _serialize_ticket_detail(ticket)


@router.patch("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: uuid.UUID,
    payload: TicketUpdate,
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.AGENT)),
    db: AsyncSession = Depends(get_db),
):
    service = TicketService(db)
    return await service.update_ticket(current_user, ticket_id, payload)


@router.post(
    "/{ticket_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_comment(
    ticket_id: uuid.UUID,
    payload: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TicketService(db)
    comment = await service.add_comment(current_user, ticket_id, payload)
    return CommentResponse(
        id=comment.id,
        ticket_id=comment.ticket_id,
        tenant_id=comment.tenant_id,
        author_id=comment.author_id,
        author_name=current_user.full_name,
        author_role=current_user.role.value,
        body=comment.body,
        is_internal=comment.is_internal,
        created_at=comment.created_at,
    )


@router.post(
    "/{ticket_id}/ai-draft",
    response_model=TicketResponse,
    dependencies=[Depends(ai_rate_limit)],
)
async def regenerate_ai_draft(
    ticket_id: uuid.UUID,
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.AGENT)),
    db: AsyncSession = Depends(get_db),
):
    service = TicketService(db)
    return await service.regenerate_ai_draft(current_user, ticket_id)
