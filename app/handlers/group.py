import asyncio
import html
import re
import time
from collections import defaultdict, deque

from aiogram import Bot, F, Router
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, ChatPermissions, Message

from app.db.client import db
from app.db.repos.groups import groups
from app.db.repos.notes import notes
from app.db.repos.users import users
from app.db.repos.warns import warns
from app.keyboards.common import (
    captcha_kb,
    open_pm_kb,
    report_kb,
    undo_kb,
)
from app.middlewares.auth import bust_admins, get_admins
from app.services import captcha
from app.services.billing import check_cap
from app.services.moderation import (
    auto_delete,
    ban,
    extract_target,
    human,
    kick,
    mention,
    mute,
    parse_duration,
    purge,
    unban,
    unmute,
)

router = Router(name="groups")

GROUP_TYPES = {ChatType.GROUP, ChatType.SUPERGROUP}
LOCK_TYPES = {
    "links",
    "forward",
    "sticker",
    "gif",
    "media",
    "url",
    "mention",
    "bot",
    "inline",
    "poll",
    "game",
    "contact",
    "location",
}

_flood_buckets: dict[tuple[int, int], deque] = defaultdict(deque)


def is_group(message: Message) -> bool:
    return message.chat.type in GROUP_TYPES


async def require_admin(message: Message, bot: Bot) -> bool:
    if not message.from_user:
        return False

    admins = await get_admins(bot, message.chat.id)

    if message.from_user.id not in admins:
        return False

    return True


async def safe_delete(message: Message):
    try:
        await message.delete()
    except Exception:
        pass


async def reject_admin_target(bot: Bot, chat_id: int, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        return member.status in {
            ChatMemberStatus.CREATOR,
            ChatMemberStatus.ADMINISTRATOR,
        }
    except Exception:
        return False


async def target_or_error(message: Message) -> tuple[int | None, str]:
    user_id, args = extract_target(message)

    if user_id is None:
        response = await message.reply(
            "Reply to a user's message or provide their numeric Telegram user ID."
        )
        await auto_delete(response, 30)

    return user_id, args


async def moderation_allowed(
    message: Message,
    bot: Bot,
    target_id: int,
) -> bool:
    me = await bot.get_me()

    if target_id == me.id:
        response = await message.reply("I cannot moderate myself.")
        await auto_delete(response, 20)
        return False

    if target_id == message.from_user.id:
        response = await message.reply("You cannot use this command on yourself.")
        await auto_delete(response, 20)
        return False

    if await reject_admin_target(bot, message.chat.id, target_id):
        response = await message.reply("I cannot moderate another group administrator.")
        await auto_delete(response, 20)
        return False

    return True


def reason_or_default(text: str) -> str:
    value = text.strip()
    return value[:500] if value else "No reason provided"


@router.message(Command("settings"))
async def settings_command(message: Message, bot: Bot):
    if not is_group(message) or not await require_admin(message, bot):
        return

    await users.add_admin_group(message.from_user.id, message.chat.id)

    me = await bot.get_me()

    response = await message.reply(
        "⚙️ Configure this group privately:",
        reply_markup=open_pm_kb(me.username or "", message.chat.id),
    )

    await auto_delete(response, 30)
    await auto_delete(message, 30)


@router.message(Command("warn"))
async def warn_command(message: Message, bot: Bot, group: dict):
    if not is_group(message) or not await require_admin(message, bot):
        return

    target_id, args = await target_or_error(message)

    if target_id is None or not await moderation_allowed(message, bot, target_id):
        return

    reason = reason_or_default(args)
    count = await warns.add(
        message.chat.id,
        target_id,
        reason,
        message.from_user.id,
    )

    warn_config = group.get("settings", {}).get("warns", {})
    limit = int(warn_config.get("limit", 3))
    display_name = await mention(bot, message.chat.id, target_id)

    if count >= limit:
        action = warn_config.get("action", "mute")
        duration = int(warn_config.get("duration", 86400))

        if action == "ban":
            await ban(bot, group, target_id, message.from_user.id)
            action_text = "banned"
        elif action == "kick":
            await kick(bot, group, target_id, message.from_user.id)
            action_text = "kicked"
        else:
            await mute(
                bot,
                group,
                target_id,
                message.from_user.id,
                duration,
            )
            action_text = f"muted for {human(duration)}"

        await warns.reset(message.chat.id, target_id)

        response = await message.reply(
            f"⚠️ {display_name} reached {limit}/{limit} warns and was "
            f"<b>{action_text}</b>.\nReason: {html.escape(reason)}"
        )
    else:
        response = await message.reply(
            f"⚠️ {display_name} warned ({count}/{limit}).\n"
            f"Reason: {html.escape(reason)}",
            reply_markup=undo_kb("warn", message.chat.id, target_id),
        )

    await auto_delete(response, 60)


@router.message(Command("dwarn"))
async def delete_warn_command(message: Message, bot: Bot, group: dict):
    replied = message.reply_to_message

    if replied:
        await safe_delete(replied)

    await warn_command(message, bot, group)


@router.message(Command("rmwarn"))
async def remove_warn_command(message: Message, bot: Bot):
    if not is_group(message) or not await require_admin(message, bot):
        return

    target_id, _ = await target_or_error(message)

    if target_id is None:
        return

    removed = await warns.remove_last(message.chat.id, target_id)
    display_name = await mention(bot, message.chat.id, target_id)

    text = (
        f"↩️ Removed the latest warning from {display_name}."
        if removed
        else f"{display_name} has no warnings."
    )

    response = await message.reply(text)
    await auto_delete(response, 30)


@router.message(Command("resetwarns"))
async def reset_warns_command(message: Message, bot: Bot):
    if not is_group(message) or not await require_admin(message, bot):
        return

    target_id, _ = await target_or_error(message)

    if target_id is None:
        return

    await warns.reset(message.chat.id, target_id)
    display_name = await mention(bot, message.chat.id, target_id)

    response = await message.reply(f"✅ Reset all warnings for {display_name}.")
    await auto_delete(response, 30)


@router.message(Command("warns"))
async def list_warns_command(message: Message, bot: Bot):
    if not is_group(message):
        return

    target_id, _ = extract_target(message)

    if target_id is None:
        target_id = message.from_user.id

    records = await warns.list(message.chat.id, target_id)
    display_name = await mention(bot, message.chat.id, target_id)

    if not records:
        response = await message.reply(f"{display_name} has no warnings.")
        await auto_delete(response, 30)
        return

    lines = [f"⚠️ <b>Warnings for {display_name}</b>\n"]

    for index, record in enumerate(records, start=1):
        reason = html.escape(record.get("reason", "No reason"))
        lines.append(f"{index}. {reason}")

    response = await message.reply("\n".join(lines))
    await auto_delete(response, 60)


@router.message(Command("ban"))
async def ban_command(message: Message, bot: Bot, group: dict):
    if not is_group(message) or not await require_admin(message, bot):
        return

    target_id, args = await target_or_error(message)

    if target_id is None or not await moderation_allowed(message, bot, target_id):
        return

    await ban(bot, group, target_id, message.from_user.id)
    display_name = await mention(bot, message.chat.id, target_id)

    response = await message.reply(
        f"🚫 {display_name} was banned.\n"
        f"Reason: {html.escape(reason_or_default(args))}",
        reply_markup=undo_kb("ban", message.chat.id, target_id),
    )

    await auto_delete(response, 60)


@router.message(Command("tban"))
async def timed_ban_command(message: Message, bot: Bot, group: dict):
    if not is_group(message) or not await require_admin(message, bot):
        return

    target_id, args = await target_or_error(message)

    if target_id is None or not await moderation_allowed(message, bot, target_id):
        return

    parts = args.split(maxsplit=1)
    seconds = parse_duration(parts[0] if parts else None)

    if not seconds:
        response = await message.reply(
            "Usage: reply with <code>/tban 2h reason</code>."
        )
        await auto_delete(response, 30)
        return

    reason = reason_or_default(parts[1] if len(parts) > 1 else "")
    await ban(bot, group, target_id, message.from_user.id, seconds)
    display_name = await mention(bot, message.chat.id, target_id)

    response = await message.reply(
        f"🚫 {display_name} was banned for <b>{human(seconds)}</b>.\n"
        f"Reason: {html.escape(reason)}",
        reply_markup=undo_kb("ban", message.chat.id, target_id),
    )

    await auto_delete(response, 60)


@router.message(Command("unban"))
async def unban_command(message: Message, bot: Bot, group: dict):
    if not is_group(message) or not await require_admin(message, bot):
        return

    target_id, _ = await target_or_error(message)

    if target_id is None:
        return

    await unban(bot, group, target_id, message.from_user.id)
    display_name = await mention(bot, message.chat.id, target_id)

    response = await message.reply(f"✅ {display_name} was unbanned.")
    await auto_delete(response, 30)


@router.message(Command("mute"))
async def mute_command(message: Message, bot: Bot, group: dict):
    if not is_group(message) or not await require_admin(message, bot):
        return

    target_id, args = await target_or_error(message)

    if target_id is None or not await moderation_allowed(message, bot, target_id):
        return

    await mute(bot, group, target_id, message.from_user.id)
    display_name = await mention(bot, message.chat.id, target_id)

    response = await message.reply(
        f"🔇 {display_name} was muted.\n"
        f"Reason: {html.escape(reason_or_default(args))}",
        reply_markup=undo_kb("mute", message.chat.id, target_id),
    )

    await auto_delete(response, 60)


@router.message(Command("tmute"))
async def timed_mute_command(message: Message, bot: Bot, group: dict):
    if not is_group(message) or not await require_admin(message, bot):
        return

    target_id, args = await target_or_error(message)

    if target_id is None or not await moderation_allowed(message, bot, target_id):
        return

    parts = args.split(maxsplit=1)
    seconds = parse_duration(parts[0] if parts else None)

    if not seconds:
        response = await message.reply(
            "Usage: reply with <code>/tmute 30m reason</code>."
        )
        await auto_delete(response, 30)
        return

    reason = reason_or_default(parts[1] if len(parts) > 1 else "")
    await mute(bot, group, target_id, message.from_user.id, seconds)
    display_name = await mention(bot, message.chat.id, target_id)

    response = await message.reply(
        f"🔇 {display_name} was muted for <b>{human(seconds)}</b>.\n"
        f"Reason: {html.escape(reason)}",
        reply_markup=undo_kb("mute", message.chat.id, target_id),
    )

    await auto_delete(response, 60)


@router.message(Command("unmute"))
async def unmute_command(message: Message, bot: Bot, group: dict):
    if not is_group(message) or not await require_admin(message, bot):
        return

    target_id, _ = await target_or_error(message)

    if target_id is None:
        return

    await unmute(bot, group, target_id, message.from_user.id)
    display_name = await mention(bot, message.chat.id, target_id)

    response = await message.reply(f"✅ {display_name} was unmuted.")
    await auto_delete(response, 30)


@router.message(Command("kick"))
async def kick_command(message: Message, bot: Bot, group: dict):
    if not is_group(message) or not await require_admin(message, bot):
        return

    target_id, args = await target_or_error(message)

    if target_id is None or not await moderation_allowed(message, bot, target_id):
        return

    await kick(bot, group, target_id, message.from_user.id)
    display_name = await mention(bot, message.chat.id, target_id)

    response = await message.reply(
        f"👢 {display_name} was kicked.\n"
        f"Reason: {html.escape(reason_or_default(args))}"
    )

    await auto_delete(response, 60)


@router.message(Command("del"))
async def delete_command(message: Message, bot: Bot):
    if not is_group(message) or not await require_admin(message, bot):
        return

    if message.reply_to_message:
        await safe_delete(message.reply_to_message)

    await safe_delete(message)


@router.message(Command("purge"))
async def purge_command(message: Message, bot: Bot):
    if not is_group(message) or not await require_admin(message, bot):
        return

    if not message.reply_to_message:
        response = await message.reply(
            "Reply to the first message you want to delete, then send /purge."
        )
        await auto_delete(response, 30)
        return

    start_id = message.reply_to_message.message_id
    end_id = message.message_id

    count = await purge(bot, message.chat.id, start_id, end_id)

    response = await bot.send_message(
        message.chat.id,
        f"🧹 Deleted approximately {count} messages.",
    )

    await auto_delete(response, 10)


@router.message(Command("lock"))
async def lock_command(
    message: Message,
    bot: Bot,
    group: dict,
    command: CommandObject,
):
    if not is_group(message) or not await require_admin(message, bot):
        return

    lock_type = (command.args or "").strip().lower()

    if lock_type not in LOCK_TYPES:
        response = await message.reply(
            "Available lock types:\n"
            "<code>"
            + " ".join(sorted(LOCK_TYPES))
            + "</code>"
        )
        await auto_delete(response, 45)
        return

    await groups.set_setting(
        message.chat.id,
        f"locks.{lock_type}",
        True,
    )

    response = await message.reply(f"🔒 Locked <b>{lock_type}</b> messages.")
    await auto_delete(response, 30)


@router.message(Command("unlock"))
async def unlock_command(
    message: Message,
    bot: Bot,
    group: dict,
    command: CommandObject,
):
    if not is_group(message) or not await require_admin(message, bot):
        return

    lock_type = (command.args or "").strip().lower()

    if lock_type not in LOCK_TYPES:
        response = await message.reply(
            "Available lock types:\n"
            "<code>"
            + " ".join(sorted(LOCK_TYPES))
            + "</code>"
        )
        await auto_delete(response, 45)
        return

    await groups.set_setting(
        message.chat.id,
        f"locks.{lock_type}",
        False,
    )

    response = await message.reply(f"🔓 Unlocked <b>{lock_type}</b> messages.")
    await auto_delete(response, 30)


@router.message(Command("locks"))
async def locks_command(message: Message, group: dict):
    if not is_group(message):
        return

    lock_settings = group.get("settings", {}).get("locks", {})
    active = sorted(name for name, value in lock_settings.items() if value)

    response = await message.reply(
        "🔒 <b>Active locks</b>\n\n"
        + (", ".join(active) if active else "Nothing is locked.")
    )

    await auto_delete(response, 45)


@router.message(Command("setrules"))
async def set_rules_command(
    message: Message,
    bot: Bot,
    command: CommandObject,
):
    if not is_group(message) or not await require_admin(message, bot):
        return

    rules_text = (command.args or "").strip()

    if not rules_text and message.reply_to_message:
        rules_text = (
            message.reply_to_message.text
            or message.reply_to_message.caption
            or ""
        ).strip()

    if not rules_text:
        response = await message.reply(
            "Usage: <code>/setrules Your group rules</code>, "
            "or reply to a rules message."
        )
        await auto_delete(response, 45)
        return

    await groups.set_setting(
        message.chat.id,
        "rules",
        rules_text[:4000],
    )

    response = await message.reply("✅ Group rules updated.")
    await auto_delete(response, 30)


@router.message(Command("rules"))
async def rules_command(message: Message, group: dict):
    if not is_group(message):
        return

    rules_text = group.get("settings", {}).get("rules")

    if not rules_text:
        response = await message.reply("No group rules have been configured.")
    else:
        response = await message.reply(
            f"📋 <b>{html.escape(group['title'])} rules</b>\n\n"
            f"{html.escape(rules_text)}"
        )

    await auto_delete(response, 120)


def note_content(source: Message) -> tuple[str, str | None, str | None]:
    if source.text:
        return "text", source.text, None

    if source.caption and not any(
        [
            source.photo,
            source.video,
            source.document,
            source.animation,
            source.audio,
            source.voice,
        ]
    ):
        return "text", source.caption, None

    if source.photo:
        return "photo", source.caption, source.photo[-1].file_id

    if source.video:
        return "video", source.caption, source.video.file_id

    if source.document:
        return "document", source.caption, source.document.file_id

    if source.animation:
        return "animation", source.caption, source.animation.file_id

    if source.audio:
        return "audio", source.caption, source.audio.file_id

    if source.voice:
        return "voice", source.caption, source.voice.file_id

    if source.sticker:
        return "sticker", None, source.sticker.file_id

    return "text", None, None


async def send_note(message: Message, note: dict):
    content_type = note.get("content_type", "text")
    content = note.get("content") or ""
    file_id = note.get("file_id")

    if content_type == "photo" and file_id:
        await message.answer_photo(file_id, caption=content)
    elif content_type == "video" and file_id:
        await message.answer_video(file_id, caption=content)
    elif content_type == "document" and file_id:
        await message.answer_document(file_id, caption=content)
    elif content_type == "animation" and file_id:
        await message.answer_animation(file_id, caption=content)
    elif content_type == "audio" and file_id:
        await message.answer_audio(file_id, caption=content)
    elif content_type == "voice" and file_id:
        await message.answer_voice(file_id, caption=content)
    elif content_type == "sticker" and file_id:
        await message.answer_sticker(file_id)
    else:
        await message.answer(html.escape(content))


@router.message(Command("save"))
async def save_note_command(
    message: Message,
    bot: Bot,
    group: dict,
    command: CommandObject,
):
    if not is_group(message) or not await require_admin(message, bot):
        return

    args = (command.args or "").strip()
    parts = args.split(maxsplit=1)

    if not parts:
        response = await message.reply(
            "Usage: <code>/save name content</code>, or reply to a message "
            "with <code>/save name</code>."
        )
        await auto_delete(response, 45)
        return

    key = parts[0].lower().lstrip("#")

    if not re.fullmatch(r"[a-z0-9_]{1,64}", key):
        response = await message.reply(
            "Note names may contain lowercase letters, numbers and underscores."
        )
        await auto_delete(response, 30)
        return

    existing = await notes.get(message.chat.id, key)

    if not existing:
        allowed, current, limit = await check_cap(group, "notes")

        if not allowed:
            response = await message.reply(
                f"🔒 Notes limit reached ({current}/{limit}). "
                "Open /settings to upgrade."
            )
            await auto_delete(response, 45)
            return

    if message.reply_to_message:
        source = message.reply_to_message
        content_type, content, file_id = note_content(source)
    elif len(parts) > 1:
        content_type, content, file_id = "text", parts[1], None
    else:
        response = await message.reply(
            "Add note content after the name or reply to a message."
        )
        await auto_delete(response, 30)
        return

    await notes.save(
        message.chat.id,
        key,
        content_type,
        content,
        file_id,
        message.from_user.id,
    )

    response = await message.reply(f"✅ Saved note <code>#{key}</code>.")
    await auto_delete(response, 30)


@router.message(Command("clear"))
async def clear_note_command(
    message: Message,
    bot: Bot,
    command: CommandObject,
):
    if not is_group(message) or not await require_admin(message, bot):
        return

    key = (command.args or "").strip().lower().lstrip("#")

    if not key:
        response = await message.reply("Usage: <code>/clear name</code>")
        await auto_delete(response, 30)
        return

    deleted = await notes.delete(message.chat.id, key)

    response = await message.reply(
        f"✅ Deleted note <code>#{html.escape(key)}</code>."
        if deleted
        else "That note does not exist."
    )

    await auto_delete(response, 30)


@router.message(Command("notes"))
async def notes_command(message: Message):
    if not is_group(message):
        return

    records = await notes.list(message.chat.id)

    if not records:
        response = await message.reply("No notes have been saved.")
        await auto_delete(response, 30)
        return

    names = " ".join(f"#{html.escape(item['key'])}" for item in records)

    response = await message.reply(
        f"📝 <b>Saved notes</b>\n\n{names}"
    )

    await auto_delete(response, 60)


@router.message(Command("report"))
async def report_command(message: Message, bot: Bot, group: dict):
    if not is_group(message) or not message.reply_to_message:
        return

    reported_message = message.reply_to_message

    if not reported_message.from_user:
        return

    admins = await bot.get_chat_administrators(message.chat.id)
    reporter = html.escape(message.from_user.full_name)
    reported = html.escape(reported_message.from_user.full_name)

    report_text = (
        f"📣 <b>New report in {html.escape(group['title'])}</b>\n\n"
        f"Reported by: {reporter}\n"
        f"Reported user: {reported}\n"
        f"Message ID: <code>{reported_message.message_id}</code>"
    )

    sent = 0

    for admin in admins:
        if admin.user.is_bot:
            continue

        try:
            await bot.send_message(
                admin.user.id,
                report_text,
                reply_markup=report_kb(
                    message.chat.id,
                    reported_message.message_id,
                    reported_message.from_user.id,
                ),
            )
            sent += 1
        except Exception:
            pass

    response = await message.reply(
        "📣 Report sent to group administrators."
        if sent
        else "⚠️ I could not privately contact the administrators. "
             "They must start the bot first."
    )

    await auto_delete(response, 30)
    await auto_delete(message, 30)


@router.message(Command("setwelcome"))
async def set_welcome_command(
    message: Message,
    bot: Bot,
    command: CommandObject,
):
    if not is_group(message) or not await require_admin(message, bot):
        return

    welcome_text = (command.args or "").strip()

    if not welcome_text:
        response = await message.reply(
            "Usage: <code>/setwelcome Welcome {mention} to {chatname}!</code>"
        )
        await auto_delete(response, 45)
        return

    await groups.set_setting(
        message.chat.id,
        "welcome.text",
        welcome_text[:4000],
    )
    await groups.set_setting(
        message.chat.id,
        "welcome.on",
        True,
    )

    response = await message.reply("✅ Welcome message updated and enabled.")
    await auto_delete(response, 30)


@router.message(F.new_chat_members)
async def new_members_handler(message: Message, bot: Bot, group: dict):
    settings_data = group.get("settings", {})
    captcha_settings = settings_data.get("captcha", {})
    welcome_settings = settings_data.get("welcome", {})

    me = await bot.get_me()

    for member in message.new_chat_members:
        if member.id == me.id:
            try:
                bot_member = await bot.get_chat_member(message.chat.id, me.id)
                ready = bot_member.status == ChatMemberStatus.ADMINISTRATOR
            except Exception:
                ready = False

            await groups.set_active(message.chat.id, True)

            text = (
                "✅ I'm ready. Administrators can use /settings."
                if ready
                else "⚠️ Make me an administrator with permission to delete "
                     "messages and restrict users."
            )

            await message.answer(text)
            continue

        if member.is_bot:
            continue

        if captcha_settings.get("on", False):
            try:
                await bot.restrict_chat_member(
                    message.chat.id,
                    member.id,
                    permissions=ChatPermissions(can_send_messages=False),
                )

                timeout = int(captcha_settings.get("timeout", 300))

                captcha_message = await message.answer(
                    f"👋 {member.mention_html()}, press the button below within "
                    f"{timeout // 60 or 1} minute(s) to prove you're human.",
                    reply_markup=captcha_kb(member.id),
                )

                await captcha.register(
                    message.chat.id,
                    member.id,
                    captcha_message.message_id,
                    timeout,
                )
            except Exception:
                pass

        elif welcome_settings.get("on", True):
            template = welcome_settings.get(
                "text",
                "Welcome {mention} to {chatname}!",
            )

            replacements = {
                "{first}": html.escape(member.first_name),
                "{last}": html.escape(member.last_name or ""),
                "{mention}": member.mention_html(),
                "{username}": (
                    f"@{html.escape(member.username)}"
                    if member.username
                    else member.mention_html()
                ),
                "{chatname}": html.escape(message.chat.title or "the group"),
            }

            welcome_text = template

            for key, value in replacements.items():
                welcome_text = welcome_text.replace(key, value)

            sent = await message.answer(welcome_text)

            delete_after = int(welcome_settings.get("del_after", 300))
            await auto_delete(sent, delete_after)

    if settings_data.get("clean_service", True):
        await safe_delete(message)


@router.message(F.left_chat_member)
async def left_member_handler(message: Message, group: dict):
    settings_data = group.get("settings", {})

    if settings_data.get("goodbye", {}).get("on", False):
        member = message.left_chat_member
        template = settings_data["goodbye"].get("text", "Bye {first}.")

        goodbye_text = template.replace(
            "{first}",
            html.escape(member.first_name),
        )

        sent = await message.answer(goodbye_text)
        await auto_delete(sent, 120)

    if settings_data.get("clean_service", True):
        await safe_delete(message)


@router.callback_query(F.data.startswith("captcha:"))
async def captcha_callback(query: CallbackQuery, bot: Bot):
    try:
        expected_user_id = int(query.data.split(":", 1)[1])
    except (ValueError, IndexError):
        await query.answer("Invalid captcha.", show_alert=True)
        return

    if query.from_user.id != expected_user_id:
        await query.answer(
            "This verification button belongs to another member.",
            show_alert=True,
        )
        return

    record = await captcha.solve(
        query.message.chat.id,
        query.from_user.id,
    )

    if not record:
        await query.answer(
            "This captcha has expired or was already solved.",
            show_alert=True,
        )
        return

    await bot.restrict_chat_member(
        query.message.chat.id,
        query.from_user.id,
        permissions=ChatPermissions(
            can_send_messages=True,
            can_send_audios=True,
            can_send_documents=True,
            can_send_photos=True,
            can_send_videos=True,
            can_send_video_notes=True,
            can_send_voice_notes=True,
            can_send_polls=True,
            can_send_other_messages=True,
            can_add_web_page_previews=True,
            can_invite_users=True,
        ),
    )

    await query.answer("Verified successfully.")
    await query.message.edit_text(
        f"✅ {query.from_user.mention_html()} has been verified."
    )
    await auto_delete(query.message, 15)


@router.callback_query(F.data.startswith("undo:"))
async def undo_callback(query: CallbackQuery, bot: Bot):
    parts = query.data.split(":")

    if len(parts) != 4:
        await query.answer("Invalid action.", show_alert=True)
        return

    action = parts[1]

    try:
        chat_id = int(parts[2])
        user_id = int(parts[3])
    except ValueError:
        await query.answer("Invalid action.", show_alert=True)
        return

    admins = await get_admins(bot, chat_id)

    if query.from_user.id not in admins:
        await query.answer("Administrators only.", show_alert=True)
        return

    group = await groups.get(chat_id)

    if not group:
        await query.answer("Group not found.", show_alert=True)
        return

    if action == "warn":
        changed = await warns.remove_last(chat_id, user_id)

        if not changed:
            await query.answer("Warning already removed.", show_alert=True)
            return

    elif action == "ban":
        await unban(bot, group, user_id, query.from_user.id)

    elif action == "mute":
        await unmute(bot, group, user_id, query.from_user.id)

    else:
        await query.answer("Unknown action.", show_alert=True)
        return

    await query.answer("Action undone.")

    try:
        await query.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass


@router.callback_query(F.data.startswith("rep:"))
async def report_action_callback(query: CallbackQuery, bot: Bot):
    parts = query.data.split(":")

    if len(parts) < 2:
        await query.answer("Invalid report.", show_alert=True)
        return

    action = parts[1]

    if action == "ignore":
        await query.answer("Report ignored.")
        await query.message.edit_reply_markup(reply_markup=None)
        return

    if len(parts) != 6:
        await query.answer("Invalid report.", show_alert=True)
        return

    try:
        chat_id = int(parts[2])
        message_id = int(parts[3])
        user_id = int(parts[4])
    except ValueError:
        await query.answer("Invalid report.", show_alert=True)
        return

    admins = await get_admins(bot, chat_id)

    if query.from_user.id not in admins:
        await query.answer("Administrators only.", show_alert=True)
        return

    if action == "del":
        try:
            await bot.delete_message(chat_id, message_id)
        except Exception:
            await query.answer("I could not delete that message.", show_alert=True)
            return

        await query.answer("Message deleted.")

    elif action == "ban":
        group = await groups.get(chat_id)

        if not group:
            await query.answer("Group not found.", show_alert=True)
            return

        await ban(bot, group, user_id, query.from_user.id)

        try:
            await bot.delete_message(chat_id, message_id)
        except Exception:
            pass

        await query.answer("User banned.")

    await query.message.edit_reply_markup(reply_markup=None)


@router.my_chat_member()
async def bot_status_handler(event, bot: Bot):
    chat_id = event.chat.id
    new_status = event.new_chat_member.status

    active = new_status in {
        ChatMemberStatus.MEMBER,
        ChatMemberStatus.ADMINISTRATOR,
    }

    try:
        await groups.ensure(chat_id, event.chat.title or "Telegram Group")
        await groups.set_active(chat_id, active)
    except Exception:
        pass

    bust_admins(chat_id)


@router.chat_member()
async def member_status_handler(event):
    bust_admins(event.chat.id)


def contains_link(message: Message) -> bool:
    entities = list(message.entities or []) + list(message.caption_entities or [])

    for entity in entities:
        if entity.type in {"url", "text_link"}:
            return True

    content = message.text or message.caption or ""

    return bool(
        re.search(
            r"(https?://|www\.|t\.me/|telegram\.me/)",
            content,
            re.IGNORECASE,
        )
    )


def has_entity(message: Message, entity_type: str) -> bool:
    entities = list(message.entities or []) + list(message.caption_entities or [])
    return any(entity.type == entity_type for entity in entities)


def violates_lock(message: Message, locks: dict) -> bool:
    if locks.get("links") and contains_link(message):
        return True

    if locks.get("url") and contains_link(message):
        return True

    if locks.get("forward") and message.forward_origin:
        return True

    if locks.get("sticker") and message.sticker:
        return True

    if locks.get("gif") and message.animation:
        return True

    if locks.get("media") and any(
        [
            message.photo,
            message.video,
            message.document,
            message.audio,
            message.voice,
            message.video_note,
            message.animation,
        ]
    ):
        return True

    if locks.get("mention") and has_entity(message, "mention"):
        return True

    if locks.get("inline") and message.via_bot:
        return True

    if locks.get("poll") and message.poll:
        return True

    if locks.get("game") and message.game:
        return True

    if locks.get("contact") and message.contact:
        return True

    if locks.get("location") and message.location:
        return True

    return False


async def apply_flood_control(
    message: Message,
    bot: Bot,
    group: dict,
) -> bool:
    flood = group.get("settings", {}).get("flood", {})

    if not flood.get("on", False) or not message.from_user:
        return False

    admins = await get_admins(bot, message.chat.id)

    if message.from_user.id in admins:
        return False

    key = (message.chat.id, message.from_user.id)
    bucket = _flood_buckets[key]
    now_value = time.monotonic()
    seconds = int(flood.get("seconds", 5))
    count = int(flood.get("count", 8))

    while bucket and now_value - bucket[0] > seconds:
        bucket.popleft()

    bucket.append(now_value)

    if len(bucket) < count:
        return False

    bucket.clear()

    await mute(
        bot,
        group,
        message.from_user.id,
        0,
        300,
    )

    notice = await message.answer(
        f"🌊 {message.from_user.mention_html()} was muted for 5 minutes "
        "for flooding."
    )

    await auto_delete(notice, 30)
    return True


@router.message(F.text.regexp(r"^#[a-zA-Z0-9_]{1,64}$"))
async def note_trigger_handler(message: Message):
    if not is_group(message):
        return

    key = (message.text or "")[1:].lower()
    note = await notes.get(message.chat.id, key)

    if note:
        await send_note(message, note)


@router.message()
async def moderation_watch_handler(message: Message, bot: Bot, group: dict):
    if not is_group(message) or not message.from_user:
        return

    if message.text and message.text.startswith("/"):
        return

    admins = await get_admins(bot, message.chat.id)

    if message.from_user.id in admins:
        return

    if await apply_flood_control(message, bot, group):
        return

    locks = group.get("settings", {}).get("locks", {})

    if violates_lock(message, locks):
        await safe_delete(message)
