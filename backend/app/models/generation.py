from sqlalchemy import Column, String, Text, ForeignKey, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base

class Generation(Base):
    __tablename__ = "generations"
    
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    template_id = Column(UUID(as_uuid=True), ForeignKey("templates.id", ondelete="SET NULL"), nullable=True)
    prompt = Column(Text, nullable=True)
    status = Column(String(50), default="pending")
    tex_content = Column(Text, nullable=True)
    pdf_file_path = Column(String(500), nullable=True)
    error_message = Column(Text, nullable=True)
    version = Column(Integer, default=1)
    
    project = relationship("Project", back_populates="generations")
    template = relationship("Template", back_populates="generations")