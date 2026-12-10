LIMITS = {
    "free": {
        "notes": 20,
        "filters": 10,
        "blocklist": 30,
        "welcome_variants": 1,
        "timed_actions": 50,
        "log_days": 7,
    },
    "pro": {
        "notes": 10_000,
        "filters": 10_000,
        "blocklist": 10_000,
        "welcome_variants": 5,
        "timed_actions": 100_000,
        "log_days": 90,
    },
}

PLANS = {
    "pro": {"label": "Pro", "stars": 250, "groups": 1, "period": 2_592_000},
    "pro_pack": {"label": "Pro Pack", "stars": 900, "groups": 5, "period": 2_592_000},
    "pro_year": {"label": "Pro Yearly", "stars": 2400, "groups": 1, "period": None, "days": 365},
}


def limit_for(plan: str, key: str) -> int:
    return LIMITS.get(plan, LIMITS["free"])[key]
