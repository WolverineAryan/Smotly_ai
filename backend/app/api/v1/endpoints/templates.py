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
@router.get("/")
async def list_templates(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Get all templates (system + user's custom)"""
    result = await db.execute(
        select(Template).where(
            (Template.is_system == True) | (Template.creator_id == current_user.id)
        ).order_by(Template.is_system.desc(), Template.created_at.desc())
    )
    templates = result.scalars().all()
    return [{
        "id": str(t.id), 
        "name": t.name, 
        "description": t.description,
        "category": t.category, 
        "is_system": t.is_system,
        "creator_id": str(t.creator_id) if t.creator_id else None,
        "is_active": t.is_active,
        "created_at": str(t.created_at) if t.created_at else None,
    } for t in templates]

@router.post("/upload-zip")
async def upload_template_zip(
    name: str = Form(...),
    description: str = Form(""),
    category: str = Form("Custom"),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Upload ZIP with full folder structure preserved"""
    
    if not file.filename.endswith('.zip'):
        raise HTTPException(status_code=400, detail="Please upload a ZIP file")
    
    try:
        zip_content = await file.read()
        zip_buffer = io.BytesIO(zip_content)
        
        file_structure = {}  # Store all files
        main_tex_content = None
        main_tex_filename = None
        
        with zipfile.ZipFile(zip_buffer, 'r') as zf:
            all_files = []
            
            for file_path in zf.namelist():
                # Skip macOS metadata and hidden files
                if file_path.startswith('__MACOSX') or file_path.startswith('._') or file_path.startswith('.'):
                    continue
                
                # Skip directories
                if file_path.endswith('/'):
                    continue
                
                try:
                    content = zf.read(file_path).decode('utf-8', errors='ignore')
                    
                    file_info = {
                        "filename": os.path.basename(file_path),
                        "filepath": file_path,
                        "content": content,
                        "file_type": get_file_type(file_path),
                    }
                    
                    all_files.append(file_info)
                    
                    # Check if this is the main tex file
                    if file_path.endswith('.tex') and ('\\documentclass' in content or '\\begin{document}' in content):
                        if main_tex_content is None or len(content) > len(main_tex_content or ""):
                            main_tex_content = content
                            main_tex_filename = file_path
                    
                except Exception as e:
                    logger.warning(f"Could not read file {file_path}: {str(e)}")
            
            # If no main tex found, use the first .tex file
            if not main_tex_content:
                tex_files = [f for f in all_files if f['filepath'].endswith('.tex')]
                if tex_files:
                    main_tex_content = tex_files[0]['content']
                    main_tex_filename = tex_files[0]['filepath']
            
            if not main_tex_content:
                raise HTTPException(status_code=400, detail="No valid .tex file found in ZIP")
            
            # Build file tree
            file_structure = {
                "main_tex_file": main_tex_filename,
                "total_files": len(all_files),
                "files": all_files,
                "folder_tree": build_folder_tree(all_files),
            }
        
        # Auto-insert ##CONTENT## placeholder if missing
        if '##CONTENT##' not in main_tex_content:
            if '\\begin{document}' in main_tex_content:
                main_tex_content = re.sub(
                    r'(\\begin\{document\}.*?\n)',
                    r'\1##CONTENT##\n',
                    main_tex_content,
                    flags=re.DOTALL
                )
            else:
                main_tex_content += '\n##CONTENT##\n'
        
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
                "upload_type": "zip",
                "all_files": all_files,  # Store ALL files for later reconstruction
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
            "file_structure": {
                "total_files": len(all_files),
                "main_file": main_tex_filename,
                "files": [f['filepath'] for f in all_files],
            },
            "message": f"Template uploaded with {len(all_files)} files!"
        }
        
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid ZIP file")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing ZIP: {str(e)}")


def get_file_type(filepath: str) -> str:
    """Determine file type from extension"""
    ext = filepath.lower().split('.')[-1] if '.' in filepath else ''
    type_map = {
        'tex': 'tex', 'bib': 'bib', 'cls': 'cls', 'sty': 'sty',
        'bst': 'bst', 'pdf': 'pdf', 'png': 'img', 'jpg': 'img',
        'jpeg': 'img', 'eps': 'img', 'svg': 'img', 'txt': 'txt',
        'csv': 'data', 'json': 'data',
    }
    return type_map.get(ext, 'other')


def build_folder_tree(files: list) -> dict:
    """Build a folder tree structure from flat file list"""
    tree = {}
    for f in files:
        parts = f['filepath'].split('/')
        current = tree
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        current[parts[-1]] = f['filename']
    return tree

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
@router.get("/system")
async def get_system_templates(db: AsyncSession = Depends(get_db)) -> Any:
    """Get only system templates - public endpoint"""
    result = await db.execute(
        select(Template).where(Template.is_system == True).order_by(Template.name)
    )
    templates = result.scalars().all()
    return [{
        "id": str(t.id), 
        "name": t.name, 
        "description": t.description,
        "category": t.category, 
        "is_system": t.is_system,
    } for t in templates]

@router.post("/seed")
async def seed_templates(db: AsyncSession = Depends(get_db)) -> Any:
    """Seed default system templates"""
    count = 0
    for t in SEED_TEMPLATES:
        result = await db.execute(select(Template).where(Template.name == t["name"], Template.is_system == True))
        if not result.scalar_one_or_none():
            db.add(Template(**t))
            count += 1
    await db.commit()
    return {"message": f"Seeded {count} new templates"}