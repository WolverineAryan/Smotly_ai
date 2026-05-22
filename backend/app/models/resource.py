from sqlalchemy import Column, String, Text, ForeignKey, Integer, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from app.db.base import Base

class ResourceType(str, enum.Enum):
    TEXT = "text"
    DATA = "data_note"
    ATTACHMENT = "attachment"

class Resource(Base):
    __tablename__ = "resources"
    
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    type = Column(SQLEnum(ResourceType), nullable=False, default=ResourceType.TEXT)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=True)
    file_path = Column(String(500), nullable=True)  # S3 object key
    file_name = Column(String(255), nullable=True)
    file_size = Column(Integer, nullable=True)
    mime_type = Column(String(100), nullable=True)
    order_index = Column(Integer, default=0)
    
    # Relationships
    project = relationship("Project", back_populates="resources")
    
    def __repr__(self):
        return f"<Resource {self.title} ({self.type})>"