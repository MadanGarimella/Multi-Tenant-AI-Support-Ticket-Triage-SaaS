from pydantic import BaseModel


class AnalyticsSummary(BaseModel):
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int
    urgent_tickets: int
    by_category: dict[str, int]
    by_priority: dict[str, int]
    cached: bool = False
