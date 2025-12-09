"""
Helper utilities for the Diagram-as-Code Generator.

This module provides common utility functions used throughout the application.
"""

import os
import re
import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def ensure_directory(path: str) -> Path:
    """
    Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path to ensure exists.

    Returns:
        Path object for the directory.
    """
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


def sanitize_filename(name: str, max_length: int = 50) -> str:
    """
    Sanitize a string for use as a filename.

    Args:
        name: The string to sanitize.
        max_length: Maximum length of the filename.

    Returns:
        Sanitized filename string.
    """
    # Remove or replace invalid characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', name)
    # Replace whitespace with underscores
    sanitized = re.sub(r'\s+', '_', sanitized)
    # Remove leading/trailing underscores and dots
    sanitized = sanitized.strip('_.')
    # Truncate to max length
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    # Ensure we have something
    if not sanitized:
        sanitized = "diagram"
    return sanitized


def generate_timestamp(format_str: str = "%Y%m%d_%H%M%S") -> str:
    """
    Generate a timestamp string.

    Args:
        format_str: strftime format string.

    Returns:
        Formatted timestamp string.
    """
    return datetime.now().strftime(format_str)


def generate_cache_key(*parts: str) -> str:
    """
    Generate a cache key from multiple parts.

    Args:
        *parts: String parts to include in the key.

    Returns:
        MD5 hash of the combined parts.
    """
    combined = "|".join(str(p) for p in parts)
    return hashlib.md5(combined.encode()).hexdigest()


def extract_code_blocks(text: str, language: Optional[str] = None) -> list:
    """
    Extract code blocks from markdown-formatted text.

    Args:
        text: Text containing code blocks.
        language: Optional language filter (e.g., "python", "plantuml").

    Returns:
        List of code block contents.
    """
    if language:
        pattern = rf'```{language}\s*\n(.*?)```'
    else:
        pattern = r'```(?:\w+)?\s*\n(.*?)```'

    matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)

    # If no code blocks found, try to extract the raw text
    if not matches:
        # Check if it looks like code without markdown formatting
        if text.strip().startswith(("from ", "import ", "@startuml", "@startmindmap", "flowchart", "erDiagram")):
            return [text.strip()]

    return [m.strip() for m in matches]


def clean_llm_response(response: str) -> str:
    """
    Clean LLM response by removing explanations and keeping only code.

    Args:
        response: Raw LLM response text.

    Returns:
        Cleaned code string.
    """
    # Try to extract code blocks first
    code_blocks = extract_code_blocks(response)
    if code_blocks:
        return code_blocks[0]

    # Remove common explanation patterns
    lines = response.strip().split('\n')
    code_lines = []
    in_code = False

    for line in lines:
        # Skip common explanation prefixes
        lower_line = line.lower().strip()
        if any(lower_line.startswith(p) for p in [
            "here", "this", "the following", "below", "note:",
            "explanation:", "i've", "i have", "let me"
        ]):
            continue

        # Start capturing at import/start markers
        if any(line.strip().startswith(p) for p in [
            "from ", "import ", "@start", "flowchart", "erDiagram",
            "graph ", "sequenceDiagram", "classDiagram"
        ]):
            in_code = True

        if in_code:
            code_lines.append(line)

    return '\n'.join(code_lines) if code_lines else response.strip()


def validate_python_syntax(code: str) -> tuple:
    """
    Validate Python code syntax.

    Args:
        code: Python code string.

    Returns:
        Tuple of (is_valid, error_message).
    """
    try:
        compile(code, '<string>', 'exec')
        return True, None
    except SyntaxError as e:
        return False, f"Syntax error at line {e.lineno}: {e.msg}"


def check_dangerous_patterns(code: str) -> list:
    """
    Check code for potentially dangerous patterns.

    Args:
        code: Code string to check.

    Returns:
        List of found dangerous patterns.
    """
    dangerous_patterns = [
        (r'\bsubprocess\b', "subprocess module usage"),
        (r'\beval\s*\(', "eval() function"),
        (r'\bexec\s*\(', "exec() function"),
        (r'__import__\s*\(', "__import__() function"),
        (r'\bopen\s*\([^)]*[\'"][wa]', "file write operation"),
        (r'\bos\.system\s*\(', "os.system() call"),
        (r'\bos\.popen\s*\(', "os.popen() call"),
        (r'\bos\.remove\s*\(', "os.remove() call"),
        (r'\bshutil\.rmtree\s*\(', "shutil.rmtree() call"),
        (r'\brequests\.(get|post|put|delete)\s*\(', "HTTP request"),
        (r'\burllib', "urllib module usage"),
    ]

    found = []
    for pattern, description in dangerous_patterns:
        if re.search(pattern, code):
            found.append(description)

    return found


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.

    Args:
        size_bytes: Size in bytes.

    Returns:
        Formatted size string (e.g., "1.5 MB").
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length.

    Args:
        text: Text to truncate.
        max_length: Maximum length including suffix.
        suffix: Suffix to add if truncated.

    Returns:
        Truncated text.
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


class ProgressReporter:
    """Simple progress reporter for CLI output."""

    def __init__(self, total_steps: int = 0, quiet: bool = False):
        self.total_steps = total_steps
        self.current_step = 0
        self.quiet = quiet

    def start(self, message: str) -> None:
        """Start a new operation."""
        if not self.quiet:
            print(f"  {message}...", end="", flush=True)

    def done(self, message: str = "done") -> None:
        """Mark current operation as done."""
        if not self.quiet:
            print(f" {message}")

    def error(self, message: str) -> None:
        """Report an error."""
        if not self.quiet:
            print(f" ERROR: {message}")

    def step(self, message: str) -> None:
        """Report a step."""
        self.current_step += 1
        if not self.quiet:
            if self.total_steps:
                print(f"[{self.current_step}/{self.total_steps}] {message}")
            else:
                print(f"  {message}")

    def info(self, message: str) -> None:
        """Print info message."""
        if not self.quiet:
            print(f"  {message}")
