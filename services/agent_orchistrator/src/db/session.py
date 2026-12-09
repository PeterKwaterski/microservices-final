from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from config import ASYNC_DB_URL

engine = None
async_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_async_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return the session factory after ensuring the engine exists.

    Callers must use this instead of importing ``async_session_factory`` directly:
    a from-import keeps the initial ``None`` binding after lazy engine setup.
    """
    _ensure_engine()
    if async_session_factory is None:
        raise RuntimeError('async session factory is not initialized')
    return async_session_factory


def _ensure_engine() -> None:
    global engine, async_session_factory
    if engine is not None:
        return
    if not ASYNC_DB_URL:
        raise RuntimeError('DATABASE_URL is not configured for orchestrator')
    engine = create_async_engine(
        ASYNC_DB_URL,
        pool_pre_ping=True,
        pool_recycle=3600,
    )
    async_session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


async def get_db():
    factory = get_async_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    _ensure_engine()
    assert engine is not None
    async with engine.connect() as conn:
        await conn.execute(text('SELECT 1'))


async def close_db() -> None:
    global engine, async_session_factory
    if engine is not None:
        await engine.dispose()
    engine = None
    async_session_factory = None
