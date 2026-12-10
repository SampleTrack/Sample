from datetime import timedelta
from app.db.client import db, now


async def register(chat_id: int, user_id: int, msg_id: int, timeout: int):
    await db.db.captcha.update_one(
        {"chat_id": chat_id, "user_id": user_id},
        {"$set": {"msg_id": msg_id, "expire_at": now() + timedelta(seconds=timeout)}},
        upsert=True,
    )


async def solve(chat_id: int, user_id: int) -> dict | None:
    return await db.db.captcha.find_one_and_delete({"chat_id": chat_id, "user_id": user_id})


async def pending(chat_id: int, user_id: int) -> bool:
    return await db.db.captcha.count_documents({"chat_id": chat_id, "user_id": user_id}) > 0
