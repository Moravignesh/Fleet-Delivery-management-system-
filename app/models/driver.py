from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum as SAEnum, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.db.session import Base


class DriverAvailability(str, enum.Enum):
    available = "available"
    busy = "busy"
    offline = "offline"
    suspended = "suspended"


class Driver(Base):
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    driver_name = Column(String(255), nullable=False)
    license_number = Column(String(100), unique=True, nullable=False)
    phone_number = Column(String(20), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    availability_status = Column(
        SAEnum(DriverAvailability), default=DriverAvailability.offline
    )
    total_deliveries = Column(Integer, default=0)
    completed_deliveries = Column(Integer, default=0)
    rating = Column(Float, default=5.0)
    is_suspended = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="driver_profile")
    vehicle = relationship("Vehicle", back_populates="driver")
    deliveries = relationship("Delivery", back_populates="driver")
    locations = relationship("TrackingLocation", back_populates="driver")
