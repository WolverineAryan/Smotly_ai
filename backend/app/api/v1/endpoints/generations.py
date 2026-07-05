from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Any, List
import uuid
from uuid import UUID

from app.db.base import get_db
from app.models.user import User
from app.models.project import Project
from app.models.project_file import ProjectFile
from app.schemas import GenerationRequest, GenerationResponse, AutoHealRequest, CitationSearchRequest, CitationSearchResponse
from app.core.dependencies import get_current_active_user
from app.services.ai_service import ai_service

router = APIRouter()

@router.post("/generate/{project_id}", response_model=GenerationResponse)
async def generate_document(
    project_id: UUID,
    gen_in: GenerationRequest,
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

    # Fetch ALL project files to give the AI full context
    pf_result = await db.execute(select(ProjectFile).where(ProjectFile.project_id == project_id))
    project_files_db = pf_result.scalars().all()
    project_files_context = [
        {"filename": f.filepath or f.filename, "content": f.content, "is_binary": f.is_binary}
        for f in project_files_db
    ]

    template_skeleton = ""
    if project.template_id:
        temp_res = await db.execute(select(Template).where(Template.id == project.template_id))
        temp_obj = temp_res.scalar_one_or_none()
        if temp_obj:
            template_skeleton = temp_obj.latex_skeleton or ""

    latex_content = ai_service.generate_latex_document(
        prompt=gen_in.prompt,
        template_skeleton=template_skeleton,
        document_type=gen_in.document_type,
        current_content=gen_in.current_content,
        instruction_type=gen_in.instruction_type,
        project_files=project_files_context,
        active_file_name=gen_in.active_file_name,
        project_name=project.name
    )

    return {"tex_content": latex_content}

@router.post("/auto-heal", response_model=GenerationResponse)
async def auto_heal(
    heal_in: AutoHealRequest,
    current_user: User = Depends(get_current_active_user)
):
    corrected_content = ai_service.auto_heal_compilation_error(
        file_name=heal_in.filename,
        file_content=heal_in.content,
        error_logs=heal_in.error_logs
    )
    return {"tex_content": corrected_content}

@router.post("/citations/search", response_model=List[CitationSearchResponse])
async def search_citations(
    search_in: CitationSearchRequest,
    current_user: User = Depends(get_current_active_user)
):
    results = await ai_service.search_academic_citations(search_in.query)
    return results

@router.post("/citations/append/{project_id}")
async def append_citation(
    project_id: UUID,
    citation: CitationSearchResponse,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify ownership
    proj_result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    if not proj_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    # Find or create a .bib file in the project
    bib_result = await db.execute(
        select(ProjectFile).where(ProjectFile.project_id == project_id, ProjectFile.file_type == "bib")
    )
    bib_file = bib_result.scalar_one_or_none()
    
    if not bib_file:
        # Create a default references.bib
        bib_file = ProjectFile(
            project_id=project_id,
            filename="references.bib",
            filepath="references.bib",
            content="",
            file_type="bib",
            is_binary=False
        )
        db.add(bib_file)
        await db.commit()
        await db.refresh(bib_file)

    # Append citation and save
    existing_content = bib_file.content or ""
    if citation.bibtex not in existing_content:
        # Add spacing
        if existing_content and not existing_content.endswith("\n\n"):
            existing_content += "\n\n"
        existing_content += citation.bibtex
        bib_file.content = existing_content
        await db.commit()
        await db.refresh(bib_file)

    return {
        "message": "Citation added successfully",
        "citation_key": citation.citation_key,
        "bib_file_id": str(bib_file.id)
    }
