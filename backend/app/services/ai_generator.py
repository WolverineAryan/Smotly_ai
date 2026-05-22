from celery import Task
from typing import List, Dict, Any
from app.celery_app import celery_app
from app.core.config import settings

class AIGenerationTask(Task):
    """Base task for AI generation"""
    max_retries = 2
    default_retry_delay = 5

@celery_app.task(
    bind=True,
    base=AIGenerationTask,
    name="generate_latex_content"
)
def generate_latex_content(
    self,
    project_id: str,
    resources: List[Dict[str, Any]],
    prompt: str,
    template_skeleton: str
):
    """
    Generate LaTeX content using AI
    
    Args:
        project_id: Project ID
        resources: List of resources with content
        prompt: User's generation prompt
        template_skeleton: LaTeX template skeleton
    
    Returns:
        Generated LaTeX content
    """
    try:
        # In production, this would call OpenAI/Anthropic API
        # For now, return a template response
        
        # Build context from resources
        context = "\n\n".join([
            f"### {r.get('title', 'Resource')}\n{r.get('content', '')}"[:1000]
            for r in resources
        ])
        
        # Mock AI generation (replace with actual API call)
        latex_content = build_latex_document(template_skeleton, context, prompt)
        
        return {
            "success": True,
            "project_id": project_id,
            "latex_content": latex_content,
            "token_count": len(latex_content.split()),
        }
        
    except Exception as e:
        raise self.retry(exc=e)

def build_latex_document(skeleton: str, context: str, prompt: str) -> str:
    """Build LaTeX document from template and context"""
    
    # Replace placeholders in template
    latex = skeleton.replace("##TITLE##", prompt[:100] if prompt else "Generated Document")
    latex = latex.replace("##CONTENT##", f"% Context:\n% {context[:500]}\n\n% Generated content would go here")
    
    return latex