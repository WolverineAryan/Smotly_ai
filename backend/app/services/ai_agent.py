import logging
from typing import List, Dict, Any
import json
from app.core.config import settings

logger = logging.getLogger(__name__)

class AIAgent:
    """Intelligent AI Agent for LaTeX project management"""
    
    def __init__(self):
        self.provider = settings.AI_PROVIDER
        self.conversation_history = []
        self.project_context = {}
        
        if self.provider == "groq":
            try:
                from groq import Groq
                self.client = Groq(api_key=settings.GROQ_API_KEY)
                self.model = settings.AI_MODEL
                logger.info(f"✅ AI Agent ready: {self.model}")
            except Exception as e:
                logger.error(f"Agent init failed: {str(e)}")
                self.client = None
        else:
            self.client = None
    
    def analyze_project(self, project_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the entire project and return insights"""
        
        analysis = {
            "main_file": None,
            "total_files": len(project_data.get("files", [])),
            "sections_found": [],
            "issues": [],
            "suggestions": [],
            "structure_quality": "good"
        }
        
        files = project_data.get("files", [])
        main_content = ""
        
        # Find main file
        for f in files:
            if f.get("filepath") == "main.tex" or f.get("filename") == "main.tex":
                main_content = f.get("content", "")
                analysis["main_file"] = f.get("filename")
                break
        
        if not main_content:
            analysis["issues"].append("No main.tex found")
            return analysis
        
        # Check for duplicate sections
        sections = []
        for line in main_content.split('\n'):
            if '\\section{' in line:
                section_name = line.split('\\section{')[1].split('}')[0] if '}' in line.split('\\section{')[1] else 'unknown'
                if section_name in sections:
                    analysis["issues"].append(f"Duplicate section: {section_name}")
                    analysis["suggestions"].append(f"Merge or remove duplicate '{section_name}' section")
                sections.append(section_name)
        
        analysis["sections_found"] = sections
        
        # Check for missing sections
        expected = ["Introduction", "Methodology", "Results", "Discussion", "Conclusion"]
        missing = [s for s in expected if s not in str(sections)]
        if missing:
            analysis["issues"].append(f"Missing sections: {', '.join(missing)}")
            analysis["suggestions"].append(f"Add: {', '.join(missing)}")
        
        # Check for duplicate \begin{document}
        begin_count = main_content.count('\\begin{document}')
        if begin_count > 1:
            analysis["issues"].append(f"Multiple \\begin{{document}} found ({begin_count} times)")
            analysis["structure_quality"] = "needs_fix"
        
        # Check for duplicate \end{document}
        end_count = main_content.count('\\end{document}')
        if end_count > 1:
            analysis["issues"].append(f"Multiple \\end{{document}} found ({end_count} times)")
            analysis["structure_quality"] = "needs_fix"
        
        # Check for missing files referenced in \input/\include
        input_pattern = r'\\(?:input|include)\{([^}]+)\}'
        import re
        referenced_files = re.findall(input_pattern, main_content)
        existing_files = [f.get("filename", "") for f in files]
        for ref in referenced_files:
            ref_name = ref if ref.endswith('.tex') else ref + '.tex'
            if ref_name not in existing_files:
                analysis["issues"].append(f"Missing referenced file: {ref_name}")
                analysis["suggestions"].append(f"Create {ref_name} or remove \\include{{{ref}}}")
        
        return analysis
    
    def generate_content(
        self,
        prompt: str,
        project_context: Dict[str, Any],
        current_file_content: str = "",
        instruction_type: str = "generate",
        conversation_history: List[Dict] = None
    ) -> str:
        """Generate professional content with full project awareness"""
        
        if not self.client:
            return self._fallback(prompt, current_file_content)
        
        # Build comprehensive system prompt
        analysis = self.analyze_project(project_context)
        
        system_prompt = f"""You are an EXPERT LaTeX document creator and project manager. You have FULL context of the project.

PROJECT ANALYSIS:
- Files: {analysis['total_files']} total
- Sections found: {', '.join(analysis['sections_found']) if analysis['sections_found'] else 'None'}
- Issues detected: {', '.join(analysis['issues']) if analysis['issues'] else 'None'}
- Structure quality: {analysis['structure_quality']}

CURRENT FILE CONTENT (for context):
{current_file_content[:3000]}

CONVERSATION HISTORY:
{self._format_history(conversation_history or [])}

USER REQUEST: {prompt}
INSTRUCTION TYPE: {instruction_type}

CRITICAL RULES:
1. NEVER duplicate \\documentclass, \\begin{{document}}, or preamble
2. ONLY output the content that needs to be added/changed
3. If adding a section, use proper \\section{{Title}} format
4. Maintain consistent academic tone and LaTeX style
5. Add proper citations using \\cite{{author2024}} format
6. Format code with proper spacing (one blank line between sections)
7. Fix any issues detected in the analysis
8. If creating a new file, specify the filename

OUTPUT: Only the LaTeX code to be inserted. No explanations."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a LaTeX expert. Output only valid LaTeX code."},
                    {"role": "user", "content": system_prompt}
                ],
                temperature=0.7,
                max_tokens=4096,
            )
            
            content = response.choices[0].message.content
            return self._clean_content(content)
            
        except Exception as e:
            logger.error(f"Agent generation failed: {str(e)}")
            return self._fallback(prompt, current_file_content)
    
    def _format_history(self, history: List[Dict]) -> str:
        """Format conversation history for context"""
        if not history:
            return "No previous conversation."
        return "\n".join([
            f"{'User' if h['role'] == 'user' else 'AI'}: {h['content'][:200]}"
            for h in history[-5:]  # Last 5 messages
        ])
    
    def _clean_content(self, content: str) -> str:
        """Clean AI-generated content"""
        content = content.strip()
        if content.startswith("```"): content = content.split("```")[1]
        if content.startswith("latex\n"): content = content[6:]
        
        # Remove any preamble
        content = content.replace("\\documentclass{article}", "")
        content = content.replace("\\begin{document}", "")
        content = content.replace("\\end{document}", "")
        
        return content.strip()
    
    def _fallback(self, prompt: str, current: str) -> str:
        """Fallback when AI unavailable"""
        return f"""
\\section{{Generated Content}}
% Prompt: {prompt[:100]}
% AI Agent unavailable. Please check API configuration.

\\subsection{{Key Points}}
\\begin{{itemize}}
    \\item Review the project structure and requirements
    \\item Add relevant content based on the prompt
    \\item Ensure proper LaTeX formatting
\\end{{itemize}}
"""


# Singleton
ai_agent = AIAgent()