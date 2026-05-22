from sqlalchemy import Column, String, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db.base import Base

class Project(Base):
    __tablename__ = "projects"
    
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    template_id = Column(UUID(as_uuid=True), ForeignKey("templates.id", ondelete="SET NULL"), nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    main_tex_file = Column(String(255), default="main.tex")
    file_structure = Column(JSON, nullable=True)  # Store file tree as JSON
    
    user = relationship("User", back_populates="projects")
    template = relationship("Template", foreign_keys=[template_id])
    resources = relationship("Resource", back_populates="project", cascade="all, delete-orphan")
    generations = relationship("Generation", back_populates="project", cascade="all, delete-orphan")
    project_files = relationship("ProjectFile", back_populates="project", cascade="all, delete-orphan")