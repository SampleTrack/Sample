from datetime import datetime, timedelta
from app.db.client import db, now


class PaymentsRepo:
    col = lambda self: db.db.payments

    async def record(self, charge_id: str, user_id: int, chat_id: int, plan: str, stars: int,
                     is_recurring: bool, period_end: datetime | None):
        await self.col().update_one(
            {"_id": charge_id},
            {"$set": {"user_id": user_id, "chat_id": chat_id, "plan": plan, "stars": stars,
                      "is_recurring": is_recurring, "period_end": period_end, "at": now(), "refunded": False}},
            upsert=True,
        )

    async def last_for_chat(self, chat_id: int) -> dict | None:
        return await self.col().find_one({"chat_id": chat_id}, sort=[("at", -1)])

    async def mark_refunded(self, charge_id: str):
        await self.col().update_one({"_id": charge_id}, {"$set": {"refunded": True}})

    async def mrr_stars(self) -> int:
        since = now() - timedelta(days=30)
        pipeline = [{"$match": {"at": {"$gte": since}, "refunded": False}},
                    {"$group": {"_id": None, "total": {"$sum": "$stars"}}}]
        res = await self.col().aggregate(pipeline).to_list(1)
        return res[0]["total"] if res else 0


class TimedActionsRepo:
    col = lambda self: db.db.timed_actions

    async def add(self, chat_id: int, user_id: int, action: str, run_at: datetime):
        await self.col().insert_one({"chat_id": chat_id, "user_id": user_id, "action": action, "run_at": run_at})

    async def due(self) -> list[dict]:
        return await self.col().find({"run_at": {"$lte": now()}}).to_list(200)

    async def remove(self, _id):
        await self.col().delete_one({"_id": _id})

    async def count(self, chat_id: int) -> int:
        return await self.col().count_documents({"chat_id": chat_id})


class LogsRepo:
    col = lambda self: db.db.logs

    async def add(self, chat_id: int, type_: str, actor: int, target: int | None, meta: dict, days: int):
        await self.col().insert_one({"chat_id": chat_id, "type": type_, "actor": actor, "target": target,
                                     "meta": meta, "at": now(), "expire_at": now() + timedelta(days=days)})


payments = PaymentsRepo()
timed_actions = TimedActionsRepo()
logs = LogsRepo()
