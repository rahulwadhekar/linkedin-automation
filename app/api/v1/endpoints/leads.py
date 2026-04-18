from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.schemas.lead import  LinkedInFetchInput
from app.services import lead_service
from app.core.auth import get_current_user, get_db
from app.services.lead_process_service import process_user_leads
router = APIRouter()
from app.core.redis_client import redis_client
from app.models.lead import Lead
import json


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



@router.post("/process-my-leads")
def process_my_leads(current_user = Depends(get_current_user)):

    job = {
        "type": "process_leads",
        "user_id": current_user.id
    }

    redis_client.lpush("campaign_queue", json.dumps(job))

    return {"message": "Lead processing job added"}


@router.get("/")
def get_leads(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    leads = db.query(Lead).filter(Lead.user_id == current_user.id).all()
    return leads