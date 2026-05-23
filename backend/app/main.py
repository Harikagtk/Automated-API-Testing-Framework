from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db.mongo import mongo_store
from app.routes.api import router as api_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    await mongo_store.connect()
    yield
    await mongo_store.disconnect()


app = FastAPI(title='Automated API Testing Backend', version='1.0.0', lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.allowed_origins),
    allow_origin_regex=r'^https?://(localhost|127\.0\.0\.1)(:\d+)?$',
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


@app.get('/health')
async def health():
    return {'status': 'ok', 'mongoConnected': mongo_store.db is not None}


@app.get('/favicon.ico')
async def favicon():
    # Return no content for favicon requests to avoid 404 noise in logs/devtools
    return Response(status_code=204)


app.include_router(api_router)
