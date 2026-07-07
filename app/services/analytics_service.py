import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case
from typing import List

from app.models.delivery import Delivery, DeliveryStatus
from app.models.driver import Driver, DriverAvailability
from app.models.vehicle import Vehicle, VehicleStatus
from app.schemas.analytics import DashboardAnalytics, DriverPerformance, DeliveryAnalytics
from app.db.redis import cache_get, cache_set, analytics_key


async def get_dashboard(db: AsyncSession) -> DashboardAnalytics:
    cached = await cache_get(analytics_key("dashboard"))
    if cached:
        return DashboardAnalytics(**cached)

    # Delivery counts by status
    result = await db.execute(
        select(Delivery.status, func.count(Delivery.id)).group_by(Delivery.status)
    )
    status_counts = {row[0]: row[1] for row in result.all()}

    total = sum(status_counts.values())
    pending = status_counts.get(DeliveryStatus.pending, 0)
    active = (
        status_counts.get(DeliveryStatus.assigned, 0)
        + status_counts.get(DeliveryStatus.picked_up, 0)
        + status_counts.get(DeliveryStatus.in_transit, 0)
    )
    completed = status_counts.get(DeliveryStatus.delivered, 0)
    cancelled = status_counts.get(DeliveryStatus.cancelled, 0)

    # Active drivers
    result = await db.execute(
        select(func.count(Driver.id)).where(
            Driver.availability_status == DriverAvailability.busy
        )
    )
    active_drivers = result.scalar() or 0

    # Vehicle utilization
    result = await db.execute(select(func.count(Vehicle.id)).where(Vehicle.is_active == True))
    total_vehicles = result.scalar() or 1
    result = await db.execute(
        select(func.count(Vehicle.id)).where(Vehicle.status == VehicleStatus.in_use)
    )
    in_use_vehicles = result.scalar() or 0
    vehicle_utilization = round((in_use_vehicles / total_vehicles) * 100, 1)

    # Average delivery time (minutes)
    result = await db.execute(
        select(func.avg(Delivery.actual_duration)).where(
            Delivery.actual_duration.isnot(None)
        )
    )
    avg_delivery_time = result.scalar() or 0.0

    success_rate = round((completed / total * 100) if total > 0 else 0.0, 1)

    data = DashboardAnalytics(
        total_deliveries=total,
        pending_deliveries=pending,
        active_deliveries=active,
        completed_deliveries=completed,
        cancelled_deliveries=cancelled,
        active_drivers=active_drivers,
        vehicle_utilization=vehicle_utilization,
        average_delivery_time=float(avg_delivery_time),
        delivery_success_rate=success_rate,
    )

    await cache_set(analytics_key("dashboard"), data.model_dump(), expire=300)
    return data


async def get_driver_analytics(db: AsyncSession) -> List[DriverPerformance]:
    cached = await cache_get(analytics_key("drivers"))
    if cached:
        return [DriverPerformance(**d) for d in cached]

    result = await db.execute(select(Driver).order_by(Driver.completed_deliveries.desc()))
    drivers = result.scalars().all()

    performances = []
    for d in drivers:
        success_rate = (
            round(d.completed_deliveries / d.total_deliveries * 100, 1)
            if d.total_deliveries > 0
            else 0.0
        )
        performances.append(
            DriverPerformance(
                driver_id=d.id,
                driver_name=d.driver_name,
                total_deliveries=d.total_deliveries,
                completed_deliveries=d.completed_deliveries,
                success_rate=success_rate,
                average_delivery_time=None,
                rating=d.rating,
            )
        )

    await cache_set(analytics_key("drivers"), [p.model_dump() for p in performances], expire=300)
    return performances


async def get_delivery_analytics(db: AsyncSession) -> DeliveryAnalytics:
    # By status
    result = await db.execute(
        select(Delivery.status, func.count(Delivery.id)).group_by(Delivery.status)
    )
    by_status = {row[0]: row[1] for row in result.all()}

    # By priority
    result = await db.execute(
        select(Delivery.priority, func.count(Delivery.id)).group_by(Delivery.priority)
    )
    by_priority = {row[0]: row[1] for row in result.all()}

    # Avg weight
    result = await db.execute(select(func.avg(Delivery.package_weight)))
    avg_weight = result.scalar() or 0.0

    return DeliveryAnalytics(
        by_status=by_status,
        by_priority=by_priority,
        by_date=[],  # Would add date bucketing in production
        average_weight=float(avg_weight),
    )
