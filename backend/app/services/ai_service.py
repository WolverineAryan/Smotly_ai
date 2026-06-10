import logging
from typing import List, Dict, Any
from app.core.config import settings

logger = logging.getLogger(__name__)

class AIGenerationService:
    """Context-aware AI-powered document generation and modification"""
    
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
    
    def search_and_download_image(self, query: str, project_id: str) -> Dict[str, Any]:
        """Search web for relevant image and add to project"""
        try:
            import httpx
            import uuid
            
            # Use Unsplash API for free images (no key needed for basic use)
            search_url = f"https://source.unsplash.com/800x600/?{query.replace(' ', ',')}"
            
            response = httpx.get(search_url, follow_redirects=True, timeout=15.0)
            
            if response.status_code == 200 and len(response.content) > 1000:
                # Save image to project
                import base64
                image_data = base64.b64encode(response.content).decode('utf-8')
                
                filename = f"{query.replace(' ', '_')[:30]}.jpg"
                
                return {
                    "success": True,
                    "filename": filename,
                    "content": image_data,
                    "file_type": "img",
                    "message": f"Image downloaded: {filename}"
                }
            
            return {"success": False, "message": "No suitable image found"}
            
        except Exception as e:
            logger.error(f"Image search failed: {str(e)}")
            return {"success": False, "message": str(e)}

    def generate_latex_document(
        self,
        prompt: str,
        template_skeleton: str = "",
        resources: List[Dict[str, Any]] = None,
        project_name: str = "Untitled",
        author_name: str = "User",
        include_images: bool = False,
        document_type: str = "research_paper",
        current_content: str = "",
        instruction_type: str = "generate"
    ) -> str:
        """Generate or modify LaTeX content with full context awareness"""
        
        if not self.is_available():
            return self._generate_fallback(prompt, project_name, author_name, template_skeleton, document_type, current_content, instruction_type)
        
        # Build resources context
        resources_context = ""
        if resources:
            resources_context = "\n\n".join([
                f"### {r.get('title', 'Resource')}\n{r.get('content', '')[:1500]}"
                for r in resources[:5]
            ])
        
        # Build system prompt based on instruction type
        if instruction_type == "modify":
            system_prompt = f"""You are a LaTeX expert. MODIFY the existing document based on the user's request.

CURRENT DOCUMENT CONTENT (for context - only output the CHANGED parts):
{current_content[:3000]}

USER REQUEST: {prompt}

RESOURCES AVAILABLE:
{resources_context if resources_context else 'No additional resources.'}

CRITICAL INSTRUCTIONS:
1. ONLY output the section(s) that need to be changed
2. Keep the EXACT same LaTeX structure and commands
3. If asked to change title, output: \\title{{New Title Here}}
4. If asked to add/modify a section, output the complete section with \\section{{...}}
5. Preserve all existing \\label, \\ref, \\cite commands
6. Maintain consistent formatting with the rest of the document
7. DO NOT output the entire document - only the changed parts
8. DO NOT include \\documentclass, \\begin{{document}}, or preamble
9. Use proper LaTeX formatting

OUTPUT: Only the modified/new LaTeX code. No explanations."""
        
        elif instruction_type == "fix":
            system_prompt = f"""You are a LaTeX expert. FIX the errors in the provided content.

CURRENT CONTENT WITH ERRORS:
{current_content[:3000]}

USER REQUEST: {prompt}

TASKS:
1. Fix any LaTeX syntax errors (missing brackets, undefined commands)
2. Fix formatting issues
3. Ensure all \\begin{{...}} have matching \\end{{...}}
4. Fix any math mode errors
5. Fix citation formatting

OUTPUT: Only the CORRECTED version of the problematic section(s). No explanations."""
        
        elif instruction_type == "expand":
            system_prompt = f"""You are an expert academic writer. EXPAND the existing content with more detail.

CURRENT CONTENT (for context):
{current_content[:3000]}

USER REQUEST: {prompt}

RESOURCES: {resources_context if resources_context else 'Use your knowledge to add factual content.'}

INSTRUCTIONS:
1. Add 300-800 words of NEW content that fits seamlessly
2. Maintain the same tone, style, and academic level
3. Use proper LaTeX formatting with \\section{{}}, \\subsection{{}}, etc.
4. Add relevant citations using \\cite{{author2024}} format
5. Include specific examples, data, or case studies
6. The new content should flow naturally from the existing text
7. DO NOT repeat existing content
8. DO NOT include \\documentclass, \\begin{{document}}, or preamble

OUTPUT: Only the new expanded content in LaTeX format. No explanations."""
        
        elif instruction_type == "section":
            system_prompt = f"""You are an expert academic writer. Write a high-quality section for a LaTeX document.

DOCUMENT CONTEXT:
{current_content[:2000] if current_content else 'New document'}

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
9. Match the style and tone of the existing document

OUTPUT: Return only the LaTeX section content, no explanations."""
        
        else:  # generate - full document
            system_prompt = f"""You are an expert academic writer and LaTeX specialist. Create a COMPLETE, professional document.

DOCUMENT TYPE: {document_type}
TITLE: {project_name}
AUTHOR: {author_name}

TEMPLATE STRUCTURE:
{template_skeleton[:1000] if template_skeleton else 'Standard article format'}

RESOURCES:
{resources_context if resources_context else 'Use your knowledge to write factual content.'}

EXISTING CONTENT (for context - build upon or replace as needed):
{current_content[:2000] if current_content else 'New document'}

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
            return self._clean_response(content, instruction_type)
            
        except Exception as e:
            logger.error(f"Generation failed: {str(e)}")
            return self._generate_fallback(prompt, project_name, author_name, template_skeleton, instruction_type, current_content)
    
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
        
        # For modifications/sections, don't add preamble
        if document_type in ("section", "modify", "fix", "expand"):
            return content
        
        # For full documents, ensure proper structure
        if "\\documentclass" not in content[:200]:
            content = "\\documentclass[12pt,a4paper]{article}\n\\usepackage[utf8]{inputenc}\n\\usepackage{amsmath,amssymb}\n\\usepackage{graphicx}\n\\usepackage{hyperref}\n\\usepackage{geometry}\n\\geometry{margin=1in}\n" + content
        
        if "\\begin{document}" not in content:
            content += "\n\\begin{document}\n\\end{document}"
        
        return content
    
    def _generate_fallback(
        self, 
        prompt: str, 
        title: str, 
        author: str, 
        template: str = "", 
        doc_type: str = "research_paper",
        current_content: str = "",
        instruction_type: str = "generate"
    ) -> str:
        """Generate document without AI (fallback using template)"""
        
        if instruction_type == "modify":
            return f"% Suggested modification based on: {prompt}\n% Please configure AI (Groq API key) for automatic modifications."
        
        if instruction_type == "fix":
            return current_content  # Return unchanged if AI unavailable
        
        if instruction_type == "expand":
            return f"""
\\subsection{{Additional Content}}
% Prompt: {prompt}
This section provides expanded analysis and discussion based on the requested topic.

\\begin{{quote}}
The importance of this subject cannot be overstated, as recent developments have highlighted 
the need for comprehensive understanding and thorough investigation \\cite{{author2024}}.
\\end{{quote}}

Key considerations include the methodological approach, theoretical framework, and practical 
implications of the findings presented in this document.
"""
        
        if doc_type == "section":
            return f"""
\\section{{Generated Content}}
% Prompt: {prompt}
This section presents analysis and findings related to the requested topic.

\\begin{{quote}}
The significance of this research area continues to grow as new developments emerge 
\\cite{{author2024}}.
\\end{{quote}}

\\subsection{{Key Points}}
\\begin{{itemize}}
    \\item First key point related to the topic
    \\item Second important consideration  
    \\item Third relevant finding with supporting evidence
\\end{{itemize}}

\\subsection{{Analysis}}
The analysis reveals several important aspects that warrant further consideration.
Recent studies have shown significant developments in this area \\cite{{researcher2023}}.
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
            from docx.shared import Pt
            import io
            import re
            
            doc = Document()
            
            # Set default font
            style = doc.styles['Normal']
            style.font.name = 'Times New Roman'
            style.font.size = Pt(12)
            
            # Extract title
            title_match = re.search(r'\\title\{([^}]*)\}', latex_content)
            if title_match:
                heading = doc.add_heading(title_match[1], level=0)
            
            # Extract body
            body_match = re.search(r'\\begin\{document\}(.*?)\\end\{document\}', latex_content, re.DOTALL)
            if body_match:
                body = body_match[1]
                
                # Process chapters and sections
                for line in body.split('\n'):
                    line = line.strip()
                    if not line:
                        continue
                    
                    # Chapter
                    chapter_match = re.match(r'\\chapter\{([^}]*)\}', line)
                    if chapter_match:
                        doc.add_heading(chapter_match[1], level=1)
                        continue
                    
                    # Section
                    section_match = re.match(r'\\section\{([^}]*)\}', line)
                    if section_match:
                        doc.add_heading(section_match[1], level=2)
                        continue
                    
                    # Subsection
                    subsection_match = re.match(r'\\subsection\{([^}]*)\}', line)
                    if subsection_match:
                        doc.add_heading(subsection_match[1], level=3)
                        continue
                    
                    # Clean and add text
                    clean = re.sub(r'\\textbf\{([^}]*)\}', r'\1', line)
                    clean = re.sub(r'\\textit\{([^}]*)\}', r'\1', clean)
                    clean = re.sub(r'\\cite\{([^}]*)\}', r'[\1]', clean)
                    clean = re.sub(r'\\begin\{itemize\}', '', clean)
                    clean = re.sub(r'\\end\{itemize\}', '', clean)
                    clean = re.sub(r'\\item\s', '• ', clean)
                    clean = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', clean)
                    clean = re.sub(r'\\[a-zA-Z]+', '', clean)
                    
                    if clean.strip() and not clean.startswith('\\'):
                        doc.add_paragraph(clean.strip())
            
            buffer = io.BytesIO()
            doc.save(buffer)
            return buffer.getvalue()
            
        except ImportError:
            raise Exception("python-docx not installed. Run: pip install python-docx")
        except Exception as e:
            raise Exception(f"DOCX conversion failed: {str(e)}")


# Singleton instances
ai_service = AIGenerationService()
compiler = DocumentCompiler()