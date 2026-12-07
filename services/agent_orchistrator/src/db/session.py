from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import ASYNC_DB_URL

engine = None
async_session_factory = None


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
    _ensure_engine()
    assert async_session_factory is not None
    async with async_session_factory() as session:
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