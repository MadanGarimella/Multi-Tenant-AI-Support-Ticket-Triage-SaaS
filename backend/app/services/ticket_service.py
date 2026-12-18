import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import get_redis
from app.models.comment import TicketComment
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.user import User, UserRole
from app.repositories.ticket_repo import TicketRepository
from app.schemas.ticket import CommentCreate, TicketCreate, TicketUpdate
from app.services.ai_service import generate_contextual_draft, triage_ticket_with_ai


class TicketService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = TicketRepository(db)

    async def _invalidate_analytics_cache(self, tenant_id: uuid.UUID) -> None:
        redis = await get_redis()
        if redis is not None:
            try:
                await redis.delete(f"analytics:summary:{tenant_id}")
            except Exception:
                pass

    async def create_ticket(self, user: User, data: TicketCreate) -> Ticket:
        triage = await triage_ticket_with_ai(data.title, data.description)
        ticket = await self.repo.create(
            tenant_id=user.tenant_id,
            created_by_id=user.id,
            title=data.title,
            description=data.description,
            priority=triage.priority,
            category=triage.category,
            ai_summary=triage.ai_summary,
            ai_suggested_reply=triage.ai_suggested_reply,
        )
        await self._invalidate_analytics_cache(user.tenant_id)
        return ticket

    async def list_tickets(
        self,
        user: User,
        status_filter: TicketStatus | None = None,
        priority_filter: TicketPriority | None = None,
        search: str | None = None,
    ) -> list[Ticket]:
        created_by_id = user.id if user.role == UserRole.CUSTOMER else None
        return await self.repo.list_tickets(
            tenant_id=user.tenant_id,
            created_by_id=created_by_id,
            status=status_filter,
            priority=priority_filter,
            search=search,
        )

    async def get_ticket(self, user: User, ticket_id: uuid.UUID) -> Ticket:
        ticket = await self.repo.get_by_id(
            ticket_id=ticket_id,
            tenant_id=user.tenant_id,
            include_comments=True,
        )
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ticket not found.",
            )
        if user.role == UserRole.CUSTOMER and ticket.created_by_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customers can only view their own tickets.",
            )
        return ticket

    async def update_ticket(
        self,
        user: User,
        ticket_id: uuid.UUID,
        data: TicketUpdate,
    ) -> Ticket:
        if user.role == UserRole.CUSTOMER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only support agents or admins can update tickets.",
            )
        ticket = await self.repo.get_by_id(ticket_id=ticket_id, tenant_id=user.tenant_id)
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ticket not found.",
            )

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(ticket, field, value)

        await self.db.flush()
        await self._invalidate_analytics_cache(user.tenant_id)
        return ticket

    async def add_comment(
        self,
        user: User,
        ticket_id: uuid.UUID,
        data: CommentCreate,
    ) -> TicketComment:
        ticket = await self.get_ticket(user, ticket_id)
        if data.is_internal and user.role == UserRole.CUSTOMER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customers cannot post internal notes.",
            )
        comment = await self.repo.add_comment(
            ticket_id=ticket.id,
            tenant_id=user.tenant_id,
            author_id=user.id,
            body=data.body,
            is_internal=data.is_internal,
        )
        return comment

    async def regenerate_ai_draft(self, user: User, ticket_id: uuid.UUID) -> Ticket:
        if user.role == UserRole.CUSTOMER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only support agents or admins can generate AI drafts.",
            )
        ticket = await self.get_ticket(user, ticket_id)
        thread_messages = [
            f"[{'Internal' if c.is_internal else 'Public'}] {c.body}"
            for c in ticket.comments
        ]
        draft = await generate_contextual_draft(
            title=ticket.title,
            description=ticket.description,
            thread_messages=thread_messages,
        )
        ticket.ai_suggested_reply = draft
        await self.db.flush()
        return ticket
