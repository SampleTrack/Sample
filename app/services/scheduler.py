import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot
from app.db.repos.payments import timed_actions
from app.db.repos.groups import groups
from app.services import moderation
from app.services.billing import downgrade

log = logging.getLogger("scheduler")
_sched: AsyncIOScheduler | None = None


async def run_timed_actions(bot: Bot):
    for job in await timed_actions.due():
        try:
            g = await groups.get(job["chat_id"])
            if g:
                if job["action"] == "unmute":
                    await moderation.unmute(bot, g, job["user_id"], 0)
                elif job["action"] == "unban":
                    await moderation.unban(bot, g, job["user_id"], 0)
        except Exception as e:
            log.warning("timed action failed: %s", e)
        await timed_actions.remove(job["_id"])


async def expire_premium(bot: Bot):
    async for g in await groups.expired_premium():
        await downgrade(g["_id"])
        if g.get("buyer_id"):
            try:
                await bot.send_message(
                    g["buyer_id"],
                    f"⏳ <b>{g['title']}</b> is back on Free. Your premium plan has expired. Use /premium to renew.",
                )
            except Exception:
                pass


def start_scheduler(bot: Bot):
    global _sched
    _sched = AsyncIOScheduler()
    _sched.add_job(run_timed_actions, "interval", seconds=60, args=[bot], max_instances=1)
    _sched.add_job(expire_premium, "interval", minutes=30, args=[bot], max_instances=1)
    _sched.start()


def stop_scheduler():
    if _sched:
        _sched.shutdown(wait=False)
