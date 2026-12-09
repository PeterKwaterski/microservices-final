from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import ASYNC_DB_URL

engine = create_async_engine(ASYNC_DB_URL, pool_pre_ping=True) if ASYNC_DB_URL else None
factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False) if engine else None


async def get_db():
    assert factory is not None
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db():
    if engine:
        async with engine.connect() as conn:
            await conn.execute(text('SELECT 1'))
