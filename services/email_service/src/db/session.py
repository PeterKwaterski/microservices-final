import os

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from config import ASYNC_DB_URL
from exceptions import UpstreamSQLError

engine = create_async_engine(
    ASYNC_DB_URL,
    echo=os.getenv('SQL_ECHO', '').lower() in {'1', 'true', 'yes'},
    pool_recycle=3600,
    connect_args={'timeout': 10},
    pool_pre_ping=True,
)
async_session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False, autoflush=False)

async def get_db():
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except SQLAlchemyError as e:
            await session.rollback()
            raise UpstreamSQLError('A SQL Error occured', 500) from e
        except Exception:
            # e.g. HTTPException(404/403) from the route: roll back but keep its status code.
            await session.rollback()
            raise

async def init_db():
    try:
        async with engine.connect() as conn:
            await conn.execute(text('SELECT 1'))
            await conn.execute(
                text(
                    'ALTER TABLE email_connections '
                    'ADD COLUMN IF NOT EXISTS backfill_max_messages INTEGER'
                )
            )
            await conn.execute(
                text(
                    'ALTER TABLE email_connections '
                    'ADD COLUMN IF NOT EXISTS backfill_imported_count INTEGER NOT NULL DEFAULT 0'
                )
            )
            await conn.execute(
                text(
                    'ALTER TABLE email_connections '
                    'ADD COLUMN IF NOT EXISTS backfill_target_count INTEGER'
                )
            )
            await conn.execute(
                text('ALTER TABLE email_summaries ADD COLUMN IF NOT EXISTS agent_category TEXT')
            )
            await conn.commit()
    except Exception as e:
        raise UpstreamSQLError('Engine is dead', 500) from e

async def close_db():
    await engine.dispose()
