import logging
from datetime import datetime, timezone

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.config import settings

log = logging.getLogger("db")


class Database:
    client: AsyncIOMotorClient | None = None
    db: AsyncIOMotorDatabase | None = None

    async def connect(self):
        self.client = AsyncIOMotorClient(settings.MONGO_URI, serverSelectionTimeoutMS=8000)
        self.db = self.client[settings.DB_NAME]
        await self._indexes()
        log.info("Mongo connected")

    async def _indexes(self):
        d = self.db
        await d.groups.create_index("owner_id")
        await d.groups.create_index("premium_until")
        await d.users.create_index("groups_admin")
        await d.warns.create_index([("chat_id", 1), ("user_id", 1)])
        await d.notes.create_index([("chat_id", 1), ("key", 1)], unique=True)
        await d.filters.create_index([("chat_id", 1), ("key", 1)], unique=True)
        await d.blocklist.create_index([("chat_id", 1), ("key", 1)], unique=True)
        await d.timed_actions.create_index("run_at")
        await d.logs.create_index("expire_at", expireAfterSeconds=0)
        await d.captcha.create_index("expire_at", expireAfterSeconds=0)

    async def ping(self) -> bool:
        try:
            await self.client.admin.command("ping")
            return True
        except Exception:
            return False

    async def close(self):
        if self.client:
            self.client.close()


db = Database()


def now() -> datetime:
    return datetime.now(timezone.utc)
