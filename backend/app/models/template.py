from sqlalchemy import Column, String, Text, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base

class Template(Base):
    __tablename__ = "templates"
    
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    is_system = Column(Boolean, default=False)
    creator_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    latex_skeleton = Column(Text, nullable=True)
    template_metadata = Column(JSON, nullable=True)
    category = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    
    creator = relationship("User", back_populates="templates")
    generations = relationship("Generation", back_populates="template")
