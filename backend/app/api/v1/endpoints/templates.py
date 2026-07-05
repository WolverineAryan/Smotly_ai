from fastapi import APIRouter, Depends, HTTPException, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import List, Any
import uuid

from app.db.base import get_db
from app.models.user import User
from app.models.template import Template
from app.schemas import TemplateResponse, TemplateCreate
from app.core.dependencies import get_current_active_user

router = APIRouter()

# Default templates to seed when database initializes
SEED_TEMPLATES = [
    {
        "name": "Academic Article (IEEE)",
        "description": "Standard double-column IEEE Transactions template for conference and journal papers.",
        "category": "Academic",
        "is_system": True,
        "latex_skeleton": (
            "\\documentclass[conference]{IEEEtran}\n"
            "\\usepackage{cite}\n"
            "\\usepackage{amsmath,amssymb,amsfonts}\n"
            "\\usepackage{graphicx}\n\n"
            "\\begin{document}\n"
            "\\title{A Project-Aware LaTeX AI Assistant Platform}\n\n"
            "\\author{\\IEEEauthorblockN{First Author}\n"
            "\\IEEEauthorblockA{\\textit{Department of Computer Science}\\\\ \n"
            "\\textit{Smotly University}\\\\ \n"
            "City, Country\\\\ \n"
            "email@smotly.ai}\n"
            "}\n\n"
            "\\maketitle\n\n"
            "\\begin{abstract}\n"
            "This document presents the implementation of Smotly.ai, a specialized web-based IDE designed to elevate document authoring via LLMs.\n"
            "\\end{abstract}\n\n"
            "\\begin{IEEEkeywords}\n"
            "LaTeX, Artificial Intelligence, Web IDE, Compiler\n"
            "\\end{IEEEkeywords}\n\n"
            "\\section{Introduction}\n"
            "Welcome to the IEEE template. Write your introductory sections here.\n\n"
            "\\section{Literature Review}\n"
            "Cite real papers using the smart Academic Citation Engine \\cite{smotly2024}.\n\n"
            "\\bibliographystyle{IEEEtran}\n"
            "\\bibliography{references}\n"
            "\\end{document}"
        ),
        "template_metadata": {
            "files": [
                {
                    "filename": "references.bib",
                    "filepath": "references.bib",
                    "content": "@article{smotly2024,\n  title={A Project-Aware LaTeX AI Assistant Platform},\n  author={Thormise, Pranav},\n  journal={Journal of AI Systems},\n  year={2024}\n}\n",
                    "file_type": "bib",
                    "is_binary": False
                }
            ]
        }
    },
    {
        "name": "Professional Resume",
        "description": "Clean, minimalist single-page resume template for software developers and researchers.",
        "category": "Resume",
        "is_system": True,
        "latex_skeleton": (
            "\\documentclass[letterpaper,11pt]{article}\n"
            "\\usepackage{latexsym}\n"
            "\\usepackage[empty]{fullpage}\n"
            "\\usepackage{titlesec}\n"
            "\\usepackage{marvosym}\n"
            "\\usepackage[usenames,dvipsnames]{color}\n"
            "\\usepackage{verbatim}\n"
            "\\usepackage{enumitem}\n"
            "\\usepackage[hidelinks]{hyperref}\n"
            "\\usepackage{fancyhdr}\n"
            "\\usepackage[english]{babel}\n"
            "\\usepackage{tabularx}\n\n"
            "\\pagestyle{fancy}\n"
            "\\fancyhf{}\n"
            "\\fancyfoot{}\n"
            "\\renewcommand{\\headrulewidth}{0pt}\n"
            "\\renewcommand{\\footrulewidth}{0pt}\n\n"
            "\\addtolength{\\oddsidemargin}{-0.5in}\n"
            "\\addtolength{\\evensidemargin}{-0.5in}\n"
            "\\addtolength{\\textwidth}{1.0in}\n"
            "\\addtolength{\\topmargin}{-.5in}\n"
            "\\addtolength{\\textheight}{1.0in}\n\n"
            "\\urlstyle{same}\n\n"
            "\\titleformat{\\section}{\n"
            "  \\vspace{-4pt}\\scshape\\raggedright\\large\n"
            "}{}{0em}{}[\\color{black}\\titlerule \\vspace{-5pt}]\n\n"
            "\\begin{document}\n\n"
            "\\begin{center}\n"
            "    \\textbf{\\Huge \\scshape Pranav Thormise} \\\\\n"
            "    \\small C-level Developer $|$ \\href{mailto:email@smotly.ai}{email@smotly.ai} $|$ \\href{https://linkedin.com}{linkedin.com/in/username}\n"
            "\\end{center}\n\n"
            "\\section{Experience}\n"
            "\\begin{itemize}[leftmargin=0.15in, label={}]\n"
            "    \\item\n"
            "    \\begin{tabularx}{\\textwidth}{l@{\\extracolsep{\\fill}}r}\n"
            "      \\textbf{Lead Engineer} -- Smotly.ai & Mumbai, India \\\\\n"
            "      \\textit{Jan 2024 -- Present} & \\\\\n"
            "    \\end{tabularx}\n"
            "    \\begin{itemize}\n"
            "        \\item Led development of real-time LaTeX AI IDE leveraging FastAPI and Next.js.\n"
            "        \\item Rebuilt backend to use Groq LPU API leading to 10x faster AI response times.\n"
            "    \\end{itemize}\n"
            "\\end{itemize}\n\n"
            "\\section{Skills}\n"
            "\\begin{itemize}[leftmargin=0.15in, label={}]\n"
            "    \\item \\textbf{Languages}: Python, TypeScript, SQL, LaTeX\n"
            "    \\item \\textbf{Frameworks}: FastAPI, Next.js, React, TailwindCSS\n"
            "\\end{itemize}\n\n"
            "\\end{document}"
        ),
        "template_metadata": {"files": []}
    }
]

@router.get("/", response_model=List[TemplateResponse])
async def list_templates(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Template).where(
            (Template.is_system == True) | (Template.creator_id == current_user.id)
        ).order_by(Template.is_system.desc())
    )
    return result.scalars().all()

@router.post("/", response_model=TemplateResponse)
async def create_template(
    template_in: TemplateCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    template = Template(
        name=template_in.name,
        description=template_in.description,
        is_system=False,
        creator_id=current_user.id,
        latex_skeleton=template_in.latex_skeleton,
        template_metadata=template_in.template_metadata or {"files": []},
        category=template_in.category or "Custom",
        is_active=True
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)
    return template

@router.post("/seed")
async def seed_templates(db: AsyncSession = Depends(get_db)):
    """Seed default system templates"""
    # Delete old system templates first to allow updating system templates
    await db.execute(delete(Template).where(Template.is_system == True))
    await db.commit()

    count = 0
    for t in SEED_TEMPLATES:
        db_template = Template(
            name=t["name"],
            description=t["description"],
            is_system=True,
            latex_skeleton=t["latex_skeleton"],
            template_metadata=t["template_metadata"],
            category=t["category"],
            is_active=True
        )
        db.add(db_template)
        count += 1
    await db.commit()
    return {"message": f"Seeded {count} system templates successfully."}
