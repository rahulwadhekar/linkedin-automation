from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.models.behavior.behavior_stat import BehaviorStat
from app.models.behavior.action_log import ActionLog


# =============================
# 🔥 UPDATE STATS (MAIN)
# =============================
def update_stats(
    db: Session,
    user_id: int,
    account_id: int,
    action: str,
    success: bool
):
    stat = db.query(BehaviorStat).filter_by(
        user_id=user_id,
        account_id=account_id,
        action=action
    ).first()

    # 🔥 create if not exists
    if not stat:
        stat = BehaviorStat(
            user_id=user_id,
            account_id=account_id,
            action=action,
            success_count=0,
            fail_count=0
        )
        db.add(stat)

    # 🔥 update counters
    if success:
        stat.success_count += 1
    else:
        stat.fail_count += 1

    db.flush()

    return stat


# =============================
# 🔥 GET SUCCESS RATE
# =============================
def get_success_rate(
    db: Session,
    user_id: int,
    account_id: int,
    action: str
) -> float:

    stat = db.query(BehaviorStat).filter_by(
        user_id=user_id,
        account_id=account_id,
        action=action
    ).first()

    if not stat:
        return 1.0  # assume success initially

    total = stat.success_count + stat.fail_count

    if total == 0:
        return 1.0

    return stat.success_count / total


# =============================
# 🔥 RECENT FAILURE RATE (SMART)
# =============================
def get_recent_failure_rate(
    db: Session,
    user_id: int,
    account_id: int,
    action: str
) -> float:

    last_1h = datetime.utcnow() - timedelta(hours=1)

    logs = db.query(ActionLog).filter(
        ActionLog.user_id == user_id,
        ActionLog.account_id == account_id,
        ActionLog.action == action,
        ActionLog.created_at >= last_1h
    ).all()

    if not logs:
        return 0.0

    total = len(logs)
    fails = sum(1 for log in logs if log.status == "fail")

    return fails / total


# =============================
# 🔥 SHOULD SLOW DOWN?
# =============================
def should_slow_down(
    db: Session,
    user_id: int,
    account_id: int,
    action: str
) -> bool:

    failure_rate = get_recent_failure_rate(
        db,
        user_id,
        account_id,
        action
    )

    return failure_rate > 0.3  # 30% failure threshold


# =============================
# 🔥 SHOULD SPEED UP?
# =============================
def should_speed_up(
    db: Session,
    user_id: int,
    account_id: int,
    action: str
) -> bool:

    success_rate = get_success_rate(
        db,
        user_id,
        account_id,
        action
    )

    return success_rate > 0.9