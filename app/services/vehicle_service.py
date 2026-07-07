from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException
from typing import List, Optional

from app.models.vehicle import Vehicle, VehicleStatus
from app.schemas.vehicle import VehicleCreate, VehicleUpdate


async def create_vehicle(data: VehicleCreate, db: AsyncSession) -> Vehicle:
    result = await db.execute(
        select(Vehicle).where(Vehicle.vehicle_number == data.vehicle_number)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Vehicle number already exists")

    vehicle = Vehicle(**data.model_dump())
    db.add(vehicle)
    await db.flush()
    await db.refresh(vehicle)
    return vehicle


async def get_all_vehicles(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 50,
    status: Optional[VehicleStatus] = None,
) -> List[Vehicle]:
    query = select(Vehicle).where(Vehicle.is_active == True)
    if status:
        query = query.where(Vehicle.status == status)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def get_vehicle(vehicle_id: int, db: AsyncSession) -> Vehicle:
    result = await db.execute(
        select(Vehicle).where(Vehicle.id == vehicle_id, Vehicle.is_active == True)
    )
    vehicle = result.scalar_one_or_none()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return vehicle


async def update_vehicle(vehicle_id: int, data: VehicleUpdate, db: AsyncSession) -> Vehicle:
    vehicle = await get_vehicle(vehicle_id, db)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(vehicle, field, value)
    await db.flush()
    await db.refresh(vehicle)
    return vehicle


async def delete_vehicle(vehicle_id: int, db: AsyncSession) -> None:
    vehicle = await get_vehicle(vehicle_id, db)
    vehicle.is_active = False  # Soft delete
