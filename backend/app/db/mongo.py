import asyncio

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import PyMongoError

from app.config import settings


class MongoStore:
    def __init__(self) -> None:
        self.client: AsyncIOMotorClient | None = None
        self.db = None
        self.last_error: str | None = None

    async def connect(self) -> None:
        if self.db is not None:
            return

        if self.client is None:
            self.client = AsyncIOMotorClient(settings.mongo_uri)

        # Retry a few times so container startup works even if MongoDB is still initializing.
        for attempt in range(10):
            try:
                await self.client.admin.command('ping')
                self.db = self.client[settings.db_name]
                self.last_error = None
                return
            except PyMongoError as exc:
                self.last_error = f'{type(exc).__name__}: {exc}'
                if attempt == 9:
                    self.db = None
                    return
                await asyncio.sleep(1)

    async def ensure_connected(self) -> bool:
        if self.db is None:
            await self.connect()

        return self.db is not None

    async def disconnect(self) -> None:
        if self.client:
            self.client.close()
        self.client = None
        self.db = None
        self.last_error = None


mongo_store = MongoStore()
