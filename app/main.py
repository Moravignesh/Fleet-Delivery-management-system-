from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.v1.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.db.session import Base, get_engine
    import app.models  # noqa – register all ORM models
    async with get_engine().begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Database tables ready")
    yield
    await get_engine().dispose()
    print("✅ Database connections closed")


app = FastAPI(
    title=settings.APP_NAME,
    description="""
## Fleet & Delivery Management Platform

A scalable backend for managing delivery operations, fleet, drivers, and real-time tracking.

### Features
- 🔐 JWT Authentication with Roles (Admin / Dispatcher / Driver)
- 🚚 Driver & Vehicle Management
- 📦 Delivery Order Lifecycle Management
- 🗺️ Real-Time Tracking via WebSockets
- 📊 Analytics Dashboard
- 🔔 Background Notifications via Celery
- ⚡ Redis Caching
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/", tags=["Health"])
async def root():
    return {"message": "Fleet & Delivery Management Platform", "version": "1.0.0", "status": "running"}


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "healthy"}
