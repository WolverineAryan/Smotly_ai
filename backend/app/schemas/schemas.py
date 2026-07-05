from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime

# --- AUTH SCHEMAS ---
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    full_name: Optional[str]
    tier: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# --- PROJECT SCHEMAS ---
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    template_id: Optional[UUID] = None

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    main_tex_file: Optional[str] = None

class ProjectResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    template_id: Optional[UUID]
    user_id: UUID
    main_tex_file: str
    file_structure: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# --- PROJECT FILE SCHEMAS ---
class ProjectFileCreate(BaseModel):
    filename: str
    filepath: str
    content: Optional[str] = ""
    is_binary: Optional[bool] = False
    file_type: Optional[str] = "tex"

class ProjectFileUpdate(BaseModel):
    content: Optional[str] = None
    filepath: Optional[str] = None

class ProjectFileResponse(BaseModel):
    id: UUID
    project_id: UUID
    filename: str
    filepath: str
    content: str
    s3_object_key: Optional[str]
    is_binary: bool
    file_type: str
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# --- TEMPLATE SCHEMAS ---
class TemplateCreate(BaseModel):
    name: str
    description: Optional[str] = None
    latex_skeleton: str
    category: Optional[str] = "Custom"
    template_metadata: Optional[Dict[str, Any]] = None

class TemplateResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    is_system: bool
    creator_id: Optional[UUID]
    latex_skeleton: Optional[str]
    category: Optional[str]
    template_metadata: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True

# --- GENERATION SCHEMAS ---
class GenerationRequest(BaseModel):
    prompt: str
    document_type: Optional[str] = "section"  # section, paragraph, table, entire
    instruction_type: Optional[str] = "generate"  # generate, modify
    current_content: Optional[str] = ""
    active_file_name: Optional[str] = ""

class GenerationResponse(BaseModel):
    tex_content: str

class AutoHealRequest(BaseModel):
    filename: str
    content: str
    error_logs: str

class CitationSearchRequest(BaseModel):
    query: str

class CitationSearchResponse(BaseModel):
    title: str
    authors: str
    year: str
    venue: str
    bibtex: str
    citation_key: str
