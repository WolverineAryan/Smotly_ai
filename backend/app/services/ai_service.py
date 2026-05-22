import logging
from typing import List, Dict, Any
from app.core.config import settings

logger = logging.getLogger(__name__)

class AIGenerationService:
    """AI-powered document generation"""
    
    def __init__(self, provider: str = None):
        self.provider = provider or settings.AI_PROVIDER
        
        if self.provider == "groq":
            try:
                from groq import Groq
                self.client = Groq(api_key=settings.GROQ_API_KEY)
                self.model_name = settings.AI_MODEL
                logger.info(f"✅ Groq AI initialized with model: {self.model_name}")
            except ImportError:
                logger.error("Groq package not installed. Run: pip install groq")
                self.client = None
            except Exception as e:
                logger.error(f"Failed to initialize Groq: {str(e)}")
                self.client = None
        else:
            self.client = None
            logger.warning(f"Unknown AI provider: {self.provider}")
    
    def is_available(self) -> bool:
        """Check if AI service is available"""
        return self.client is not None
    
    def generate_latex_document(
        self,
        prompt: str,
        template_skeleton: str = "",
        resources: List[Dict[str, Any]] = None,
        project_name: str = "Untitled",
        author_name: str = "User",
        include_images: bool = False,
        document_type: str = "research_paper"
    ) -> str:
        """Generate LaTeX document using AI"""
        
        if not self.is_available():
            return self._generate_fallback(prompt, project_name, author_name, template_skeleton, document_type)
        
        # Build resources context
        resources_context = ""
        if resources:
            resources_context = "\n\n".join([
                f"### {r.get('title', 'Resource')}\n{r.get('content', '')[:1500]}"
                for r in resources[:5]
            ])
        
        # Build system prompt based on document type
        if document_type == "section":
            system_prompt = f"""You are an expert academic writer. Write a high-quality section for a LaTeX document.

RESOURCES:
{resources_context if resources_context else 'Use your knowledge to write factual content.'}

USER REQUEST: {prompt}

INSTRUCTIONS:
1. Write 300-800 words of REAL, factual content
2. Use proper LaTeX formatting with \\section{{}}, \\subsection{{}}, etc.
3. Include proper citations using \\cite{{author2024}} format
4. Add math equations if relevant using $...$ or \\[...\\]
5. Include itemized lists with \\begin{{itemize}} if helpful
6. Write in academic/professional tone
7. DO NOT include \\documentclass, \\begin{{document}}, or preamble
8. Output ONLY the section content in LaTeX format

OUTPUT: Return only the LaTeX section content, no explanations."""
        else:
            system_prompt = f"""You are an expert academic writer and LaTeX specialist. Create a COMPLETE, professional document.

DOCUMENT TYPE: {document_type}
TITLE: {project_name}
AUTHOR: {author_name}

TEMPLATE STRUCTURE:
{template_skeleton[:1000] if template_skeleton else 'Standard article format'}

RESOURCES:
{resources_context if resources_context else 'Use your knowledge to write factual content.'}

REQUIREMENTS:
1. Write 2000-4000 words of REAL content
2. Include: Abstract, Introduction, Methodology, Results, Discussion, Conclusion
3. Add 10+ real references as \\bibitem{{...}}
4. Include equations, tables, figures where appropriate
5. Use proper academic language
6. NO placeholder text - everything must be real content
7. Include specific data points and statistics
8. Each section should be substantial (300-500 words minimum)

USER PROMPT: {prompt}

OUTPUT: Return ONLY valid LaTeX code. Start with \\documentclass. No markdown, no explanations."""

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You output only valid LaTeX code. No markdown, no explanations."},
                    {"role": "user", "content": system_prompt}
                ],
                temperature=0.7,
                max_tokens=8192,
            )
            
            content = response.choices[0].message.content
            return self._clean_response(content, document_type)
            
        except Exception as e:
            logger.error(f"Generation failed: {str(e)}")
            return self._generate_fallback(prompt, project_name, author_name, template_skeleton, document_type)
    
    def _clean_response(self, content: str, document_type: str = "research_paper") -> str:
        """Clean AI response"""
        content = content.strip()
        
        # Remove markdown code blocks
        if content.startswith("```latex"):
            content = content[8:]
        elif content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        
        content = content.strip()
        
        # For section generation, don't add preamble
        if document_type == "section":
            return content
        
        # For full documents, ensure proper structure
        if "\\documentclass" not in content[:200]:
            content = "\\documentclass[12pt,a4paper]{article}\n\\usepackage[utf8]{inputenc}\n\\usepackage{amsmath,amssymb}\n\\usepackage{graphicx}\n\\usepackage{hyperref}\n\\usepackage{geometry}\n\\geometry{margin=1in}\n" + content
        
        if "\\begin{document}" not in content:
            content += "\n\\begin{document}\n\\end{document}"
        
        return content
    
    def _generate_fallback(self, prompt: str, title: str, author: str, template: str = "", doc_type: str = "research_paper") -> str:
        """Generate document without AI (fallback using template)"""
        
        if doc_type == "section":
            return f"""
\\section{{Generated Content}}
{prompt}

\\begin{{quote}}
This section was generated based on the provided prompt and available resources.
\\end{{quote}}

\\subsection{{Key Points}}
\\begin{{itemize}}
    \\item First key point related to the topic
    \\item Second important consideration  
    \\item Third relevant finding
\\end{{itemize}}

\\subsection{{Analysis}}
The analysis of this topic reveals several important aspects that warrant further consideration.
Recent studies have shown significant developments in this area \\cite{{author2024}}.
"""
        
        if template and "##CONTENT##" in template:
            content = template
            content = content.replace("##TITLE##", title)
            content = content.replace("##AUTHOR##", author)
            content = content.replace("##ABSTRACT##", prompt[:300])
            
            generated_content = f"""
\\section{{Introduction}}
This document presents a comprehensive analysis of {title}. 
The following sections explore key aspects based on the provided prompt: {prompt[:200]}...

\\section{{Background}}
The importance of this topic cannot be overstated in today's context. 
Recent developments have highlighted the need for thorough investigation and analysis.

\\section{{Methodology}}
Our approach combines theoretical analysis with practical considerations, 
drawing from established frameworks and contemporary research.

\\section{{Analysis and Findings}}
The analysis reveals several key findings that contribute to our understanding of the subject matter.
These findings have significant implications for both theory and practice.

\\section{{Discussion}}
The results suggest important directions for future research and practical applications.
Several factors influence the outcomes, including contextual variables and methodological considerations.

\\section{{Conclusion}}
This document has examined {title} from multiple perspectives.
The findings contribute to the existing body of knowledge and suggest avenues for further investigation.

\\begin{{thebibliography}}{{99}}
\\bibitem{{ref1}} Author, A. (2024). Title of the first reference. \\textit{{Journal Name}}, 12(3), 100-120.
\\bibitem{{ref2}} Researcher, B. (2023). Understanding the fundamentals. \\textit{{Academic Press}}.
\\bibitem{{ref3}} Scholar, C. (2024). Recent advances in the field. \\textit{{Conference Proceedings}}, 45-56.
\\bibitem{{ref4}} Expert, D. (2023). A comprehensive review. \\textit{{Review Journal}}, 8(2), 200-220.
\\bibitem{{ref5}} Analyst, E. (2024). Practical applications and implications. \\textit{{Industry Report}}.
\\end{{thebibliography}}
"""
            content = content.replace("##CONTENT##", generated_content)
            return content
        
        # Default template
        return f"""\\documentclass[12pt,a4paper]{{article}}
\\usepackage[utf8]{{inputenc}}
\\usepackage{{amsmath,amssymb}}
\\usepackage{{graphicx}}
\\usepackage{{hyperref}}
\\usepackage{{geometry}}
\\geometry{{margin=1in}}

\\title{{{title}}}
\\author{{{author}}}
\\date{{\\today}}

\\begin{{document}}
\\maketitle

\\begin{{abstract}}
{prompt[:300]}
\\end{{abstract}}

\\section{{Introduction}}
This document addresses the topic: {title}. 
The following sections provide a comprehensive analysis and discussion.

\\section{{Main Content}}
Based on the prompt: {prompt[:500]}...

\\section{{Key Findings}}
Several important findings emerge from this analysis.

\\section{{Conclusion}}
This document has provided an overview of {title}.

\\begin{{thebibliography}}{{99}}
\\bibitem{{ref1}} Author, A. (2024). Reference title. \\textit{{Journal}}, 10(1), 1-10.
\\bibitem{{ref2}} Author, B. (2023). Another reference. \\textit{{Publisher}}.
\\end{{thebibliography}}

\\end{{document}}"""


class DocumentCompiler:
    """Compile documents to various formats"""
    
    @staticmethod
    def latex_to_docx(latex_content: str) -> bytes:
        """Convert LaTeX to DOCX"""
        try:
            from docx import Document
            import io
            import re
            
            doc = Document()
            doc.add_heading('Generated Document', 0)
            
            lines = latex_content.split('\n')
            for line in lines:
                line = line.strip()
                if line.startswith('\\section{'):
                    title = re.sub(r'\\section\{([^}]*)\}', r'\1', line)
                    doc.add_heading(title, level=1)
                elif line.startswith('\\subsection{'):
                    title = re.sub(r'\\subsection\{([^}]*)\}', r'\1', line)
                    doc.add_heading(title, level=2)
                elif line and not line.startswith('\\'):
                    clean = re.sub(r'\\[a-zA-Z]+(\{[^}]*\})*', '', line).strip()
                    if clean:
                        doc.add_paragraph(clean)
            
            buffer = io.BytesIO()
            doc.save(buffer)
            return buffer.getvalue()
        except ImportError:
            raise Exception("python-docx not installed")
        except Exception as e:
            raise Exception(f"DOCX conversion failed: {str(e)}")


# Singleton instances
ai_service = AIGenerationService()
compiler = DocumentCompiler()