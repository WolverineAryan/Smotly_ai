from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any

from app.db.base import get_db
from app.models.user import User
from app.core.dependencies import get_current_active_user
from app.schemas.auth import UserResponse

router = APIRouter()

@router.get("/me", response_model=UserResponse)
async def read_current_user(
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """Get current user information"""
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "tier": current_user.tier.value if hasattr(current_user.tier, 'value') else current_user.tier,
        "is_active": current_user.is_active,
    }

@router.put("/me")
async def update_current_user(
    full_name: str = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Update current user"""
    if full_name:
        current_user.full_name = full_name
    
    await db.commit()
    await db.refresh(current_user)
    
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "tier": current_user.tier.value if hasattr(current_user.tier, 'value') else current_user.tier,
        "is_active": current_user.is_active,
    }