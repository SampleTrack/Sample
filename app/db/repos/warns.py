from app.db.client import db, now


class WarnsRepo:
    col = lambda self: db.db.warns

    async def add(self, chat_id: int, user_id: int, reason: str, by: int) -> int:
        await self.col().insert_one({"chat_id": chat_id, "user_id": user_id, "reason": reason, "by": by, "at": now()})
        return await self.count(chat_id, user_id)

    async def count(self, chat_id: int, user_id: int) -> int:
        return await self.col().count_documents({"chat_id": chat_id, "user_id": user_id})

    async def list(self, chat_id: int, user_id: int) -> list[dict]:
        return await self.col().find({"chat_id": chat_id, "user_id": user_id}).sort("at", 1).to_list(50)

    async def remove_last(self, chat_id: int, user_id: int) -> bool:
        doc = await self.col().find_one({"chat_id": chat_id, "user_id": user_id}, sort=[("at", -1)])
        if not doc:
            return False
        await self.col().delete_one({"_id": doc["_id"]})
        return True

    async def reset(self, chat_id: int, user_id: int):
        await self.col().delete_many({"chat_id": chat_id, "user_id": user_id})


warns = WarnsRepo()
