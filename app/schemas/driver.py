from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from app.models.driver import DriverAvailability


class DriverCreate(BaseModel):
    driver_name: str
    license_number: str
    phone_number: str
    email: EmailStr
    password: str
    vehicle_id: Optional[int] = None


class DriverUpdate(BaseModel):
    driver_name: Optional[str] = None
    phone_number: Optional[str] = None
    vehicle_id: Optional[int] = None
    availability_status: Optional[DriverAvailability] = None


class DriverOut(BaseModel):
    id: int
    driver_name: str
    license_number: str
    phone_number: str
    vehicle_id: Optional[int]
    availability_status: DriverAvailability
    total_deliveries: int
    completed_deliveries: int
    rating: float
    is_suspended: bool
    created_at: datetime

    class Config:
        from_attributes = True
