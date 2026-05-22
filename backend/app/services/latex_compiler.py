import httpx
import logging
from typing import List, Dict, Any
import subprocess
import tempfile
import os
import re
import io
from pathlib import Path

logger = logging.getLogger(__name__)

class LatexCompiler:
    """LaTeX compiler using latexonline.cc API with local fallback"""
    
    def __init__(self):
        self.api_url = "https://latexonline.cc/compile"
        logger.info("✅ Using latexonline.cc for PDF compilation")
    
    def is_available(self) -> bool:
        return True
    
    def compile_to_pdf(self, main_tex_content: str, project_files: List[Dict[str, Any]] = None) -> bytes:
        """Compile LaTeX to PDF"""
        tex_source = main_tex_content
        
        if project_files:
            tex_source = self._resolve_inputs(tex_source, project_files)
        
        files_payload = {}
        if project_files:
            for f in project_files:
                filepath = f.get('filepath', f.get('filename', ''))
                content = f.get('content', '')
                if filepath and content:
                    files_payload[filepath] = content
        
        try:
            response = httpx.post(
                self.api_url,
                json={
                    "compiler": "pdflatex",
                    "source": tex_source,
                    "files": files_payload if files_payload else None,
                },
                timeout=60.0
            )
            
            if response.status_code == 200 and len(response.content) > 100:
                if response.content[:4] == b'%PDF':
                    logger.info(f"✅ PDF generated via latexonline.cc: {len(response.content)} bytes")
                    return response.content
        except Exception as e:
            logger.warning(f"latexonline.cc failed: {str(e)}")
        
        try:
            return self._local_compile(main_tex_content, project_files)
        except Exception as e:
            logger.error(f"Local compilation also failed: {str(e)}")
            raise Exception(f"All compilation methods failed. Try downloading as .tex instead.")
    
    def _local_compile(self, main_tex_content: str, project_files: List[Dict[str, Any]] = None) -> bytes:
        """Fallback local compilation using pdflatex"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            
            if project_files:
                for file_info in project_files:
                    filepath = file_info.get('filepath', file_info.get('filename', 'unknown.tex'))
                    content = file_info.get('content', '')
                    if not content or not filepath:
                        continue
                    filepath = filepath.replace('./', '').replace('.\\', '')
                    full_path = tmpdir_path / filepath
                    full_path.parent.mkdir(parents=True, exist_ok=True)
                    with open(full_path, 'w', encoding='utf-8', errors='ignore') as f:
                        f.write(content)
            
            main_tex_path = tmpdir_path / 'main.tex'
            if not main_tex_path.exists():
                with open(main_tex_path, 'w', encoding='utf-8') as f:
                    f.write(main_tex_content)
            
            for _ in range(2):
                subprocess.run(
                    ['pdflatex', '-interaction=nonstopmode', '-output-directory', str(tmpdir_path), 'main.tex'],
                    capture_output=True, text=True, timeout=60, cwd=str(tmpdir_path)
                )
            
            pdf_file = tmpdir_path / 'main.pdf'
            if pdf_file.exists():
                with open(pdf_file, 'rb') as f:
                    return f.read()
            
            raise Exception("Local pdflatex failed")
    
    def _resolve_inputs(self, content: str, files: List[Dict[str, Any]]) -> str:
        """Resolve \input and \include commands"""
        def replace_input(match):
            filename = match.group(1).strip()
            if not filename.endswith('.tex'):
                filename += '.tex'
            for f in files:
                fpath = f.get('filepath', '')
                fname = f.get('filename', '')
                if fname == filename or fpath.endswith('/' + filename):
                    return f.get('content', '')
            return f'% [File: {filename}]'
        
        return re.sub(r'\\(?:input|include)\{([^}]+)\}', replace_input, content)
    
    def compile_to_docx(self, main_tex_content: str, project_files: List[Dict[str, Any]] = None) -> bytes:
        """Convert LaTeX to DOCX"""
        from docx import Document
        from docx.shared import Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from datetime import datetime
        
        content = main_tex_content
        if project_files:
            content = self._resolve_inputs(content, project_files)
        
        doc = Document()
        style = doc.styles['Normal']
        style.font.name = 'Times New Roman'
        style.font.size = Pt(12)
        
        title_match = re.search(r'\\title\{([^}]*)\}', content)
        if title_match:
            heading = doc.add_heading(title_match[1], level=0)
            heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        body_match = re.search(r'\\begin\{document\}(.*?)\\end\{document\}', content, re.DOTALL)
        if body_match:
            body = body_match[1]
            body = re.sub(r'\\maketitle', '', body)
            body = re.sub(r'\\tableofcontents', '', body)
            
            for para_text in body.split('\n\n'):
                para_text = para_text.strip()
                if para_text and not para_text.startswith('\\'):
                    para_text = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', para_text)
                    para_text = re.sub(r'\\[a-zA-Z]+', '', para_text)
                    if para_text.strip():
                        doc.add_paragraph(para_text)
        
        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        return buffer.getvalue()


latex_compiler = LatexCompiler()