from datetime import datetime
import logging

from app.services.linkedin_service import fetch_linkedin_profiles
from app.repositories import lead_repo
from app.services.account_service import get_available_account
from app.services.session_service import get_active_session, get_session_data
from app.services.tracking_service import (
    get_or_create_tracking,
    check_limit,
    update_tracking,
    ACCOUNT_LIMITS
)
from app.services.account_upgrade_service import update_account_type
logger = logging.getLogger(__name__)


def fetch_and_store_from_linkedin(db, user_id: int, filter_url: str):

    # STEP 1: Get account
    account = get_available_account(db, user_id)
    if not account:
        logger.error("❌ No available account")
        return []

    # STEP 2: Tracking
    tracking = get_or_create_tracking(db, user_id, account.id)

    # 🔥 LIMIT CHECK
    if not check_limit(tracking, account, "scrape"):
        logger.warning("🚫 Scrape limit reached")
        return []

    # 🔥 Remaining quota
    limits = ACCOUNT_LIMITS.get(account.account_type, ACCOUNT_LIMITS["new"])
    remaining = limits["scrape"] - tracking.profiles_scraped

    if remaining <= 0:
        logger.warning("🚫 No quota left")
        return []

    # STEP 3: Session
    session = get_active_session(db, account.id)
    if not session:
        logger.error("❌ No active session")
        return []

    try:
        session_dict = get_session_data(session)

        urls = fetch_linkedin_profiles(
            filter_url,
            session_dict,
            account,
            session,
            max_limit=remaining
        )

        if isinstance(urls, dict) and urls.get("error") == "session_expired":
            session.status = "expired"
            db.commit()
            return {"error": "session_expired"}

        if not urls:
            logger.warning("⚠️ No URLs scraped")
            return []

        # STEP 4: Store leads
        new_leads = lead_repo.bulk_insert_leads(db, urls, user_id)

        count = len(new_leads)

        # 🔥 UPDATE TRACKING
        update_tracking(db, tracking, account, "scrape", count)
        update_account_type(account)


        account.last_used_at = datetime.utcnow()

        logger.info(f"✅ Stored {count} leads")
        return new_leads

    except Exception as e:
        db.rollback()
        logger.error(f"🔥 Error: {str(e)}")
        return []