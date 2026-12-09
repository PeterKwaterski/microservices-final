from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')
ASYNC_DB_URL = f'postgresql+asyncpg://{DATABASE_URL}'

AGENT_ORCHESTRATOR_URL = os.getenv('AGENT_ORCHESTRATOR_URL')
CONNECTION_SERVICE_URL = os.getenv('CONNECTION_SERVICE_URL', 'http://localhost:8004')
INTERNAL_SERVICE_SECRET = os.getenv('INTERNAL_SERVICE_SECRET', '')
# Held only by the API gateway: proves a destructive request came from a signed-in user,
# never from the agent (which calls this service directly and does not have it).
USER_ACTION_SECRET = os.getenv('USER_ACTION_SECRET', '')
_draft_gen = os.getenv('DRAFT_GENERATION_TIMEOUT', os.getenv('TIMEOUT', '120'))
DRAFT_GENERATION_TIMEOUT = float(_draft_gen) if _draft_gen else 120.0

AGENT_FOLDER_JUNK = os.getenv('AGENT_FOLDER_JUNK', 'Junk')
AGENT_FOLDER_REVIEW = os.getenv('AGENT_FOLDER_REVIEW', 'Review')


def _csv_env(name: str, default: str) -> tuple[str, ...]:
    raw = os.getenv(name, default)
    return tuple(part.strip() for part in raw.split(',') if part.strip())


INBOX_FOLDER_NAMES = _csv_env('INBOX_FOLDER_NAMES', 'INBOX,Inbox')
SENT_FOLDER_NAMES = _csv_env('SENT_FOLDER_NAMES', 'SENT,Sent')
_failure_backoff = os.getenv('AGENT_FAILURE_BACKOFF_BASE_SECONDS', '60')
AGENT_FAILURE_BACKOFF_BASE_SECONDS = float(_failure_backoff)

GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET')
MICROSOFT_CLIENT_ID = os.getenv('MICROSOFT_CLIENT_ID')
MICROSOFT_CLIENT_SECRET = os.getenv('MICROSOFT_CLIENT_SECRET')
MICROSOFT_TENANT_ID = os.getenv('MICROSOFT_TENANT_ID', 'common')

backfill_max = os.getenv('BACKFILL_MAX_MESSAGES')
BACKFILL_MAX_MESSAGES = int(backfill_max) if backfill_max else None

KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
KAFKA_TOPIC_CONNECTION_CHANGED = os.getenv(
    'KAFKA_TOPIC_CONNECTION_CHANGED', 'mailbox.connection.changed'
)
KAFKA_TOPIC_MESSAGE_INGESTED = os.getenv('KAFKA_TOPIC_MESSAGE_INGESTED', 'mail.message.ingested')
KAFKA_TOPIC_MESSAGE_UPDATED = os.getenv('KAFKA_TOPIC_MESSAGE_UPDATED', 'mail.message.updated')
KAFKA_TOPIC_MESSAGE_DELETED = os.getenv('KAFKA_TOPIC_MESSAGE_DELETED', 'mail.message.deleted')
KAFKA_TOPIC_DRAFT_SEND = os.getenv('KAFKA_TOPIC_DRAFT_SEND', 'mail.draft.send')
KAFKA_TOPIC_DRAFT_SEND_DLQ = os.getenv('KAFKA_TOPIC_DRAFT_SEND_DLQ', 'mail.draft.send.dlq')
KAFKA_CONSUMER_GROUP = os.getenv('KAFKA_CONSUMER_GROUP', 'email-sync')
KAFKA_SEND_CONSUMER_GROUP = os.getenv('KAFKA_SEND_CONSUMER_GROUP', 'email-sync-send')

WEBHOOK_PUBLIC_BASE_URL = os.getenv('WEBHOOK_PUBLIC_BASE_URL', 'http://localhost:8001')
GOOGLE_PUBSUB_TOPIC = os.getenv('GOOGLE_PUBSUB_TOPIC')
# Pub/Sub push authentication: when set, every Gmail push must carry a Google-signed ID token
# with this audience (and, if given, from this service account).
GOOGLE_PUBSUB_PUSH_AUDIENCE = os.getenv('GOOGLE_PUBSUB_PUSH_AUDIENCE', '')
GOOGLE_PUBSUB_PUSH_SERVICE_ACCOUNT = os.getenv('GOOGLE_PUBSUB_PUSH_SERVICE_ACCOUNT', '')

WORKER_HOST = os.getenv('WORKER_HOST', '0.0.0.0')
_worker_port = os.getenv('WORKER_PORT', '8001')
WORKER_PORT = int(_worker_port)

_outbox_poll = os.getenv('OUTBOX_POLL_INTERVAL_SECONDS', '2.0')
OUTBOX_POLL_INTERVAL_SECONDS = float(_outbox_poll)
_renew_poll = os.getenv('SUBSCRIPTION_RENEW_INTERVAL_SECONDS', '3600')
SUBSCRIPTION_RENEW_INTERVAL_SECONDS = float(_renew_poll)
_delta_poll = os.getenv('DELTA_SYNC_INTERVAL_SECONDS', '900')
DELTA_SYNC_INTERVAL_SECONDS = float(_delta_poll)
_send_retries = os.getenv('DRAFT_SEND_MAX_RETRIES', '3')
DRAFT_SEND_MAX_RETRIES = int(_send_retries)
