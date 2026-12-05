import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL', 'postgres:postgres@localhost:5434/context_db')
ASYNC_DB_URL = f'postgresql+asyncpg://{DATABASE_URL}'

OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
OPENAI_EMBEDDING_MODEL = os.getenv('OPENAI_EMBEDDING_MODEL', 'text-embedding-3-small')
OPENAI_MERGE_MODEL = os.getenv('OPENAI_MERGE_MODEL', 'gpt-4.1-mini')
EMBEDDING_DIMENSIONS = int(os.getenv('EMBEDDING_DIMENSIONS', '1536'))

KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
KAFKA_TOPIC_CONTEXT_FACTS_PROPOSED = os.getenv(
    'KAFKA_TOPIC_CONTEXT_FACTS_PROPOSED', 'context.facts.proposed'
)
KAFKA_CONSUMER_GROUP = os.getenv('KAFKA_CONSUMER_GROUP', 'context-service')

_similarity = os.getenv('CONTEXT_SIMILARITY_MAX_DISTANCE', '0.35')
CONTEXT_SIMILARITY_MAX_DISTANCE = float(_similarity)
_merge = os.getenv('CONTEXT_MERGE_MAX_DISTANCE', '0.4')
CONTEXT_MERGE_MAX_DISTANCE = float(_merge)

PROMPT_BLOCK_MAX_CHARS = int(os.getenv('PROMPT_BLOCK_MAX_CHARS', '2000'))

HOST = os.getenv('HOST', '0.0.0.0')
_port = os.getenv('PORT', '8003')
PORT = int(_port)

TIMEOUT = os.getenv('TIMEOUT', '30')