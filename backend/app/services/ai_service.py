import logging
from google import genai
from google.genai import types

from app.core.config import settings
from app.models.ticket import TicketPriority
from app.schemas.ticket import AITriageResult

logger = logging.getLogger(__name__)


def _fallback_triage(title: str, description: str) -> AITriageResult:
    text = f"{title} {description}".lower()
    if any(k in text for k in ("invoice", "billing", "charge", "payment", "refund", "plan")):
        category = "Billing"
    elif any(k in text for k in ("login", "password", "account", "sso", "2fa", "access")):
        category = "Account"
    elif any(k in text for k in ("feature", "request", "enhancement", "would love", "roadmap")):
        category = "Feature Request"
    else:
        category = "Technical"

    if any(k in text for k in ("outage", "down", "urgent", "critical", "production", "500")):
        priority = TicketPriority.URGENT
    elif any(k in text for k in ("broken", "error", "fail", "cannot", "blocked")):
        priority = TicketPriority.HIGH
    elif category == "Feature Request":
        priority = TicketPriority.LOW
    else:
        priority = TicketPriority.MEDIUM

    return AITriageResult(
        priority=priority,
        category=category,
        ai_summary=f"Customer reported a {category.lower()} issue: {title[:120]}",
        ai_suggested_reply=(
            "Thank you for reaching out to TriageFlow Support. "
            "We have received your request and a support specialist is reviewing the details. "
            "We will follow up with an update shortly."
        ),
    )


async def triage_ticket_with_ai(title: str, description: str) -> AITriageResult:
    if not settings.GEMINI_API_KEY:
        return _fallback_triage(title, description)

    prompt = (
        "You are an expert SaaS customer support triage assistant. "
        "Analyze the following support ticket and classify its priority "
        "(LOW, MEDIUM, HIGH, URGENT), category (Billing, Technical, Account, Feature Request), "
        "provide a concise 1-2 sentence ai_summary, and a helpful, empathetic ai_suggested_reply.\n\n"
        f"Title: {title}\n"
        f"Description: {description}"
    )

    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = await client.aio.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AITriageResult,
                temperature=0.2,
            ),
        )
        if response.parsed is not None:
            return response.parsed
        if response.text:
            return AITriageResult.model_validate_json(response.text)
    except Exception as exc:
        logger.warning("Gemini AI triage failed, using fallback: %s", exc)

    return _fallback_triage(title, description)


async def generate_contextual_draft(
    title: str,
    description: str,
    thread_messages: list[str],
) -> str:
    if not settings.GEMINI_API_KEY:
        return (
            f"Hi there,\n\nThank you for the update regarding '{title}'. "
            "Our team has reviewed the conversation history and is actively working on this for you. "
            "Please let us know if you have any additional details to share.\n\nBest regards,\nSupport Team"
        )

    thread_text = "\n".join(thread_messages) if thread_messages else "No replies yet."
    prompt = (
        "You are an expert SaaS support agent. Draft a clear, empathetic, and actionable "
        "reply to the customer based on the ticket and full conversation thread below.\n\n"
        f"Ticket Title: {title}\n"
        f"Description: {description}\n\n"
        f"Conversation Thread:\n{thread_text}"
    )

    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = await client.aio.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.4),
        )
        if response.text:
            return response.text.strip()
    except Exception as exc:
        logger.warning("Gemini AI draft generation failed, using fallback: %s", exc)

    return (
        f"Hi there,\n\nThank you for your patience regarding '{title}'. "
        "We are reviewing the latest details in your thread and will provide a resolution shortly.\n\n"
        "Best regards,\nSupport Team"
    )
