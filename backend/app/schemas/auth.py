from pydantic import BaseModel
from typing import Optional

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    tier: str = "free"
    is_active: bool = True
    
    class Config:
        from_attributes = True

class LoginResponse(BaseModel):
    user: UserResponse
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: Optional[str] = None

class TokenRefresh(BaseModel):
    refresh_token: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class GenerationRequest(BaseModel):
    template_id: Optional[str] = None
    prompt: Optional[str] = None    
    project_id: str

class GenerationResponse(BaseModel):
    id: str
    project_id: str
    status: str
    tex_content: Optional[str] = None
    version: int
    created_at: Optional[str] = None
    
    class Config:
        from_attributes = True
        