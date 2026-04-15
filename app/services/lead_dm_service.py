from app.models.lead import Lead
from app.services.dm_service import send_dm
from datetime import datetime
import random
from app.services.dm_service import get_random_dm
from datetime import datetime, timedelta


def process_user_dm(db, user_id: int):

    leads = db.query(Lead).filter(
        Lead.user_id == user_id,
        Lead.connection_sent == True
    ).all()

    random.shuffle(leads)  # 🔥 random order

    for lead in leads:

        # 🔥 LIMIT CHECK
        if not can_send_dm(db, user_id):
            print("🚫 Daily DM limit reached")
            break

        # 🔥 skip already messaged
        if lead.engagement_type == "dm":
            continue

        message = get_random_dm(lead.name)

        success = send_dm(lead.linkedin_url, message)

        if success:
            lead.engagement_type = "dm"
            lead.last_interaction_at = datetime.utcnow()



def can_send_dm(db, user_id, limit=10):
    """
    Check if user can send more DMs today
    """

    # 🔥 Last 24 hours window
    last_24_hours = datetime.utcnow() - timedelta(days=1)

    count = db.query(Lead).filter(
        Lead.user_id == user_id,
        Lead.engagement_type == "dm",
        Lead.last_interaction_at >= last_24_hours
    ).count()

    return count < limit            