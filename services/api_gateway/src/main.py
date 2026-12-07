from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import FRONTEND_ORIGIN
from routes.accounts import router as accounts_router
from routes.emails import router as email_router
from routes.workflows import router as workflows_router

app = FastAPI()

_origins = [origin.strip() for origin in FRONTEND_ORIGIN.split(',') if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins or ['http://localhost:3000'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
    expose_headers=['Location'],
)

app.include_router(email_router)
app.include_router(accounts_router)
app.include_router(workflows_router)