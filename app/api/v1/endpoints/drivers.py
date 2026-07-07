from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from app.db.session import get_db
from app.schemas.driver import DriverCreate, DriverUpdate, DriverOut
from app.services import driver_service
from app.core.security import require_roles, get_current_user
from app.models.user import UserRole
from app.models.driver import DriverAvailability

router = APIRouter(prefix="/drivers", tags=["Drivers"])

admin_only = require_roles(UserRole.admin)
admin_or_dispatcher = require_roles(UserRole.admin, UserRole.dispatcher)


@router.post("", response_model=DriverOut, status_code=201)
async def create_driver(
    data: DriverCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_only),
):
    """Create a new driver (Admin only)."""
    return await driver_service.create_driver(data, db)


@router.get("", response_model=List[DriverOut])
async def list_drivers(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, le=200),
    availability: Optional[DriverAvailability] = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_or_dispatcher),
):
    """List all drivers with optional availability filter."""
    return await driver_service.get_all_drivers(db, skip, limit, availability)


@router.get("/{driver_id}", response_model=DriverOut)
async def get_driver(
    driver_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_or_dispatcher),
):
    """Get a single driver by ID."""
    return await driver_service.get_driver(driver_id, db)


@router.put("/{driver_id}", response_model=DriverOut)
async def update_driver(
    driver_id: int,
    data: DriverUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_only),
):
    """Update driver information (Admin only)."""
    return await driver_service.update_driver(driver_id, data, db)


@router.post("/{driver_id}/suspend", response_model=DriverOut)
async def suspend_driver(
    driver_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_only),
):
    """Suspend a driver (Admin only)."""
    return await driver_service.suspend_driver(driver_id, db)


@router.delete("/{driver_id}", status_code=204)
async def delete_driver(
    driver_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_only),
):
    """Delete a driver (Admin only)."""
    await driver_service.delete_driver(driver_id, db)
