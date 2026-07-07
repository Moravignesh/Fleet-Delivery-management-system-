from pydantic import BaseModel
from typing import List, Optional


class DashboardAnalytics(BaseModel):
    total_deliveries: int
    pending_deliveries: int
    active_deliveries: int
    completed_deliveries: int
    cancelled_deliveries: int
    active_drivers: int
    vehicle_utilization: float  # percentage
    average_delivery_time: float  # minutes
    delivery_success_rate: float  # percentage


class DriverPerformance(BaseModel):
    driver_id: int
    driver_name: str
    total_deliveries: int
    completed_deliveries: int
    success_rate: float
    average_delivery_time: Optional[float]
    rating: float


class DeliveryAnalytics(BaseModel):
    by_status: dict
    by_priority: dict
    by_date: list
    average_weight: float
