from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')
ASYNC_DB_URL = f'postgresql+asyncpg://{DATABASE_URL}'

LLM_SERVICE_URL = os.getenv('LLM_SERVICE_URL')
TIMEOUT = os.getenv('TIMEOUT')

GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET')
MICROSOFT_CLIENT_ID = os.getenv('MICROSOFT_CLIENT_ID')
MICROSOFT_CLIENT_SECRET = os.getenv('MICROSOFT_CLIENT_SECRET')
MICROSOFT_TENANT_ID = os.getenv('MICROSOFT_TENANT_ID', 'common')

backfill_max = os.getenv('BACKFILL_MAX_MESSAGES')
BACKFILL_MAX_MESSAGES = int(backfill_max) if backfill_max else None