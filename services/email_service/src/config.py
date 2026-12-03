from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')
ASYNC_DB_URL = f'postgresql+asyncpg://{DATABASE_URL}'