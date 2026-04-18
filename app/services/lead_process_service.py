import json
import logging
import time
import random

from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from app.models.lead import Lead
from app.services.send_connection_request import send_connection_request
from app.services.account_service import get_available_account
from app.services.session_service import get_active_session

from app.services.tracking_service import (
    get_or_create_tracking,
    check_limit,
    update_tracking,
    ACCOUNT_LIMITS
)

from app.core.human_behavior import human_behavior

logger = logging.getLogger(__name__)


def process_user_leads(db, user_id: int):

    logger.info(f"🚀 START: process_user_leads | user_id={user_id}")

    # ── WEEKLY LIMIT ─────────────────────────────
    try:
        one_week_ago = datetime.utcnow() - timedelta(days=7)

        sent_count = db.query(Lead).filter(
            Lead.user_id == user_id,
            Lead.connection_sent == True,
            Lead.connection_sent_at >= one_week_ago
        ).count()

        remaining_weekly = 10 - sent_count

        logger.info(f"📊 Weekly used: {sent_count} | Remaining: {remaining_weekly}")

        if remaining_weekly <= 0:
            return {"message": "Weekly limit reached"}

    except Exception as e:
        logger.error(f"❌ Weekly limit check failed: {e}")
        return {"error": "db_error"}

    # ── GET LEADS ─────────────────────────────
    try:
        leads = db.query(Lead).filter(
            Lead.user_id == user_id,
            Lead.connection_sent == False
        ).limit(remaining_weekly).all()

        if not leads:
            return {"message": "No leads to process"}

        logger.info(f"📥 Leads fetched: {len(leads)}")

    except Exception as e:
        logger.error(f"❌ Fetch leads failed: {e}")
        return {"error": "db_error"}

    # ── GET ACCOUNT ─────────────────────────────
    account = get_available_account(db, user_id, action="connect")

    if not account:
        logger.error("❌ No available account")
        return {"error": "no_account"}

    logger.info(f"✅ Using account: {account.id}")

    # ── TRACKING ─────────────────────────────
    try:
        tracking = get_or_create_tracking(db, user_id, account.id)

        limits = ACCOUNT_LIMITS.get(account.account_type, ACCOUNT_LIMITS["new"])
        remaining_daily = limits["connect"] - tracking.connections_sent

        logger.info(f"📈 Daily: {tracking.connections_sent}/{limits['connect']}")

        if remaining_daily <= 0:
            return {"message": "Daily limit reached"}

    except Exception as e:
        logger.error(f"❌ Tracking error: {e}")
        return {"error": "tracking_error"}

    # ── GET SESSION ─────────────────────────────
    session = get_active_session(db, account.id)

    if not session:
        logger.error("❌ No active session")
        return {"error": "no_session"}

    # ── START BROWSER ─────────────────────────────
    with sync_playwright() as p:

        try:
            session_dict = json.loads(session.session_data)
        except Exception as e:
            logger.error(f"❌ Session parse error: {e}")
            session.status = "invalid"
            db.commit()
            return {"error": "invalid_session"}

        try:
            browser = p.chromium.launch(
                headless=True,
                proxy={"server": account.proxy} if account.proxy else None
            )
        except Exception as e:
            logger.error(f"❌ Browser launch failed: {e}")
            return {"error": "browser_failed"}

        try:
            context = browser.new_context(
                storage_state=session_dict,
                user_agent=getattr(session, "user_agent", None)
            )

            page = context.new_page()
            page.set_default_navigation_timeout(60000)

        except Exception as e:
            logger.error(f"❌ Context creation failed: {e}")
            browser.close()
            return {"error": "context_failed"}

        # ── SESSION VALIDATION ─────────────────────────────
        try:
            page.goto("https://www.linkedin.com/feed")

            if "login" in page.url or "checkpoint" in page.url:
                logger.error("❌ Session expired")
                session.status = "expired"
                db.commit()
                browser.close()
                return {"error": "session_expired"}

        except PlaywrightTimeoutError:
            logger.error("❌ Feed load timeout")
            browser.close()
            return {"error": "timeout"}

        except Exception as e:
            logger.error(f"❌ Session validation error: {e}")
            browser.close()
            return {"error": "validation_failed"}

        logger.info("✅ Session valid")

        success = 0

        # ── PROCESS LEADS ─────────────────────────────
        for lead in leads:

            # 🔥 CHECK LIMIT
            if not check_limit(tracking, account, "connect"):
                logger.warning("🚫 Daily limit reached mid-run")
                break

            try:
                logger.info(f"\n👉 Processing: {lead.linkedin_url}")

                result = send_connection_request(page, lead.linkedin_url)

                # ── HANDLE RESPONSE ─────────────────────

                if isinstance(result, dict):

                    # ❌ SESSION EXPIRED
                    if result.get("error") == "session_expired":
                        session.status = "expired"
                        db.commit()
                        browser.close()
                        return {"error": "session_expired"}

                    # ❌ LINKEDIN LIMIT
                    if result.get("error") == "linkedin_limit":
                        logger.error("🚫 LinkedIn limit hit")
                        break

                    # ❌ TIMEOUT
                    if result.get("error") == "timeout":
                        logger.warning("⏱ Timeout - skipping")
                        continue

                    # ❌ BUTTON ISSUE
                    if result.get("error") == "no_connect_button":
                        logger.warning("⚠️ No connect button")
                        continue

                    # ⚠️ ALREADY CONNECTED
                    if result.get("status") == "already_connected":
                        lead.connection_sent = True
                        lead.connection_status = "connected"
                        continue

                    # ⚠️ ALREADY PENDING
                    if result.get("status") == "already_pending":
                        lead.connection_sent = True
                        lead.connection_status = "pending"
                        continue

                    # ✅ SUCCESS
                    if result.get("status") == "success":
                        lead.connection_sent = True
                        lead.connection_sent_at = datetime.utcnow()
                        lead.connection_status = "pending"

                        success += 1

                        update_tracking(db, tracking, account, "connect", 1)
                        account.last_used_at = datetime.utcnow()

                else:
                    logger.warning("⚠️ Unknown response")

                # ── HUMAN DELAY ─────────────────────
                delay = random.randint(20, 60)
                logger.info(f"⏳ Sleep {delay}s")
                time.sleep(delay)

            except Exception as e:
                logger.error(f"❌ Lead error: {e}")
                db.rollback()
                continue

        # ── CLEANUP ─────────────────────────────
        try:
            db.commit()
        except Exception as e:
            logger.error(f"❌ Commit failed: {e}")
            db.rollback()

        browser.close()

    logger.info(f"🎯 DONE | Sent: {success}")

    return {
        "sent_this_run": success,
        "remaining_this_week": max(0, 10 - (sent_count + success))
    }