from sqlalchemy import Column, Integer, String, Float, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.db.base_class import Base


class BehaviorProfile(Base):
    __tablename__ = "behavior_profiles"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    account_id = Column(Integer, ForeignKey("linkedin_accounts.id"), index=True)

    speed = Column(Float, default=1.0)
    activity_level = Column(String, default="medium")
    break_probability = Column(Float, default=0.2)

    max_connect_per_week = Column(Integer, default=15)
    max_dm_per_day = Column(Integer, default=10)
    max_react_per_day = Column(Integer, default=20)

    user = relationship("User", back_populates="behavior_profiles")
    account = relationship("LinkedInAccount", back_populates="behavior_profiles")

    __table_args__ = (
        UniqueConstraint("user_id", "account_id", name="unique_profile_per_account"),
    )