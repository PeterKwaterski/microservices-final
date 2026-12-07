from contextlib import asynccontextmanager

from fastapi import FastAPI

from db.session import init_db
from routes.chats import router as chats_router
from routes.messages import router as messages_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(chats_router)
app.include_router(messages_router)


@app.get('/health')
async def health():
    return {'status': 'healthy'}