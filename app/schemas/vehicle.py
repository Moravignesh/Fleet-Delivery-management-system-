from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.vehicle import VehicleType, FuelType, VehicleStatus


class VehicleCreate(BaseModel):
    vehicle_number: str
    vehicle_type: VehicleType
    capacity: float
    fuel_type: FuelType
    status: VehicleStatus = VehicleStatus.available


class VehicleUpdate(BaseModel):
    vehicle_number: Optional[str] = None
    vehicle_type: Optional[VehicleType] = None
    capacity: Optional[float] = None
    fuel_type: Optional[FuelType] = None
    status: Optional[VehicleStatus] = None


class VehicleOut(BaseModel):
    id: int
    vehicle_number: str
    vehicle_type: VehicleType
    capacity: float
    fuel_type: FuelType
    status: VehicleStatus
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
