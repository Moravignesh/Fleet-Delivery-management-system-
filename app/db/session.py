from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
import os


class Base(DeclarativeBase):
    pass


def _make_engine():
    url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://fleetuser:fleetpass@localhost:5432/fleetdb"
    )
    kwargs = {
        "echo": os.getenv("DEBUG", "false").lower() == "true",
    }
    if url.startswith("postgresql"):
        kwargs.update(pool_pre_ping=True, pool_size=10, max_overflow=20)
    return create_async_engine(url, **kwargs)


def _make_session_factory(engine):
    return async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )


# Lazy singletons — only created when first accessed
_engine = None
_session_factory = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = _make_engine()
    return _engine


def get_session_factory():
    global _session_factory
    if _session_factory is None:
        _session_factory = _make_session_factory(get_engine())
    return _session_factory


# Convenience alias used by Alembic and Celery (accesses engine directly)
@property
def engine():
    return get_engine()


# Module-level alias for backward compat in main.py lifespan
class _EngineProxy:
    def begin(self):
        return get_engine().begin()
    def dispose(self):
        import asyncio
        return get_engine().dispose()

engine = _EngineProxy()

# Used by WebSocket endpoint to open sessions manually
AsyncSessionLocal = None  # resolved below

class _SessionProxy:
    def __call__(self):
        return get_session_factory()()

AsyncSessionLocal = _SessionProxy()


async def get_db():
    async with get_session_factory()() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
