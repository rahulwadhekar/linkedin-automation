from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.db.base_class import Base


class ActionSummary(Base):
    __tablename__ = "action_summary"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    account_id = Column(Integer, ForeignKey("linkedin_accounts.id"), index=True)

    action = Column(String)

    count_24h = Column(Integer, default=0)
    count_7d = Column(Integer, default=0)

    last_updated = Column(DateTime)

    user = relationship("User")
    account = relationship("LinkedInAccount")

    __table_args__ = (
        UniqueConstraint("user_id", "account_id", "action", name="unique_summary"),
    )