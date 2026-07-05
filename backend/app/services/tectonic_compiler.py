import os
import subprocess
import tempfile
import shutil
import logging
from typing import Dict, List, Tuple, Optional

logger = logging.getLogger(__name__)

class TectonicCompiler:
    def __init__(self, executable_path: str = "./tectonic.exe"):
        self.executable_path = executable_path
        
    def is_available(self) -> bool:
        # Check if tectonic.exe is locally present or in PATH
        if os.path.exists(self.executable_path):
            return True
        try:
            subprocess.run(["tectonic", "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            return True
        except FileNotFoundError:
            return False
            
    def _get_executable(self) -> str:
        if os.path.exists(self.executable_path):
            return os.path.abspath(self.executable_path)
        return "tectonic"

    async def compile(
        self, 
        files: List[Dict[str, str]], 
        main_file: str = "main.tex"
    ) -> Tuple[bool, Optional[bytes], str]:
        """
        Compiles a list of files in a temporary directory using Tectonic.
        Returns:
            Tuple[success: bool, pdf_data: Optional[bytes], logs: str]
        """
        exec_path = self._get_executable()
        if not self.is_available():
            return False, None, "Tectonic compiler is not installed or available on this system."

        with tempfile.TemporaryDirectory() as temp_dir:
            # Write all files to the temporary directory
            for f in files:
                filepath = f.get("filepath") or f.get("filename")
                content = f.get("content", "")
                is_binary = f.get("is_binary", False)
                
                # Handle subdirectories inside the temp directory
                full_path = os.path.join(temp_dir, filepath)
                os.makedirs(os.path.dirname(full_path), exist_ok=True)
                
                if is_binary:
                    import base64
                    try:
                        bin_data = base64.b64decode(content)
                        with open(full_path, "wb") as f_out:
                            f_out.write(bin_data)
                    except Exception as e:
                        logger.error(f"Failed to write binary file {filepath}: {str(e)}")
                else:
                    with open(full_path, "w", encoding="utf-8", errors="ignore") as f_out:
                        f_out.write(content)

            # Ensure the main file exists
            main_path = os.path.join(temp_dir, main_file)
            if not os.path.exists(main_path):
                return False, None, f"Main file '{main_file}' not found in project files."

            # Execute tectonic
            try:
                cmd = [exec_path, "--keep-intermediates", main_file]
                logger.info(f"Running command: {' '.join(cmd)} in {temp_dir}")
                
                result = subprocess.run(
                    cmd,
                    cwd=temp_dir,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=60 # 1 minute timeout
                )
                
                success = result.returncode == 0
                pdf_bytes = None
                logs = result.stdout or ""
                
                pdf_path = main_path.replace(".tex", ".pdf")
                if success and os.path.exists(pdf_path):
                    with open(pdf_path, "rb") as f_pdf:
                        pdf_bytes = f_pdf.read()
                else:
                    # If compiler failed, check if we generated log files to append
                    log_file_path = main_path.replace(".tex", ".log")
                    if os.path.exists(log_file_path):
                        with open(log_file_path, "r", errors="ignore") as f_log:
                            logs += "\n--- LaTeX Log Output ---\n" + f_log.read()
                            
                return success, pdf_bytes, logs
                
            except subprocess.TimeoutExpired:
                return False, None, "Compilation timed out (took longer than 60 seconds)."
            except Exception as e:
                return False, None, f"An unexpected compiler error occurred: {str(e)}"

tectonic_compiler = TectonicCompiler()
