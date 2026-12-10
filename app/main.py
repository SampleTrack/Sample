import asyncio
import logging

from aiohttp import web
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiogram.types import BotCommand, BotCommandScopeAllPrivateChats, BotCommandScopeAllGroupChats

from app.config import settings
from app.bot import build_bot, build_dispatcher
from app.db.client import db
from app.services.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("main")

ALLOWED_UPDATES = [
    "message", "edited_message", "callback_query", "chat_member",
    "my_chat_member", "pre_checkout_query", "chat_join_request",
]

PM_COMMANDS = [
    BotCommand(command="start", description="Main menu"),
    BotCommand(command="help", description="Command list"),
    BotCommand(command="premium", description="Upgrade a group"),
    BotCommand(command="mygroups", description="Groups you manage"),
]
GROUP_COMMANDS = [
    BotCommand(command="settings", description="Open settings in PM"),
    BotCommand(command="rules", description="Show group rules"),
    BotCommand(command="report", description="Report a message to admins"),
    BotCommand(command="warn", description="Warn a user (reply)"),
    BotCommand(command="ban", description="Ban a user (reply)"),
    BotCommand(command="mute", description="Mute a user (reply)"),
    BotCommand(command="kick", description="Kick a user (reply)"),
    BotCommand(command="purge", description="Delete messages from reply to here"),
    BotCommand(command="lock", description="Lock a content type"),
    BotCommand(command="unlock", description="Unlock a content type"),
]


async def on_startup(bot):
    await db.connect()
    await bot.set_my_commands(PM_COMMANDS, scope=BotCommandScopeAllPrivateChats())
    await bot.set_my_commands(GROUP_COMMANDS, scope=BotCommandScopeAllGroupChats())
    url = settings.base_url + settings.webhook_path
    await bot.set_webhook(
        url=url,
        secret_token=settings.WEBHOOK_SECRET,
        allowed_updates=ALLOWED_UPDATES,
        drop_pending_updates=False,
    )
    start_scheduler(bot)
    log.info("Webhook set to %s", url)


async def on_shutdown(bot):
    stop_scheduler()
    await db.close()
    await bot.session.close()


async def health(request: web.Request):
    ok = await db.ping()
    return web.json_response({"ok": ok}, status=200 if ok else 503)


def main():
    bot = build_bot()
    dp = build_dispatcher()
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    app = web.Application()
    app.router.add_get("/health", health)
    app.router.add_get("/", health)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=settings.WEBHOOK_SECRET).register(
        app, path=settings.webhook_path
    )
    setup_application(app, dp, bot=bot)
    web.run_app(app, host="0.0.0.0", port=settings.PORT)


if __name__ == "__main__":
    main()
