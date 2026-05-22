import subprocess
import tempfile
import os
from pathlib import Path
from celery import Task
from app.celery_app import celery_app

class LatexCompilationTask(Task):
    """Base task for LaTeX compilation"""
    max_retries = 3
    default_retry_delay = 10

@celery_app.task(
    bind=True, 
    base=LatexCompilationTask,
    name="compile_latex_document"
)
def compile_latex_document(self, tex_content: str, generation_id: str):
    """
    Compile LaTeX content to PDF
    
    Args:
        tex_content: Raw LaTeX content
        generation_id: Generation ID for tracking
    
    Returns:
        dict with success status and file paths or errors
    """
    try:
        # Create temporary directory
        with tempfile.TemporaryDirectory() as tmpdir:
            tex_file = Path(tmpdir) / "document.tex"
            
            # Write .tex file
            tex_file.write_text(tex_content)
            
            # Run pdflatex twice (for references)
            for _ in range(2):
                result = subprocess.run(
                    ["pdflatex", "-interaction=nonstopmode", str(tex_file)],
                    cwd=tmpdir,
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if result.returncode != 0:
                    # Parse errors from log
                    log_file = Path(tmpdir) / "document.log"
                    if log_file.exists():
                        log_content = log_file.read_text()
                        errors = parse_latex_errors(log_content)
                        return {
                            "success": False,
                            "generation_id": generation_id,
                            "errors": errors,
                            "log": log_content[-1000:]  # Last 1000 chars
                        }
            
            # Read generated PDF
            pdf_file = Path(tmpdir) / "document.pdf"
            if pdf_file.exists():
                with open(pdf_file, "rb") as f:
                    pdf_content = f.read()
                
                return {
                    "success": True,
                    "generation_id": generation_id,
                    "pdf_size": len(pdf_content),
                    "pdf_content": pdf_content,  # In production, upload to S3
                }
            
            return {
                "success": False,
                "generation_id": generation_id,
                "errors": ["PDF was not generated"],
            }
            
    except subprocess.TimeoutExpired:
        raise self.retry(exc=Exception("Compilation timeout"))
    except Exception as e:
        raise self.retry(exc=e)

def parse_latex_errors(log_content: str):
    """Parse LaTeX log for errors"""
    errors = []
    for line in log_content.split("\n"):
        if line.startswith("!"):
            errors.append(line.strip())
    return errors[:10]  # Return first 10 errors