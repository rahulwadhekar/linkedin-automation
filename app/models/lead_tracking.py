from sqlalchemy import Column, Integer, Date, ForeignKey
from sqlalchemy.orm import relationship
from datetime import date
from app.db.base_class import Base
from sqlalchemy import UniqueConstraint

class LeadTracking(Base):
    __tablename__ = "lead_tracking"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    account_id = Column(Integer, ForeignKey("linkedin_accounts.id"), index=True)

    date = Column(Date, default=date.today, index=True)

    # 🔥 Daily metrics
    profiles_scraped = Column(Integer, default=0)
    connections_sent = Column(Integer, default=0)
    posts_liked = Column(Integer, default=0)

    __table_args__ = (
        UniqueConstraint("user_id", "account_id", "date", name="unique_daily_tracking"),

    )
    user = relationship("User")
    account = relationship("LinkedInAccount")