from sqlalchemy import Column, Integer, String, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.db.base_class import Base


class BehaviorStat(Base):
    __tablename__ = "behavior_stats"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    account_id = Column(Integer, ForeignKey("linkedin_accounts.id"), index=True)

    action = Column(String, index=True)

    success_count = Column(Integer, default=0)
    fail_count = Column(Integer, default=0)

    user = relationship("User", back_populates="behavior_stats")
    account = relationship("LinkedInAccount", back_populates="behavior_stats")

    __table_args__ = (
        UniqueConstraint("user_id", "account_id", "action", name="unique_stat"),
    )