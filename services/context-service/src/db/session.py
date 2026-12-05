from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import ASYNC_DB_URL

engine = create_async_engine(
    ASYNC_DB_URL,
    echo=False,
    pool_recycle=3600,
    connect_args={'connect_timeout': 10},
    pool_pre_ping=True,
)
async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db():
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    async with engine.connect() as conn:
        await conn.execute(text('SELECT 1'))


async def close_db() -> None:
    await engine.dispose()