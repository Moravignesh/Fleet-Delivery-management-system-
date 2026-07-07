from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.db.session import get_db
from app.schemas.analytics import DashboardAnalytics, DriverPerformance, DeliveryAnalytics
from app.services import analytics_service
from app.core.security import require_roles
from app.models.user import UserRole

router = APIRouter(prefix="/analytics", tags=["Analytics"])

admin_or_dispatcher = require_roles(UserRole.admin, UserRole.dispatcher)


@router.get("/dashboard", response_model=DashboardAnalytics)
async def dashboard(
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_or_dispatcher),
):
    """Get overall fleet dashboard metrics."""
    return await analytics_service.get_dashboard(db)


@router.get("/drivers", response_model=List[DriverPerformance])
async def driver_analytics(
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_or_dispatcher),
):
    """Get per-driver performance analytics."""
    return await analytics_service.get_driver_analytics(db)


@router.get("/deliveries", response_model=DeliveryAnalytics)
async def delivery_analytics(
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_or_dispatcher),
):
    """Get delivery analytics breakdown."""
    return await analytics_service.get_delivery_analytics(db)
