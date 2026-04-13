from sqlalchemy.orm import Session
from app.models.lead import Lead
from app.services.send_connection_request import send_connection_request
from datetime import datetime, timedelta
import time
import random
from app.core.human_behavior import human_behavior


def process_user_leads(db, user_id: int):

    one_week_ago = datetime.utcnow() - timedelta(days=7)

    # 🔹 Count already sent in last 7 days
    sent_count = db.query(Lead).filter(
        Lead.user_id == user_id,
        Lead.connection_sent == True,
        Lead.connection_sent_at >= one_week_ago
    ).count()

    remaining = 2 - sent_count

    if remaining <= 0:
        return {"message": "Weekly limit reached (10 connections)"}

    # 🔹 Fetch unsent leads
    leads = db.query(Lead).filter(
        Lead.user_id == user_id,
        Lead.connection_sent == False
    ).limit(remaining).all()

    success = 0

    for lead in leads:
        try:
            send_connection_request(lead.linkedin_url)
            human_behavior("connect")   # 🔥 MUST ADD HERE


            # ✅ Mark as sent
            lead.connection_sent = True
            lead.connection_sent_at = datetime.utcnow()
            lead.connection_status = "pending"


            success += 1

        except Exception as e:
            print(f"❌ Failed: {lead.linkedin_url}")

    db.commit()

    return {
        "sent_this_run": success,
        "remaining_this_week": 10 - (sent_count + success)
    }