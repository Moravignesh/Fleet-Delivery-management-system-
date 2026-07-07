from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException
from typing import Optional
from datetime import datetime

from app.models.tracking import TrackingLocation
from app.models.delivery import Delivery
from app.models.driver import Driver
from app.schemas.tracking import LocationUpdate, TrackingInfo
from app.db.redis import set_driver_location, get_driver_location
from app.utils.websocket_manager import manager
from app.utils.geo import is_within_radius


async def record_location(data: LocationUpdate, driver_id: int, db: AsyncSession) -> TrackingLocation:
    # Verify driver owns this delivery
    result = await db.execute(
        select(Delivery).where(
            Delivery.id == data.delivery_id,
            Delivery.driver_id == driver_id,
        )
    )
    delivery = result.scalar_one_or_none()
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found or not assigned to you")

    # Store in DB
    location = TrackingLocation(
        delivery_id=data.delivery_id,
        driver_id=driver_id,
        latitude=data.latitude,
        longitude=data.longitude,
        speed=data.speed,
        heading=data.heading,
    )
    db.add(location)

    # Store in Redis for live access
    await set_driver_location(driver_id, data.latitude, data.longitude, data.speed)

    await db.flush()
    await db.refresh(location)

    # Geo-fencing check
    geo_event = None
    if delivery.pickup_lat and delivery.pickup_lng:
        if is_within_radius(delivery.pickup_lat, delivery.pickup_lng, data.latitude, data.longitude):
            geo_event = "at_pickup"

    if delivery.delivery_lat and delivery.delivery_lng:
        if is_within_radius(delivery.delivery_lat, delivery.delivery_lng, data.latitude, data.longitude):
            geo_event = "at_destination"

    # Broadcast via WebSocket
    ws_payload = {
        "type": "location_update",
        "delivery_id": data.delivery_id,
        "driver_id": driver_id,
        "latitude": data.latitude,
        "longitude": data.longitude,
        "speed": data.speed,
        "heading": data.heading,
        "status": delivery.status,
        "geo_event": geo_event,
        "timestamp": location.recorded_at.isoformat() if location.recorded_at else datetime.utcnow().isoformat(),
    }
    await manager.broadcast_to_delivery(data.delivery_id, ws_payload)

    return location


async def get_tracking_info(delivery_id: int, db: AsyncSession) -> TrackingInfo:
    result = await db.execute(select(Delivery).where(Delivery.id == delivery_id))
    delivery = result.scalar_one_or_none()
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found")

    # Get last 20 location points
    result = await db.execute(
        select(TrackingLocation)
        .where(TrackingLocation.delivery_id == delivery_id)
        .order_by(TrackingLocation.recorded_at.desc())
        .limit(20)
    )
    locations = result.scalars().all()

    # Try Redis for live location
    live_location = None
    if delivery.driver_id:
        live_location = await get_driver_location(delivery.driver_id)

    current_lat = live_location["lat"] if live_location else (locations[0].latitude if locations else None)
    current_lng = live_location["lng"] if live_location else (locations[0].longitude if locations else None)
    speed = live_location["speed"] if live_location else (locations[0].speed if locations else None)

    return TrackingInfo(
        delivery_id=delivery_id,
        driver_id=delivery.driver_id,
        current_lat=current_lat,
        current_lng=current_lng,
        speed=speed,
        delivery_status=delivery.status,
        last_updated=locations[0].recorded_at if locations else None,
        history=list(reversed(locations)),
    )
