import uuid
from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from fastapi import HTTPException

from app.models.delivery import Delivery, DeliveryStatus, DeliveryPriority
from app.models.driver import Driver, DriverAvailability
from app.models.vehicle import Vehicle, VehicleStatus
from app.schemas.delivery import DeliveryCreate, DeliveryUpdate, RouteAssignment, DeliveryFilter
from app.db.redis import cache_set, cache_delete, delivery_status_key
from app.utils.geo import calculate_distance


def generate_order_number() -> str:
    return f"ORD-{uuid.uuid4().hex[:8].upper()}"


async def create_delivery(data: DeliveryCreate, db: AsyncSession) -> Delivery:
    delivery = Delivery(
        order_number=generate_order_number(),
        **data.model_dump(),
    )
    db.add(delivery)
    await db.flush()
    await db.refresh(delivery)
    return delivery


async def get_deliveries(
    db: AsyncSession,
    filters: DeliveryFilter,
    skip: int = 0,
    limit: int = 50,
) -> List[Delivery]:
    query = select(Delivery)
    conditions = []

    if filters.order_number:
        conditions.append(Delivery.order_number.ilike(f"%{filters.order_number}%"))
    if filters.driver_id:
        conditions.append(Delivery.driver_id == filters.driver_id)
    if filters.vehicle_id:
        conditions.append(Delivery.vehicle_id == filters.vehicle_id)
    if filters.status:
        conditions.append(Delivery.status == filters.status)
    if filters.priority:
        conditions.append(Delivery.priority == filters.priority)
    if filters.date_from:
        conditions.append(Delivery.created_at >= filters.date_from)
    if filters.date_to:
        conditions.append(Delivery.created_at <= filters.date_to)

    if conditions:
        query = query.where(and_(*conditions))

    query = query.order_by(Delivery.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def get_delivery(delivery_id: int, db: AsyncSession) -> Delivery:
    result = await db.execute(select(Delivery).where(Delivery.id == delivery_id))
    delivery = result.scalar_one_or_none()
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found")
    return delivery


async def update_delivery(delivery_id: int, data: DeliveryUpdate, db: AsyncSession) -> Delivery:
    delivery = await get_delivery(delivery_id, db)

    if delivery.status in [DeliveryStatus.delivered, DeliveryStatus.cancelled]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot update a {delivery.status} delivery"
        )

    update_data = data.model_dump(exclude_none=True)

    # Handle status transitions with timestamps
    if "status" in update_data:
        new_status = update_data["status"]
        now = datetime.now(timezone.utc)
        status_timestamps = {
            DeliveryStatus.assigned: "assigned_at",
            DeliveryStatus.picked_up: "picked_up_at",
            DeliveryStatus.in_transit: "in_transit_at",
            DeliveryStatus.delivered: "delivered_at",
            DeliveryStatus.cancelled: "cancelled_at",
        }
        if new_status in status_timestamps:
            setattr(delivery, status_timestamps[new_status], now)

        # Update driver stats on completion
        if new_status == DeliveryStatus.delivered and delivery.driver_id:
            result = await db.execute(select(Driver).where(Driver.id == delivery.driver_id))
            driver = result.scalar_one_or_none()
            if driver:
                driver.completed_deliveries += 1
                driver.availability_status = DriverAvailability.available

        if new_status == DeliveryStatus.cancelled and delivery.driver_id:
            result = await db.execute(select(Driver).where(Driver.id == delivery.driver_id))
            driver = result.scalar_one_or_none()
            if driver:
                driver.availability_status = DriverAvailability.available

    for field, value in update_data.items():
        setattr(delivery, field, value)

    # Cache status
    await cache_set(
        delivery_status_key(delivery_id),
        {"status": delivery.status, "delivery_id": delivery_id},
        expire=3600,
    )

    await db.flush()
    await db.refresh(delivery)
    return delivery


async def assign_delivery(
    delivery_id: int,
    assignment: RouteAssignment,
    assigned_by_id: int,
    db: AsyncSession,
) -> Delivery:
    delivery = await get_delivery(delivery_id, db)

    if delivery.status not in [DeliveryStatus.pending, DeliveryStatus.assigned]:
        raise HTTPException(
            status_code=400,
            detail="Can only assign pending or already-assigned deliveries"
        )

    # Validate driver
    result = await db.execute(select(Driver).where(Driver.id == assignment.driver_id))
    driver = result.scalar_one_or_none()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    if driver.is_suspended:
        raise HTTPException(status_code=400, detail="Driver is suspended")

    # Validate vehicle
    result = await db.execute(select(Vehicle).where(Vehicle.id == assignment.vehicle_id))
    vehicle = result.scalar_one_or_none()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    # Calculate distance if coords available
    estimated_distance = None
    estimated_duration = None
    if (delivery.pickup_lat and delivery.pickup_lng and
            delivery.delivery_lat and delivery.delivery_lng):
        estimated_distance = calculate_distance(
            delivery.pickup_lat, delivery.pickup_lng,
            delivery.delivery_lat, delivery.delivery_lng,
        )
        # Rough estimate: avg 40 km/h in city
        estimated_duration = int((estimated_distance / 40) * 60)

    delivery.driver_id = assignment.driver_id
    delivery.vehicle_id = assignment.vehicle_id
    delivery.assigned_by_id = assigned_by_id
    delivery.status = DeliveryStatus.assigned
    delivery.assigned_at = datetime.now(timezone.utc)
    delivery.estimated_distance = estimated_distance
    delivery.estimated_duration = estimated_duration

    driver.availability_status = DriverAvailability.busy
    driver.total_deliveries += 1

    await db.flush()
    await db.refresh(delivery)
    return delivery


async def cancel_delivery(delivery_id: int, db: AsyncSession) -> Delivery:
    delivery = await get_delivery(delivery_id, db)
    if delivery.status in [DeliveryStatus.delivered, DeliveryStatus.cancelled]:
        raise HTTPException(status_code=400, detail=f"Cannot cancel a {delivery.status} delivery")

    if delivery.driver_id:
        result = await db.execute(select(Driver).where(Driver.id == delivery.driver_id))
        driver = result.scalar_one_or_none()
        if driver:
            driver.availability_status = DriverAvailability.available

    delivery.status = DeliveryStatus.cancelled
    delivery.cancelled_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(delivery)
    return delivery
