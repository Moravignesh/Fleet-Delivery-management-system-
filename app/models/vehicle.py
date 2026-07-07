from sqlalchemy import Column, Integer, String, Float, Enum as SAEnum, DateTime, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.db.session import Base


class VehicleType(str, enum.Enum):
    motorcycle = "motorcycle"
    car = "car"
    van = "van"
    truck = "truck"


class FuelType(str, enum.Enum):
    petrol = "petrol"
    diesel = "diesel"
    electric = "electric"
    hybrid = "hybrid"


class VehicleStatus(str, enum.Enum):
    available = "available"
    in_use = "in_use"
    maintenance = "maintenance"
    retired = "retired"


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_number = Column(String(50), unique=True, index=True, nullable=False)
    vehicle_type = Column(SAEnum(VehicleType), nullable=False)
    capacity = Column(Float, nullable=False)  # in kg
    fuel_type = Column(SAEnum(FuelType), nullable=False)
    status = Column(SAEnum(VehicleStatus), default=VehicleStatus.available)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    driver = relationship("Driver", back_populates="vehicle", uselist=False)
    deliveries = relationship("Delivery", back_populates="vehicle")
