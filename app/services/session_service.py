import json
from app.models.session import Session


def save_session(db, user_id, account_id, session_json):
    """
    session_json can be:
      - a dict  (from playwright context.storage_state())
      - a str   (already serialized JSON from API upload)
    We always store as a JSON string.
    """
    if isinstance(session_json, dict):
        data_str = json.dumps(session_json)
    else:
        # validate it's real JSON before storing
        json.loads(session_json)   # raises if invalid
        data_str = session_json

    # Deactivate any existing active sessions for this account
    db.query(Session).filter(
        Session.account_id == account_id,
        Session.status == "active"
    ).update({"status": "replaced"})

    session = Session(
        user_id=user_id,
        account_id=account_id,
        session_data=data_str
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_active_session(db, account_id):
    return db.query(Session).filter(
        Session.account_id == account_id,
        Session.status == "active"
    ).first()


def get_session_data(session) -> dict:
    """
    Always returns the session_data as a dict,
    ready to be passed to playwright storage_state=.
    """
    if isinstance(session.session_data, dict):
        return session.session_data
    return json.loads(session.session_data)