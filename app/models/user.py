from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from app.db.base_class import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, index=True)
    password = Column(String)

    # CORE
    leads = relationship("Lead", back_populates="user")
    linkedin_accounts = relationship(
        "LinkedInAccount",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    # SESSIONS
    sessions = relationship("Session", back_populates="user")

    # BEHAVIOR SYSTEM
    behavior_profiles = relationship("BehaviorProfile", back_populates="user")
    behavior_stats = relationship("BehaviorStat", back_populates="user")
    action_logs = relationship("ActionLog", back_populates="user")
    risk_logs = relationship("RiskLog", back_populates="user")