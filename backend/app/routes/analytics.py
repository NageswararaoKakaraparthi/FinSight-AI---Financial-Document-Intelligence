from fastapi import APIRouter

from app.models.schemas import AnalyticsResponse
from app.services.analytics_service import compute_analytics

router = APIRouter(tags=["Analytics"])


@router.get("/analytics", response_model=AnalyticsResponse)
def get_analytics() -> AnalyticsResponse:
    return compute_analytics()
