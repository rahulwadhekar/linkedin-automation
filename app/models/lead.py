from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.base_class import Base
from sqlalchemy import Boolean
from sqlalchemy import UniqueConstraint

class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    linkedin_url = Column(String, index=True)

    status = Column(String, default="new")
    created_at = Column(DateTime, default=datetime.utcnow)

    name = Column(String, nullable=True)
    email = Column(String, nullable=True)
    company = Column(String, nullable=True)
    title = Column(String, nullable=True)

    user_id = Column(Integer, ForeignKey("users.id"))
    user = relationship("User", back_populates="leads")

    connection_sent = Column(Boolean, default=False)
    connection_sent_at = Column(DateTime, nullable=True)

    connection_status = Column(String, default="not_sent")

    last_interaction_at = Column(DateTime, nullable=True)
    engagement_type = Column(String, nullable=True)  # 🔥 ADD BACK

    posts = relationship(
    "LeadPost",
    back_populates="lead",
    cascade="all, delete-orphan"
    )

    __table_args__ = (
    UniqueConstraint("user_id", "linkedin_url", name="unique_user_profile"),
    )