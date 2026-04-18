from datetime import datetime
from app.models.behavior.action_summary import ActionSummary


def update_summary(db, user_id, account_id, action):

    summary = db.query(ActionSummary).filter_by(
        user_id=user_id,
        account_id=account_id,
        action=action
    ).first()

    if not summary:
        summary = ActionSummary(
            user_id=user_id,
            account_id=account_id,
            action=action,
            count_24h=0,
            count_7d=0,
            last_updated=datetime.utcnow()
        )
        db.add(summary)

    summary.count_24h += 1
    summary.count_7d += 1
    db.flush()