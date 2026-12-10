import time
from collections import defaultdict, deque
from typing import Any, Awaitable, Callable
from aiogram import BaseMiddleware
from aiogram.types import Update

PM_LIMIT, GROUP_LIMIT, WINDOW = 20, 30, 60


class ThrottleMiddleware(BaseMiddleware):
    def __init__(self):
        self.buckets: dict[str, deque] = defaultdict(deque)

    async def __call__(self, handler: Callable[[Update, dict], Awaitable[Any]], event: Update, data: dict):
        msg = event.message or event.edited_message
        if msg:
            if msg.chat.type == "private":
                key, limit = f"u:{msg.from_user.id}", PM_LIMIT
            else:
                key, limit = f"c:{msg.chat.id}", GROUP_LIMIT
            q = self.buckets[key]
            t = time.monotonic()
            while q and t - q[0] > WINDOW:
                q.popleft()
            if len(q) >= limit:
                return None
            q.append(t)
        return await handler(event, data)
