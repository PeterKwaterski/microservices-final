from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import text

from config import ASYNC_DB_URL
from exceptions import UpstreamSQLError

engine = create_async_engine(ASYNC_DB_URL, echo=True, pool_recycle=3600, connect_args={'connect_timeout': 10}, pool_pre_ping=True)
async_session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)

async def get_db():
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            raise UpstreamSQLError('A SQL Error occured', 500) from e

async def init_db():
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception as e:
        raise UpstreamSQLError('Engine is dead', 500) from e

async def close_db():
    await engine.dispose()