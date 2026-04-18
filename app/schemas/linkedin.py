from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class LinkedInAccountCreate(BaseModel):
    email: str
    proxy: Optional[str] = None


class LinkedInAccountResponse(BaseModel):
    id: int
    email: Optional[str]
    status: str
    last_used_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class SessionUploadRequest(BaseModel):
    account_id: int
    session_json: Any   # accepts dict or raw JSON string


class ConnectAccountRequest(BaseModel):
    account_id: int