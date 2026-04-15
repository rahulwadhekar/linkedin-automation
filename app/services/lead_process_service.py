from app.models.lead import Lead
from app.services.send_connection_request import send_connection_request
from datetime import datetime, timedelta
import time
import random
from app.core.human_behavior import human_behavior


from playwright.sync_api import sync_playwright

def process_user_leads(db, user_id: int):

    one_week_ago = datetime.utcnow() - timedelta(days=7)

    sent_count = db.query(Lead).filter(
        Lead.user_id == user_id,
        Lead.connection_sent == True,
        Lead.connection_sent_at >= one_week_ago
    ).count()

    remaining = 10 - sent_count

    if remaining <= 0:
        return {"message": "Weekly limit reached"}

    leads = db.query(Lead).filter(
        Lead.user_id == user_id,
        Lead.connection_sent == False
    ).limit(remaining).all()

    success = 0

    # 🔥 OPEN BROWSER ONCE
    with sync_playwright() as p:

        browser = p.chromium.launch_persistent_context(
            user_data_dir=f"./profiles/linkedin_profile_user_1",
            headless=False,
            args=["--disable-blink-features=AutomationControlled"]
        )

        page = browser.new_page()

        for lead in leads:
            try:
                result = send_connection_request(page, lead.linkedin_url)

                if result:
                    lead.connection_sent = True
                    lead.connection_sent_at = datetime.utcnow()
                    lead.connection_status = "pending"

                    success += 1

                # 🔥 HUMAN DELAY BETWEEN REQUESTS
                time.sleep(random.randint(20, 60))

            except Exception as e:
                print(f"❌ Failed: {lead.linkedin_url}")

        db.commit()
        browser.close()

    return {
        "sent_this_run": success,
        "remaining_this_week": 10 - (sent_count + success)
    }