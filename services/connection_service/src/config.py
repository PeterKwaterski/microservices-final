import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')
ASYNC_DB_URL = f'postgresql+asyncpg://{DATABASE_URL}' if DATABASE_URL else None

KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
KAFKA_TOPIC_CONNECTION_CHANGED = os.getenv(
    'KAFKA_TOPIC_CONNECTION_CHANGED', 'mailbox.connection.changed'
)

INTERNAL_SERVICE_SECRET = os.getenv('INTERNAL_SERVICE_SECRET', 'dev-internal-secret')
HOST = os.getenv('HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', '8004'))