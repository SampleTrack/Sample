from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import settings
from app.middlewares.auth import AuthMiddleware
from app.middlewares.db import DbMiddleware
from app.middlewares.throttle import ThrottleMiddleware
from app.handlers import pm, group, payments


def build_bot() -> Bot:
    return Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())

    dp.update.outer_middleware(ThrottleMiddleware())
    dp.update.outer_middleware(DbMiddleware())
    dp.update.outer_middleware(AuthMiddleware())

    dp.include_router(payments.router)
    dp.include_router(pm.router)
    dp.include_router(group.router)
    return dp
