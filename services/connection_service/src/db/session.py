from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import ASYNC_DB_URL

engine = create_async_engine(ASYNC_DB_URL, pool_pre_ping=True) if ASYNC_DB_URL else None
async_session_factory = (
    async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)
    if engine
    else None
)


async def get_db():
    if async_session_factory is None:
        raise RuntimeError('DATABASE_URL not configured')
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    if engine is None:
        raise RuntimeError('DATABASE_URL not configured')
    async with engine.connect() as conn:
        await conn.execute(text('SELECT 1'))


async def close_db() -> None:
    if engine is not None:
        await engine.dispose()
