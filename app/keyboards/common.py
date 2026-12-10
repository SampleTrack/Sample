from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton as B
from aiogram.utils.keyboard import InlineKeyboardBuilder
from app.config import settings


def start_kb(bot_username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [B(text="➕ Add to Group", url=f"https://t.me/{bot_username}?startgroup=true")],
        [B(text="📖 Commands", callback_data="help"), B(text="💎 Premium", callback_data="premium")],
        [B(text="🛟 Support", url=settings.SUPPORT_CHAT)],
    ])


def groups_kb(group_docs: list[dict], bot_username: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for g in group_docs:
        badge = "💎" if g.get("plan") != "free" else "🆓"
        kb.button(text=f"{badge} {g['title'][:30]}", callback_data=f"g:{g['_id']}:home")
    kb.adjust(1)
    kb.row(B(text="➕ Add to Group", url=f"https://t.me/{bot_username}?startgroup=true"),
           B(text="💎 Premium", callback_data="premium"))
    return kb.as_markup()


def settings_home_kb(chat_id: int) -> InlineKeyboardMarkup:
    c = f"g:{chat_id}:"
    return InlineKeyboardMarkup(inline_keyboard=[
        [B(text="👋 Welcome", callback_data=c + "welcome"), B(text="🔐 Captcha", callback_data=c + "captcha")],
        [B(text="⚠️ Warns", callback_data=c + "warns"), B(text="🔒 Locks", callback_data=c + "locks")],
        [B(text="🌊 Anti-flood", callback_data=c + "flood"), B(text="🧹 Clean service", callback_data=c + "clean")],
        [B(text="📝 Notes", callback_data=c + "notes"), B(text="📋 Rules", callback_data=c + "rules")],
        [B(text="💎 Upgrade", callback_data=f"buy:{chat_id}")],
        [B(text="⬅️ My Groups", callback_data="mygroups")],
    ])


def toggle_kb(chat_id: int, section: str, on: bool, extra: list[list[B]] | None = None) -> InlineKeyboardMarkup:
    rows = [[B(text="❌ Turn Off" if on else "✅ Turn On", callback_data=f"g:{chat_id}:{section}:toggle")]]
    rows += extra or []
    rows.append([B(text="⬅️ Back", callback_data=f"g:{chat_id}:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_kb(chat_id: int, to: str = "home") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[B(text="⬅️ Back", callback_data=f"g:{chat_id}:{to}")]])


def open_pm_kb(bot_username: str, chat_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [B(text="⚙️ Open settings in PM", url=f"https://t.me/{bot_username}?start=settings_{chat_id}")]
    ])


def plans_kb(chat_id: int | None) -> InlineKeyboardMarkup:
    suffix = f":{chat_id}" if chat_id else ""
    return InlineKeyboardMarkup(inline_keyboard=[
        [B(text="💎 Pro ⭐250 / month", callback_data=f"pay:pro{suffix}")],
        [B(text="💎 Pro Pack ⭐900 / month (5 groups)", callback_data=f"pay:pro_pack{suffix}")],
        [B(text="💎 Pro Yearly ⭐2400 one-time", callback_data=f"pay:pro_year{suffix}")],
        [B(text="⬅️ Back", callback_data="mygroups")],
    ])


def undo_kb(action: str, chat_id: int, user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[B(text="↩️ Undo", callback_data=f"undo:{action}:{chat_id}:{user_id}")]])


def captcha_kb(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[B(text="🤖 I'm human", callback_data=f"captcha:{user_id}")]])


def report_kb(chat_id: int, msg_id: int, user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        B(text="🗑 Delete", callback_data=f"rep:del:{chat_id}:{msg_id}:{user_id}"),
        B(text="🚫 Ban", callback_data=f"rep:ban:{chat_id}:{msg_id}:{user_id}"),
        B(text="✖️ Ignore", callback_data="rep:ignore"),
    ]])
