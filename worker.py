import json
import time
import logging

from app.core.redis_client import redis_client
from app.db.session import SessionLocal
from app.services.lead_service import fetch_and_store_from_linkedin

# ---------------- LOGGING CONFIG ---------------- #

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)

# ---------------- JOB PROCESSOR ---------------- #

def process_scrape_job(db, job):
    user_id = job["user_id"]
    filter_url = job["filter_url"]

    logger.info(f"🚀 Starting scrape job | user_id={user_id}")

    for attempt in range(1, 4):
        try:
            logger.info(f"🔁 Attempt {attempt}")

            # ✅ Correct flow: Worker → Service → Repo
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


# ---------------- WORKER LOOP ---------------- #

def worker():
    logger.info("👷 Worker started and waiting for jobs...")

    while True:
        try:
            job_data = redis_client.brpop("campaign_queue", timeout=5)

            if not job_data:
                continue

            _, job_json = job_data
            job = json.loads(job_json)

            logger.info(f"📥 Job received: {job}")

            db = SessionLocal()

            try:
                if job.get("type") == "scrape":
                    process_scrape_job(db, job)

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