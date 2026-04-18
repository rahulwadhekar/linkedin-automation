from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.base_class import Base


class ActionLog(Base):
    __tablename__ = "action_logs"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    account_id = Column(Integer, ForeignKey("linkedin_accounts.id"), index=True)

    action = Column(String, index=True)
    status = Column(String, default="success")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="action_logs")
    account = relationship("LinkedInAccount", back_populates="action_logs")