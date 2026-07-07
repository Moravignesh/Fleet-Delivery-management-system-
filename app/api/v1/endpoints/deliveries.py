from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from datetime import datetime

from app.db.session import get_db
from app.schemas.delivery import (
    DeliveryCreate, DeliveryUpdate, DeliveryOut,
    RouteAssignment, DeliveryFilter
)
from app.services import delivery_service
from app.core.security import require_roles, get_current_user
from app.models.user import UserRole
from app.models.delivery import DeliveryStatus, DeliveryPriority
from app.tasks.notification_tasks import (
    send_delivery_assigned, send_driver_started,
    send_delivery_completed, send_delivery_cancelled,
)

router = APIRouter(prefix="/deliveries", tags=["Deliveries"])

admin_only = require_roles(UserRole.admin)
admin_or_dispatcher = require_roles(UserRole.admin, UserRole.dispatcher)
all_roles = require_roles(UserRole.admin, UserRole.dispatcher, UserRole.driver)


@router.post("", response_model=DeliveryOut, status_code=201)
async def create_delivery(
    data: DeliveryCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_or_dispatcher),
):
    """Create a new delivery order."""
    return await delivery_service.create_delivery(data, db)


@router.get("", response_model=List[DeliveryOut])
async def list_deliveries(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, le=200),
    order_number: Optional[str] = None,
    driver_id: Optional[int] = None,
    vehicle_id: Optional[int] = None,
    status: Optional[DeliveryStatus] = None,
    priority: Optional[DeliveryPriority] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(all_roles),
):
    """List deliveries with filters. Drivers only see their own."""
    filters = DeliveryFilter(
        order_number=order_number,
        driver_id=driver_id,
        vehicle_id=vehicle_id,
        status=status,
        priority=priority,
        date_from=date_from,
        date_to=date_to,
    )

    # Drivers can only see their assigned deliveries
    if current_user.role == UserRole.driver:
        from app.models.driver import Driver
        from sqlalchemy import select
        result = await db.execute(select(Driver).where(Driver.user_id == current_user.id))
        driver = result.scalar_one_or_none()
        if driver:
            filters.driver_id = driver.id

    return await delivery_service.get_deliveries(db, filters, skip, limit)


@router.get("/{delivery_id}", response_model=DeliveryOut)
async def get_delivery(
    delivery_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(all_roles),
):
    """Get a delivery by ID."""
    return await delivery_service.get_delivery(delivery_id, db)


@router.put("/{delivery_id}", response_model=DeliveryOut)
async def update_delivery(
    delivery_id: int,
    data: DeliveryUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(all_roles),
):
    """Update delivery details or status."""
    delivery = await delivery_service.update_delivery(delivery_id, data, db)

    # Trigger notifications based on status change
    if data.status:
        if data.status == DeliveryStatus.in_transit:
            send_driver_started.delay(delivery_id, delivery.customer_email)
        elif data.status == DeliveryStatus.delivered:
            send_delivery_completed.delay(delivery_id, delivery.customer_email)
        elif data.status == DeliveryStatus.cancelled:
            send_delivery_cancelled.delay(delivery_id, delivery.customer_email)

    return delivery


@router.post("/{delivery_id}/assign", response_model=DeliveryOut)
async def assign_delivery(
    delivery_id: int,
    assignment: RouteAssignment,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(admin_or_dispatcher),
):
    """Assign a driver and vehicle to a delivery."""
    delivery = await delivery_service.assign_delivery(
        delivery_id, assignment, current_user.id, db
    )
    # Trigger assignment notification async
    send_delivery_assigned.delay(
        delivery_id,
        "Driver",  # would fetch driver name in production
        delivery.customer_email,
    )
    return delivery


@router.post("/{delivery_id}/cancel", response_model=DeliveryOut)
async def cancel_delivery(
    delivery_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_or_dispatcher),
):
    """Cancel a delivery."""
    delivery = await delivery_service.cancel_delivery(delivery_id, db)
    send_delivery_cancelled.delay(delivery_id, delivery.customer_email)
    return delivery


@router.delete("/{delivery_id}", status_code=204)
async def delete_delivery(
    delivery_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_only),
):
    """Hard delete a delivery record (Admin only)."""
    delivery = await delivery_service.get_delivery(delivery_id, db)
    await db.delete(delivery)
