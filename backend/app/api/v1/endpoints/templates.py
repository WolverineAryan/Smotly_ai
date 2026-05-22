from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Any, Optional
import zipfile
import io
import os
import re

from app.db.base import get_db
from app.models.user import User
from app.models.template import Template
from app.core.dependencies import get_current_active_user

router = APIRouter()

# ... (keep existing seed templates and other endpoints) ...

@router.post("/upload-zip")
async def upload_template_zip(
    name: str = Form(...),
    description: str = Form(""),
    category: str = Form("Custom"),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Upload a ZIP file containing a complete LaTeX project.
    The system will:
    1. Extract the ZIP
    2. Find the main .tex file
    3. Store all files
    4. Use the main .tex as the template skeleton
    """
    
    if not file.filename.endswith('.zip'):
        raise HTTPException(status_code=400, detail="Please upload a ZIP file")
    
    try:
        # Read ZIP file
        zip_content = await file.read()
        zip_buffer = io.BytesIO(zip_content)
        
        main_tex_content = None
        main_tex_filename = None
        all_files = []
        file_structure = {}
        
        with zipfile.ZipFile(zip_buffer, 'r') as zf:
            # List all files
            file_list = zf.namelist()
            
            # Skip __MACOSX and hidden files
            tex_files = [f for f in file_list if f.endswith('.tex') and not f.startswith('__MACOSX') and not f.startswith('.')]
            
            if not tex_files:
                raise HTTPException(status_code=400, detail="No .tex file found in the ZIP")
            
            # Find the main .tex file (largest or contains \documentclass)
            for tex_file in tex_files:
                content = zf.read(tex_file).decode('utf-8', errors='ignore')
                
                # Check if this is the main file (contains \documentclass or \begin{document})
                if '\\documentclass' in content or '\\begin{document}' in content:
                    if main_tex_content is None or len(content) > len(main_tex_content):
                        main_tex_content = content
                        main_tex_filename = tex_file
            
            # If no clear main file, use the first one
            if main_tex_content is None and tex_files:
                main_tex_content = zf.read(tex_files[0]).decode('utf-8', errors='ignore')
                main_tex_filename = tex_files[0]
            
            if not main_tex_content:
                raise HTTPException(status_code=400, detail="Could not find valid LaTeX content")
            
            # Store file structure info
            file_structure = {
                "total_files": len(file_list),
                "tex_files": len(tex_files),
                "main_file": main_tex_filename,
                "has_images": any(f.endswith(('.png', '.jpg', '.jpeg', '.pdf', '.eps')) for f in file_list),
                "has_bibliography": any(f.endswith('.bib') for f in file_list),
            }
        
        # Check if template has ##CONTENT## placeholder
        # If not, try to intelligently insert it
        if '##CONTENT##' not in main_tex_content:
            # Try to insert ##CONTENT## after \begin{document}
            if '\\begin{document}' in main_tex_content:
                # Find the first section or content after begin document
                main_tex_content = re.sub(
                    r'(\\begin\{document\}.*?\n)',
                    r'\1##CONTENT##\n',
                    main_tex_content,
                    flags=re.DOTALL
                )
            else:
                # Add it at the end
                main_tex_content += '\n##CONTENT##\n'
        
        # Create template
        template = Template(
            name=name,
            description=description or f"Uploaded from {file.filename}",
            category=category,
            is_system=False,
            creator_id=current_user.id,
            latex_skeleton=main_tex_content,
            template_metadata={
                "original_filename": file.filename,
                "main_tex_file": main_tex_filename,
                "file_structure": file_structure,
                "upload_type": "zip"
            },
            is_active=True
        )
        db.add(template)
        await db.commit()
        await db.refresh(template)
        
        return {
            "id": str(template.id),
            "name": template.name,
            "description": template.description,
            "category": template.category,
            "is_system": template.is_system,
            "file_structure": file_structure,
            "message": "ZIP template uploaded successfully!"
        }
        
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid ZIP file")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing ZIP: {str(e)}")


@router.post("/upload")
async def upload_template_single(
    name: str = Form(...),
    description: str = Form(""),
    category: str = Form("Custom"),
    file: UploadFile = File(None),
    latex_skeleton: str = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Upload a single .tex file template"""
    
    content = None
    
    if file:
        try:
            file_content = await file.read()
            content = file_content.decode('utf-8', errors='ignore')
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Could not read file: {str(e)}")
    elif latex_skeleton:
        content = latex_skeleton
    
    if not content:
        raise HTTPException(status_code=400, detail="No template content provided")
    
    # Auto-insert ##CONTENT## if missing
    if '##CONTENT##' not in content:
        if '\\begin{document}' in content:
            content = re.sub(
                r'(\\begin\{document\}.*?\n)',
                r'\1##CONTENT##\n',
                content,
                flags=re.DOTALL
            )
        else:
            content += '\n##CONTENT##\n'
    
    template = Template(
        name=name,
        description=description,
        category=category,
        is_system=False,
        creator_id=current_user.id,
        latex_skeleton=content,
        template_metadata={"upload_type": "single_file"},
        is_active=True
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)
    
    return {
        "id": str(template.id),
        "name": template.name,
        "description": template.description,
        "category": template.category,
        "is_system": template.is_system,
        "message": "Template uploaded successfully"
    }


@router.post("/create")
async def create_template_paste(
    name: str,
    description: str = "",
    category: str = "Custom",
    latex_skeleton: str = "",
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Create template by pasting LaTeX code"""
    
    if not name:
        raise HTTPException(status_code=400, detail="Template name is required")
    if not latex_skeleton:
        raise HTTPException(status_code=400, detail="Template code is required")
    
    # Auto-insert ##CONTENT## if missing
    if '##CONTENT##' not in latex_skeleton:
        if '\\begin{document}' in latex_skeleton:
            latex_skeleton = re.sub(
                r'(\\begin\{document\}.*?\n)',
                r'\1##CONTENT##\n',
                latex_skeleton,
                flags=re.DOTALL
            )
        else:
            latex_skeleton += '\n##CONTENT##\n'
    
    template = Template(
        name=name,
        description=description,
        category=category,
        is_system=False,
        creator_id=current_user.id,
        latex_skeleton=latex_skeleton,
        template_metadata={"upload_type": "pasted"},
        is_active=True
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)
    
    return {
        "id": str(template.id),
        "name": template.name,
        "description": template.description,
        "category": template.category,
        "is_system": template.is_system,
        "message": "Template created successfully"
    }