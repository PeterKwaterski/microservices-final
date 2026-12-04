from fastapi import FastAPI

from routes.emails import router as email_router
from routes.accounts import router as accounts_router

app = FastAPI()

app.include_router(email_router)
app.include_router(accounts_router)