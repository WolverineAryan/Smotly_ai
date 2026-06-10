import io
import re
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class LatexCompiler:
    """Simple LaTeX to PDF compiler"""
    
    def compile_to_pdf(self, main_tex_content: str, project_files: List[Dict[str, Any]] = None) -> bytes:
        """Compile LaTeX to PDF"""
        
        tex_source = main_tex_content
        if project_files:
            for f in project_files:
                content = f.get('content', '')
                if content and '\\documentclass' in content:
                    tex_source = content
                    break
        
        if not tex_source:
            raise Exception("No LaTeX content found")
        
        # Clean the tex
        tex_source = self._clean_tex(tex_source)
        
        # Generate PDF using ReportLab
        return self._generate_pdf(tex_source)
    
    def _clean_tex(self, content: str) -> str:
        """Remove duplicate document environments"""
        begin_count = content.count('\\begin{document}')
        if begin_count > 1:
            first = content.find('\\begin{document}')
            content = content[:first + 16] + content[first + 16:].replace('\\begin{document}', '')
        
        end_count = content.count('\\end{document}')
        if end_count > 1:
            last = content.rfind('\\end{document}')
            content = content[:last].replace('\\end{document}', '') + '\\end{document}'
        
        return content
    
    def _generate_pdf(self, tex_source: str) -> bytes:
        """Generate PDF with basic formatting"""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
            from reportlab.lib.colors import HexColor
            
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=50, leftMargin=50, topMargin=50, bottomMargin=50)
            styles = getSampleStyleSheet()
            story = []
            
            # Styles
            title_style = ParagraphStyle('T', parent=styles['Title'], fontSize=20, alignment=TA_CENTER, spaceAfter=20)
            section_style = ParagraphStyle('S', parent=styles['Heading2'], fontSize=14, spaceBefore=20, spaceAfter=8)
            body_style = ParagraphStyle('B', parent=styles['Normal'], fontSize=11, alignment=TA_JUSTIFY, leading=14, spaceAfter=8)
            
            # Title
            title_match = re.search(r'\\title\{([^}]*)\}', tex_source)
            if title_match:
                story.append(Paragraph(title_match[1], title_style))
            
            # Author
            author_match = re.search(r'\\author\{([^}]*)\}', tex_source)
            if author_match:
                story.append(Paragraph(author_match[1], ParagraphStyle('A', parent=styles['Normal'], fontSize=11, alignment=TA_CENTER, spaceAfter=20)))
            
            # Body
            body_match = re.search(r'\\begin\{document\}(.*?)\\end\{document\}', tex_source, re.DOTALL)
            if body_match:
                content = body_match[1]
                content = re.sub(r'\\maketitle', '', content)
                
                # Process sections
                sections = re.split(r'\\section\{([^}]*)\}', content)
                for i in range(1, len(sections), 2):
                    if i + 1 < len(sections):
                        story.append(Paragraph(f'{sections[i].strip()}', section_style))
                        
                        body_text = sections[i + 1]
                        # Clean LaTeX
                        body_text = re.sub(r'\\subsection\{([^}]*)\}', r'<br/><b>\1</b><br/>', body_text)
                        body_text = re.sub(r'\\textbf\{([^}]*)\}', r'<b>\1</b>', body_text)
                        body_text = re.sub(r'\\textit\{([^}]*)\}', r'<i>\1</i>', body_text)
                        body_text = re.sub(r'\\cite\{([^}]*)\}', r'[\1]', body_text)
                        body_text = re.sub(r'\\begin\{itemize\}', '', body_text)
                        body_text = re.sub(r'\\end\{itemize\}', '', body_text)
                        body_text = re.sub(r'\\item\s', '• ', body_text)
                        body_text = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', body_text)
                        body_text = re.sub(r'\\[a-zA-Z]+', '', body_text)
                        
                        for para in body_text.split('\n\n'):
                            if para.strip():
                                story.append(Paragraph(para.strip(), body_style))
            
            doc.build(story)
            buffer.seek(0)
            return buffer.getvalue()
            
        except ImportError:
            raise Exception("ReportLab not installed. Run: pip install reportlab")
        except Exception as e:
            raise Exception(f"PDF generation failed: {str(e)}")


latex_compiler = LatexCompiler()