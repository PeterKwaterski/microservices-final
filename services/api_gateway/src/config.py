from dotenv import load_dotenv
import os

load_dotenv()

EMAIL_SERVICE_URL = os.getenv('EMAIL_SERVICE_URL')
TIMEOUT = os.getenv('TIMEOUT')

AUTH0_DOMAIN = os.getenv('AUTH0_DOMAIN')
AUTH0_API_AUDIENCE = os.getenv('AUTH0_API_AUDIENCE')