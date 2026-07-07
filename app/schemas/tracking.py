from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class LocationUpdate(BaseModel):
    delivery_id: int
    latitude: float
    longitude: float
    speed: float = 0.0
    heading: Optional[float] = None


class LocationOut(BaseModel):
    id: int
    delivery_id: int
    driver_id: int
    latitude: float
    longitude: float
    speed: float
    heading: Optional[float]
    recorded_at: datetime

    class Config:
        from_attributes = True


class TrackingInfo(BaseModel):
    delivery_id: int
    driver_id: Optional[int]
    current_lat: Optional[float]
    current_lng: Optional[float]
    speed: Optional[float]
    delivery_status: str
    last_updated: Optional[datetime]
    history: list[LocationOut] = []
