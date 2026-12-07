from contextlib import asynccontextmanager

from fastapi import FastAPI

from db.session import close_db, init_db
from kafka.producer import close_producer
from routes.connections import router as connections_router
from routes.github import router as github_router
from routes.internal import router as internal_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_producer()
    await close_db()


app = FastAPI(lifespan=lifespan)
app.include_router(connections_router)
app.include_router(github_router)
app.include_router(internal_router)


@app.get('/health')
async def health():
    return {'status': 'healthy'}