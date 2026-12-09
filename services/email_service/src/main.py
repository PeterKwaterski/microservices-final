from contextlib import asynccontextmanager

from fastapi import FastAPI
from observability import bootstrap_observability

from db.session import init_db, close_db
from routes.emails import router as email_router
from routes.drafts import router as draft_router
from routes.connections import router as connections_router
from routes.agent_failures import router as agent_failures_router
from routes.user_data import router as user_data_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    try:
        yield
    finally:
        await close_db()


app = FastAPI(lifespan=lifespan)
bootstrap_observability(app, default_service_name='email-api')

app.include_router(email_router)
app.include_router(user_data_router)
app.include_router(draft_router)
app.include_router(connections_router)
app.include_router(agent_failures_router)

