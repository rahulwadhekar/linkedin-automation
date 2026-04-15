from app.models.lead import Lead
from app.models.lead_post import LeadPost
from app.services.react_to_post import react_to_multiple_posts
from app.services.post_scraper_service import scrape_posts_for_lead

from playwright.sync_api import sync_playwright
from datetime import datetime, timedelta
import random
import time


def can_interact_today(db, user_id, limit=10):
    last_24_hours = datetime.utcnow() - timedelta(days=1)

    count = db.query(Lead).filter(
        Lead.user_id == user_id,
        Lead.last_interaction_at >= last_24_hours
    ).count()

    return count < limit


def can_engage_today(db, user_id, limit=15):
    last_24_hours = datetime.utcnow() - timedelta(days=1)

    count = db.query(Lead).filter(
        Lead.user_id == user_id,
        Lead.engagement_type == "reaction",
        Lead.last_interaction_at >= last_24_hours
    ).count()

    return count < limit


def process_user_leads_posts(db, user_id: int):

    leads = db.query(Lead).filter(
        Lead.user_id == user_id
    ).all()

    random.shuffle(leads)

    processed_count = 0

    # 🔥 OPEN BROWSER ONCE
    with sync_playwright() as p:

        browser = p.chromium.launch_persistent_context(
            user_data_dir=f"./profiles/linkedin_profile_user_1",
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
            viewport={"width": 1280, "height": 800}
        )

        page = browser.new_page()

        for lead in leads:

            if processed_count >= 10:
                break

            if not can_interact_today(db, user_id):
                break

            if not can_engage_today(db, user_id):
                break

            if lead.last_interaction_at:
                if datetime.utcnow() - lead.last_interaction_at < timedelta(days=2):
                    continue

            if random.random() > 0.6:
                continue

            try:
                # ================= SCRAPE =================
                posts = scrape_posts_for_lead(page, lead)

                if not posts:
                    continue

                for p in posts:
                    exists = db.query(LeadPost).filter(
                        LeadPost.lead_id == lead.id,
                        LeadPost.post_url == p
                    ).first()

                    if not exists:
                        db.add(LeadPost(lead_id=lead.id, post_url=p))

                db.commit()

                # ================= DELAY =================
                time.sleep(random.randint(20, 60))

                # ================= REACT =================
                posts_to_react = db.query(LeadPost).filter(
                    LeadPost.lead_id == lead.id,
                    LeadPost.reacted == False
                ).limit(random.randint(1, 2)).all()

                post_urls = [p.post_url for p in posts_to_react]

                # 🔥 PASS SAME PAGE
                success = react_to_multiple_posts(post_urls, page)

                if success:
                    for post in posts_to_react:
                        post.reacted = True
                        post.reaction_type = random.choice(
                            ["like", "love", "celebrate", "insightful"]
                        )
                        post.reacted_at = datetime.utcnow()

                    lead.last_interaction_at = datetime.utcnow()
                    lead.engagement_type = "reaction"
                    lead.last_post_url = post_urls[0]

                db.commit()

                processed_count += 1

                # 🔥 HUMAN DELAY BETWEEN LEADS
                time.sleep(random.randint(30, 90))

            except Exception as e:
                db.rollback()
                print(f"❌ Error: {e}")

        browser.close()