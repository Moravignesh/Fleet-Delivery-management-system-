from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import json

from app.db.session import get_db, get_session_factory
from app.schemas.tracking import LocationUpdate, LocationOut, TrackingInfo
from app.services import tracking_service
from app.core.security import require_roles, decode_token
from app.models.user import UserRole, User
from app.models.driver import Driver
from app.utils.websocket_manager import manager

router = APIRouter(prefix="/tracking", tags=["Tracking"])

driver_only = require_roles(UserRole.driver)
all_roles = require_roles(UserRole.admin, UserRole.dispatcher, UserRole.driver)


@router.post("/location", response_model=LocationOut)
async def update_location(
    data: LocationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(driver_only),
):
    """Driver posts their current location (REST fallback)."""
    result = await db.execute(select(Driver).where(Driver.user_id == current_user.id))
    driver = result.scalar_one_or_none()
    if not driver:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Driver profile not found")
    return await tracking_service.record_location(data, driver.id, db)


@router.get("/{delivery_id}", response_model=TrackingInfo)
async def get_tracking(
    delivery_id: int,
    db: AsyncSession = Depends(get_db),
    _=Depends(all_roles),
):
    """Get current tracking info for a delivery."""
    return await tracking_service.get_tracking_info(delivery_id, db)


@router.websocket("/ws/tracking/{delivery_id}")
async def websocket_tracking(
    websocket: WebSocket,
    delivery_id: int,
    token: str = Query(...),
):
    """
    WebSocket endpoint for real-time delivery tracking.
    Connect: ws://host/api/v1/tracking/ws/tracking/{delivery_id}?token=<jwt>
    """
    try:
        payload = decode_token(token)
        user_id = int(payload.get("sub"))
        role = payload.get("role")
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        return

    await manager.connect(websocket, delivery_id)

    try:
        SessionFactory = get_session_factory()
        async with SessionFactory() as db:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
            if not user:
                await websocket.close(code=4001)
                return

            tracking = await tracking_service.get_tracking_info(delivery_id, db)
            await manager.send_personal_message(websocket, {
                "type": "connected",
                "delivery_id": delivery_id,
                "current_status": tracking.delivery_status,
                "current_lat": tracking.current_lat,
                "current_lng": tracking.current_lng,
            })

        while True:
            raw = await websocket.receive_text()
            if role != UserRole.driver:
                continue

            try:
                data = json.loads(raw)
                location_data = LocationUpdate(
                    delivery_id=delivery_id,
                    latitude=data["latitude"],
                    longitude=data["longitude"],
                    speed=data.get("speed", 0.0),
                    heading=data.get("heading"),
                )
            except (KeyError, ValueError):
                await manager.send_personal_message(websocket, {
                    "type": "error", "message": "Invalid location payload"
                })
                continue

            async with SessionFactory() as db:
                result = await db.execute(select(Driver).where(Driver.user_id == user_id))
                driver = result.scalar_one_or_none()
                if driver:
                    await tracking_service.record_location(location_data, driver.id, db)
                    await db.commit()

    except WebSocketDisconnect:
        manager.disconnect(websocket, delivery_id)
