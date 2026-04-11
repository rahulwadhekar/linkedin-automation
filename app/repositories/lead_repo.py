from sqlalchemy.orm import Session
from app.models.lead import Lead

def bulk_insert_leads(db: Session, urls: list[str], user_id: int):

    print(f"🔗 Fetched {len(urls)} URLs from LinkedIn")

    if not urls:
        return []

    # ✅ Only check duplicates for THIS user
    existing_urls = set(
        row[0] for row in db.query(Lead.linkedin_url)
        .filter(
            Lead.linkedin_url.in_(urls),
            Lead.user_id == user_id
        )
        .all()
    )

    # ✅ Prepare new leads
    new_leads = [
        Lead(
            linkedin_url=url,
            user_id=user_id
        )
        for url in urls
        if url not in existing_urls
    ]

    if not new_leads:
        return []

    # ✅ Add to session (NO COMMIT here)
    db.add_all(new_leads)

    return new_leads