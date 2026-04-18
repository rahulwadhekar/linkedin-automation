from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.models.behavior.behavior_profile import BehaviorProfile
from app.models.behavior.risk_log import RiskLog
from app.core.redis_client import redis_client


DEFAULT_LIMITS = {
    "connect": {"daily": 5, "weekly": 15},
    "message": {"daily": 10},
    "react": {"daily": 20},
}


# =============================
# ✅ CHECK EXECUTION (REDIS BASED)
# =============================
def can_execute(db: Session, user_id: int, account_id: int, action: str) -> bool:

    profile = db.query(BehaviorProfile).filter_by(
        user_id=user_id,
        account_id=account_id
    ).first()

    limits = dict(DEFAULT_LIMITS.get(action, {}))

    if profile:
        if action == "connect":
            limits["weekly"] = profile.max_connect_per_week
        elif action == "message":
            limits["daily"] = profile.max_dm_per_day
        elif action == "react":
            limits["daily"] = profile.max_react_per_day

    # =============================
    # 🔥 REDIS DAILY CHECK
    # =============================
    if "daily" in limits:
        key = f"{user_id}:{account_id}:{action}:24h"

        count = redis_client.get(key)
        count = int(count) if count else 0

        if count >= limits["daily"]:
            return False

    # =============================
    # 🔥 REDIS WEEKLY CHECK
    # =============================
    if "weekly" in limits:
        key = f"{user_id}:{account_id}:{action}:7d"

        count = redis_client.get(key)
        count = int(count) if count else 0

        if count >= limits["weekly"]:
            return False

    return True


# =============================
# ✅ UPDATE RISK + REDIS COUNTERS
# =============================
def update_risk(
    db: Session,
    user_id: int,
    account_id: int,
    action: str,
    success=True
):

    risk_score = 0

    # 🔥 Update Redis counters
    key_24h = f"{user_id}:{account_id}:{action}:24h"
    key_7d = f"{user_id}:{account_id}:{action}:7d"

    redis_client.incr(key_24h)
    redis_client.expire(key_24h, 86400)

    redis_client.incr(key_7d)
    redis_client.expire(key_7d, 604800)

    # 🔥 failure risk
    if not success:
        risk_score += 30

    # 🔥 recent fail tracking (use Redis)
    fail_key = f"{user_id}:{account_id}:fail:1h"

    if not success:
        redis_client.incr(fail_key)
        redis_client.expire(fail_key, 3600)

    fail_count = redis_client.get(fail_key)
    fail_count = int(fail_count) if fail_count else 0

    if fail_count >= 3:
        risk_score += 50

    # 🔥 store risk log (only when needed)
    if risk_score > 0:
        db.add(RiskLog(
            user_id=user_id,
            account_id=account_id,
            action=action,
            risk_score=risk_score,
            reason="risk_detected"
        ))

    return risk_score