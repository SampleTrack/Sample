import time
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware, Bot
from aiogram.types import Update
from app.config import settings

CACHE_TTL = 300
_admin_cache: dict[int, tuple[float, dict[int, Any]]] = {}


async def get_admins(bot: Bot, chat_id: int) -> dict[int, Any]:
    cached = _admin_cache.get(chat_id)
    if cached and time.monotonic() - cached[0] < CACHE_TTL:
        return cached[1]
    admins = {m.user.id: m for m in await bot.get_chat_administrators(chat_id)}
    _admin_cache[chat_id] = (time.monotonic(), admins)
    return admins


def bust_admins(chat_id: int):
    _admin_cache.pop(chat_id, None)


class AuthMiddleware(BaseMiddleware):
    async def __call__(self, handler: Callable[[Update, dict], Awaitable[Any]], event: Update, data: dict):
        user = data.get("event_from_user")
        chat = data.get("event_chat")
        role = "member"
        admin_member = None
        if user:
            if user.id == settings.OWNER_ID:
                role = "owner"
            elif user.id in settings.sudo_list:
                role = "sudo"
            elif chat and chat.type in ("group", "supergroup"):
                admins = await get_admins(data["bot"], chat.id)
                admin_member = admins.get(user.id)
                if admin_member:
                    role = "admin"
        data["role"] = role
        data["admin_member"] = admin_member
        data["is_admin"] = role in ("owner", "sudo", "admin")
        return await handler(event, data)
