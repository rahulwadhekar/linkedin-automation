import json
import time
from app.core.redis_client import redis_client
from app.db.session import SessionLocal

from app.services.linkedin_service import fetch_linkedin_profiles
from app.repositories import lead_repo


def process_scrape_job(db, job):
    user_id = job["user_id"]
    filter_url = job["filter_url"]

    for _ in range(3):  # retry 3 times

       
        try:

            urls = fetch_linkedin_profiles(filter_url, "/tmp")

            
            leads = lead_repo.bulk_insert_leads(db, urls)


            print(f"🎯 Stored {len(leads)} leads")
            return

        except Exception as e:

            # disable bad account
            db.commit()



def worker():
    print("👷 Worker started...")

    while True:
        job_data = redis_client.brpop("campaign_queue", timeout=5)

        if not job_data:
            continue

        _, job_json = job_data
        job = json.loads(job_json)

        db = SessionLocal()

        try:
            print(f"📥 Job received: {job}")

            if job["type"] == "scrape":
                process_scrape_job(db, job)

            

        except Exception as e:
            db.rollback()
            print(f"🔥 Worker error: {e}")

        finally:
            db.close()

        time.sleep(2)


if __name__ == "__main__":
    worker()