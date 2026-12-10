from app.db.client import db, now


class UsersRepo:
    col = lambda self: db.db.users

    async def upsert(self, user_id: int, first: str, username: str | None):
        await self.col().update_one(
            {"_id": user_id},
            {"$set": {"first": first, "username": username, "seen_at": now()},
             "$setOnInsert": {"gbanned": False, "groups_admin": [], "lang": "en"}},
            upsert=True,
        )

    async def get(self, user_id: int) -> dict | None:
        return await self.col().find_one({"_id": user_id})

    async def add_admin_group(self, user_id: int, chat_id: int):
        await self.col().update_one({"_id": user_id}, {"$addToSet": {"groups_admin": chat_id}}, upsert=True)

    async def remove_admin_group(self, user_id: int, chat_id: int):
        await self.col().update_one({"_id": user_id}, {"$pull": {"groups_admin": chat_id}})

    async def set_gban(self, user_id: int, value: bool, reason: str = ""):
        await self.col().update_one({"_id": user_id}, {"$set": {"gbanned": value, "gban_reason": reason}}, upsert=True)

    async def count(self) -> int:
        return await self.col().count_documents({})


users = UsersRepo()
