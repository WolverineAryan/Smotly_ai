from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Any
import uuid
import io
import zipfile
import re

from app.db.base import get_db
from app.models.user import User
from app.models.project import Project
from app.models.template import Template
from app.models.resource import Resource
from app.models.generation import Generation
from app.models.project_file import ProjectFile
from app.core.dependencies import get_current_active_user
from app.services.latex_compiler import latex_compiler
from app.services.ai_service import ai_service

router = APIRouter()

DEFAULT_TEMPLATE = r"""\documentclass[12pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{hyperref}
\usepackage{geometry}
\geometry{margin=1in}
\title{##TITLE##}
\author{##AUTHOR##}
\date{\today}
\begin{document}
\maketitle
\begin{abstract}
##ABSTRACT##
\end{abstract}
##CONTENT##
\end{document}"""


@router.get("/project/{project_id}")
async def get_generations(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    gen_result = await db.execute(
        select(Generation).where(Generation.project_id == uuid.UUID(project_id)).order_by(Generation.created_at.desc())
    )
    generations = gen_result.scalars().all()
    return [{
        "id": str(g.id), "project_id": str(g.project_id),
        "prompt": g.prompt, "status": g.status,
        "tex_content": g.tex_content, "version": g.version or 1,
        "created_at": str(g.created_at) if g.created_at else None
    } for g in generations]


@router.post("/generate/{project_id}")
async def generate_document(
    project_id: str,
    prompt: str = None,
    template_id: str = None,
    document_type: str = "section",
    instruction_type: str = "generate",
    current_content: str = "",
    include_images: bool = False,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Generate or modify LaTeX content with AI"""
    
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id), Project.user_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get resources
    res_result = await db.execute(select(Resource).where(Resource.project_id == uuid.UUID(project_id)))
    resources = res_result.scalars().all()
    resources_data = [{"title": r.title, "content": r.content, "type": r.type} for r in resources]
    
    # Get template
    template_skeleton = ""
    template_name = "Default"
    effective_template_id = template_id or project.template_id
    if effective_template_id:
        t_result = await db.execute(select(Template).where(Template.id == uuid.UUID(str(effective_template_id))))
        template = t_result.scalar_one_or_none()
        if template:
            template_skeleton = template.latex_skeleton or ""
            template_name = template.name
    
    try:
        latex_content = ai_service.generate_latex_document(
            prompt=prompt or "Generate content",
            template_skeleton=template_skeleton,
            resources=resources_data,
            project_name=project.name,
            author_name=current_user.full_name or current_user.email,
            document_type=document_type,
            current_content=current_content,
            instruction_type=instruction_type,
            include_images=include_images
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Generation failed: {str(e)}")
    
    generation = Generation(
        project_id=uuid.UUID(project_id),
        prompt=prompt, status="completed",
        tex_content=latex_content, version=1
    )
    db.add(generation)
    await db.commit()
    
    return {
        "id": str(generation.id),
        "tex_content": latex_content,
        "instruction_type": instruction_type,
        "status": "completed"
    }


@router.post("/download-zip/{project_id}")
async def download_zip(project_id: str, db: AsyncSession = Depends(get_db)) -> Any:
    files = (await db.execute(select(ProjectFile).where(ProjectFile.project_id == uuid.UUID(project_id)))).scalars().all()
    if not files:
        raise HTTPException(status_code=404, detail="No files found")

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            if f.content:
                zf.writestr(f.filepath or f.filename, f.content)
    zip_buffer.seek(0)

    project = (await db.execute(select(Project).where(Project.id == uuid.UUID(project_id)))).scalar_one_or_none()
    safe_name = re.sub(r'[^a-zA-Z0-9]', '_', project.name if project else 'project')
    return StreamingResponse(zip_buffer, media_type="application/zip", headers={
        "Content-Disposition": f"attachment; filename={safe_name}.zip"
    })


@router.post("/download-pdf/{project_id}")
async def download_pdf(project_id: str, db: AsyncSession = Depends(get_db)) -> Any:
    """Download compiled PDF"""
    
    result = await db.execute(select(ProjectFile).where(ProjectFile.project_id == uuid.UUID(project_id)))
    files = result.scalars().all()
    
    if not files:
        raise HTTPException(status_code=404, detail="No files found")
    
    files_data = []
    main_content = ""
    
    for f in files:
        files_data.append({
            "filename": f.filename,
            "filepath": f.filepath or f.filename,
            "content": f.content or "",
            "file_type": f.file_type
        })
        if f.content and '\\documentclass' in f.content:
            main_content = f.content
    
    if not main_content:
        for f in files:
            if f.content and f.file_type in ('tex', None):
                main_content = f.content
                break
    
    if not main_content:
        raise HTTPException(status_code=400, detail="No LaTeX content found")
    
    try:
        pdf_content = latex_compiler.compile_to_pdf(main_content, files_data)
        
        project = (await db.execute(select(Project).where(Project.id == uuid.UUID(project_id)))).scalar_one_or_none()
        safe_name = re.sub(r'[^a-zA-Z0-9]', '_', project.name if project else 'document')
        
        return StreamingResponse(io.BytesIO(pdf_content), media_type="application/pdf", headers={
            "Content-Disposition": f"attachment; filename={safe_name}.pdf"
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/download-docx/{project_id}")
async def download_docx(project_id: str, db: AsyncSession = Depends(get_db)) -> Any:
    files_result = await db.execute(select(ProjectFile).where(ProjectFile.project_id == uuid.UUID(project_id)))
    files = files_result.scalars().all()
    
    main_content = ""
    for f in files:
        if (f.filepath == "main.tex" or f.filename == "main.tex") and f.content:
            main_content = f.content
            break
    if not main_content:
        for f in files:
            if f.file_type == "tex" and f.content:
                main_content = f.content
                break
    
    if not main_content:
        raise HTTPException(status_code=400, detail="No .tex content found")
    
    try:
        from docx import Document
        
        doc = Document()
        body_match = re.search(r'\\begin\{document\}(.*?)\\end\{document\}', main_content, re.DOTALL)
        if body_match:
            for para in body_match[1].split('\n\n'):
                clean = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', para.strip())
                clean = re.sub(r'\\[a-zA-Z]+', '', clean)
                if clean.strip():
                    doc.add_paragraph(clean.strip())
        
        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        
        project = (await db.execute(select(Project).where(Project.id == uuid.UUID(project_id)))).scalar_one_or_none()
        safe_name = re.sub(r'[^a-zA-Z0-9]', '_', project.name if project else 'document')
        return StreamingResponse(buffer, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={
            "Content-Disposition": f"attachment; filename={safe_name}.docx"
        })
    except ImportError:
        raise HTTPException(status_code=500, detail="python-docx not installed. Run: pip install python-docx")


@router.get("/download/{generation_id}")
async def download_document(generation_id: str, format: str = "tex", db: AsyncSession = Depends(get_db)) -> Any:
    result = await db.execute(select(Generation).where(Generation.id == uuid.UUID(generation_id)))
    gen = result.scalar_one_or_none()
    if not gen or not gen.tex_content:
        raise HTTPException(status_code=404, detail="Not found")
    
    if format == "tex":
        return StreamingResponse(io.BytesIO(gen.tex_content.encode('utf-8')), media_type="application/x-tex", headers={
            "Content-Disposition": "attachment; filename=document.tex"
        })
    elif format == "zip":
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("document.tex", gen.tex_content)
        zip_buffer.seek(0)
        return StreamingResponse(zip_buffer, media_type="application/zip", headers={
            "Content-Disposition": "attachment; filename=document.zip"
        })
    else:
        return StreamingResponse(io.BytesIO(gen.tex_content.encode('utf-8')), media_type="text/plain", headers={
            "Content-Disposition": f"attachment; filename=document.{format}"
        })