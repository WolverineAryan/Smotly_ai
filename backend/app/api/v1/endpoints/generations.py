from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Any
import uuid
import io
import zipfile
from fastapi.responses import StreamingResponse
import io
import subprocess
import tempfile
import os
import re
import httpx

from app.db.base import get_db
from app.models.user import User
from app.models.project import Project
from app.models.template import Template
from app.models.resource import Resource
from app.models.generation import Generation
from app.core.dependencies import get_current_active_user
from app.services.ai_service import ai_service, compiler
from app.services.latex_to_html import latex_converter
from app.models.project_file import ProjectFile

router = APIRouter()

@router.post("/download-zip/{project_id}")
async def download_zip(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Download all project files as ZIP"""
    
    # Get all project files
    files_result = await db.execute(
        select(ProjectFile).where(ProjectFile.project_id == uuid.UUID(project_id))
    )
    files = files_result.scalars().all()
    
    if not files:
        raise HTTPException(status_code=404, detail="No files found")
    
    # Create ZIP in memory
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            # Use the filepath as the path in the ZIP
            zf.writestr(f.filepath or f.filename, f.content or '')
    
    zip_buffer.seek(0)
    
    # Get project name
    project_result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id))
    )
    project = project_result.scalar_one_or_none()
    project_name = project.name if project else 'project'
    safe_name = re.sub(r'[^a-zA-Z0-9]', '_', project_name)
    
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={
            "Content-Disposition": f"attachment; filename={safe_name}.zip",
            "Access-Control-Allow-Origin": "*",
        }
    )


@router.post("/download-pdf/{project_id}")
async def download_pdf(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Download as PDF using real LaTeX compiler"""
    
    # Get all project files
    files_result = await db.execute(
        select(ProjectFile).where(ProjectFile.project_id == uuid.UUID(project_id))
    )
    files = files_result.scalars().all()
    
    if not files:
        raise HTTPException(status_code=404, detail="No files found")
    
    # Build files data
    files_data = []
    main_tex_content = ""
    
    for f in files:
        files_data.append({
            "filename": f.filename,
            "filepath": f.filepath,
            "content": f.content or "",
            "file_type": f.file_type
        })
        if f.filepath == "main.tex" or f.filename == "main.tex":
            main_tex_content = f.content or ""
    
    if not main_tex_content:
        # Use first .tex file
        for f in files:
            if f.file_type == "tex":
                main_tex_content = f.content or ""
                break
    
    if not main_tex_content:
        raise HTTPException(status_code=400, detail="No LaTeX content found")
    
    try:
        # Try real LaTeX compilation
        pdf_content = latex_compiler.compile_to_pdf(main_tex_content, files_data)
        
        project_result = await db.execute(select(Project).where(Project.id == uuid.UUID(project_id)))
        project = project_result.scalar_one_or_none()
        safe_name = re.sub(r'[^a-zA-Z0-9]', '_', project.name if project else 'document')
        
        return StreamingResponse(
            io.BytesIO(pdf_content),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={safe_name}.pdf",
                "Access-Control-Allow-Origin": "*",
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF compilation failed: {str(e)}")


    
@router.post("/download-docx/{project_id}")
async def download_docx(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Download as DOCX"""
    
    # Get all project files
    files_result = await db.execute(
        select(ProjectFile).where(ProjectFile.project_id == uuid.UUID(project_id))
    )
    files = files_result.scalars().all()
    
    files_data = []
    main_tex_content = ""
    
    for f in files:
        files_data.append({
            "filename": f.filename,
            "filepath": f.filepath,
            "content": f.content or "",
            "file_type": f.file_type
        })
        if f.filepath == "main.tex" or f.filename == "main.tex":
            main_tex_content = f.content or ""
    
    if not main_tex_content:
        for f in files:
            if f.file_type == "tex":
                main_tex_content = f.content or ""
                break
    
    try:
        docx_content = latex_compiler.compile_to_docx(main_tex_content, files_data)
        
        project_result = await db.execute(select(Project).where(Project.id == uuid.UUID(project_id)))
        project = project_result.scalar_one_or_none()
        safe_name = re.sub(r'[^a-zA-Z0-9]', '_', project.name if project else 'document')
        
        return StreamingResponse(
            io.BytesIO(docx_content),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={
                "Content-Disposition": f"attachment; filename={safe_name}.docx",
                "Access-Control-Allow-Origin": "*",
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DOCX generation failed: {str(e)}")


@router.post("/compile-html/{project_id}")
async def compile_to_html(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Compile LaTeX to HTML using proper parser"""
    
    # Get all project files
    from app.models.project_file import ProjectFile
    files_result = await db.execute(
        select(ProjectFile).where(ProjectFile.project_id == uuid.UUID(project_id))
    )
    files = files_result.scalars().all()
    
    # Find main.tex
    main_file = None
    files_data = []
    for f in files:
        files_data.append({
            "filename": f.filename,
            "filepath": f.filepath,
            "content": f.content,
            "file_type": f.file_type
        })
        if f.filepath == "main.tex" or f.filename == "main.tex":
            main_file = f
    
    if not main_file:
        raise HTTPException(status_code=404, detail="main.tex not found")
    
    # Convert to HTML
    html_content = latex_converter.convert(main_file.content, files_data)
    
    return {"html": html_content}

@router.get("/project/{project_id}")
async def get_generations(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Get all generations for a project"""
    
    # Verify project exists and belongs to user
    result = await db.execute(
        select(Project).where(
            Project.id == uuid.UUID(project_id),
            Project.user_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get generations
    gen_result = await db.execute(
        select(Generation)
        .where(Generation.project_id == uuid.UUID(project_id))
        .order_by(Generation.created_at.desc())
    )
    generations = gen_result.scalars().all()
    
    return [{
        "id": str(g.id),
        "project_id": str(g.project_id),
        "template_id": str(g.template_id) if g.template_id else None,
        "prompt": g.prompt,
        "status": g.status,
        "tex_content": g.tex_content,
        "pdf_file_path": g.pdf_file_path,
        "error_message": g.error_message,
        "version": g.version or 1,
        "created_at": str(g.created_at) if g.created_at else None,
    } for g in generations]


@router.post("/generate/{project_id}")
async def generate_document(
    project_id: str,
    prompt: str = None,
    template_id: str = None,
    document_type: str = "research_paper",
    include_images: bool = False,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Generate a complete LaTeX document using AI"""
    
    # Verify project ownership
    result = await db.execute(
        select(Project).where(
            Project.id == uuid.UUID(project_id),
            Project.user_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Get template
    template = None
    effective_template_id = template_id or project.template_id
    
    if effective_template_id:
        t_result = await db.execute(
            select(Template).where(Template.id == uuid.UUID(str(effective_template_id)))
        )
        template = t_result.scalar_one_or_none()
    
    # Get resources
    res_result = await db.execute(
        select(Resource).where(Resource.project_id == uuid.UUID(project_id))
    )
    resources = res_result.scalars().all()
    
    # Build resources data list
    resources_data = [
        {"title": r.title, "content": r.content, "type": r.type}
        for r in resources
    ]
    
    # Use default template if none selected
    if template and template.latex_skeleton:
        template_skeleton = template.latex_skeleton
        template_name = template.name
    else:
        template_skeleton = DEFAULT_TEMPLATE
        template_name = "Default Academic"
    
    # Generate with AI
    try:
        if document_type == "section" or document_type == "manual":
            # For section generation (editor mode) - generate focused content
            latex_content = ai_service.generate_latex_document(
                prompt=prompt or "Generate content",
                template_skeleton="",
                resources=resources_data,
                project_name=project.name,
                author_name=current_user.full_name or current_user.email,
                document_type="section"
            )
        else:
            # Full document generation
            latex_content = ai_service.generate_latex_document(
                prompt=prompt or "Generate a comprehensive document",
                template_skeleton=template_skeleton,
                resources=resources_data,
                project_name=project.name,
                author_name=current_user.full_name or current_user.email,
                include_images=include_images,
                document_type=document_type
            )
    except Exception as e:
        # Create failed generation record
        generation = Generation(
            project_id=uuid.UUID(project_id),
            template_id=uuid.UUID(str(effective_template_id)) if effective_template_id else None,
            prompt=prompt,
            status="failed",
            error_message=str(e),
            version=1
        )
        db.add(generation)
        await db.commit()
        raise HTTPException(status_code=500, detail=f"AI Generation failed: {str(e)}")
    
    # Get version number
    count_result = await db.execute(
        select(Generation).where(Generation.project_id == uuid.UUID(project_id))
    )
    version = len(count_result.scalars().all()) + 1
    
    # Save generation
    generation = Generation(
        project_id=uuid.UUID(project_id),
        template_id=uuid.UUID(str(effective_template_id)) if effective_template_id else None,
        prompt=prompt,
        status="completed",
        tex_content=latex_content,
        version=version
    )
    db.add(generation)
    await db.commit()
    await db.refresh(generation)
    
    return {
        "id": str(generation.id),
        "project_id": str(generation.project_id),
        "template_id": str(generation.template_id) if generation.template_id else None,
        "template_name": template_name,
        "status": generation.status,
        "tex_content": generation.tex_content,
        "version": generation.version,
        "prompt": generation.prompt,
        "token_count": len(latex_content.split()) if latex_content else 0,
        "created_at": str(generation.created_at) if generation.created_at else None,
    }

@router.get("/preview-pdf/{generation_id}")
async def preview_pdf(
    generation_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Generate PDF preview from LaTeX using pdflatex"""
    
    result = await db.execute(
        select(Generation).where(Generation.id == uuid.UUID(generation_id))
    )
    generation = result.scalar_one_or_none()
    
    if not generation or not generation.tex_content:
        raise HTTPException(status_code=404, detail="Not found")
    
    # Try pdflatex first
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            tex_file = os.path.join(tmpdir, "document.tex")
            
            # Write .tex file
            with open(tex_file, 'w', encoding='utf-8') as f:
                f.write(generation.tex_content)
            
            # Run pdflatex twice for references
            for _ in range(2):
                result = subprocess.run(
                    ["pdflatex", "-interaction=nonstopmode", "-output-directory", tmpdir, tex_file],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    cwd=tmpdir
                )
            
            pdf_file = os.path.join(tmpdir, "document.pdf")
            if os.path.exists(pdf_file):
                with open(pdf_file, 'rb') as f:
                    pdf_content = f.read()
                
                return StreamingResponse(
                    io.BytesIO(pdf_content),
                    media_type="application/pdf",
                    headers={
                        "Content-Disposition": "inline; filename=preview.pdf",
                        "Access-Control-Allow-Origin": "*",
                    }
                )
            else:
                # If pdflatex fails, return the log
                log_file = os.path.join(tmpdir, "document.log")
                log_content = ""
                if os.path.exists(log_file):
                    with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                        log_content = f.read()[-2000:]  # Last 2000 chars
                
                raise Exception(f"pdflatex failed: {log_content}")
                
    except FileNotFoundError:
        # pdflatex not installed - fallback to ReportLab
        pass
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=500, detail="Compilation timed out")
    except Exception as e:
        # Fallback to ReportLab
        pass
    
    # Fallback: Generate PDF with ReportLab
    return generate_reportlab_pdf(generation)


def generate_reportlab_pdf(generation):
    """Fallback PDF generation using ReportLab"""
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
    from reportlab.lib.colors import HexColor
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=60, leftMargin=60, topMargin=60, bottomMargin=60)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_match = re.search(r'\\title\{([^}]*)\}', generation.tex_content)
    if title_match:
        title = title_match[1].replace('\\\\', '<br/>')
        story.append(Paragraph(title, ParagraphStyle('T', parent=styles['Title'], fontSize=22, alignment=TA_CENTER, spaceAfter=20, fontName='Helvetica-Bold')))
    
    # Author
    author_match = re.search(r'\\author\{([^}]*)\}', generation.tex_content)
    if author_match:
        story.append(Paragraph(author_match[1], ParagraphStyle('A', parent=styles['Normal'], fontSize=12, alignment=TA_CENTER, textColor='#666', spaceAfter=30)))
    
    # Body content
    body_match = re.search(r'\\begin\{document\}([\s\S]*?)\\end\{document\}', generation.tex_content)
    if body_match:
        content = body_match[1]
        
        # Abstract
        abs_match = re.search(r'\\begin\{abstract\}([\s\S]*?)\\end\{abstract\}', content)
        if abs_match:
            abs_text = clean_text(abs_match[1])
            story.append(Paragraph(f'<b>Abstract</b><br/><br/>{abs_text}', ParagraphStyle('Abs', parent=styles['Normal'], fontSize=10, alignment=TA_JUSTIFY, leftIndent=15, rightIndent=15, backColor='#f8fafc', borderPadding=10, borderLeftWidth=3, borderLeftColor='#3b82f6', spaceAfter=20)))
        
        # Sections
        sections = re.split(r'\\section\{([^}]*)\}', content)
        for i in range(1, len(sections), 2):
            if i + 1 < len(sections):
                story.append(Paragraph(f'{sections[i].strip()}', ParagraphStyle('H', parent=styles['Heading2'], fontSize=15, fontName='Helvetica-Bold', spaceBefore=20, spaceAfter=8)))
                body = clean_text(sections[i + 1])
                for para in body.split('\n\n'):
                    if para.strip():
                        story.append(Paragraph(para.strip(), ParagraphStyle('B', parent=styles['Normal'], fontSize=11, alignment=TA_JUSTIFY, leading=16, spaceAfter=10)))
    
    doc.build(story)
    buffer.seek(0)
    
    return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": "inline; filename=preview.pdf", "Access-Control-Allow-Origin": "*"})


def clean_text(text: str) -> str:
    """Clean LaTeX text for ReportLab"""
    text = re.sub(r'\\textbf\{([^}]*)\}', r'<b>\1</b>', text)
    text = re.sub(r'\\textit\{([^}]*)\}', r'<i>\1</i>', text)
    text = re.sub(r'\\cite\{([^}]*)\}', r'[\1]', text)
    text = re.sub(r'\\begin\{itemize\}', '', text)
    text = re.sub(r'\\end\{itemize\}', '', text)
    text = re.sub(r'\\begin\{enumerate\}', '', text)
    text = re.sub(r'\\end\{enumerate\}', '', text)
    text = re.sub(r'\\item\s', '• ', text)
    text = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', text)
    text = re.sub(r'\\[a-zA-Z]+', '', text)
    text = re.sub(r'\\maketitle', '', text)
    text = re.sub(r'\\tableofcontents', '', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


@router.get("/download/{generation_id}")
async def download_document(
    generation_id: str,
    format: str = "tex",
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Download generated document in various formats"""
    
    result = await db.execute(
        select(Generation).where(Generation.id == uuid.UUID(generation_id))
    )
    generation = result.scalar_one_or_none()
    
    if not generation:
        raise HTTPException(status_code=404, detail="Generation not found")
    
    if generation.status != "completed" or not generation.tex_content:
        raise HTTPException(status_code=400, detail="Document not ready")
    
    try:
        if format == "tex":
            content = generation.tex_content.encode('utf-8')
            return StreamingResponse(
                io.BytesIO(content),
                media_type="application/x-tex",
                headers={"Content-Disposition": "attachment; filename=document.tex"}
            )
            
        elif format == "zip":
            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("document.tex", generation.tex_content)
                try:
                    docx_content = compiler.latex_to_docx(generation.tex_content)
                    zf.writestr("document.docx", docx_content)
                except:
                    pass
            
            zip_buffer.seek(0)
            return StreamingResponse(
                zip_buffer,
                media_type="application/zip",
                headers={"Content-Disposition": "attachment; filename=document.zip"}
            )
            
        elif format == "docx":
            docx_content = compiler.latex_to_docx(generation.tex_content)
            return StreamingResponse(
                io.BytesIO(docx_content),
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": "attachment; filename=document.docx"}
            )
        
        else:
            content = generation.tex_content.encode('utf-8')
            return StreamingResponse(
                io.BytesIO(content),
                media_type="text/plain",
                headers={"Content-Disposition": f"attachment; filename=document.{format}"}
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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

@router.get("/compile-pdf/{generation_id}")
async def compile_real_pdf(
    generation_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Compile LaTeX to real PDF"""
    
    result = await db.execute(
        select(Generation).where(Generation.id == uuid.UUID(generation_id))
    )
    generation = result.scalar_one_or_none()
    
    if not generation or not generation.tex_content:
        raise HTTPException(status_code=404, detail="Not found")
    
    # Try multiple online compilers
    compilers = [
        {
            "url": "https://latexonline.cc/compile",
            "data": {"compiler": "pdflatex", "source": generation.tex_content}
        },
        {
            "url": "https://texlive2020.latexonline.cc/compile", 
            "data": {"compiler": "pdflatex", "source": generation.tex_content}
        }
    ]
    
    last_error = None
    
    for compiler in compilers:
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    compiler["url"],
                    json=compiler["data"]
                )
                
                if response.status_code == 200 and len(response.content) > 100:
                    # Check if it's actually a PDF
                    if response.content[:4] == b'%PDF':
                        return StreamingResponse(
                            io.BytesIO(response.content),
                            media_type="application/pdf",
                            headers={
                                "Content-Disposition": "inline; filename=document.pdf",
                                "Access-Control-Allow-Origin": "*",
                            }
                        )
                    else:
                        last_error = "Response was not a valid PDF"
                else:
                    last_error = f"Status {response.status_code}: {response.text[:200]}"
        except Exception as e:
            last_error = str(e)
            continue
    
    # If all online compilers fail, generate a proper PDF using ReportLab
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
        from reportlab.lib.colors import HexColor
        import re as regex
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=60, leftMargin=60, topMargin=60, bottomMargin=60)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title_match = regex.search(r'\\title\{([^}]*)\}', generation.tex_content)
        if title_match:
            story.append(Paragraph(title_match[1], ParagraphStyle('T', parent=styles['Title'], fontSize=22, alignment=TA_CENTER, spaceAfter=20, fontName='Helvetica-Bold')))
        
        # Author
        author_match = regex.search(r'\\author\{([^}]*)\}', generation.tex_content)
        if author_match:
            story.append(Paragraph(author_match[1], ParagraphStyle('A', parent=styles['Normal'], fontSize=12, alignment=TA_CENTER, textColor='#666', spaceAfter=30)))
        
        # Body
        body_match = regex.search(r'\\begin\{document\}([\s\S]*?)\\end\{document\}', generation.tex_content)
        if body_match:
            content = body_match[1]
            
            # Abstract
            abs_match = regex.search(r'\\begin\{abstract\}([\s\S]*?)\\end\{abstract\}', content)
            if abs_match:
                abs_text = clean_text(abs_match[1])
                story.append(Paragraph(f'<b>Abstract</b><br/><br/>{abs_text}', ParagraphStyle('Abs', parent=styles['Normal'], fontSize=10, alignment=TA_JUSTIFY, leftIndent=15, rightIndent=15, backColor='#f8fafc', borderPadding=10, borderLeftWidth=3, borderLeftColor='#3b82f6', spaceAfter=20)))
            
            # Sections
            sections = regex.split(r'\\section\{([^}]*)\}', content)
            for i in range(1, len(sections), 2):
                if i + 1 < len(sections):
                    story.append(Paragraph(sections[i].strip(), ParagraphStyle('H', parent=styles['Heading2'], fontSize=15, fontName='Helvetica-Bold', spaceBefore=20, spaceAfter=8)))
                    body = clean_text(sections[i + 1])
                    for para in body.split('\n\n'):
                        if para.strip():
                            story.append(Paragraph(para.strip(), ParagraphStyle('B', parent=styles['Normal'], fontSize=11, alignment=TA_JUSTIFY, leading=16, spaceAfter=10)))
        
        doc.build(story)
        buffer.seek(0)
        
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": "inline; filename=document.pdf",
                "Access-Control-Allow-Origin": "*",
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"All compilation methods failed. Last error: {last_error}")


def clean_text(text: str) -> str:
    """Clean LaTeX for ReportLab"""
    import re as regex
    text = regex.sub(r'\\textbf\{([^}]*)\}', r'<b>\1</b>', text)
    text = regex.sub(r'\\textit\{([^}]*)\}', r'<i>\1</i>', text)
    text = regex.sub(r'\\cite\{([^}]*)\}', r'[\1]', text)
    text = regex.sub(r'\\begin\{itemize\}', '', text)
    text = regex.sub(r'\\end\{itemize\}', '', text)
    text = regex.sub(r'\\begin\{enumerate\}', '', text)
    text = regex.sub(r'\\end\{enumerate\}', '', text)
    text = regex.sub(r'\\item\s', '• ', text)
    text = regex.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', text)
    text = regex.sub(r'\\[a-zA-Z]+', '', text)
    text = regex.sub(r'\\maketitle', '', text)
    text = regex.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

