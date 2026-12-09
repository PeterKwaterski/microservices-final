from contextlib import asynccontextmanager

from fastapi import FastAPI
from observability import bootstrap_observability

from db.session import init_db
from routes.chats import router as chats_router
from routes.messages import router as messages_router
from routes.user_data import router as user_data_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(lifespan=lifespan)
bootstrap_observability(app, default_service_name='teams-api')
app.include_router(chats_router)
app.include_router(user_data_router)
app.include_router(messages_router)


@app.get('/health')
async def health():
    return {'status': 'healthy'}
