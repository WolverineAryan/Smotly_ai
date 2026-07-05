from sqlalchemy import Column, String, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base

class Generation(Base):
    __tablename__ = "generations"
    
    prompt = Column(Text, nullable=False)
    document_type = Column(String(100), default="section")  # section, paragraph, table, entire
    tex_content = Column(Text, nullable=True)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    template_id = Column(UUID(as_uuid=True), ForeignKey("templates.id", ondelete="SET NULL"), nullable=True)
    generation_metadata = Column(JSON, nullable=True)
    
    project = relationship("Project", back_populates="generations")
    template = relationship("Template", back_populates="generations")
