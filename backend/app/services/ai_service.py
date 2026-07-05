import logging
import os
import httpx
from typing import List, Dict, Any, Optional
from app.core.config import settings

logger = logging.getLogger(__name__)

try:
    from groq import Groq
except ImportError:
    logger.error("Groq package not installed. Run: pip install groq")
    Groq = None

class AIGenerationService:
    def __init__(self):
        self.provider = settings.AI_PROVIDER
        self.model_name = settings.AI_MODEL
        self.client = None
        self._init_client()
        
    def _init_client(self):
        api_key = settings.GROQ_API_KEY
        if Groq and api_key:
            try:
                self.client = Groq(api_key=api_key)
                logger.info(f"Groq AI initialized with model: {self.model_name}")
            except Exception as e:
                logger.error(f"Failed to initialize Groq client: {str(e)}")
        else:
            logger.warning("Groq client not initialized (missing API key or package).")

    def generate_latex_document(
        self,
        prompt: str,
        template_skeleton: str = "",
        document_type: str = "section",
        current_content: str = "",
        instruction_type: str = "generate",
        project_files: List[Dict[str, Any]] = None,
        active_file_name: str = "",
        project_name: str = "Document"
    ) -> str:
        """
        Generates LaTeX code based on prompt, active file content, and wider project context.
        """
        if not self.client:
            return self._generate_fallback(prompt, current_content)

        # Build clean project context (main.tex, bib, and active file)
        context_str = ""
        if project_files:
            active_file_content = ""
            main_tex_content = ""
            bib_content = ""
            other_files = []

            for f in project_files:
                filename = f.get("filename", "")
                content = f.get("content", "")
                if f.get("is_binary", False):
                    continue
                
                # Check if it's the active file
                if filename == active_file_name:
                    active_file_content = content
                elif filename == "main.tex":
                    main_tex_content = content
                elif filename.endswith(".bib"):
                    bib_content = content
                elif len(other_files) < 3:  # limit other context to prevent token overflows
                    other_files.append(f"{filename}:\n{content[:1000]}")

            # Assemble context with token limit safeguards
            context_str += f"=== ACTIVE FILE BEING EDITED ({active_file_name}) ===\n{active_file_content[:6000]}\n\n"
            if main_tex_content and active_file_name != "main.tex":
                context_str += f"=== MAIN DOCUMENT STRUCTURE (main.tex) ===\n{main_tex_content[:3000]}\n\n"
            if bib_content:
                context_str += f"=== BIBLIOGRAPHY FILE ===\n{bib_content[:2000]}\n\n"
            if other_files:
                context_str += f"=== OTHER PROJECT FILES ===\n" + "\n---\n".join(other_files)

        # Define the system prompt
        system_prompt = (
            "You are an expert LaTeX and academic writing assistant.\n"
            "Your task is to generate valid, compilation-ready LaTeX markup based on the user request and provided project context.\n\n"
            "Guidelines:\n"
            "1. Output ONLY the raw LaTeX content to replace or insert. Do not wrap in markdown ```latex blocks.\n"
            "2. Ensure you look at the FULL PROJECT CONTEXT (.bib files, main.tex) to match styling, custom packages, and bibliography citation keys.\n"
            "3. If replacing/modifying text, output ONLY the revised text corresponding to the request.\n"
            "4. Do not include introductory/outro conversational texts."
        )

        user_content = (
            f"Project Name: {project_name}\n"
            f"Document Type: {document_type}\n"
            f"Action: {instruction_type} (either generate new, or modify/insert into existing selection)\n"
            f"User Instruction: {prompt}\n\n"
        )
        if context_str:
            user_content += f"=== PROJECT CONTEXT ===\n{context_str}\n\n"
        if current_content:
            user_content += f"=== CURRENT SELECTED TEXT / CONTENT ===\n{current_content}\n\n"
            
        user_content += "Fulfill the instruction and output ONLY LaTeX code."

        try:
            response = self.client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                model=self.model_name,
                temperature=0.3,
                max_tokens=2048,
            )
            content = response.choices[0].message.content.strip()
            
            # Clean markdown formatting if any
            if content.startswith("```latex"):
                content = content[8:]
            elif content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
                
            return content.strip()
        except Exception as e:
            logger.error(f"Groq API error: {str(e)}")
            return f"% AI Generation Error: {str(e)}\n\n% Make sure your GROQ_API_KEY is correct in your backend .env file."

    def auto_heal_compilation_error(
        self,
        file_name: str,
        file_content: str,
        error_logs: str
    ) -> str:
        """
        Analyzes compilation logs and patches the LaTeX file content to fix syntax errors.
        """
        if not self.client:
            return file_content

        system_prompt = (
            "You are a LaTeX compilation debugger. Your job is to analyze compile error logs and fix the source LaTeX file.\n"
            "Guidelines:\n"
            "1. Output ONLY the corrected, fully complete file content. No conversation, no explanations, no markdown blocks.\n"
            "2. If the compilation error log complains about a 'missing \\item' or error in '.bbl' file (commonly caused by an empty bibliography file), "
            "you must resolve it by adding '\\nocite{*}' right above the '\\bibliographystyle' command in the source document so that it compiles successfully."
        )
        
        user_content = (
            f"File Name: {file_name}\n\n"
            f"=== COMPILE ERROR LOGS ===\n{error_logs[:3000]}\n\n"
            f"=== BROKEN SOURCE FILE CONTENT ===\n{file_content}\n\n"
            f"Please repair the syntax errors (e.g. missing brackets, unescaped characters, bad packages) and return the full corrected LaTeX document."
        )

        try:
            response = self.client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                model=self.model_name,
                temperature=0.1,
                max_tokens=4096,
            )
            content = response.choices[0].message.content.strip()
            
            if content.startswith("```latex"):
                content = content[8:]
            elif content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
                
            return content.strip()
        except Exception as e:
            logger.error(f"Auto-heal failed: {str(e)}")
            return file_content

    async def search_academic_citations(self, query: str) -> List[Dict[str, Any]]:
        """
        Queries Semantic Scholar API for academic papers and fetches their BibTeX.
        """
        url = "https://api.semanticscholar.org/graph/v1/paper/search"
        params = {
            "query": query,
            "limit": 5,
            "fields": "title,authors,year,citationStyles,venue,externalIds"
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=10)
                if response.status_code != 200:
                    logger.error(f"Semantic Scholar API error: {response.text}")
                    return []
                
                data = response.json()
                results = []
                for paper in data.get("data", []):
                    bibtex = paper.get("citationStyles", {}).get("bibtex", "")
                    # Generate a citation key if it's missing from the bibtex
                    citation_key = ""
                    if bibtex:
                        match = re.search(r'@[a-zA-Z]+\{([^,]+),', bibtex)
                        if match:
                            citation_key = match.group(1)
                            
                    results.append({
                        "title": paper.get("title", "Unknown Title"),
                        "authors": ", ".join([a.get("name", "") for a in paper.get("authors", [])]),
                        "year": paper.get("year", "N/A"),
                        "venue": paper.get("venue", "N/A"),
                        "bibtex": bibtex,
                        "citation_key": citation_key
                    })
                return results
        except Exception as e:
            logger.error(f"Failed to query Semantic Scholar: {str(e)}")
            return []

    def _generate_fallback(self, prompt: str, current_content: str) -> str:
        return f"% Groq AI Client not initialized.\n% Prompt was: {prompt}\n{current_content}"

import re
ai_service = AIGenerationService()
