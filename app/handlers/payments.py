import html
from datetime import datetime, timedelta, timezone

from aiogram import Bot, F, Router
from aiogram.enums import ChatMemberStatus
from aiogram.types import (
    CallbackQuery,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)

from app.config import settings
from app.db.client import now
from app.db.repos.groups import groups
from app.db.repos.payments import payments
from app.limits import PLANS
from app.services.billing import activate
from app.texts import en

router = Router(name="payments")


async def user_can_manage(
    bot: Bot,
    user_id: int,
    chat_id: int,
) -> bool:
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


def parse_payment_payload(payload: str):
    parts = payload.split(":")

    if len(parts) != 3 or parts[0] != "groupguard":
        return None

    plan_key = parts[1]

    try:
        chat_id = int(parts[2])
    except ValueError:
        return None

    if plan_key not in PLANS:
        return None

    return plan_key, chat_id


@router.callback_query(F.data.startswith("pay:"))
async def create_invoice_callback(query: CallbackQuery, bot: Bot):
    parts = query.data.split(":")

    if len(parts) != 3:
        await query.answer("Select a group first.", show_alert=True)
        return

    plan_key = parts[1]

    try:
        chat_id = int(parts[2])
    except ValueError:
        await query.answer("Invalid group.", show_alert=True)
        return

    if plan_key not in PLANS:
        await query.answer("Invalid plan.", show_alert=True)
        return

    # Pro Pack is not enabled until multi-group entitlement assignment is built.
    if plan_key == "pro_pack":
        await query.answer(
            "Pro Pack will be enabled after multi-group billing is completed. "
            "Choose Pro or Pro Yearly for now.",
            show_alert=True,
        )
        return

    if not await user_can_manage(bot, query.from_user.id, chat_id):
        await query.answer(
            "You must be an administrator in this group.",
            show_alert=True,
        )
        return

    group = await groups.get(chat_id)

    if not group:
        await query.answer("Group not found.", show_alert=True)
        return

    plan = PLANS[plan_key]
    title = f"GroupGuard {plan['label']}"
    description = (
        f"Premium management features for {group['title']}. "
        "Includes higher limits, advanced moderation and premium tools."
    )
    payload = f"groupguard:{plan_key}:{chat_id}"

    invoice_arguments = {
        "chat_id": query.from_user.id,
        "title": title,
        "description": description[:255],
        "payload": payload,
        "currency": "XTR",
        "prices": [
            LabeledPrice(
                label=f"{plan['label']} · {group['title'][:30]}",
                amount=plan["stars"],
            )
        ],
        "provider_token": "",
    }

    if plan.get("period"):
        invoice_arguments["subscription_period"] = plan["period"]

    await bot.send_invoice(**invoice_arguments)
    await query.answer()


@router.pre_checkout_query()
async def pre_checkout_handler(
    pre_checkout: PreCheckoutQuery,
    bot: Bot,
):
    parsed = parse_payment_payload(pre_checkout.invoice_payload)

    if not parsed:
        await pre_checkout.answer(
            ok=False,
            error_message="This payment link is invalid or expired.",
        )
        return

    plan_key, chat_id = parsed
    plan = PLANS[plan_key]

    if pre_checkout.currency != "XTR":
        await pre_checkout.answer(
            ok=False,
            error_message="This purchase must be paid with Telegram Stars.",
        )
        return

    if pre_checkout.total_amount != plan["stars"]:
        await pre_checkout.answer(
            ok=False,
            error_message="The invoice amount is incorrect. Please try again.",
        )
        return

    group = await groups.get(chat_id)

    if not group or not group.get("active", True):
        await pre_checkout.answer(
            ok=False,
            error_message="The group is no longer available.",
        )
        return

    if not await user_can_manage(bot, pre_checkout.from_user.id, chat_id):
        await pre_checkout.answer(
            ok=False,
            error_message="You are no longer an administrator in this group.",
        )
        return

    await pre_checkout.answer(ok=True)


@router.message(F.successful_payment)
async def successful_payment_handler(message: Message, bot: Bot):
    payment = message.successful_payment
    parsed = parse_payment_payload(payment.invoice_payload)

    if not parsed:
        await message.answer(
            "Payment received, but the invoice information was invalid. "
            "Contact support with your payment receipt."
        )
        return

    plan_key, chat_id = parsed
    plan = PLANS[plan_key]
    group = await groups.get(chat_id)

    if not group:
        await message.answer(
            "Payment received, but I cannot find the group. Contact support."
        )
        return

    charge_id = payment.telegram_payment_charge_id

    # Telegram supplies an expiration timestamp for recurring subscriptions.
    period_end = getattr(
        payment,
        "subscription_expiration_date",
        None,
    )

    if isinstance(period_end, int):
        period_end = datetime.fromtimestamp(
            period_end,
            tz=timezone.utc,
        )

    if period_end is None:
        if plan.get("days"):
            period_end = now() + timedelta(days=plan["days"])
        else:
            period_end = now() + timedelta(days=30)

    is_recurring = bool(
        getattr(payment, "is_recurring", False)
    )

    await payments.record(
        charge_id=charge_id,
        user_id=message.from_user.id,
        chat_id=chat_id,
        plan=plan_key,
        stars=payment.total_amount,
        is_recurring=is_recurring,
        period_end=period_end,
    )

    premium_until = await activate(
        chat_id=chat_id,
        plan_key=plan_key,
        buyer_id=message.from_user.id,
        period_end=period_end,
    )

    renew_text = (
        "It will renew automatically."
        if plan.get("period")
        else "This is a one-time yearly purchase."
    )

    await message.answer(
        en.PAID.format(
            title=html.escape(group["title"]),
            until=premium_until.strftime("%d %b %Y"),
            renew=renew_text,
        )
    )

    if settings.LOG_CHANNEL:
        try:
            await bot.send_message(
                settings.LOG_CHANNEL,
                "💎 <b>New premium payment</b>\n\n"
                f"Group: {html.escape(group['title'])}\n"
                f"Group ID: <code>{chat_id}</code>\n"
                f"Buyer: <code>{message.from_user.id}</code>\n"
                f"Plan: {html.escape(plan['label'])}\n"
                f"Stars: ⭐ {payment.total_amount}\n"
                f"Charge: <code>{html.escape(charge_id)}</code>",
            )
        except Exception:
            pass
