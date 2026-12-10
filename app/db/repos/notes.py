from app.db.client import db, now


class KeyedRepo:
    def __init__(self, name: str):
        self.name = name

    def col(self):
        return db.db[self.name]

    async def get(self, chat_id: int, key: str) -> dict | None:
        return await self.col().find_one({"chat_id": chat_id, "key": key.lower()})

    async def save(self, chat_id: int, key: str, content_type: str, content: str | None,
                   file_id: str | None, by: int, action: str | None = None) -> bool:
        res = await self.col().update_one(
            {"chat_id": chat_id, "key": key.lower()},
            {"$set": {"content_type": content_type, "content": content, "file_id": file_id,
                      "action": action, "by": by, "at": now()}},
            upsert=True,
        )
        return res.upserted_id is not None

    async def delete(self, chat_id: int, key: str) -> bool:
        res = await self.col().delete_one({"chat_id": chat_id, "key": key.lower()})
        return res.deleted_count > 0

    async def list(self, chat_id: int) -> list[dict]:
        return await self.col().find({"chat_id": chat_id}).sort("key", 1).to_list(500)

    async def count(self, chat_id: int) -> int:
        return await self.col().count_documents({"chat_id": chat_id})


notes = KeyedRepo("notes")
filters = KeyedRepo("filters")
blocklist = KeyedRepo("blocklist")
