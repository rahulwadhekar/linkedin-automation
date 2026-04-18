import threading
import logging
from fastapi import APIRouter, Depends, HTTPException

from app.core.auth import get_current_user, get_db
from app.services.session_service import save_session
from app.services.linkedin_login_service import login_and_save_session
from app.models.linkedIn_account import LinkedInAccount
from app.schemas.linkedin import (
    LinkedInAccountCreate,
    LinkedInAccountResponse,
    SessionUploadRequest,
    ConnectAccountRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter()


# ── CREATE ACCOUNT ───────────────────────────────────────

@router.post("/accounts", response_model=LinkedInAccountResponse)
def create_account(
    data: LinkedInAccountCreate,
    db=Depends(get_db),
    user=Depends(get_current_user)
):
    """
    Create a LinkedIn account record for the current user.
    After this, call POST /connect-account to start the Playwright session.
    """
    account = LinkedInAccount(
        user_id=user.id,
        email=data.email,
        proxy=data.proxy,
        status="active",
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    logger.info(f"✅ Account created: id={account.id} user={user.id}")
    return account


# ── LIST ACCOUNTS ────────────────────────────────────────

@router.get("/accounts", response_model=list[LinkedInAccountResponse])
def list_accounts(
    db=Depends(get_db),
    user=Depends(get_current_user)
):
    """Return all LinkedIn accounts belonging to the current user."""
    return db.query(LinkedInAccount).filter(
        LinkedInAccount.user_id == user.id
    ).all()


# ── CONNECT ACCOUNT (trigger Playwright login) ───────────

@router.post("/connect-account")
def connect_account(
    data: ConnectAccountRequest,
    db=Depends(get_db),
    user=Depends(get_current_user)
):
    """
    Triggers a Playwright browser on the server machine.
    The user must complete LinkedIn login in that browser.
    Session is captured and saved automatically.

    Runs in a background thread so the HTTP request returns immediately.
    """
    # Verify the account belongs to this user
    account = db.query(LinkedInAccount).filter(
        LinkedInAccount.id == data.account_id,
        LinkedInAccount.user_id == user.id
    ).first()

    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    # Run playwright in background thread (it blocks on browser interaction)
    def run_login():
        try:
            login_and_save_session(
                user_id=user.id,
                account_id=data.account_id
            )
        except Exception as e:
            logger.error(f"🔥 Background login failed: {e}")

    thread = threading.Thread(target=run_login, daemon=True)
    thread.start()

    return {
        "message": "Browser opened on server. Complete LinkedIn login there. "
                   "Session will be saved automatically."
    }


# ── UPLOAD SESSION MANUALLY ──────────────────────────────

@router.post("/upload-session")
def upload_session(
    data: SessionUploadRequest,
    db=Depends(get_db),
    user=Depends(get_current_user)
):
    """
    Manually upload a Playwright storage_state JSON.
    Useful for headless servers where opening a browser isn't possible.
    """
    # Verify account ownership
    account = db.query(LinkedInAccount).filter(
        LinkedInAccount.id == data.account_id,
        LinkedInAccount.user_id == user.id
    ).first()

    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    save_session(
        db,
        user_id=user.id,
        account_id=data.account_id,
        session_json=data.session_json
    )

    return {"message": "Session saved successfully"}