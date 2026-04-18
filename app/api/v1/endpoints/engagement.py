import json
from fastapi import APIRouter, Depends
from app.core.auth import get_current_user
from app.core.redis_client import redis_client

router = APIRouter()


@router.post("/engage-posts")
def engage_posts(current_user=Depends(get_current_user)):
    job = {"type": "engage_posts", "user_id": current_user.id}
    redis_client.lpush("campaign_queue", json.dumps(job))
    return {"message": "Engage posts job queued"}


@router.post("/send-dm")
def send_dm(current_user=Depends(get_current_user)):
    job = {"type": "send_dm", "user_id": current_user.id}
    redis_client.lpush("campaign_queue", json.dumps(job))
    return {"message": "DM job queued"}