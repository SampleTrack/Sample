from datetime import timedelta
from app.db.client import now
from app.db.repos.groups import groups
from app.db.repos.notes import notes, filters, blocklist
from app.db.repos.payments import timed_actions
from app.limits import limit_for, PLANS


def is_premium(group: dict) -> bool:
    if group.get("plan", "free") == "free":
        return False
    until = group.get("premium_until")
    return until is None or until > now()


def plan_of(group: dict) -> str:
    return "pro" if is_premium(group) else "free"


_COUNTERS = {"notes": notes, "filters": filters, "blocklist": blocklist}


async def check_cap(group: dict, key: str) -> tuple[bool, int, int]:
    limit = limit_for(plan_of(group), key)
    if key in _COUNTERS:
        current = await _COUNTERS[key].count(group["_id"])
    elif key == "timed_actions":
        current = await timed_actions.count(group["_id"])
    else:
        current = 0
    return current < limit, current, limit


async def activate(chat_id: int, plan_key: str, buyer_id: int, period_end=None):
    plan = PLANS[plan_key]
    if period_end is None:
        days = plan.get("days") or 30
        g = await groups.get(chat_id)
        base = g["premium_until"] if g and g.get("premium_until") and g["premium_until"] > now() else now()
        period_end = base + timedelta(days=days)
    await groups.set_plan(chat_id, "pro", period_end, buyer_id)
    return period_end


async def downgrade(chat_id: int):
    await groups.set_plan(chat_id, "free", None, None)
