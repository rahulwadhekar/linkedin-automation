from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from datetime import datetime
from app.db.base_class import Base
from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import relationship


class LeadPost(Base):
    __tablename__ = "lead_posts"

    id = Column(Integer, primary_key=True, index=True)

    lead_id = Column(Integer, ForeignKey("leads.id"), index=True)

    post_url = Column(String, nullable=False, index=True)

    status = Column(String, default="pending")  # 🔥 NEW
    reacted = Column(Boolean, default=False)

    reaction_type = Column(String, nullable=True)

    retry_count = Column(Integer, default=0)  # 🔥 NEW

    created_at = Column(DateTime, default=datetime.utcnow)
    reacted_at = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("lead_id", "post_url", name="unique_lead_post"),
    )
    lead = relationship("Lead", back_populates="posts")