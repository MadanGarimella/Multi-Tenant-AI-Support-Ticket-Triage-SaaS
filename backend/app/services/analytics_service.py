import json
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.redis import get_redis
from app.repositories.ticket_repo import TicketRepository
from app.schemas.analytics import AnalyticsSummary


class AnalyticsService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = TicketRepository(db)

    async def get_summary(self, tenant_id: uuid.UUID) -> AnalyticsSummary:
        cache_key = f"analytics:summary:{tenant_id}"
        redis = await get_redis()

        if redis is not None:
            try:
                cached_raw = await redis.get(cache_key)
                if cached_raw:
                    data = json.loads(cached_raw)
                    data["cached"] = True
                    return AnalyticsSummary(**data)
            except Exception:
                pass

        counts = await self.repo.get_analytics_counts(tenant_id)
        summary = AnalyticsSummary(**counts, cached=False)

        if redis is not None:
            try:
                await redis.set(
                    cache_key,
                    summary.model_dump_json(),
                    ex=settings.ANALYTICS_CACHE_TTL_SECONDS,
                )
            except Exception:
                pass

        return summary
