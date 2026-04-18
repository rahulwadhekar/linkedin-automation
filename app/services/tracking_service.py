# app/services/tracking_service.py

from datetime import date
from app.models.lead_tracking import LeadTracking

ACCOUNT_LIMITS = {
    "new": {"scrape": 40, "connect": 10, "like": 15},
    "medium": {"scrape": 80, "connect": 20, "like": 30},
    "old": {"scrape": 150, "connect": 40, "like": 60},
}


def get_or_create_tracking(db, user_id, account_id):
    tracking = db.query(LeadTracking).filter(
        LeadTracking.user_id == user_id,
        LeadTracking.account_id == account_id,
        LeadTracking.date == date.today()
    ).first()

    if not tracking:
        tracking = LeadTracking(
            user_id=user_id,
            account_id=account_id
        )
        db.add(tracking)
        db.commit()
        db.refresh(tracking)

    return tracking


def check_limit(tracking, account, action):
    limits = ACCOUNT_LIMITS.get(account.account_type, ACCOUNT_LIMITS["new"])

    if action == "scrape":
        return tracking.profiles_scraped < limits["scrape"]

    if action == "connect":
        return tracking.connections_sent < limits["connect"]

    if action == "like":
        return tracking.posts_liked < limits["like"]

    return True


def update_tracking(db, tracking, account, action, count=1):
    if action == "scrape":
        tracking.profiles_scraped += count
        account.total_scraped += count

    elif action == "connect":
        tracking.connections_sent += count
        account.total_connections += count

    elif action == "like":
        tracking.posts_liked += count
        account.total_likes += count

    db.commit()