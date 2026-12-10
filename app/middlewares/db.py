from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware
from aiogram.types import Update
from app.db.repos.groups import groups
from app.db.repos.users import users


class DbMiddleware(BaseMiddleware):
    async def __call__(self, handler: Callable[[Update, dict], Awaitable[Any]], event: Update, data: dict):
        user = data.get("event_from_user")
        chat = data.get("event_chat")
        if user and not user.is_bot:
            await users.upsert(user.id, user.first_name, user.username)
        if chat and chat.type in ("group", "supergroup"):
            data["group"] = await groups.ensure(chat.id, chat.title or "")
        else:
            data["group"] = None
        return await handler(event, data)
