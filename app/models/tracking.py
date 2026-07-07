from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, String, Text, Boolean, Enum as SAEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.db.session import Base


class TrackingLocation(Base):
    __tablename__ = "tracking_locations"

    id = Column(Integer, primary_key=True, index=True)
    delivery_id = Column(Integer, ForeignKey("deliveries.id"), nullable=False, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=False, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed = Column(Float, default=0.0)  # km/h
    heading = Column(Float, nullable=True)  # degrees
    recorded_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    delivery = relationship("Delivery", back_populates="tracking_locations")
    driver = relationship("Driver", back_populates="locations")


class NotificationType(str, enum.Enum):
    delivery_assigned = "delivery_assigned"
    driver_started = "driver_started"
    delivery_delayed = "delivery_delayed"
    delivery_completed = "delivery_completed"
    delivery_cancelled = "delivery_cancelled"
    pickup_reached = "pickup_reached"
    destination_reached = "destination_reached"


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    delivery_id = Column(Integer, ForeignKey("deliveries.id"), nullable=True)
    notification_type = Column(SAEnum(NotificationType), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="notifications")
    delivery = relationship("Delivery", back_populates="notifications")
