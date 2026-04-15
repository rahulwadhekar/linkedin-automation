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
# ---------------- LOGGING CONFIG ---------------- #

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)

# ---------------- GLOBAL STATE ---------------- #

last_withdraw_run_date = None
WITHDRAW_ENABLED = False  # 🔥 turn ON/OFF easily

# ---------------- SCRAPE JOB ---------------- #

def process_scrape_job(db, job):
    user_id = job["user_id"]
    filter_url = job["filter_url"]

    logger.info(f"🚀 Starting scrape job | user_id={user_id}")

    for attempt in range(1, 4):
        try:
            logger.info(f"🔁 Attempt {attempt}")

            leads = fetch_and_store_from_linkedin(
                db,
                user_id,
                filter_url
            )

            if not leads:
                raise Exception("No leads stored")

            logger.info(f"🎯 Stored {len(leads)} leads for user {user_id}")
            return

        except Exception as e:
            db.rollback()

            logger.error(
                f"❌ Attempt {attempt} failed | user_id={user_id} | error={str(e)}"
            )

            sleep_time = attempt * 5
            logger.info(f"⏳ Retrying after {sleep_time} seconds...")
            time.sleep(sleep_time)

    logger.critical(f"🔥 All retries failed for user_id={user_id}")


# ---------------- WITHDRAW LOGIC ---------------- #

def should_run_withdraw():
    now = datetime.now()

    # 🔥 Only between 12 AM → 6 AM
    return 0 <= now.hour <= 6


def run_withdraw_job():
    global last_withdraw_run_date

    now = datetime.now()

    # 🔥 Run only once per day
    if last_withdraw_run_date == now.date():
        return

    # 🔥 Random chance (30%)
    if random.random() > 0.3:
        logger.info("⏭️ Skipping withdraw (randomized)")
        return

    logger.info("🌙 Preparing withdraw job...")

    # 🔥 Random delay (0–30 min)
    delay = random.randint(0, 1800)
    logger.info(f"⏳ Waiting {delay} sec before withdraw...")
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


# ---------------- WORKER LOOP ---------------- #

def worker():
    logger.info("👷 Worker started and waiting for jobs...")

    while True:
        try:
            # 🔥 CHECK NIGHT WITHDRAW FIRST
            if WITHDRAW_ENABLED and should_run_withdraw():

                run_withdraw_job()

            # 🔥 FETCH JOB FROM REDIS
            job_data = redis_client.brpop("campaign_queue", timeout=5)

            if not job_data:
                time.sleep(2)
                continue

            _, job_json = job_data
            job = json.loads(job_json)

            logger.info(f"📥 Job received: {job}")

            db = SessionLocal()

            try:
                if job.get("type") == "scrape":
                    process_scrape_job(db, job)

                elif job.get("type") == "process_leads":
                    process_user_leads(db, job["user_id"])
                elif job.get("type") == "engage_posts":
                    process_user_leads_posts(db, job["user_id"])
                elif job.get("type") == "send_dm":
                    process_user_dm(db, job["user_id"])        

                db.commit()

            except Exception as e:
                db.rollback()
                logger.error(f"🔥 Worker processing error: {str(e)}")

            finally:
                db.close()

        except Exception as e:
            logger.critical(f"💥 Worker loop crash: {str(e)}")

        time.sleep(2)


# ---------------- ENTRY POINT ---------------- #

if __name__ == "__main__":
    worker()