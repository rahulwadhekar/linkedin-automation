from app.models.linkedIn_account import LinkedInAccount
from app.models.session import Session
from app.services.tracking_service import (
    get_or_create_tracking,
    ACCOUNT_LIMITS
)
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def get_available_account(db, user_id, action="scrape"):
    """
    action: "scrape" | "like" | "connect"
    """

    logger.info(f"🔍 Finding available account | user_id={user_id} | action={action}")

    # STEP 1: Get all active accounts
    accounts = db.query(LinkedInAccount).filter(
        LinkedInAccount.user_id == user_id,
        LinkedInAccount.status == "active"
    ).all()

    logger.info(f"📊 Total active accounts: {len(accounts)}")

    if not accounts:
        logger.warning("❌ No active accounts found")
        return None

    valid_accounts = []

    # STEP 2: Filter valid accounts
    for acc in accounts:

        logger.info(f"\n👉 Checking account: {acc.id}")

        # 🔹 STEP 2.1: Check session (relaxed)
        session = db.query(Session).filter(
            Session.account_id == acc.id
        ).first()

        if not session:
            logger.warning(f"❌ No session for account {acc.id}")
            continue

        logger.info(f"✅ Session found | status={session.status}")

        if session.status not in ["active", None]:
            logger.warning(f"❌ Session not usable: {session.status}")
            continue

        # 🔹 STEP 2.2: Tracking
        tracking = get_or_create_tracking(db, user_id, acc.id)

        limits = ACCOUNT_LIMITS.get(acc.account_type, ACCOUNT_LIMITS["new"])

        # 🔥 Dynamic limit based on action
        if action == "scrape":
            remaining = limits["scrape"] - tracking.profiles_scraped
            used = tracking.profiles_scraped

        elif action == "like":
            remaining = limits["like"] - tracking.posts_liked
            used = tracking.posts_liked

        elif action == "connect":
            remaining = limits["connect"] - tracking.connections_sent
            used = tracking.connections_sent

        else:
            logger.warning(f"⚠️ Unknown action: {action}")
            continue

        logger.info(f"📈 Used: {used} | Remaining: {remaining}")

        # 🔥 Only valid if quota remains
        if remaining <= 0:
            logger.warning(f"❌ No quota left for account {acc.id}")
            continue

        logger.info(f"✅ Account {acc.id} is VALID")
        valid_accounts.append(acc)

    if not valid_accounts:
        logger.error("❌ No valid accounts available after filtering")
        return None

    # STEP 3: Smart sorting (Least Recently Used)
    valid_accounts.sort(key=lambda x: x.last_used_at or datetime.min)

    selected = valid_accounts[0]

    logger.info(f"🎯 Selected account: {selected.id}")

    return selected