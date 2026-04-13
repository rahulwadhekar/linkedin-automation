from app.models.lead import Lead
from app.services.react_to_post import react_to_post
from datetime import datetime
import random


def process_user_leads_posts(db, user_id: int):

    leads = db.query(Lead).filter(
        Lead.user_id == user_id
    ).all()

    random.shuffle(leads)  # 🔥 random order

    for lead in leads:

        # limit (VERY IMPORTANT)
        if random.random() > 0.5:
            continue

        if lead.last_interaction_at:
            continue

        post_url = lead.linkedin_url + "recent-activity/shares/"

        success = react_to_post(post_url)

        if success:
            lead.last_interaction_at = datetime.utcnow()
            lead.engagement_type = "reaction"