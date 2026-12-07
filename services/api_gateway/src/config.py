from dotenv import load_dotenv
import os

load_dotenv()

EMAIL_SERVICE_URL = os.getenv('EMAIL_SERVICE_URL')
AGENT_ORCHESTRATOR_URL = os.getenv('AGENT_ORCHESTRATOR_URL', 'http://localhost:8002')
CRON_SECRET = os.getenv('CRON_SECRET', '')
TIMEOUT = os.getenv('TIMEOUT')
_draft_gen = os.getenv('DRAFT_GENERATION_TIMEOUT', os.getenv('TIMEOUT', '120'))
DRAFT_GENERATION_TIMEOUT = float(_draft_gen) if _draft_gen else 120.0

AUTH0_DOMAIN = os.getenv('AUTH0_DOMAIN')
AUTH0_API_AUDIENCE = os.getenv('AUTH0_API_AUDIENCE')

GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET')
MICROSOFT_CLIENT_ID = os.getenv('MICROSOFT_CLIENT_ID')
MICROSOFT_CLIENT_SECRET = os.getenv('MICROSOFT_CLIENT_SECRET')
MICROSOFT_TENANT_ID = os.getenv('MICROSOFT_TENANT_ID', 'common')
OAUTH_REDIRECT_BASE_URL = os.getenv('OAUTH_REDIRECT_BASE_URL')
OAUTH_STATE_SECRET = os.getenv('OAUTH_STATE_SECRET')
FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:3000')
FRONTEND_ORIGIN = os.getenv('FRONTEND_ORIGIN', 'http://localhost:3000')