from datetime import datetime
from app.db.client import db, now

DEFAULT_SETTINGS = {
    "welcome": {"on": True, "text": "Welcome {mention} to {chatname}!", "buttons": [], "del_after": 300, "del_prev": True},
    "goodbye": {"on": False, "text": "Bye {first}."},
    "captcha": {"on": False, "type": "button", "timeout": 300, "fail": "kick"},
    "warns": {"limit": 3, "action": "mute", "duration": 86400},
    "locks": {},
    "flood": {"on": False, "count": 8, "seconds": 5, "action": "mute"},
    "night": {"on": False, "start": "23:00", "end": "07:00"},
    "clean_service": True,
    "log_chat": None,
    "rules": "",
    "del_cmd_after": 60,
}


class GroupsRepo:
    col = lambda self: db.db.groups

    async def get(self, chat_id: int) -> dict | None:
        return await self.col().find_one({"_id": chat_id})

    async def ensure(self, chat_id: int, title: str, owner_id: int | None = None) -> dict:
        doc = await self.get(chat_id)
        if doc:
            if doc.get("title") != title:
                await self.col().update_one({"_id": chat_id}, {"$set": {"title": title, "updated_at": now()}})
                doc["title"] = title
            return doc
        doc = {
            "_id": chat_id, "title": title, "owner_id": owner_id, "plan": "free",
            "premium_until": None, "buyer_id": None, "active": True, "tz": "UTC", "lang": "en",
            "settings": DEFAULT_SETTINGS, "counters": {"notes": 0, "filters": 0, "blocklist": 0},
            "created_at": now(), "updated_at": now(),
        }
        await self.col().insert_one(doc)
        return doc

    async def set_setting(self, chat_id: int, path: str, value):
        await self.col().update_one({"_id": chat_id}, {"$set": {f"settings.{path}": value, "updated_at": now()}})

    async def set_active(self, chat_id: int, active: bool):
        await self.col().update_one({"_id": chat_id}, {"$set": {"active": active}})

    async def migrate(self, old_id: int, new_id: int):
        doc = await self.get(old_id)
        if doc:
            doc["_id"] = new_id
            await self.col().insert_one(doc)
            await self.col().delete_one({"_id": old_id})

    async def set_plan(self, chat_id: int, plan: str, until: datetime | None, buyer_id: int | None):
        await self.col().update_one(
            {"_id": chat_id}, {"$set": {"plan": plan, "premium_until": until, "buyer_id": buyer_id}}
        )

    async def expired_premium(self):
        return self.col().find({"plan": {"$ne": "free"}, "premium_until": {"$lt": now()}})

    async def inc_counter(self, chat_id: int, key: str, delta: int = 1):
        await self.col().update_one({"_id": chat_id}, {"$inc": {f"counters.{key}": delta}})

    async def count(self, query: dict | None = None) -> int:
        return await self.col().count_documents(query or {})


groups = GroupsRepo()
