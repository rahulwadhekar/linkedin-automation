from fastapi import APIRouter
from app.api.v1.endpoints import auth, engagement, linkedin
from app.api.v1.endpoints import leads


api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(leads.router, prefix="/leads", tags=["Leads"])
api_router.include_router(engagement.router, prefix="/engagement", tags=["Engagement"])
api_router.include_router(linkedin.router, prefix="/linkedin", tags=["LinkedIn"])


