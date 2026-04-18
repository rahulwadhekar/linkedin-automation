from app.models.lead import Lead
from app.services.dm_service import send_dm, get_random_dm
from app.services.account_service import get_available_account
from app.services.session_service import get_active_session

from datetime import datetime, timedelta
import random
import time

from playwright.sync_api import sync_playwright


def process_user_dm(db, user_id: int):

    leads = db.query(Lead).filter(
        Lead.user_id == user_id,
        Lead.connection_sent == True
    ).all()

    if not leads:
        return {"message": "No leads"}

    random.shuffle(leads)

    # 🔥 GET ACCOUNT
    account = get_available_account(db, user_id)
    if not account:
        return {"error": "no_account"}

    # 🔥 GET SESSION
    session = get_active_session(db, account.id)
    if not session:
        return {"error": "no_session"}

    success = 0

    # 🔥 OPEN BROWSER ONCE
    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"]
        )

        context = browser.new_context(
            storage_state=session.session_data,
            proxy={"server": account.proxy} if account.proxy else None
        )

        page = context.new_page()

        # 🔥 SESSION VALIDATION
        page.goto("https://www.linkedin.com/feed")

        if "login" in page.url:
            session.status = "expired"
            db.commit()
            browser.close()
            return {"error": "session_expired"}

        # 🔥 PROCESS ALL LEADS
        for lead in leads:

            if not can_send_dm(db, user_id):
                print("🚫 Daily DM limit reached")
                break

            if lead.engagement_type == "dm":
                continue

            try:
                result = send_dm(page, lead.linkedin_url, lead.name)

                # 🔥 SESSION EXPIRED HANDLING
                if isinstance(result, dict) and result.get("error") == "session_expired":
                    session.status = "expired"
                    db.commit()
                    browser.close()
                    return {"error": "session_expired"}

                if result:
                    lead.engagement_type = "dm"
                    lead.last_interaction_at = datetime.utcnow()

                    account.daily_used += 1
                    account.last_used_at = datetime.utcnow()

                    success += 1

                # 🔥 HUMAN DELAY
                time.sleep(random.randint(20, 60))

            except Exception as e:
                print(f"❌ Failed: {lead.linkedin_url}")

        db.commit()
        browser.close()

    return {
        "sent_dm": success
    }


def can_send_dm(db, user_id, limit=10):

    last_24_hours = datetime.utcnow() - timedelta(days=1)

    count = db.query(Lead).filter(
        Lead.user_id == user_id,
        Lead.engagement_type == "dm",
        Lead.last_interaction_at >= last_24_hours
    ).count()

    return count < limit