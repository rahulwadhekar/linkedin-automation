from app.services.linkedin_service import fetch_linkedin_profiles
from app.repositories import lead_repo

def fetch_and_store_from_linkedin(db, user_id: int, filter_url: str):

    # Step 1: Fetch profiles (Scraper)
    urls = fetch_linkedin_profiles(filter_url, "./profiles/linkedin_profile_user_1")

    # Step 2: Store in DB
    new_leads = lead_repo.bulk_insert_leads(db, urls, user_id)

    return new_leads