import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.comment import TicketComment
from app.models.ticket import Ticket, TicketPriority, TicketStatus


class TicketRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        tenant_id: uuid.UUID,
        created_by_id: uuid.UUID,
        title: str,
        description: str,
        priority: TicketPriority = TicketPriority.MEDIUM,
        category: str = "Technical",
        ai_summary: str | None = None,
        ai_suggested_reply: str | None = None,
    ) -> Ticket:
        ticket = Ticket(
            tenant_id=tenant_id,
            created_by_id=created_by_id,
            title=title,
            description=description,
            priority=priority,
            category=category,
            ai_summary=ai_summary,
            ai_suggested_reply=ai_suggested_reply,
        )
        self.db.add(ticket)
        await self.db.flush()
        return ticket

    async def get_by_id(
        self,
        ticket_id: uuid.UUID,
        tenant_id: uuid.UUID,
        include_comments: bool = False,
    ) -> Ticket | None:
        stmt = select(Ticket).where(
            Ticket.id == ticket_id,
            Ticket.tenant_id == tenant_id,
        )
        if include_comments:
            stmt = stmt.options(
                selectinload(Ticket.comments).selectinload(TicketComment.author)
            )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_tickets(
        self,
        tenant_id: uuid.UUID,
        created_by_id: uuid.UUID | None = None,
        status: TicketStatus | None = None,
        priority: TicketPriority | None = None,
        search: str | None = None,
    ) -> list[Ticket]:
        stmt = select(Ticket).where(Ticket.tenant_id == tenant_id)
        if created_by_id is not None:
            stmt = stmt.where(Ticket.created_by_id == created_by_id)
        if status is not None:
            stmt = stmt.where(Ticket.status == status)
        if priority is not None:
            stmt = stmt.where(Ticket.priority == priority)
        if search:
            pattern = f"%{search}%"
            stmt = stmt.where(
                or_(Ticket.title.ilike(pattern), Ticket.description.ilike(pattern))
            )
        stmt = stmt.order_by(Ticket.created_at.desc())
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def add_comment(
        self,
        ticket_id: uuid.UUID,
        tenant_id: uuid.UUID,
        author_id: uuid.UUID,
        body: str,
        is_internal: bool = False,
    ) -> TicketComment:
        comment = TicketComment(
            ticket_id=ticket_id,
            tenant_id=tenant_id,
            author_id=author_id,
            body=body,
            is_internal=is_internal,
        )
        self.db.add(comment)
        await self.db.flush()
        return comment

    async def get_analytics_counts(self, tenant_id: uuid.UUID) -> dict:
        status_rows = await self.db.execute(
            select(Ticket.status, func.count(Ticket.id))
            .where(Ticket.tenant_id == tenant_id)
            .group_by(Ticket.status)
        )
        status_counts = {row[0].value: row[1] for row in status_rows.all()}

        priority_rows = await self.db.execute(
            select(Ticket.priority, func.count(Ticket.id))
            .where(Ticket.tenant_id == tenant_id)
            .group_by(Ticket.priority)
        )
        priority_counts = {row[0].value: row[1] for row in priority_rows.all()}

        category_rows = await self.db.execute(
            select(Ticket.category, func.count(Ticket.id))
            .where(Ticket.tenant_id == tenant_id)
            .group_by(Ticket.category)
        )
        category_counts = {row[0]: row[1] for row in category_rows.all()}

        total = sum(status_counts.values())
        return {
            "total_tickets": total,
            "open_tickets": status_counts.get(TicketStatus.OPEN.value, 0),
            "in_progress_tickets": status_counts.get(TicketStatus.IN_PROGRESS.value, 0),
            "resolved_tickets": status_counts.get(TicketStatus.RESOLVED.value, 0),
            "closed_tickets": status_counts.get(TicketStatus.CLOSED.value, 0),
            "urgent_tickets": priority_counts.get(TicketPriority.URGENT.value, 0),
            "by_category": category_counts,
            "by_priority": priority_counts,
        }
