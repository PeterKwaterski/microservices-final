from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')
ASYNC_DB_URL = f'postgresql+asyncpg://{DATABASE_URL}'

LLM_SERVICE_URL = os.getenv('LLM_SERVICE_URL')
TIMEOUT = os.getenv('TIMEOUT')