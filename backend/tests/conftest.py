from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import app
from app.models.ticket import TicketPriority
from app.schemas.ticket import AITriageResult

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    async with session_maker() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        try:
            yield db_session
            await db_session.commit()
        except Exception:
            await db_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db

    mock_triage = AITriageResult(
        priority=TicketPriority.HIGH,
        category="Technical",
        ai_summary="Mocked AI summary for testing.",
        ai_suggested_reply="Mocked AI suggested reply.",
    )

    with (
        patch("app.services.ticket_service.triage_ticket_with_ai", new=AsyncMock(return_value=mock_triage)),
        patch("app.services.ticket_service.generate_contextual_draft", new=AsyncMock(return_value="Updated AI draft reply.")),
        patch("app.core.rate_limiter.get_redis", new=AsyncMock(return_value=None)),
        patch("app.services.analytics_service.get_redis", new=AsyncMock(return_value=None)),
        patch("app.services.ticket_service.get_redis", new=AsyncMock(return_value=None)),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac

    app.dependency_overrides.clear()
