from fastapi import APIRouter
from app.api.v1.endpoints import auth, drivers, vehicles, deliveries, tracking, analytics

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(drivers.router)
api_router.include_router(vehicles.router)
api_router.include_router(deliveries.router)
api_router.include_router(tracking.router)
api_router.include_router(analytics.router)
