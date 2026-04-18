from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.base_class import Base


class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    account_id = Column(Integer, ForeignKey("linkedin_accounts.id"), index=True)

    session_data = Column(Text)
    cookies_json = Column(Text, nullable=True)

    user_agent = Column(String, nullable=True)
    ip_address = Column(String, nullable=True)

    status = Column(String, default="active")

    created_at = Column(DateTime, default=datetime.utcnow)
    last_validated_at = Column(DateTime, nullable=True)

    # RELATIONS
    user = relationship("User", back_populates="sessions")
    account = relationship("LinkedInAccount", back_populates="sessions")