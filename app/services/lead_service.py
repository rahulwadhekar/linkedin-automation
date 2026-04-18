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

    logger.info(f"🚀 START scrape | user_id={user_id}")

    # ==============================
    # STEP 1: ACCOUNT
    # ==============================
    account = get_available_account(db, user_id)
    if not account:
        logger.error("❌ No available account")
        return []

    logger.info(f"👤 Using account_id={account.id} | type={account.account_type}")

    # ==============================
    # STEP 2: TRACKING
    # ==============================
    tracking = get_or_create_tracking(db, user_id, account.id)

    if not check_limit(tracking, account, "scrape"):
        logger.warning("🚫 Scrape limit reached")
        return []

    limits = ACCOUNT_LIMITS.get(account.account_type, ACCOUNT_LIMITS["new"])
    remaining = limits["scrape"] - tracking.profiles_scraped

    logger.info(f"📊 Remaining scrape quota: {remaining}")

    if remaining <= 0:
        logger.warning("🚫 No quota left")
        return []

    # ==============================
    # STEP 3: SESSION
    # ==============================
    session = get_active_session(db, account.id)
    if not session:
        logger.error("❌ No active session")
        return []

    logger.info(f"🔐 Using session_id={session.id}")

    try:
        session_dict = get_session_data(session)

        # ==============================
        # STEP 4: SCRAPE (UPDATED CALL)
        # ==============================
        urls = fetch_linkedin_profiles(
            filter_url=filter_url,
            session_json=session_dict,
            account=account,
            session=session,
            db=db,                # ✅ NEW
            user_id=user_id,      # ✅ NEW
            max_limit=remaining
        )

        # ==============================
        # SESSION EXPIRED HANDLING
        # ==============================
        if isinstance(urls, dict) and urls.get("error") == "session_expired":
            logger.error("❌ Session expired → marking session")
            session.status = "expired"
            db.commit()
            return {"error": "session_expired"}

        # ==============================
        # NO DATA CASE
        # ==============================
        if not urls:
            logger.warning("⚠️ No URLs scraped")
            return []

        logger.info(f"🔗 Total URLs scraped: {len(urls)}")

        # ==============================
        # STEP 5: STORE LEADS
        # ==============================
        new_leads = lead_repo.bulk_insert_leads(db, urls, user_id)

        count = len(new_leads)

        logger.info(f"💾 Stored leads: {count}")

        # ==============================
        # STEP 6: TRACKING UPDATE
        # ==============================
        update_tracking(db, tracking, account, "scrape", count)
        update_account_type(account)

        account.last_used_at = datetime.utcnow()

        db.commit()

        logger.info(f"✅ SUCCESS scrape | user_id={user_id} | leads={count}")

        return new_leads

    except Exception as e:
        db.rollback()
        logger.error(f"🔥 ERROR scrape | user_id={user_id} | error={str(e)}")
        return []