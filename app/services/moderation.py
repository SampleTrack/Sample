import asyncio
import re
from datetime import timedelta
from aiogram import Bot
from aiogram.types import ChatPermissions, Message
from app.db.client import now
from app.db.repos.payments import timed_actions, logs
from app.limits import limit_for

MUTE_PERMS = ChatPermissions(can_send_messages=False)
UNMUTE_PERMS = ChatPermissions(
    can_send_messages=True, can_send_audios=True, can_send_documents=True, can_send_photos=True,
    can_send_videos=True, can_send_video_notes=True, can_send_voice_notes=True, can_send_polls=True,
    can_send_other_messages=True, can_add_web_page_previews=True, can_invite_users=True,
)

_DUR = re.compile(r"^(\d+)([mhdw])$")
_UNITS = {"m": 60, "h": 3600, "d": 86400, "w": 604800}


def parse_duration(text: str | None) -> int | None:
    if not text:
        return None
    m = _DUR.match(text.strip().lower())
    return int(m.group(1)) * _UNITS[m.group(2)] if m else None


def human(seconds: int) -> str:
    for unit, size in (("w", 604800), ("d", 86400), ("h", 3600), ("m", 60)):
        if seconds % size == 0:
            return f"{seconds // size}{unit}"
    return f"{seconds}s"


def extract_target(msg: Message) -> tuple[int | None, str]:
    """Returns (user_id, remaining_args). Target from reply or first arg (@user or id)."""
    parts = (msg.text or "").split(maxsplit=2)
    args = parts[1:] if len(parts) > 1 else []
    if msg.reply_to_message and msg.reply_to_message.from_user:
        return msg.reply_to_message.from_user.id, " ".join(args)
    if args and args[0].lstrip("-").isdigit():
        return int(args[0]), " ".join(args[1:])
    return None, " ".join(args)


async def mention(bot: Bot, chat_id: int, user_id: int) -> str:
    try:
        m = await bot.get_chat_member(chat_id, user_id)
        name = m.user.full_name
    except Exception:
        name = str(user_id)
    return f'<a href="tg://user?id={user_id}">{name}</a>'


async def log_action(group: dict, type_: str, actor: int, target: int | None, meta: dict | None = None):
    days = limit_for(group.get("plan", "free"), "log_days")
    await logs.add(group["_id"], type_, actor, target, meta or {}, days)


async def mute(bot: Bot, group: dict, user_id: int, by: int, seconds: int | None = None):
    chat_id = group["_id"]
    until = now() + timedelta(seconds=seconds) if seconds else None
    await bot.restrict_chat_member(chat_id, user_id, permissions=MUTE_PERMS, until_date=until)
    if seconds:
        await timed_actions.add(chat_id, user_id, "unmute", until)
    await log_action(group, "mute", by, user_id, {"seconds": seconds})


async def unmute(bot: Bot, group: dict, user_id: int, by: int):
    await bot.restrict_chat_member(group["_id"], user_id, permissions=UNMUTE_PERMS)
    await log_action(group, "unmute", by, user_id)


async def ban(bot: Bot, group: dict, user_id: int, by: int, seconds: int | None = None):
    chat_id = group["_id"]
    until = now() + timedelta(seconds=seconds) if seconds else None
    await bot.ban_chat_member(chat_id, user_id, until_date=until)
    if seconds:
        await timed_actions.add(chat_id, user_id, "unban", until)
    await log_action(group, "ban", by, user_id, {"seconds": seconds})


async def unban(bot: Bot, group: dict, user_id: int, by: int):
    await bot.unban_chat_member(group["_id"], user_id, only_if_banned=True)
    await log_action(group, "unban", by, user_id)


async def kick(bot: Bot, group: dict, user_id: int, by: int):
    await bot.ban_chat_member(group["_id"], user_id)
    await bot.unban_chat_member(group["_id"], user_id)
    await log_action(group, "kick", by, user_id)


async def auto_delete(msg: Message, after: int):
    if after <= 0:
        return

    async def _run():
        await asyncio.sleep(after)
        try:
            await msg.delete()
        except Exception:
            pass

    asyncio.create_task(_run())


async def purge(bot: Bot, chat_id: int, from_id: int, to_id: int) -> int:
    ids = list(range(from_id, to_id + 1))
    deleted = 0
    for i in range(0, len(ids), 100):
        batch = ids[i:i + 100]
        try:
            await bot.delete_messages(chat_id, batch)
            deleted += len(batch)
        except Exception:
            for mid in batch:
                try:
                    await bot.delete_message(chat_id, mid)
                    deleted += 1
                except Exception:
                    pass
    return deleted
