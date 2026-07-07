from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from fastapi import HTTPException, status
from typing import List, Optional

from app.models.driver import Driver, DriverAvailability
from app.models.user import User, UserRole
from app.models.vehicle import Vehicle, VehicleStatus
from app.schemas.driver import DriverCreate, DriverUpdate
from app.core.security import get_password_hash


async def create_driver(data: DriverCreate, db: AsyncSession) -> Driver:
    # Check if license already exists
    result = await db.execute(select(Driver).where(Driver.license_number == data.license_number))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="License number already registered")

    # Check email
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already in use")

    # Create user account for driver
    user = User(
        email=data.email,
        full_name=data.driver_name,
        hashed_password=get_password_hash(data.password),
        role=UserRole.driver,
    )
    db.add(user)
    await db.flush()

    driver = Driver(
        user_id=user.id,
        driver_name=data.driver_name,
        license_number=data.license_number,
        phone_number=data.phone_number,
        vehicle_id=data.vehicle_id,
    )
    db.add(driver)
    await db.flush()
    await db.refresh(driver)
    return driver


async def get_all_drivers(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 50,
    availability: Optional[DriverAvailability] = None,
) -> List[Driver]:
    query = select(Driver)
    if availability:
        query = query.where(Driver.availability_status == availability)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def get_driver(driver_id: int, db: AsyncSession) -> Driver:
    result = await db.execute(select(Driver).where(Driver.id == driver_id))
    driver = result.scalar_one_or_none()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    return driver


async def update_driver(driver_id: int, data: DriverUpdate, db: AsyncSession) -> Driver:
    driver = await get_driver(driver_id, db)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(driver, field, value)
    await db.flush()
    await db.refresh(driver)
    return driver


async def suspend_driver(driver_id: int, db: AsyncSession) -> Driver:
    driver = await get_driver(driver_id, db)
    driver.is_suspended = True
    driver.availability_status = DriverAvailability.suspended
    await db.flush()
    await db.refresh(driver)
    return driver


async def delete_driver(driver_id: int, db: AsyncSession) -> None:
    driver = await get_driver(driver_id, db)
    await db.delete(driver)
