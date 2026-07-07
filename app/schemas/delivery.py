from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.delivery import DeliveryStatus, DeliveryPriority


class DeliveryCreate(BaseModel):
    customer_name: str
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    pickup_address: str
    pickup_lat: Optional[float] = None
    pickup_lng: Optional[float] = None
    delivery_address: str
    delivery_lat: Optional[float] = None
    delivery_lng: Optional[float] = None
    package_weight: float
    package_description: Optional[str] = None
    priority: DeliveryPriority = DeliveryPriority.normal
    scheduled_time: Optional[datetime] = None
    notes: Optional[str] = None


class DeliveryUpdate(BaseModel):
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    pickup_address: Optional[str] = None
    pickup_lat: Optional[float] = None
    pickup_lng: Optional[float] = None
    delivery_address: Optional[str] = None
    delivery_lat: Optional[float] = None
    delivery_lng: Optional[float] = None
    package_weight: Optional[float] = None
    package_description: Optional[str] = None
    priority: Optional[DeliveryPriority] = None
    scheduled_time: Optional[datetime] = None
    status: Optional[DeliveryStatus] = None
    notes: Optional[str] = None


class RouteAssignment(BaseModel):
    driver_id: int
    vehicle_id: int


class DeliveryOut(BaseModel):
    id: int
    order_number: str
    customer_name: str
    customer_email: Optional[str]
    customer_phone: Optional[str]
    pickup_address: str
    pickup_lat: Optional[float]
    pickup_lng: Optional[float]
    delivery_address: str
    delivery_lat: Optional[float]
    delivery_lng: Optional[float]
    package_weight: float
    package_description: Optional[str]
    priority: DeliveryPriority
    scheduled_time: Optional[datetime]
    status: DeliveryStatus
    driver_id: Optional[int]
    vehicle_id: Optional[int]
    assigned_by_id: Optional[int]
    estimated_distance: Optional[float]
    estimated_duration: Optional[int]
    actual_duration: Optional[int]
    created_at: datetime
    assigned_at: Optional[datetime]
    picked_up_at: Optional[datetime]
    in_transit_at: Optional[datetime]
    delivered_at: Optional[datetime]
    cancelled_at: Optional[datetime]
    notes: Optional[str]
    is_delayed: bool

    class Config:
        from_attributes = True


class DeliveryFilter(BaseModel):
    order_number: Optional[str] = None
    driver_id: Optional[int] = None
    vehicle_id: Optional[int] = None
    status: Optional[DeliveryStatus] = None
    priority: Optional[DeliveryPriority] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
