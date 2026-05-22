from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Any
import uuid

from app.db.base import get_db
from app.models.user import User
from app.models.project import Project
from app.models.resource import Resource
from app.models.template import Template
from app.core.dependencies import get_current_active_user

router = APIRouter()

@router.get("/")
async def list_projects(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(
        select(Project).where(Project.user_id == current_user.id).order_by(Project.created_at.desc())
    )
    projects = result.scalars().all()
    return [{
        "id": str(p.id), "name": p.name, "description": p.description,
        "user_id": str(p.user_id), "status": "active", "template_id": str(p.template_id) if p.template_id else None,
        "created_at": str(p.created_at) if p.created_at else None,
        "updated_at": str(p.updated_at) if p.updated_at else None,
    } for p in projects]

@router.post("/")
async def create_project(
    name: str,
    description: str = None,
    template_id: str = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    project = Project(
        name=name,
        description=description,
        user_id=current_user.id,
        template_id=uuid.UUID(template_id) if template_id else None
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    
    # Get template info if selected
    template_info = None
    if project.template_id:
        t_result = await db.execute(select(Template).where(Template.id == project.template_id))
        template = t_result.scalar_one_or_none()
        if template:
            template_info = {"id": str(template.id), "name": template.name, "category": template.category}
    
    return {
        "id": str(project.id), "name": project.name, "description": project.description,
        "user_id": str(project.user_id), "status": "active",
        "template_id": str(project.template_id) if project.template_id else None,
        "template": template_info,
        "created_at": str(project.created_at) if project.created_at else None,
    }

@router.get("/{project_id}")
async def get_project(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id), Project.user_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get template info
    template_info = None
    if project.template_id:
        t_result = await db.execute(select(Template).where(Template.id == project.template_id))
        template = t_result.scalar_one_or_none()
        if template:
            template_info = {
                "id": str(template.id), "name": template.name,
                "description": template.description, "category": template.category,
                "latex_skeleton": template.latex_skeleton
            }
    
    # Get resources count
    res_result = await db.execute(select(Resource).where(Resource.project_id == project.id))
    resources = res_result.scalars().all()
    
    return {
        "id": str(project.id), "name": project.name, "description": project.description,
        "user_id": str(project.user_id), "status": "active",
        "template_id": str(project.template_id) if project.template_id else None,
        "template": template_info,
        "resources_count": len(resources),
        "created_at": str(project.created_at) if project.created_at else None,
    }

@router.put("/{project_id}")
async def update_project(
    project_id: str,
    name: str = None,
    description: str = None,
    template_id: str = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id), Project.user_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if name:
        project.name = name
    if description is not None:
        project.description = description
    if template_id:
        project.template_id = uuid.UUID(template_id)
    elif template_id == "":
        project.template_id = None
    
    await db.commit()
    await db.refresh(project)
    
    return {"id": str(project.id), "name": project.name, "description": project.description, "status": "active", "template_id": str(project.template_id) if project.template_id else None}

@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id), Project.user_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    await db.delete(project)
    await db.commit()
    return {"message": "Project deleted successfully"}

# --- Resource Endpoints ---
@router.get("/{project_id}/resources")
async def list_resources(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id), Project.user_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")
    
    res_result = await db.execute(
        select(Resource).where(Resource.project_id == uuid.UUID(project_id)).order_by(Resource.order_index)
    )
    resources = res_result.scalars().all()
    return [{
        "id": str(r.id), "project_id": str(r.project_id), "type": r.type,
        "title": r.title, "content": r.content, "order_index": r.order_index,
        "created_at": str(r.created_at) if r.created_at else None,
    } for r in resources]

@router.post("/{project_id}/resources")
async def add_resource(
    project_id: str,
    title: str,
    content: str = "",
    type: str = "text",
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id), Project.user_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")
    
    count_result = await db.execute(select(Resource).where(Resource.project_id == uuid.UUID(project_id)))
    count = len(count_result.scalars().all())
    
    resource = Resource(
        project_id=uuid.UUID(project_id),
        title=title, content=content, type=type, order_index=count
    )
    db.add(resource)
    await db.commit()
    await db.refresh(resource)
    return {
        "id": str(resource.id), "project_id": str(resource.project_id),
        "type": resource.type, "title": resource.title,
        "content": resource.content, "order_index": resource.order_index,
    }

@router.delete("/{project_id}/resources/{resource_id}")
async def delete_resource(
    project_id: str,
    resource_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id), Project.user_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")
    
    res_result = await db.execute(
        select(Resource).where(Resource.id == uuid.UUID(resource_id), Resource.project_id == uuid.UUID(project_id))
    )
    resource = res_result.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    
    await db.delete(resource)
    await db.commit()
    return {"message": "Resource deleted successfully"}