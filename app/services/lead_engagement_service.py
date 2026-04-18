from app.models.lead import Lead 
from app.models.lead_post import LeadPost

from app.services.react_to_post import react_to_multiple_posts
from app.services.post_scraper_service import scrape_posts_for_lead

from app.services.account_service import get_available_account
from app.services.session_service import get_active_session

from app.services.tracking_service import (
    get_or_create_tracking,
    check_limit,
    update_tracking,
    ACCOUNT_LIMITS
)

from playwright.sync_api import sync_playwright
from datetime import datetime, timedelta
import random
import time
import json 

import logging

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def process_user_leads_posts(db, user_id: int):

    logger.info(f"🚀 START: process_user_leads_posts | user_id={user_id}")

    leads = db.query(Lead).filter(
        Lead.user_id == user_id
    ).all()

    logger.info(f"📊 Total leads fetched: {len(leads)}")

    if not leads:
        logger.warning("⚠️ No leads found")
        return {"message": "no_leads"}

    random.shuffle(leads)

    # 🔥 STEP 1: ACCOUNT
    account = get_available_account(db, user_id)
    if not account:
        logger.error("❌ No account available")
        return {"error": "no_account"}

    logger.info(f"✅ Using account ID: {account.id} | Type: {account.account_type}")

    # 🔥 STEP 2: TRACKING
    tracking = get_or_create_tracking(db, user_id, account.id)

    limits = ACCOUNT_LIMITS.get(account.account_type, ACCOUNT_LIMITS["new"])
    remaining_likes = limits["like"] - tracking.posts_liked

    logger.info(f"📈 Likes used: {tracking.posts_liked} / {limits['like']} | Remaining: {remaining_likes}")

    if remaining_likes <= 0:
        logger.warning("🚫 Like limit reached")
        return {"message": "like_limit_reached"}

    # 🔥 STEP 3: SESSION
    session = get_active_session(db, account.id)
    if not session:
        logger.error("❌ No active session")
        return {"error": "no_session"}

    processed_count = 0

    with sync_playwright() as p:

        # 🔥 SESSION LOAD
        try:
            session_dict = json.loads(session.session_data)
            logger.info("✅ Session loaded successfully")
        except Exception as e:
            logger.error(f"❌ Session parsing failed: {e}")
            session.status = "invalid"
            db.commit()
            return {"error": "invalid_session"}

        # 🔥 BROWSER
        logger.info("🌐 Launching browser...")
        browser = p.chromium.launch(
            headless=True,
            proxy={"server": account.proxy} if account.proxy else None
        )

        context = browser.new_context(
            storage_state=session_dict,
            user_agent=session.user_agent if hasattr(session, "user_agent") else None
        )

        page = context.new_page()

        logger.info("🌐 Opening LinkedIn feed...")
        page.goto("https://www.linkedin.com/feed")

        if "login" in page.url:
            logger.error("❌ Session expired (redirected to login)")
            session.status = "expired"
            db.commit()
            browser.close()
            return {"error": "session_expired"}

        logger.info("✅ Session is valid")

        # 🔁 LOOP
        for lead in leads:

            logger.info(f"👉 Processing lead ID: {lead.id}")

            if processed_count >= remaining_likes:
                logger.info("🛑 Limit reached, stopping loop")
                break

            # Skip recent interaction
            if lead.last_interaction_at and \
               datetime.utcnow() - lead.last_interaction_at < timedelta(days=2):
                logger.info(f"⏭️ Skipping lead {lead.id} (recent interaction)")
                continue

            # Random skip
            if random.random() > 0.6:
                logger.info(f"🎲 Skipping lead {lead.id} (random)")
                continue

            try:
                # 🔍 SCRAPE
                logger.info(f"🔍 Scraping posts for lead {lead.id}")
                posts = scrape_posts_for_lead(page, lead)

                if isinstance(posts, dict):
                    logger.error("❌ Session expired during scraping")
                    session.status = "expired"
                    db.commit()
                    break

                logger.info(f"📥 Posts found: {len(posts)}")

                if not posts:
                    continue

                # 💾 SAVE POSTS
                for url in posts:
                    exists = db.query(LeadPost).filter(
                        LeadPost.lead_id == lead.id,
                        LeadPost.post_url == url
                    ).first()

                    if not exists:
                        logger.info(f"💾 Saving post: {url}")
                        db.add(LeadPost(lead_id=lead.id, post_url=url))

                db.commit()

                sleep_time = random.randint(5, 10)
                logger.info(f"⏳ Sleeping after scrape: {sleep_time}s")
                time.sleep(sleep_time)

                # ❤️ REACT
                posts_to_react = db.query(LeadPost).filter(
                    LeadPost.lead_id == lead.id,
                    LeadPost.reacted == False
                ).limit(random.randint(1, 2)).all()

                if not posts_to_react:
                    logger.info("⏭️ No posts to react")
                    continue

                urls = [p.post_url for p in posts_to_react]

                logger.info(f"❤️ Reacting to {len(urls)} posts")

                result = react_to_multiple_posts(urls, page)

                if isinstance(result, dict):
                    logger.error("❌ Session expired during reaction")
                    session.status = "expired"
                    db.commit()
                    break

                logger.info(f"🔥 Reaction result: {result}")

                if isinstance(result, int) and result > 0:

                    for post in posts_to_react:
                        post.reacted = True
                        post.reaction_type = random.choice(
                            ["like", "love", "celebrate", "insightful"]
                        )
                        post.reacted_at = datetime.utcnow()

                    lead.last_interaction_at = datetime.utcnow()
                    lead.engagement_type = "reaction"

                    if urls:
                        lead.last_post_url = urls[0]

                    update_tracking(db, tracking, account, "like", result)

                    account.last_used_at = datetime.utcnow()

                    db.commit()

                    processed_count += result

                    logger.info(f"✅ Updated tracking | Total processed: {processed_count}")

                sleep_time = random.randint(10, 20)
                logger.info(f"⏳ Sleeping after reaction: {sleep_time}s")
                time.sleep(sleep_time)

            except Exception as e:
                db.rollback()
                logger.error(f"❌ Error processing lead {lead.id}: {e}")

        browser.close()
        logger.info("🧹 Browser closed")

    logger.info(f"🏁 FINISHED | Total processed: {processed_count}")

    return {"processed": processed_count}