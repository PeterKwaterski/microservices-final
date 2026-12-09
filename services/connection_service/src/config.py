import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')
ASYNC_DB_URL = f'postgresql+asyncpg://{DATABASE_URL}' if DATABASE_URL else None

KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
KAFKA_TOPIC_CONNECTION_CHANGED = os.getenv(
    'KAFKA_TOPIC_CONNECTION_CHANGED', 'mailbox.connection.changed'
)

# No default: if unset, internal routes refuse every caller rather than accept a known value.
INTERNAL_SERVICE_SECRET = os.getenv('INTERNAL_SERVICE_SECRET', '')
