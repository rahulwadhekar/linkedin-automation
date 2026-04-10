from sqlalchemy.orm import Session
from app.models.lead import Lead

def bulk_insert_leads(db: Session, urls: list[str]):

    print(f"🔗 Fetched {len(urls)} URLs from LinkedIn")

    if not urls:
        return []

    # 🔥 get existing URLs in one query
    existing_urls = set(
        row[0] for row in db.query(Lead.linkedin_url)
        .filter(Lead.linkedin_url.in_(urls))
        .all()
    )

    # 🔥 prepare new leads
    new_leads = [
        Lead(linkedin_url=url)
        for url in urls
        if url not in existing_urls
    ]

    if not new_leads:
        return []

    db.add_all(new_leads)
    db.commit()

    return new_leads