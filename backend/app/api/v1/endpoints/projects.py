from fastapi import APIRouter, Depends, HTTPException, status, Response, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Any
import uuid
from uuid import UUID
import base64

from app.db.base import get_db
from app.models.user import User
from app.models.project import Project
from app.models.project_file import ProjectFile
from app.models.template import Template
from app.schemas import ProjectCreate, ProjectResponse, ProjectFileCreate, ProjectFileResponse
from app.core.dependencies import get_current_active_user
from app.services.tectonic_compiler import tectonic_compiler

router = APIRouter()

@router.get("/", response_model=List[ProjectResponse])
async def list_projects(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Project).where(Project.user_id == current_user.id))
    return result.scalars().all()

@router.post("/", response_model=ProjectResponse)
async def create_project(
    project_in: ProjectCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # Create the project
    project = Project(
        name=project_in.name,
        description=project_in.description,
        template_id=project_in.template_id,
        user_id=current_user.id,
        main_tex_file="main.tex",
        file_structure={}
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)

    # If template is selected, populate files from the template
    if project_in.template_id:
        result = await db.execute(select(Template).where(Template.id == project_in.template_id))
        template = result.scalar_one_or_none()
        if template:
            # 1. Main file
            main_file = ProjectFile(
                project_id=project.id,
                filename="main.tex",
                filepath="main.tex",
                content=template.latex_skeleton or "% Start typing here...",
                file_type="tex",
                is_binary=False
            )
            db.add(main_file)
            
            # 2. Add extra files from template metadata if they exist
            if template.template_metadata and "files" in template.template_metadata:
                for f in template.template_metadata["files"]:
                    filename = f.get("filename")
                    filepath = f.get("filepath") or filename
                    if filename == "main.tex":
                        continue
                    extra_file = ProjectFile(
                        project_id=project.id,
                        filename=filename,
                        filepath=filepath,
                        content=f.get("content", ""),
                        file_type=f.get("file_type", "tex"),
                        is_binary=f.get("is_binary", False)
                    )
                    db.add(extra_file)
    else:
        # Default empty project has main.tex
        default_tex = (
            "\\documentclass{article}\n"
            "\\title{" + project_in.name + "}\n"
            "\\author{" + (current_user.full_name or "Author") + "}\n"
            "\\date{\\today}\n\n"
            "\\begin{document}\n"
            "\\maketitle\n\n"
            "\\section{Introduction}\n"
            "Start writing your document here...\n\n"
            "\\end{document}"
        )
        main_file = ProjectFile(
            project_id=project.id,
            filename="main.tex",
            filepath="main.tex",
            content=default_tex,
            file_type="tex",
            is_binary=False
        )
        db.add(main_file)

    await db.commit()
    return project

@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.delete("/{project_id}")
async def delete_project(
    project_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    await db.delete(project)
    await db.commit()
    return {"message": "Project deleted successfully"}

# --- FILE OPERATIONS ---

@router.get("/{project_id}/files", response_model=List[ProjectFileResponse])
async def list_project_files(
    project_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify project ownership
    proj_result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    if not proj_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")
        
    result = await db.execute(
        select(ProjectFile).where(ProjectFile.project_id == project_id)
    )
    return result.scalars().all()

@router.post("/{project_id}/files", response_model=ProjectFileResponse)
async def create_project_file(
    project_id: UUID,
    file_in: ProjectFileCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify ownership
    proj_result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    if not proj_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    # Check duplicate
    dup_result = await db.execute(
        select(ProjectFile).where(ProjectFile.project_id == project_id, ProjectFile.filepath == file_in.filepath)
    )
    if dup_result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="File already exists at this path")

    db_file = ProjectFile(
        project_id=project_id,
        filename=file_in.filename,
        filepath=file_in.filepath,
        content=file_in.content,
        is_binary=file_in.is_binary,
        file_type=file_in.file_type
    )
    db.add(db_file)
    await db.commit()
    await db.refresh(db_file)
    return db_file

@router.put("/{project_id}/files/{file_id}", response_model=ProjectFileResponse)
async def update_project_file(
    project_id: UUID,
    file_id: UUID,
    file_in: ProjectFileCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify ownership
    proj_result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    if not proj_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    result = await db.execute(
        select(ProjectFile).where(ProjectFile.id == file_id, ProjectFile.project_id == project_id)
    )
    db_file = result.scalar_one_or_none()
    if not db_file:
        raise HTTPException(status_code=404, detail="File not found")

    # Update fields
    db_file.filename = file_in.filename
    db_file.filepath = file_in.filepath
    db_file.content = file_in.content
    db_file.is_binary = file_in.is_binary
    db_file.file_type = file_in.file_type

    await db.commit()
    await db.refresh(db_file)
    return db_file

@router.delete("/{project_id}/files/{file_id}")
async def delete_project_file(
    project_id: UUID,
    file_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify ownership
    proj_result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    if not proj_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    result = await db.execute(
        select(ProjectFile).where(ProjectFile.id == file_id, ProjectFile.project_id == project_id)
    )
    db_file = result.scalar_one_or_none()
    if not db_file:
        raise HTTPException(status_code=404, detail="File not found")

    if db_file.filepath == "main.tex":
        raise HTTPException(status_code=400, detail="Cannot delete the main.tex file")

    await db.delete(db_file)
    await db.commit()
    return {"message": "File deleted successfully"}

# --- COMPILATION PIPELINE ---

@router.post("/{project_id}/compile")
async def compile_project(
    project_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify ownership
    proj_result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    project = proj_result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Fetch all project files
    files_result = await db.execute(
        select(ProjectFile).where(ProjectFile.project_id == project_id)
    )
    db_files = files_result.scalars().all()
    
    # Format for tectonic
    tectonic_files = []
    for f in db_files:
        tectonic_files.append({
            "filepath": f.filepath,
            "content": f.content,
            "is_binary": f.is_binary
        })

    success, pdf_bytes, logs = await tectonic_compiler.compile(
        files=tectonic_files,
        main_file=project.main_tex_file
    )

    if not success:
        return {
            "success": False,
            "logs": logs,
            "pdf": None
        }

    # Encode pdf to base64 so it can be sent via JSON easily
    pdf_b64 = base64.b64encode(pdf_bytes).decode('utf-8')
    return {
        "success": True,
        "logs": logs,
        "pdf": pdf_b64
    }
