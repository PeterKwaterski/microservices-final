import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')
ASYNC_DB_URL = f'postgresql+asyncpg://{DATABASE_URL}' if DATABASE_URL else None
CONNECTION_SERVICE_URL = os.getenv('CONNECTION_SERVICE_URL', 'http://localhost:8004')
INTERNAL_SERVICE_SECRET = os.getenv('INTERNAL_SERVICE_SECRET', '')
KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
KAFKA_TOPIC_ISSUE_INGESTED = os.getenv('KAFKA_TOPIC_ISSUE_INGESTED', 'github.issue.ingested')
GITHUB_WEBHOOK_SECRET = os.getenv('GITHUB_WEBHOOK_SECRET', '')
