import os

from dotenv import load_dotenv

load_dotenv()

EMAIL_SERVICE_URL = os.getenv('EMAIL_SERVICE_URL', 'http://localhost:8000')
CONTEXT_SERVICE_URL = os.getenv('CONTEXT_SERVICE_URL', 'http://localhost:8003')
TEAMS_SERVICE_URL = os.getenv('TEAMS_SERVICE_URL', 'http://localhost:8005')
GITHUB_SERVICE_URL = os.getenv('GITHUB_SERVICE_URL', 'http://localhost:8007')
TIMEOUT = os.getenv('TIMEOUT', '30')

KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
KAFKA_TOPIC_MESSAGE_INGESTED = os.getenv(
    'KAFKA_TOPIC_MESSAGE_INGESTED', 'mail.message.ingested'
)
KAFKA_CONSUMER_GROUP = os.getenv('KAFKA_CONSUMER_GROUP', 'agent-orchestrator')
KAFKA_TOPIC_TEAMS_INGESTED = os.getenv('KAFKA_TOPIC_TEAMS_INGESTED', 'teams.message.ingested')
KAFKA_TOPIC_GITHUB_INGESTED = os.getenv('KAFKA_TOPIC_GITHUB_INGESTED', 'github.issue.ingested')
KAFKA_TOPIC_CONTEXT_FACTS_PROPOSED = os.getenv(
    'KAFKA_TOPIC_CONTEXT_FACTS_PROPOSED', 'context.facts.proposed'
)

OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')


def _openai_model(name: str, fallback: str) -> str:
    raw = os.getenv(name)
    if raw is None:
        return fallback
    stripped = raw.strip()
    return stripped if stripped else fallback


OPENAI_MODEL = _openai_model('OPENAI_MODEL', 'gpt-4.1-mini')
OPENAI_CLASSIFY_MODEL = _openai_model('OPENAI_CLASSIFY_MODEL', OPENAI_MODEL)
OPENAI_COMPILE_MODEL = _openai_model('OPENAI_COMPILE_MODEL', OPENAI_MODEL)

DATABASE_URL = os.getenv('DATABASE_URL')
ASYNC_DB_URL = (
    f'postgresql+asyncpg://{DATABASE_URL}' if DATABASE_URL else None
)

CRON_SECRET = os.getenv('CRON_SECRET', '')
GITHUB_MCP_SSE_URL = os.getenv('GITHUB_MCP_SSE_URL', '')
SLACK_MCP_SSE_URL = os.getenv('SLACK_MCP_SSE_URL', '')

WORKER_HOST = os.getenv('WORKER_HOST', '0.0.0.0')
_worker_port = os.getenv('WORKER_PORT', '8002')
WORKER_PORT = int(_worker_port)

_retry_poll = os.getenv('RETRY_POLL_INTERVAL_SECONDS', '30')
RETRY_POLL_INTERVAL_SECONDS = float(_retry_poll)
