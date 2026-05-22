from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Any
import uuid
import logging

from app.db.base import get_db
from app.models.user import User
from app.models.project import Project
from app.models.resource import Resource
from app.models.template import Template
from app.core.dependencies import get_current_active_user
from app.models.project_file import ProjectFile
import json

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/")
async def list_projects(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Get all projects for current user"""
    try:
        result = await db.execute(
            select(Project)
            .where(Project.user_id == current_user.id)
            .order_by(Project.created_at.desc())
        )
        projects = result.scalars().all()
        return [{
            "id": str(p.id),
            "name": p.name,
            "description": p.description,
            "user_id": str(p.user_id),
            "status": "active",
            "template_id": str(p.template_id) if p.template_id else None,
            "created_at": str(p.created_at) if p.created_at else None,
            "updated_at": str(p.updated_at) if p.updated_at else None,
        } for p in projects]
    except Exception as e:
        logger.error(f"Error listing projects: {str(e)}")
        return []


@router.post("/")
async def create_project(
    name: str,
    description: str = None,
    template_id: str = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Create a new project"""
    try:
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
            try:
                t_result = await db.execute(
                    select(Template).where(Template.id == project.template_id)
                )
                template = t_result.scalar_one_or_none()
                if template:
                    template_info = {
                        "id": str(template.id),
                        "name": template.name,
                        "category": template.category
                    }
            except Exception as e:
                logger.warning(f"Could not fetch template: {str(e)}")
        
        return {
            "id": str(project.id),
            "name": project.name,
            "description": project.description,
            "user_id": str(project.user_id),
            "status": "active",
            "template_id": str(project.template_id) if project.template_id else None,
            "template": template_info,
            "created_at": str(project.created_at) if project.created_at else None,
        }
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error creating project: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create project: {str(e)}")


@router.get("/{project_id}")
async def get_project(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Get a specific project by ID"""
    try:
        # Validate UUID format
        try:
            project_uuid = uuid.UUID(project_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid project ID format")
        
        # Get project with user check
        result = await db.execute(
            select(Project).where(
                Project.id == project_uuid,
                Project.user_id == current_user.id
            )
        )
        project = result.scalar_one_or_none()
        
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Get template info
        template_info = None
        if project.template_id:
            try:
                t_result = await db.execute(
                    select(Template).where(Template.id == project.template_id)
                )
                template = t_result.scalar_one_or_none()
                if template:
                    template_info = {
                        "id": str(template.id),
                        "name": template.name,
                        "description": template.description,
                        "category": template.category,
                        "latex_skeleton": template.latex_skeleton
                    }
            except Exception as e:
                logger.warning(f"Could not fetch template info: {str(e)}")
        
        # Count resources
        resources_count = 0
        try:
            res_result = await db.execute(
                select(Resource).where(Resource.project_id == project_uuid)
            )
            resources_count = len(res_result.scalars().all())
        except Exception as e:
            logger.warning(f"Could not count resources: {str(e)}")
        
        return {
            "id": str(project.id),
            "name": project.name,
            "description": project.description,
            "user_id": str(project.user_id),
            "status": "active",
            "template_id": str(project.template_id) if project.template_id else None,
            "template": template_info,
            "resources_count": resources_count,
            "created_at": str(project.created_at) if project.created_at else None,
            "updated_at": str(project.updated_at) if project.updated_at else None,
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting project {project_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")


@router.put("/{project_id}")
async def update_project(
    project_id: str,
    name: str = None,
    description: str = None,
    template_id: str = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Update a project"""
    try:
        # Validate UUID
        try:
            project_uuid = uuid.UUID(project_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid project ID")
        
        result = await db.execute(
            select(Project).where(
                Project.id == project_uuid,
                Project.user_id == current_user.id
            )
        )
        project = result.scalar_one_or_none()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        if name:
            project.name = name
        if description is not None:
            project.description = description
        if template_id:
            try:
                project.template_id = uuid.UUID(template_id)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid template ID")
        elif template_id == "":
            project.template_id = None
        
        await db.commit()
        await db.refresh(project)
        
        return {
            "id": str(project.id),
            "name": project.name,
            "description": project.description,
            "status": "active",
            "template_id": str(project.template_id) if project.template_id else None
        }
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error updating project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Delete a project"""
    try:
        try:
            project_uuid = uuid.UUID(project_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid project ID")
        
        result = await db.execute(
            select(Project).where(
                Project.id == project_uuid,
                Project.user_id == current_user.id
            )
        )
        project = result.scalar_one_or_none()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        await db.delete(project)
        await db.commit()
        return {"message": "Project deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error deleting project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# Resource Endpoints
# ============================================

@router.get("/{project_id}/resources")
async def list_resources(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Get resources for a project"""
    try:
        try:
            project_uuid = uuid.UUID(project_id)
        except ValueError:
            return []
        
        # Verify project ownership
        result = await db.execute(
            select(Project).where(
                Project.id == project_uuid,
                Project.user_id == current_user.id
            )
        )
        if not result.scalar_one_or_none():
            return []
        
        # Get resources
        res_result = await db.execute(
            select(Resource)
            .where(Resource.project_id == project_uuid)
            .order_by(Resource.order_index)
        )
        resources = res_result.scalars().all()
        
        return [{
            "id": str(r.id),
            "project_id": str(r.project_id),
            "type": r.type,
            "title": r.title,
            "content": r.content,
            "order_index": r.order_index,
            "created_at": str(r.created_at) if r.created_at else None,
        } for r in resources]
    except Exception as e:
        logger.error(f"Error listing resources: {str(e)}")
        return []


@router.post("/{project_id}/resources")
async def add_resource(
    project_id: str,
    title: str,
    content: str = "",
    type: str = "text",
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Add a resource to a project"""
    try:
        try:
            project_uuid = uuid.UUID(project_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid project ID")
        
        # Verify ownership
        result = await db.execute(
            select(Project).where(
                Project.id == project_uuid,
                Project.user_id == current_user.id
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Get count for order index
        count_result = await db.execute(
            select(Resource).where(Resource.project_id == project_uuid)
        )
        count = len(count_result.scalars().all())
        
        resource = Resource(
            project_id=project_uuid,
            title=title,
            content=content,
            type=type,
            order_index=count
        )
        db.add(resource)
        await db.commit()
        await db.refresh(resource)
        
        return {
            "id": str(resource.id),
            "project_id": str(resource.project_id),
            "type": resource.type,
            "title": resource.title,
            "content": resource.content,
            "order_index": resource.order_index,
        }
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error adding resource: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{project_id}/resources/{resource_id}")
async def delete_resource(
    project_id: str,
    resource_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Delete a resource from a project"""
    try:
        try:
            project_uuid = uuid.UUID(project_id)
            resource_uuid = uuid.UUID(resource_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        # Verify ownership
        result = await db.execute(
            select(Project).where(
                Project.id == project_uuid,
                Project.user_id == current_user.id
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Project not found")
        
        # Find resource
        res_result = await db.execute(
            select(Resource).where(
                Resource.id == resource_uuid,
                Resource.project_id == project_uuid
            )
        )
        resource = res_result.scalar_one_or_none()
        if not resource:
            raise HTTPException(status_code=404, detail="Resource not found")
        
        await db.delete(resource)
        await db.commit()
        return {"message": "Resource deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error deleting resource: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    

    # ============================================
# Project Files Endpoints
# ============================================

@router.get("/{project_id}/files")
async def list_project_files(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Get all files in a project"""
    # Verify ownership
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id), Project.user_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get files
    files_result = await db.execute(
        select(ProjectFile).where(ProjectFile.project_id == uuid.UUID(project_id)).order_by(ProjectFile.filepath)
    )
    files = files_result.scalars().all()
    
    return {
        "project_id": project_id,
        "main_tex_file": project.main_tex_file or "main.tex",
        "files": [{
            "id": str(f.id),
            "filename": f.filename,
            "filepath": f.filepath,
            "content": f.content,
            "file_type": f.file_type,
            "updated_at": str(f.updated_at) if f.updated_at else None,
        } for f in files]
    }


@router.get("/{project_id}/files/{file_id}")
async def get_project_file(
    project_id: str,
    file_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Get a specific file's content"""
    result = await db.execute(
        select(ProjectFile).where(
            ProjectFile.id == uuid.UUID(file_id),
            ProjectFile.project_id == uuid.UUID(project_id)
        )
    )
    file = result.scalar_one_or_none()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    return {
        "id": str(file.id),
        "filename": file.filename,
        "filepath": file.filepath,
        "content": file.content,
        "file_type": file.file_type,
    }


@router.post("/{project_id}/files")
async def create_project_file(
    project_id: str,
    filename: str,
    filepath: str = "",
    content: str = "",
    file_type: str = "tex",
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Create a new file in the project"""
    # Verify ownership
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id), Project.user_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")
    
    if not filepath:
        filepath = filename
    
    file = ProjectFile(
        project_id=uuid.UUID(project_id),
        filename=filename,
        filepath=filepath,
        content=content,
        file_type=file_type
    )
    db.add(file)
    await db.commit()
    await db.refresh(file)
    
    return {
        "id": str(file.id),
        "filename": file.filename,
        "filepath": file.filepath,
        "content": file.content,
        "file_type": file.file_type,
    }


@router.put("/{project_id}/files/{file_id}")
async def update_project_file(
    project_id: str,
    file_id: str,
    content: str = "",
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Update file content"""
    result = await db.execute(
        select(ProjectFile).where(
            ProjectFile.id == uuid.UUID(file_id),
            ProjectFile.project_id == uuid.UUID(project_id)
        )
    )
    file = result.scalar_one_or_none()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    file.content = content
    await db.commit()
    await db.refresh(file)
    
    return {"id": str(file.id), "filename": file.filename, "message": "File updated"}


@router.delete("/{project_id}/files/{file_id}")
async def delete_project_file(
    project_id: str,
    file_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Delete a file"""
    result = await db.execute(
        select(ProjectFile).where(
            ProjectFile.id == uuid.UUID(file_id),
            ProjectFile.project_id == uuid.UUID(project_id)
        )
    )
    file = result.scalar_one_or_none()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    await db.delete(file)
    await db.commit()
    return {"message": "File deleted"}


@router.post("/{project_id}/init-from-template")
async def init_project_from_template(
    project_id: str,
    template_id: str = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Initialize project files from template with full structure"""
    
    # Verify ownership
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id), Project.user_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get template
    template = None
    if template_id:
        t_result = await db.execute(select(Template).where(Template.id == uuid.UUID(template_id)))
        template = t_result.scalar_one_or_none()
    
    # Delete existing files
    existing = await db.execute(select(ProjectFile).where(ProjectFile.project_id == uuid.UUID(project_id)))
    for f in existing.scalars().all():
        await db.delete(f)
    
    files_created = []
    
    if template and template.template_metadata and template.template_metadata.get("all_files"):
        # Extract ALL files from template metadata
        all_files = template.template_metadata.get("all_files", [])
        
        for file_info in all_files:
            project_file = ProjectFile(
                project_id=uuid.UUID(project_id),
                filename=file_info["filename"],
                filepath=file_info["filepath"],
                content=file_info.get("content", ""),
                file_type=file_info.get("file_type", "tex"),
            )
            db.add(project_file)
            files_created.append(file_info["filepath"])
        
        main_tex = template.template_metadata.get("main_tex_file", "main.tex")
        project.main_tex_file = main_tex
        
    elif template and template.latex_skeleton:
        # Simple template - just create main.tex and references.bib
        main_file = ProjectFile(
            project_id=uuid.UUID(project_id),
            filename="main.tex",
            filepath="main.tex",
            content=template.latex_skeleton,
            file_type="tex"
        )
        db.add(main_file)
        files_created.append("main.tex")
        
        bib_file = ProjectFile(
            project_id=uuid.UUID(project_id),
            filename="references.bib",
            filepath="references.bib",
            content="% Add your BibTeX references here\n",
            file_type="bib"
        )
        db.add(bib_file)
        files_created.append("references.bib")
        
        project.main_tex_file = "main.tex"
        
    else:
        # Blank project
        main_content = f"""\\documentclass[12pt,a4paper]{{article}}
\\usepackage[utf8]{{inputenc}}
\\usepackage{{amsmath,amssymb}}
\\usepackage{{graphicx}}
\\usepackage{{hyperref}}
\\usepackage{{geometry}}
\\geometry{{margin=1in}}

\\title{{{project.name}}}
\\author{{Author Name}}
\\date{{\\today}}

\\begin{{document}}
\\maketitle

\\begin{{abstract}}
Your abstract here...
\\end{{abstract}}

\\section{{Introduction}}
Start writing your content here...

\\end{{document}}"""
        
        main_file = ProjectFile(
            project_id=uuid.UUID(project_id),
            filename="main.tex",
            filepath="main.tex",
            content=main_content,
            file_type="tex"
        )
        db.add(main_file)
        files_created.append("main.tex")
        
        project.main_tex_file = "main.tex"
    
    await db.commit()
    
    return {
        "message": f"Project initialized with {len(files_created)} files",
        "files": files_created,
        "main_tex_file": project.main_tex_file,
    }