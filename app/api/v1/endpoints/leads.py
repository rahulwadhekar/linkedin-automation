from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.schemas.lead import  LinkedInFetchInput
from app.services import lead_service
from app.core.auth import get_current_user
router = APIRouter()
from app.core.redis_client import redis_client
import json
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()





@router.post("/linkedin-fetch")
def linkedin_fetch(data: LinkedInFetchInput, current_user = Depends(get_current_user)):

    job = {
        "type": "scrape",
        "user_id": current_user.id,
        "filter_url": data.filter_url
    }

    redis_client.lpush("campaign_queue", json.dumps(job))

    return {
        "message": "Job added to queue"
    }