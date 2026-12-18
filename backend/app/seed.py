import asyncio
import logging

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.tenant import Tenant
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.user import User, UserRole

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


SAMPLE_TICKETS = [
    {
        "title": "Production API returning 500 on /webhooks/stripe",
        "description": "Since 09:15 UTC our Stripe webhook endpoint has been returning 500 Internal Server Error for all invoice.paid events.",
        "status": TicketStatus.OPEN,
        "priority": TicketPriority.URGENT,
        "category": "Technical",
        "ai_summary": "Customer is experiencing 500 errors on the Stripe webhook endpoint affecting invoice.paid events.",
        "ai_suggested_reply": "We are investigating the 500 errors on your /webhooks/stripe endpoint with high priority. Could you share the latest request ID from your Stripe dashboard?",
    },
    {
        "title": "Duplicate charge on October Enterprise invoice",
        "description": "Our billing statement shows two charges of $499 on October 1st. Please refund the duplicate transaction.",
        "status": TicketStatus.IN_PROGRESS,
        "priority": TicketPriority.HIGH,
        "category": "Billing",
        "ai_summary": "Customer reports a duplicate $499 charge on their October invoice and requests a refund.",
        "ai_suggested_reply": "Thank you for flagging this. I have escalated the duplicate $499 charge to our billing team and will confirm once the refund is issued.",
    },
    {
        "title": "Unable to configure Okta SAML SSO for new team members",
        "description": "When importing our Okta metadata XML, we get an 'Invalid ACS URL' validation error.",
        "status": TicketStatus.OPEN,
        "priority": TicketPriority.HIGH,
        "category": "Account",
        "ai_summary": "Customer encounters an Invalid ACS URL error while setting up Okta SAML SSO.",
        "ai_suggested_reply": "Please verify that your Okta ACS URL matches https://app.triageflow.io/sso/acs exactly without a trailing slash.",
    },
    {
        "title": "Add CSV export for monthly SLA analytics",
        "description": "It would be very helpful for our leadership team to export the monthly ticket analytics summary as a CSV.",
        "status": TicketStatus.OPEN,
        "priority": TicketPriority.LOW,
        "category": "Feature Request",
        "ai_summary": "Customer requests a CSV export option for the monthly SLA analytics dashboard.",
        "ai_suggested_reply": "Thanks for the suggestion! I have logged your request for CSV analytics exports with our product team.",
    },
    {
        "title": "Password reset email not arriving for @acme.io domain",
        "description": "Two of our new hires tried resetting their passwords but never received the reset email.",
        "status": TicketStatus.RESOLVED,
        "priority": TicketPriority.MEDIUM,
        "category": "Account",
        "ai_summary": "New hires on @acme.io are not receiving password reset emails.",
        "ai_suggested_reply": "We cleared a temporary suppression on your domain's mail relay. Please ask your team members to retry the password reset.",
    },
    {
        "title": "Dark mode contrast issue in Safari 17",
        "description": "In Safari 17 on macOS, the dropdown menu text is slightly hard to read against the background.",
        "status": TicketStatus.CLOSED,
        "priority": TicketPriority.LOW,
        "category": "Technical",
        "ai_summary": "Minor UI contrast issue reported in Safari 17 dropdown menus.",
        "ai_suggested_reply": "This styling issue has been fixed in our latest release. Please refresh your browser to see the updated contrast.",
    },
]


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Tenant).where(Tenant.slug == "acme-corp"))
        tenant = result.scalar_one_or_none()
        if not tenant:
            tenant = Tenant(name="Acme Corp", slug="acme-corp")
            db.add(tenant)
            await db.flush()
            logger.info("Created demo tenant: Acme Corp")

        users_spec = [
            ("admin@acme.io", "Admin123!", "Alice Admin", UserRole.ADMIN),
            ("agent@acme.io", "Agent123!", "Bob Agent", UserRole.AGENT),
            ("customer@acme.io", "Customer123!", "Charlie Customer", UserRole.CUSTOMER),
        ]
        user_map: dict[str, User] = {}
        for email, password, full_name, role in users_spec:
            res = await db.execute(select(User).where(User.email == email))
            user = res.scalar_one_or_none()
            if not user:
                user = User(
                    tenant_id=tenant.id,
                    email=email,
                    hashed_password=hash_password(password),
                    full_name=full_name,
                    role=role,
                )
                db.add(user)
                await db.flush()
                logger.info("Created demo user: %s (%s)", email, role.value)
            user_map[role.value] = user

        existing_tickets = await db.execute(
            select(Ticket).where(Ticket.tenant_id == tenant.id)
        )
        if not existing_tickets.scalars().first():
            customer = user_map[UserRole.CUSTOMER.value]
            agent = user_map[UserRole.AGENT.value]
            for item in SAMPLE_TICKETS:
                ticket = Ticket(
                    tenant_id=tenant.id,
                    created_by_id=customer.id,
                    assigned_to_id=agent.id if item["status"] != TicketStatus.OPEN else None,
                    title=item["title"],
                    description=item["description"],
                    status=item["status"],
                    priority=item["priority"],
                    category=item["category"],
                    ai_summary=item["ai_summary"],
                    ai_suggested_reply=item["ai_suggested_reply"],
                )
                db.add(ticket)
            logger.info("Seeded %d sample tickets for Acme Corp", len(SAMPLE_TICKETS))

        await db.commit()


if __name__ == "__main__":
    asyncio.run(seed())
