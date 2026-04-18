from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.base_class import Base


class LinkedInAccount(Base):
    __tablename__ = "linkedin_accounts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)

    email = Column(String, nullable=True)
    status = Column(String, default="active")
    proxy = Column(String, nullable=True)

    account_type = Column(String, default="new")

    total_scraped = Column(Integer, default=0)
    total_connections = Column(Integer, default=0)
    total_likes = Column(Integer, default=0)

    last_used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # RELATIONS
    user = relationship("User", back_populates="linkedin_accounts")

    sessions = relationship(
        "Session",
        back_populates="account",
        cascade="all, delete-orphan"
    )

    # BEHAVIOR
    behavior_profiles = relationship("BehaviorProfile", back_populates="account")
    behavior_stats = relationship("BehaviorStat", back_populates="account")
    action_logs = relationship("ActionLog", back_populates="account")
    risk_logs = relationship("RiskLog", back_populates="account")