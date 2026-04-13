from app.models.lead import Lead
from app.services.dm_service import send_dm
from datetime import datetime


def process_user_dm(db, user_id: int):

    leads = db.query(Lead).filter(
        Lead.user_id == user_id,
        Lead.connection_status == "pending"  # we will check accepted live
    ).all()

    for lead in leads:

        # 🔥 skip if already messaged
        if lead.engagement_type == "dm":
            continue

        message = f"Hi, thanks for connecting! 😊"

        success = send_dm(lead.linkedin_url, message)

        if success:
            lead.engagement_type = "dm"
            lead.last_interaction_at = datetime.utcnow()