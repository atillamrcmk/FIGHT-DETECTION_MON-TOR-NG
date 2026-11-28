from __future__ import annotations

import secrets
from datetime import datetime, timezone


def new_experiment_id(now: datetime | None = None) -> str:
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    stamp = moment.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"EXP-{stamp}-{secrets.token_hex(4)}"
