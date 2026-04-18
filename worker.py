import json
import time
import logging
import random
from datetime import datetime

from app.core.redis_client import redis_client
from app.db.session import SessionLocal
from app.services.lead_service import fetch_and_store_from_linkedin
from app.services.lead_process_service import process_user_leads
from app.services.withdraw_service import withdraw_connection, get_pending_old_requests
from app.services.lead_engagement_service import process_user_leads_posts
from app.services.lead_dm_service import process_user_dm

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

last_withdraw_run_date = None
WITHDRAW_ENABLED = False


# ── SCRAPE JOB ──────────────────────────────────────────

def process_scrape_job(db, job):
    user_id = job["user_id"]
    filter_url = job["filter_url"]

    logger.info(f"🚀 Starting scrape job | user_id={user_id}")

    for attempt in range(1, 4):
        try:
            logger.info(f"🔁 Attempt {attempt}")

            # ✅ FIX: fetch_and_store_from_linkedin handles account/session
            #         lookup and daily_used increment internally.
            #         Do NOT duplicate that logic here.
            leads = fetch_and_store_from_linkedin(db, user_id, filter_url)

            if isinstance(leads, dict) and leads.get("error") == "session_expired":
                logger.error("❌ Session expired — aborting scrape job")
                return

            if leads is None:
                raise Exception("Scraping returned None")

            if isinstance(leads, list) and len(leads) == 0:
                logger.warning("⚠️ No leads found (not an error)")
                return

            logger.info(f"🎯 Stored {len(leads)} leads for user {user_id}")
            return

        except Exception as e:
            db.rollback()
            logger.error(f"❌ Attempt {attempt} failed | user_id={user_id} | error={str(e)}")
            sleep_time = attempt * 5
            logger.info(f"⏳ Retrying in {sleep_time}s...")
            time.sleep(sleep_time)

    logger.critical(f"🔥 All retries failed for user_id={user_id}")


# ── WITHDRAW LOGIC ───────────────────────────────────────

def should_run_withdraw():
    return 0 <= datetime.now().hour <= 6


def run_withdraw_job():
    global last_withdraw_run_date

    now = datetime.now()
    if last_withdraw_run_date == now.date():
        return
    if random.random() > 0.3:
        logger.info("⏭️ Skipping withdraw (randomized)")
        return

    delay = random.randint(0, 1800)
    if delay > 60:
        logger.info("⏭️ Skipping long withdraw delay to avoid blocking worker")
        return

    time.sleep(delay)

    db = SessionLocal()
    try:
        logger.info("🚀 Running withdraw job...")
        leads = get_pending_old_requests(db)
        for lead in leads:
            success = withdraw_connection(lead.linkedin_url)
            if success:
                lead.connection_status = "withdrawn"
        db.commit()
        last_withdraw_run_date = now.date()
        logger.info("✅ Withdraw job completed")
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Withdraw error: {e}")
    finally:
        db.close()


# ── WORKER LOOP ──────────────────────────────────────────

def worker():
    logger.info("👷 Worker started and waiting for jobs...")

    while True:
        try:
            if WITHDRAW_ENABLED and should_run_withdraw():
                run_withdraw_job()

            job_data = redis_client.brpop("campaign_queue", timeout=5)
            if not job_data:
                time.sleep(2)
                continue

            _, job_json = job_data
            job = json.loads(job_json)

            logger.info(f"📥 Job received: {job.get('type')} | user={job.get('user_id')}")

            db = SessionLocal()
            try:
                jtype = job.get("type")

                if jtype == "scrape":
                    process_scrape_job(db, job)

                elif jtype == "process_leads":
                    process_user_leads(db, job["user_id"])

                elif jtype == "engage_posts":
                    process_user_leads_posts(db, job["user_id"])

                elif jtype == "send_dm":
                    process_user_dm(db, job["user_id"])

                else:
                    logger.warning(f"⚠️ Unknown job type: {jtype}")

                db.commit()

            except Exception as e:
                db.rollback()
                logger.error(f"🔥 Worker processing error: {str(e)}")
            finally:
                db.close()

        except Exception as e:
            logger.critical(f"💥 Worker loop crash: {str(e)}")

        time.sleep(random.randint(2, 5))


if __name__ == "__main__":
    worker()