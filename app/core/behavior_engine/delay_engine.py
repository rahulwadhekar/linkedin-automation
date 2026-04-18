import random
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.models.behavior.behavior_stat import BehaviorStat
from app.models.behavior.action_log import ActionLog


# 🔥 BASE DELAYS (human baseline)
BASE = {
    "scroll": (1, 4),
    "click": (2, 6),
    "connect": (20, 80),
    "message": (30, 120),
    "scrape": (5, 15),
    "pause": (2, 10),
    "view": (3, 12),
}


# =============================
# 🔥 HUMAN-LIKE RANDOM FUNCTION
# =============================
def weighted_random(a, b):
    return a + (b - a) * (random.random() ** 2)


# =============================
# 🔥 MAIN DELAY FUNCTION
# =============================
def get_delay(
    db: Session,
    user_id: int,
    account_id: int,
    action: str,
    profile: dict
) -> float:

    min_d, max_d = BASE.get(action, (2, 5))

    # 🔹 base delay
    delay = weighted_random(min_d, max_d)

    # =============================
    # 🔥 PROFILE SPEED ADJUSTMENT
    # =============================
    speed = profile.get("speed", 1.0)
    delay *= speed

    # =============================
    # 🔥 SUCCESS / FAILURE ADAPTATION
    # =============================
    stat = db.query(BehaviorStat).filter_by(
        user_id=user_id,
        account_id=account_id,
        action=action
    ).first()

    if stat:
        success = stat.success_count
        fail = stat.fail_count

        # 🔥 If failures high → slow down
        if fail > success:
            delay *= random.uniform(1.5, 2.5)

        # 🔥 If very successful → slightly faster
        elif success > 10 and fail == 0:
            delay *= random.uniform(0.7, 1.1)

    # =============================
    # 🔥 RECENT ACTIVITY FATIGUE
    # =============================
    last_10_min = datetime.utcnow() - timedelta(minutes=10)

    recent_actions = db.query(ActionLog).filter(
        ActionLog.user_id == user_id,
        ActionLog.account_id == account_id,
        ActionLog.created_at >= last_10_min
    ).limit(10).count()

    # 🔥 Too many actions → slow down
    if recent_actions > 15:
        delay *= random.uniform(1.5, 3)

    # =============================
    # 🔥 TIME-OF-DAY BEHAVIOR
    # =============================
    hour = datetime.now().hour

    if 0 <= hour <= 6:
        delay *= random.uniform(1.5, 2.5)  # night slow

    elif 7 <= hour <= 10:
        delay *= random.uniform(0.8, 1.2)  # morning active

    elif 11 <= hour <= 18:
        delay *= random.uniform(1.0, 1.5)

    else:
        delay *= random.uniform(1.2, 1.8)

    # =============================
    # 🔥 HUMAN VARIABILITY
    # =============================
    delay *= random.uniform(0.8, 1.3)

    # =============================
    # 🔥 RANDOM LONG PAUSE (HUMAN BREAK)
    # =============================
    if random.random() < profile.get("break_probability", 0.2):
        delay += random.uniform(10, 60)

    # =============================
    # 🔥 SAFETY LIMITS
    # =============================
    delay = max(0.5, min(delay, 300))  # between 0.5 sec and 5 min

    return delay