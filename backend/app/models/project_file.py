from sqlalchemy import Column, String, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base

class ProjectFile(Base):
    __tablename__ = "project_files"
    
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    filepath = Column(String(500), nullable=False)  # e.g., "chapters/intro.tex" or just "main.tex"
    content = Column(Text, default="")  # Text content for text files (.tex, .bib, .sty, etc.)
    s3_object_key = Column(String(500), nullable=True)  # Key for S3 storage (for images/PDFs/zips)
    is_binary = Column(Boolean, default=False)
    file_type = Column(String(50), default="tex")  # tex, bib, cls, sty, img, pdf, etc.
    
    project = relationship("Project", back_populates="project_files")
