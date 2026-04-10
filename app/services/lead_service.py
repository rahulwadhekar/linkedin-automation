from app.services.linkedin_service import fetch_linkedin_profiles
from app.repositories import lead_repo



def fetch_and_store_from_linkedin(db, user_id: int, filter_url: str):

    urls = fetch_linkedin_profiles(filter_url, "./linkedin_profile")
    new_leads = lead_repo.bulk_insert_leads(db, urls)

    return new_leads