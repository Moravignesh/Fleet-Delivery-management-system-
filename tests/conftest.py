import asyncio
import os
import pytest
import pytest_asyncio

# ── Set SQLite test URL BEFORE any app imports create the engine ──
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.session import Base, get_db
from app.core.security import get_password_hash
from app.models.user import User, UserRole

# ── Mock Celery tasks (no broker available in test env) ──
from unittest.mock import patch, MagicMock
import app.tasks.notification_tasks as notif_tasks

for task_name in [
    "send_delivery_assigned", "send_driver_started",
    "send_delivery_completed", "send_delivery_cancelled", "send_delivery_delayed",
]:
    task = getattr(notif_tasks, task_name)
    task.delay = MagicMock(return_value=None)

# ── Mock Redis cache (no Redis server available in test env) ──
import app.db.redis as redis_module

async def _noop_set(*args, **kwargs):
    return None

async def _noop_get(*args, **kwargs):
    return None

async def _noop_delete(*args, **kwargs):
    return None

redis_module.cache_set = _noop_set
redis_module.cache_get = _noop_get
redis_module.cache_delete = _noop_delete
redis_module.set_driver_location = _noop_set
redis_module.get_driver_location = _noop_get

# Re-patch references already imported into other modules
import app.services.delivery_service as delivery_service_module
import app.services.analytics_service as analytics_service_module
import app.services.tracking_service as tracking_service_module

delivery_service_module.cache_set = _noop_set
delivery_service_module.cache_delete = _noop_delete
analytics_service_module.cache_get = _noop_get
analytics_service_module.cache_set = _noop_set
tracking_service_module.set_driver_location = _noop_set
tracking_service_module.get_driver_location = _noop_get


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        import app.models  # noqa
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def test_db(test_engine):
    factory = async_sessionmaker(test_engine, expire_on_commit=False)
    async with factory() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def client(test_db):
    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def admin_user(test_db: AsyncSession):
    user = User(
        email="admin@test.com",
        full_name="Test Admin",
        hashed_password=get_password_hash("adminpass"),
        role=UserRole.admin,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
async def admin_token(client, admin_user):
    resp = await client.post("/api/v1/auth/login", json={
        "email": "admin@test.com",
        "password": "adminpass",
    })
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]
