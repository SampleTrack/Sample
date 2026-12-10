import html

from aiogram import Bot, F, Router
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message

from app.config import settings
from app.db.client import db
from app.db.repos.groups import groups
from app.db.repos.users import users
from app.keyboards.common import (
    back_kb,
    groups_kb,
    plans_kb,
    settings_home_kb,
    start_kb,
    toggle_kb,
)
from app.texts import en

router = Router(name="private")
router.message.filter(F.chat.type == ChatType.PRIVATE)
router.callback_query.filter(F.message.chat.type == ChatType.PRIVATE)


async def bot_username(bot: Bot) -> str:
    me = await bot.get_me()
    return me.username or ""


async def user_can_manage(bot: Bot, user_id: int, chat_id: int) -> bool:
    if user_id in settings.sudo_list:
        return True

    try:
        member = await bot.get_chat_member(chat_id, user_id)
        return member.status in {
            ChatMemberStatus.CREATOR,
            ChatMemberStatus.ADMINISTRATOR,
        }
    except Exception:
        return False


async def managed_groups(bot: Bot, user_id: int) -> list[dict]:
    user = await users.get(user_id)
    known_ids = list((user or {}).get("groups_admin", []))

    result = []

    for chat_id in known_ids:
        group = await groups.get(chat_id)
        if not group or not group.get("active", True):
            continue

        if await user_can_manage(bot, user_id, chat_id):
            result.append(group)
        else:
            await users.remove_admin_group(user_id, chat_id)

    return result


async def show_main_menu(message: Message, bot: Bot):
    docs = await managed_groups(bot, message.from_user.id)
    username = await bot_username(bot)

    if not docs:
        await message.answer(
            en.START_NEW,
            reply_markup=start_kb(username),
        )
        return

    lines = []
    for group in docs:
        badge = "💎 Pro" if group.get("plan") != "free" else "🆓 Free"
        lines.append(f"• {html.escape(group['title'])}  {badge}")

    text = en.START_BACK.format(
        first=html.escape(message.from_user.first_name),
        n=len(docs),
        lines="\n".join(lines),
    )

    await message.answer(
        text,
        reply_markup=groups_kb(docs, username),
    )


async def open_group_home(
    target: Message,
    bot: Bot,
    user_id: int,
    chat_id: int,
    edit: bool = False,
):
    if not await user_can_manage(bot, user_id, chat_id):
        text = (
            "⚠️ You must be an administrator in this group before you can "
            "change its settings."
        )

        if edit:
            await target.edit_text(text)
        else:
            await target.answer(text)
        return

    try:
        chat = await bot.get_chat(chat_id)
    except Exception:
        text = "⚠️ I cannot access that group. Add me again and make me an administrator."

        if edit:
            await target.edit_text(text)
        else:
            await target.answer(text)
        return

    group = await groups.ensure(chat_id, chat.title or "Telegram Group")
    await users.add_admin_group(user_id, chat_id)

    try:
        members = await bot.get_chat_member_count(chat_id)
    except Exception:
        members = "Unknown"

    plan = "💎 Pro" if group.get("plan") != "free" else "🆓 Free"

    text = en.SETTINGS_HOME.format(
        title=html.escape(group["title"]),
        plan=plan,
        members=members,
    )

    if edit:
        await target.edit_text(
            text,
            reply_markup=settings_home_kb(chat_id),
        )
    else:
        await target.answer(
            text,
            reply_markup=settings_home_kb(chat_id),
        )


@router.message(CommandStart())
async def start_command(
    message: Message,
    bot: Bot,
    command: CommandObject,
):
    argument = command.args or ""

    if argument.startswith("settings_"):
        raw_chat_id = argument.removeprefix("settings_")

        try:
            chat_id = int(raw_chat_id)
        except ValueError:
            await message.answer("Invalid group settings link.")
            return

        await open_group_home(
            target=message,
            bot=bot,
            user_id=message.from_user.id,
            chat_id=chat_id,
        )
        return

    if argument.startswith("premium_"):
        raw_chat_id = argument.removeprefix("premium_")

        try:
            chat_id = int(raw_chat_id)
        except ValueError:
            await message.answer("Invalid premium link.")
            return

        if not await user_can_manage(bot, message.from_user.id, chat_id):
            await message.answer("You must be a group administrator to upgrade it.")
            return

        await message.answer(
            en.PREMIUM_INTRO,
            reply_markup=plans_kb(chat_id),
        )
        return

    await show_main_menu(message, bot)


@router.message(Command("mygroups"))
async def my_groups_command(message: Message, bot: Bot):
    await show_main_menu(message, bot)


@router.message(Command("help"))
async def help_command(message: Message):
    await message.answer(en.HELP)


@router.message(Command("premium"))
async def premium_command(message: Message, bot: Bot):
    docs = await managed_groups(bot, message.from_user.id)

    if not docs:
        username = await bot_username(bot)
        await message.answer(
            "Add me to a group and make me an administrator before purchasing Pro.",
            reply_markup=start_kb(username),
        )
        return

    if len(docs) == 1:
        await message.answer(
            en.PREMIUM_INTRO,
            reply_markup=plans_kb(docs[0]["_id"]),
        )
        return

    lines = ["💎 <b>Select the group you want to upgrade:</b>\n"]

    for group in docs:
        lines.append(f"• {html.escape(group['title'])}")

    keyboard = []

    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    for group in docs:
        keyboard.append(
            [
                InlineKeyboardButton(
                    text=group["title"][:35],
                    callback_data=f"buy:{group['_id']}",
                )
            ]
        )

    await message.answer(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
    )


@router.callback_query(F.data == "help")
async def help_callback(query: CallbackQuery):
    await query.answer()
    await query.message.edit_text(
        en.HELP,
        reply_markup=back_kb(0, "main"),
    )


@router.callback_query(F.data == "premium")
async def premium_callback(query: CallbackQuery, bot: Bot):
    await query.answer()
    docs = await managed_groups(bot, query.from_user.id)

    if not docs:
        await query.message.edit_text(
            "Add me to a group and make me an administrator before purchasing Pro."
        )
        return

    if len(docs) == 1:
        await query.message.edit_text(
            en.PREMIUM_INTRO,
            reply_markup=plans_kb(docs[0]["_id"]),
        )
        return

    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    keyboard = [
        [
            InlineKeyboardButton(
                text=group["title"][:35],
                callback_data=f"buy:{group['_id']}",
            )
        ]
        for group in docs
    ]

    keyboard.append(
        [InlineKeyboardButton(text="⬅️ Back", callback_data="mygroups")]
    )

    await query.message.edit_text(
        "💎 <b>Select the group you want to upgrade:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
    )


@router.callback_query(F.data == "mygroups")
async def my_groups_callback(query: CallbackQuery, bot: Bot):
    await query.answer()

    docs = await managed_groups(bot, query.from_user.id)
    username = await bot_username(bot)

    if not docs:
        await query.message.edit_text(
            en.NO_GROUPS,
            reply_markup=start_kb(username),
        )
        return

    lines = []

    for group in docs:
        badge = "💎 Pro" if group.get("plan") != "free" else "🆓 Free"
        lines.append(f"• {html.escape(group['title'])}  {badge}")

    text = en.START_BACK.format(
        first=html.escape(query.from_user.first_name),
        n=len(docs),
        lines="\n".join(lines),
    )

    await query.message.edit_text(
        text,
        reply_markup=groups_kb(docs, username),
    )


@router.callback_query(F.data.startswith("buy:"))
async def buy_group_callback(query: CallbackQuery, bot: Bot):
    try:
        chat_id = int(query.data.split(":", 1)[1])
    except (ValueError, IndexError):
        await query.answer("Invalid group.", show_alert=True)
        return

    if not await user_can_manage(bot, query.from_user.id, chat_id):
        await query.answer(
            "You are no longer an administrator in this group.",
            show_alert=True,
        )
        return

    await query.answer()
    await query.message.edit_text(
        en.PREMIUM_INTRO,
        reply_markup=plans_kb(chat_id),
    )


@router.callback_query(F.data.startswith("g:"))
async def group_settings_callback(query: CallbackQuery, bot: Bot):
    parts = query.data.split(":")

    if len(parts) < 3:
        await query.answer("Invalid setting.", show_alert=True)
        return

    try:
        chat_id = int(parts[1])
    except ValueError:
        await query.answer("Invalid group.", show_alert=True)
        return

    section = parts[2]
    action = parts[3] if len(parts) > 3 else None

    if section == "main":
        await query.answer()
        await my_groups_callback(query, bot)
        return

    if not await user_can_manage(bot, query.from_user.id, chat_id):
        await query.answer(
            "You must be a group administrator.",
            show_alert=True,
        )
        return

    group = await groups.get(chat_id)

    if not group:
        await query.answer("Group not found.", show_alert=True)
        return

    await users.add_admin_group(query.from_user.id, chat_id)

    if section == "home":
        await query.answer()
        await open_group_home(
            target=query.message,
            bot=bot,
            user_id=query.from_user.id,
            chat_id=chat_id,
            edit=True,
        )
        return

    settings_data = group.get("settings", {})

    if section == "welcome":
        current = settings_data.get("welcome", {})
        enabled = current.get("on", True)

        if action == "toggle":
            enabled = not enabled
            await groups.set_setting(chat_id, "welcome.on", enabled)

        text = (
            f"⚙️ <b>{html.escape(group['title'])} › Welcome</b>\n\n"
            f"Status: {'✅ On' if enabled else '❌ Off'}\n"
            f"Delete after: {current.get('del_after', 300)} seconds\n\n"
            f"<b>Current message</b>\n"
            f"{html.escape(current.get('text', 'Welcome {mention}!'))}\n\n"
            "Use <code>/setwelcome your message</code> in the group to change it."
        )

        await query.answer()
        await query.message.edit_text(
            text,
            reply_markup=toggle_kb(chat_id, "welcome", enabled),
        )
        return

    if section == "captcha":
        current = settings_data.get("captcha", {})
        enabled = current.get("on", False)

        if action == "toggle":
            enabled = not enabled
            await groups.set_setting(chat_id, "captcha.on", enabled)

        text = (
            f"⚙️ <b>{html.escape(group['title'])} › Captcha</b>\n\n"
            f"Status: {'✅ On' if enabled else '❌ Off'}\n"
            f"Type: Button\n"
            f"Timeout: {current.get('timeout', 300)} seconds\n"
            f"Failure action: {current.get('fail', 'kick')}"
        )

        await query.answer()
        await query.message.edit_text(
            text,
            reply_markup=toggle_kb(chat_id, "captcha", enabled),
        )
        return

    if section == "clean":
        enabled = settings_data.get("clean_service", True)

        if action == "toggle":
            enabled = not enabled
            await groups.set_setting(chat_id, "clean_service", enabled)

        text = (
            f"⚙️ <b>{html.escape(group['title'])} › Service Messages</b>\n\n"
            f"Automatic deletion: {'✅ On' if enabled else '❌ Off'}\n\n"
            "When enabled, Telegram join and leave service messages are deleted."
        )

        await query.answer()
        await query.message.edit_text(
            text,
            reply_markup=toggle_kb(chat_id, "clean", enabled),
        )
        return

    if section == "warns":
        current = settings_data.get("warns", {})

        text = (
            f"⚙️ <b>{html.escape(group['title'])} › Warns</b>\n\n"
            f"Limit: {current.get('limit', 3)}\n"
            f"Action: {html.escape(current.get('action', 'mute'))}\n"
            f"Mute duration: {current.get('duration', 86400)} seconds\n\n"
            "Use <code>/warn</code>, <code>/rmwarn</code> and "
            "<code>/resetwarns</code> in the group."
        )

        await query.answer()
        await query.message.edit_text(
            text,
            reply_markup=back_kb(chat_id),
        )
        return

    if section == "locks":
        locked = settings_data.get("locks", {})
        active = [name for name, value in locked.items() if value]

        text = (
            f"⚙️ <b>{html.escape(group['title'])} › Locks</b>\n\n"
            f"Locked: {', '.join(active) if active else 'Nothing'}\n\n"
            "Manage locks in the group:\n"
            "<code>/lock links</code>\n"
            "<code>/unlock links</code>\n"
            "<code>/locks</code>"
        )

        await query.answer()
        await query.message.edit_text(
            text,
            reply_markup=back_kb(chat_id),
        )
        return

    if section == "flood":
        current = settings_data.get("flood", {})
        enabled = current.get("on", False)

        if action == "toggle":
            enabled = not enabled
            await groups.set_setting(chat_id, "flood.on", enabled)

        text = (
            f"⚙️ <b>{html.escape(group['title'])} › Anti-flood</b>\n\n"
            f"Status: {'✅ On' if enabled else '❌ Off'}\n"
            f"Limit: {current.get('count', 8)} messages in "
            f"{current.get('seconds', 5)} seconds\n"
            f"Action: {current.get('action', 'mute')}"
        )

        await query.answer()
        await query.message.edit_text(
            text,
            reply_markup=toggle_kb(chat_id, "flood", enabled),
        )
        return

    if section == "rules":
        rules = settings_data.get("rules") or "No rules have been configured."

        text = (
            f"⚙️ <b>{html.escape(group['title'])} › Rules</b>\n\n"
            f"{html.escape(rules)}\n\n"
            "Set rules by sending <code>/setrules your rules</code> in the group."
        )

        await query.answer()
        await query.message.edit_text(
            text,
            reply_markup=back_kb(chat_id),
        )
        return

    if section == "notes":
        count = await db.db.notes.count_documents({"chat_id": chat_id})

        text = (
            f"⚙️ <b>{html.escape(group['title'])} › Notes</b>\n\n"
            f"Saved notes: {count}\n\n"
            "Commands:\n"
            "<code>/save name content</code>\n"
            "<code>#name</code>\n"
            "<code>/clear name</code>\n"
            "<code>/notes</code>"
        )

        await query.answer()
        await query.message.edit_text(
            text,
            reply_markup=back_kb(chat_id),
        )
        return

    await query.answer(
        "This settings screen will be added in the next phase.",
        show_alert=True,
    )


@router.message()
async def unknown_private_message(message: Message, bot: Bot):
    username = await bot_username(bot)

    await message.answer(
        "I didn't understand that. Choose an option below or send /help.",
        reply_markup=start_kb(username),
  )
