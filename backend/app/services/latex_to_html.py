import re
from turtle import title
from typing import List, Dict, Any

class LatexToHTMLConverter:
    """Convert LaTeX to clean, valid HTML using proper parsing"""
    
    def __init__(self):
        self.figure_counter = 0
        self.table_counter = 0
        self.section_counter = 0
        self.chapter_counter = 0
    
    def convert(self, latex_content: str, project_files: List[Dict[str, Any]] = None) -> str:
        """Main conversion method"""
        
        # Reset counters
        self.figure_counter = 0
        self.table_counter = 0
        self.section_counter = 0
        self.chapter_counter = 0
        
        # Resolve \input and \include
        content = self._resolve_inputs(latex_content, project_files or [])
        
        # Extract preamble
        title = self._extract_arg(content, 'title') or 'Untitled Document'
        author = self._extract_arg(content, 'author') or ''
        
        # Extract document body
        body_match = re.search(r'\\begin\{document\}(.*?)\\end\{document\}', content, re.DOTALL)
        body = body_match.group(1) if body_match else content
        
        # Remove preamble commands from body
        body = re.sub(r'\\maketitle', '', body)
        body = re.sub(r'\\tableofcontents', '', body)
        
        # Parse the body
        parsed_body = self._parse_body(body)
        
        # Build complete HTML
        html = self._build_html(title, author, parsed_body)
        
        return html
    
    def _resolve_inputs(self, latex: str, files: List[Dict[str, Any]]) -> str:
        """Resolve \input and \include commands"""
        def replace_input(match):
            filename = match.group(1).strip()
            if not filename.endswith('.tex'):
                filename += '.tex'
            
            for f in files:
                if f.get('filename') == filename or f.get('filepath', '').endswith('/' + filename):
                    content = f.get('content', '')
                    # Strip preamble from included files
                    content = re.sub(r'\\documentclass\{[^}]*\}', '', content)
                    content = re.sub(r'\\usepackage(\[.*?\])?\{[^}]*\}', '', content)
                    content = re.sub(r'\\begin\{document\}', '', content)
                    content = re.sub(r'\\end\{document\}', '', content)
                    return content
            return f'% [File not found: {filename}]'
        
        return re.sub(r'\\(?:input|include)\{([^}]+)\}', replace_input, latex)
    
    def _extract_arg(self, content: str, command: str) -> str:
        """Extract argument from a LaTeX command"""
        match = re.search(rf'\\{command}\{{([^}}]*)\}}', content)
        return match.group(1) if match else ''
    
    def _parse_body(self, body: str) -> str:
        """Parse the document body"""
        html_parts = []
        
        # Remove custom commands
        body = re.sub(r'\\(intro|conclusion|systemdevelopment|Systemdesign|seminartitle|certificate)\b', '', body)
        body = re.sub(r'\\{[^}]*\\}', '', body)
        body = re.sub(r'\[RO\]\{[^}]*\}', '', body)
        body = re.sub(r'\[LO\]\{[^}]*\}', '', body)
        
        # Extract abstract
        abstract_match = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', body, re.DOTALL)
        if abstract_match:
            abstract_text = self._clean_text(abstract_match.group(1))
            html_parts.append(f'''
        <div class="page-wrapper">
            <div class="page-content">
                <div class="abstract-box">
                    <div class="abstract-label">Abstract</div>
                    <div class="abstract-text">{abstract_text}</div>
                </div>
                <div class="page-number">ii</div>
            </div>
        </div>''')
            body = body.replace(abstract_match.group(0), '')
        
        # Split by chapters
        chapter_splits = re.split(r'\\chapter\{([^}]*)\}', body)
        
        if len(chapter_splits) > 1:
            for i in range(1, len(chapter_splits), 2):
                chapter_title = chapter_splits[i].strip()
                chapter_body = chapter_splits[i + 1] if i + 1 < len(chapter_splits) else ''
                
                self.chapter_counter += 1
                chapter_html = self._parse_chapter(chapter_title, chapter_body)
                html_parts.append(chapter_html)
        else:
            # No chapters - sections on one page
            sections_html = self._parse_sections(body)
            if sections_html:
                html_parts.append(f'''
        <div class="page-wrapper">
            <div class="page-content">
                <div class="chapter-content">
                    {sections_html}
                </div>
                <div class="page-number">1</div>
            </div>
        </div>''')
        
        # Bibliography
        bib_match = re.search(r'\\begin\{thebibliography\}\{(\d+)\}(.*?)\\end\{thebibliography\}', body, re.DOTALL)
        if bib_match:
            bib_body = bib_match.group(2)
            bib_html = self._parse_bibliography(bib_body)
            html_parts.append(f'''
        <div class="page-wrapper">
            <div class="page-content">
                <div class="chapter-header">
                    <h1 class="chapter-title">References</h1>
                </div>
                <div class="chapter-content">
                    {bib_html}
                </div>
                <div class="page-number">{self.chapter_counter + 1}</div>
            </div>
        </div>''')
            body = body.replace(bib_match.group(0), '')
        
        return '\n'.join(html_parts)
    
    def _parse_chapter(self, title: str, body: str) -> str:
        """Parse a chapter - each chapter is a new A4 page"""
        sections_html = self._parse_sections(body)
    
        return f'''
        <div class="page-wrapper">
            <div class="page-content">
                <div class="chapter-header">
                    <div class="chapter-number">Chapter {self.chapter_counter}</div>
                    <h1 class="chapter-title">{self._escape_html(title)}</h1>
                </div>
                <div class="chapter-content">
                    {sections_html}
                </div>
                <div class="page-number">{self.chapter_counter}</div>
            </div>
        </div>'''
    
    def _parse_sections(self, text: str) -> str:
        """Parse sections from text"""
        html = ''
        
        # Remove stray custom commands
        text = re.sub(r'\\{[^}]*\\}\\{[^}]*\\}', '', text)
        text = re.sub(r'\\{[^}]*\\}', '', text)
        text = re.sub(r'\[display\]\s*\{\}\s*\{\}\s*\{[^}]*\}', '', text)
        
        sections = re.split(r'\\section\{([^}]*)\}', text)
        
        for i in range(1, len(sections), 2):
            section_title = sections[i].strip()
            section_body = sections[i + 1] if i + 1 < len(sections) else ''
            
            self.section_counter += 1
            section_html = self._parse_section_content(section_title, section_body)
            html += section_html
        
        return html
    
    def _parse_section_content(self, title: str, body: str) -> str:
        """Parse content within a section"""
        # Process subsections
        body = re.sub(
            r'\\subsection\{([^}]*)\}',
            lambda m: f'<h3 class="subsection">{self._escape_html(m.group(1))}</h3>',
            body
        )
        
        # Process figures BEFORE cleaning text
        body = self._process_figures(body)
        
        # Process tables BEFORE cleaning text
        body = self._process_tables(body)
        
        # Process itemize/enumerate environments
        body = self._process_lists(body)
        
        # Process math environments
        body = self._process_math(body)
        
        # Clean remaining LaTeX formatting
        body = self._clean_formatting(body)
        
        # Convert paragraphs (split by double newlines)
        paragraphs = re.split(r'\n\s*\n', body)
        paragraph_html = ''
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # Skip if it's already HTML
            if para.startswith('<'):
                paragraph_html += para + '\n'
            else:
                # Close any open <p> before block elements
                if re.match(r'<(?:ul|ol|h\d|div|table)', para):
                    paragraph_html += para + '\n'
                else:
                    paragraph_html += f'<p>{para}</p>\n'
        
        return f'''
        <div class="section">
            <h2 class="section-title">
                <span class="section-number">{self.section_counter}.</span>
                {self._escape_html(title)}
            </h2>
            <div class="section-body">
                {paragraph_html}
            </div>
        </div>'''
    
    def _process_figures(self, text: str) -> str:
        """Process figure environments"""
        def replace_figure(match):
            content = match.group(1)
            self.figure_counter += 1
            
            # Extract image path
            img_match = re.search(r'\\includegraphics(?:\[.*?\])?\{([^}]*)\}', content)
            img_src = img_match.group(1) if img_match else ''
            
            # Extract caption
            caption_match = re.search(r'\\caption\{([^}]*)\}', content)
            caption = caption_match.group(1) if caption_match else ''
            
            # Extract label
            label_match = re.search(r'\\label\{([^}]*)\}', content)
            label_id = label_match.group(1) if label_match else f'fig:{self.figure_counter}'
            
            return f'''
            <div class="latex-figure" id="{self._escape_html(label_id)}">
                <img src="{self._escape_html(img_src)}" alt="{self._escape_html(caption)}" style="width:85%;max-width:100%;" onerror="this.style.display='none'">
                <div class="fig-caption"><strong>Figure {self.figure_counter}:</strong> {self._clean_text(caption)}</div>
            </div>'''
        
        return re.sub(r'\\begin\{figure\}(.*?)\\end\{figure\}', replace_figure, text, flags=re.DOTALL)
    
    def _process_tables(self, text: str) -> str:
        """Process tabular environments"""
        def replace_table(match):
            content = match.group(1)
            self.table_counter += 1
            
            rows = re.split(r'\\\\', content)
            rows = [r for r in rows if r.strip() and '\\hline' not in r]
            
            html = '<table class="latex-table">\n'
            
            for i, row in enumerate(rows):
                cells = row.split('&')
                tag = 'th' if i == 0 else 'td'
                html += '<tr>\n'
                for cell in cells:
                    clean_cell = self._clean_text(cell.strip())
                    html += f'<{tag}>{clean_cell if clean_cell else "&nbsp;"}</{tag}>\n'
                html += '</tr>\n'
            
            html += '</table>'
            return html
        
        return re.sub(r'\\begin\{tabular\}(?:\[.*?\])?\{[^}]*\}(.*?)\\end\{tabular\}', replace_table, text, flags=re.DOTALL)
    
    def _process_lists(self, text: str) -> str:
        """Process itemize and enumerate environments"""
        # Itemize
        text = re.sub(
            r'\\begin\{itemize\}(.*?)\\end\{itemize\}',
            lambda m: '<ul>' + re.sub(r'\\item\s*(.*?)(?=\\item|$)', r'<li>\1</li>', m.group(1), flags=re.DOTALL) + '</ul>',
            text,
            flags=re.DOTALL
        )
        
        # Enumerate
        text = re.sub(
            r'\\begin\{enumerate\}(.*?)\\end\{enumerate\}',
            lambda m: '<ol>' + re.sub(r'\\item\s*(.*?)(?=\\item|$)', r'<li>\1</li>', m.group(1), flags=re.DOTALL) + '</ol>',
            text,
            flags=re.DOTALL
        )
        
        return text
    
    def _process_math(self, text: str) -> str:
        """Process math environments for KaTeX"""
        # Display math \[ ... \]
        text = re.sub(r'\\\[(.*?)\\\]', r'<div class="math">\1</div>', text, flags=re.DOTALL)
        
        # Inline math $ ... $
        text = re.sub(r'\$(.*?)\$', r'<span class="math-inline">\1</span>', text)
        
        return text
    
    def _clean_formatting(self, text: str) -> str:
        """Clean remaining LaTeX formatting"""
        text = re.sub(r'\\textbf\{([^}]*)\}', r'<strong>\1</strong>', text)
        text = re.sub(r'\\textit\{([^}]*)\}', r'<em>\1</em>', text)
        text = re.sub(r'\\underline\{([^}]*)\}', r'<u>\1</u>', text)
        text = re.sub(r'\\texttt\{([^}]*)\}', r'<code>\1</code>', text)
        text = re.sub(r'\\cite\{([^}]*)\}', r'[<em>\1</em>]', text)
        text = re.sub(r'\\ref\{([^}]*)\}', r'<span class="ref">\1</span>', text)
        text = re.sub(r'\\label\{[^}]*\}', '', text)
        text = re.sub(r'\\LaTeX', 'LaTeX', text)
        text = re.sub(r'\\TeX', 'TeX', text)
        
        # Remove remaining LaTeX commands
        text = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', text)
        text = re.sub(r'\\[a-zA-Z]+', '', text)
        
        # Clean up stray characters
        text = re.sub(r'``', '"', text)
        text = re.sub(r"''", '"', text)
        
        return text.strip()
    
    def _clean_text(self, text: str) -> str:
        """Clean text by removing LaTeX commands"""
        text = re.sub(r'\\textbf\{([^}]*)\}', r'<strong>\1</strong>', text)
        text = re.sub(r'\\textit\{([^}]*)\}', r'<em>\1</em>', text)
        text = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', text)
        text = re.sub(r'\\[a-zA-Z]+', '', text)
        return text.strip()
    
    def _parse_bibliography(self, bib_body: str) -> str:
        """Parse bibliography items"""
        items = re.findall(r'\\bibitem\{([^}]*)\}(.*?)(?=\\bibitem|$)', bib_body, re.DOTALL)
        
        if not items:
            return ''
        
        html = '<ol class="references">\n'
        for i, (key, text) in enumerate(items):
            clean = self._clean_text(text.strip())
            html += f'<li>[{i + 1}] {clean}</li>\n'
        html += '</ol>'
        
        return html
    
    def _escape_html(self, text: str) -> str:
        """Escape HTML special characters"""
        return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
    
    def _build_html(self, title: str, author: str, body_html: str) -> str:
        """Build the complete HTML document with A4 page styling"""
        return f'''<!DOCTYPE html>
<html lang="en">
    <head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self._escape_html(title)}</title>

    <!-- KaTeX for math rendering -->
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.8/dist/katex.min.css">
    <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.8/dist/katex.min.js"></script>
    <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.8/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body,{{delimiters:[{{left:'$$',right:'$$',display:true}},{{left:'$',right:'$',display:false}},{{left:'\\\\[',right:'\\\\]',display:true}}]}});"></script>

    <style>
    /* ============ RESET & BASE ============ */
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    
    body {{
        font-family: 'Georgia', 'Times New Roman', 'Palatino Linotype', 'Book Antiqua', serif;
        font-size: 12pt;
        line-height: 1.6;
        color: #1a1a1a;
        background: #525659;
        -webkit-font-smoothing: antialiased;
    }}

    /* ============ PAGE CONTAINER ============ */
    .document-container {{
        display: flex;
        flex-direction: column;
        align-items: center;
        padding: 30px 0;
        gap: 30px;
    }}

    /* ============ SINGLE A4 PAGE ============ */
    .page-wrapper {{
        width: 210mm;
        min-height: 297mm;
        background: #fff;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3), 0 0 0 1px rgba(0,0,0,0.05);
        position: relative;
        overflow: hidden;
    }}

    .page-content {{
        padding: 25.4mm 25.4mm;
        min-height: 297mm;
        position: relative;
    }}

    /* Page shadow effect when scrolling */
    .page-wrapper::after {{
        content: '';
        position: absolute;
        bottom: 0;
        left: 0;
        right: 0;
        height: 30px;
        background: linear-gradient(to bottom, transparent, rgba(0,0,0,0.02));
        pointer-events: none;
    }}

    /* ============ TITLE PAGE ============ */
    .title-page {{
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        text-align: center;
        min-height: 100%;
        padding: 25.4mm;
    }}

    .document-title {{
        font-size: 28pt;
        font-weight: 700;
        color: #1a1a2e;
        margin-bottom: 16px;
        line-height: 1.25;
        letter-spacing: -0.5px;
    }}

    .document-author {{
        font-size: 14pt;
        color: #555;
        font-style: italic;
        margin-bottom: 8px;
    }}

    .document-date {{
        font-size: 11pt;
        color: #888;
        text-transform: uppercase;
        letter-spacing: 3px;
        margin-top: 12px;
    }}

    .title-divider {{
        width: 80px;
        height: 3px;
        background: #1a1a2e;
        margin: 24px auto;
    }}

    /* ============ ABSTRACT ============ */
    .abstract-box {{
        background: #fafbfc;
        border-left: 4px solid #3b82f6;
        padding: 20px 24px;
        margin-top: 30px;
        border-radius: 0 8px 8px 0;
        text-align: left;
    }}

    .abstract-label {{
        font-size: 10pt;
        font-weight: 700;
        color: #3b82f6;
        text-transform: uppercase;
        letter-spacing: 2px;
        margin-bottom: 12px;
    }}

    .abstract-text {{
        font-size: 11pt;
        color: #475569;
        line-height: 1.8;
        text-align: justify;
    }}

    /* ============ CHAPTER HEADER ============ */
    .chapter-header {{
        text-align: center;
        margin-bottom: 40px;
        padding-bottom: 30px;
        border-bottom: 2px solid #1a1a2e;
    }}

    .chapter-number {{
        font-size: 12pt;
        font-weight: 600;
        color: #3b82f6;
        text-transform: uppercase;
        letter-spacing: 3px;
        margin-bottom: 12px;
    }}

    .chapter-title {{
        font-size: 24pt;
        font-weight: 700;
        color: #1a1a2e;
        line-height: 1.3;
        margin-bottom: 20px;
        letter-spacing: -0.5px;
    }}

    .chapter-divider {{
        width: 60px;
        height: 2px;
        background: #1a1a2e;
        margin: 0 auto;
        display: none;
    }}

    /* ============ SECTIONS ============ */
    .section {{
        margin-bottom: 24px;
        padding-top: 4px;
    }}

    .section:first-of-type {{
        padding-top: 0;
    }}

    .section-title {{
        font-size: 15pt;
        font-weight: 700;
        color: #1a1a2e;
        margin-bottom: 12px;
        padding-bottom: 6px;
        border-bottom: 1px solid #e2e8f0;
        display: flex;
        align-items: baseline;
        gap: 8px;
    }}

    .section-number {{
        color: #3b82f6;
        font-size: 13pt;
        min-width: 28px;
    }}

    .subsection {{
        font-size: 13pt;
        font-weight: 600;
        color: #334155;
        margin: 18px 0 10px;
    }}

    /* ============ BODY TEXT ============ */
    .section-body p {{
        margin-bottom: 10px;
        text-align: justify;
        text-indent: 0;
    }}

    .section-body p:first-of-type {{
        margin-top: 0;
    }}

    .section-body strong, .section-body b {{
        color: #0f172a;
        font-weight: 600;
    }}

    .section-body em, .section-body i {{
        color: #555;
    }}

    /* ============ LISTS ============ */
    .section-body ul, .section-body ol {{
        margin: 10px 0 10px 24px;
        padding-left: 8px;
    }}

    .section-body li {{
        margin-bottom: 4px;
        line-height: 1.5;
    }}

    /* ============ FIGURES ============ */
    .latex-figure {{
        text-align: center;
        margin: 20px 0;
        padding: 16px;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        background: #fafafa;
    }}

    .latex-figure img {{
        max-width: 100%;
        height: auto;
        border-radius: 4px;
    }}

    .fig-caption {{
        font-size: 10pt;
        color: #555;
        margin-top: 8px;
        font-style: italic;
    }}

    /* ============ TABLES ============ */
    .latex-table {{
        width: 100%;
        border-collapse: collapse;
        margin: 16px 0;
        font-size: 10pt;
    }}

    .latex-table th {{
        background: #1a1a2e;
        color: #fff;
        font-weight: 600;
        padding: 8px 12px;
        text-align: left;
        border: 1px solid #1a1a2e;
    }}

    .latex-table td {{
        padding: 6px 12px;
        text-align: left;
        border: 1px solid #d1d5db;
    }}

    .latex-table tr:nth-child(even) {{
        background: #f8fafc;
    }}

    .latex-table tr:hover {{
        background: #f1f5f9;
    }}

    /* ============ REFERENCES ============ */
    .references {{
        font-size: 10pt;
        color: #475569;
        padding-left: 24px;
        line-height: 1.8;
    }}

    .references li {{
        margin-bottom: 6px;
        padding-left: 4px;
    }}

    /* ============ MATH (KaTeX) ============ */
    .math {{
        display: block;
        text-align: center;
        padding: 14px;
        margin: 14px 0;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        overflow-x: auto;
    }}

    .math-inline {{
        background: #f1f5f9;
        padding: 2px 6px;
        border-radius: 3px;
    }}

    /* ============ BLOCKQUOTE ============ */
    blockquote {{
        border-left: 3px solid #3b82f6;
        margin: 16px 0;
        padding: 8px 20px;
        font-style: italic;
        color: #555;
        background: #f8fafc;
        border-radius: 0 6px 6px 0;
    }}

    /* ============ CODE / VERBATIM ============ */
    pre {{
        background: #1e293b;
        color: #e2e8f0;
        padding: 16px;
        border-radius: 8px;
        overflow-x: auto;
        font-family: 'Courier New', 'Consolas', monospace;
        font-size: 10pt;
        line-height: 1.5;
        margin: 12px 0;
    }}

    code {{
        background: #f1f5f9;
        padding: 2px 6px;
        border-radius: 3px;
        font-family: 'Courier New', 'Consolas', monospace;
        font-size: 10.5pt;
    }}

    /* ============ PAGE NUMBER ============ */
    .page-number {{
        position: absolute;
        bottom: 15mm;
        left: 0;
        right: 0;
        text-align: center;
        font-size: 9pt;
        color: #999;
    }}

    /* ============ HEADER LINE ============ */
    .page-header-line {{
        position: absolute;
        top: 20mm;
        left: 25.4mm;
        right: 25.4mm;
        height: 1px;
        background: #e2e8f0;
    }}

    /* ============ PRINT STYLES ============ */
    @media print {{
        body {{
        background: #fff;
        }}
        
        .document-container {{
        padding: 0;
        gap: 0;
        }}
        
        .page-wrapper {{
        width: 100%;
        box-shadow: none;
        page-break-after: always;
        }}
        
        .page-wrapper:last-child {{
        page-break-after: auto;
        }}
        
        .page-content {{
        padding: 20mm;
        }}
    }}

    /* ============ RESPONSIVE ============ */
    @media (max-width: 210mm) {{
        .page-wrapper {{
        width: 100%;
        margin: 0 10px;
        }}
    }}
    </style>
    </head>
    <body>
    <div class="document-container">

    <!-- Title Page -->
    <div class="page-wrapper">
        <div class="page-content">
        <div class="title-page">
            <div class="title-area">
            <h1 class="document-title">{self._escape_html(title)}</h1>
            {f'<p class="document-author">{self._escape_html(author)}</p>' if author else ''}
            <div class="title-divider"></div>
            <p class="document-date">{self._escape_html(self._today_date())}</p>
            </div>
        </div>
        <div class="page-number">i</div>
        </div>
    </div>

    {body_html}

    </div>
    </body>
    </html>'''
    
    def _today_date(self) -> str:
        """Get today's date in readable format"""
        from datetime import datetime
        return datetime.now().strftime('%B %d, %Y')


# Singleton
latex_converter = LatexToHTMLConverter()