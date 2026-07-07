from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from app.db.session import get_db
from app.schemas.vehicle import VehicleCreate, VehicleUpdate, VehicleOut
from app.services import vehicle_service
from app.core.security import require_roles
from app.models.user import UserRole
from app.models.vehicle import VehicleStatus

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])

admin_only = require_roles(UserRole.admin)
admin_or_dispatcher = require_roles(UserRole.admin, UserRole.dispatcher)


@router.post("", response_model=VehicleOut, status_code=201)
async def create_vehicle(
    data: VehicleCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_only),
):
    """Add a new vehicle (Admin only)."""
    return await vehicle_service.create_vehicle(data, db)


@router.get("", response_model=List[VehicleOut])
async def list_vehicles(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, le=200),
    status: Optional[VehicleStatus] = None,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_or_dispatcher),
):
    """List all active vehicles."""
    return await vehicle_service.get_all_vehicles(db, skip, limit, status)


@router.get("/{vehicle_id}", response_model=VehicleOut)
async def get_vehicle(
    vehicle_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_or_dispatcher),
):
    """Get a vehicle by ID."""
    return await vehicle_service.get_vehicle(vehicle_id, db)


@router.put("/{vehicle_id}", response_model=VehicleOut)
async def update_vehicle(
    vehicle_id: int,
    data: VehicleUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_only),
):
    """Update a vehicle (Admin only)."""
    return await vehicle_service.update_vehicle(vehicle_id, data, db)


@router.delete("/{vehicle_id}", status_code=204)
async def delete_vehicle(
    vehicle_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(admin_only),
):
    """Soft-delete a vehicle (Admin only)."""
    await vehicle_service.delete_vehicle(vehicle_id, db)
