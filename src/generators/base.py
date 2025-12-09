"""
Base diagram generator class.

This module defines the abstract interface for diagram generators,
providing common functionality and ensuring consistent behavior
across different diagram types.
"""

import os
import json
import logging
import tempfile
import subprocess
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Tuple

from ..utils.helpers import (
    ensure_directory,
    sanitize_filename,
    generate_timestamp,
    clean_llm_response,
    validate_python_syntax,
    check_dangerous_patterns,
)

logger = logging.getLogger(__name__)


class DiagramGenerationError(Exception):
    """Exception raised when diagram generation fails."""
    pass


class CodeExecutionError(Exception):
    """Exception raised when code execution fails."""
    pass


class BaseGenerator(ABC):
    """
    Abstract base class for diagram generators.

    This class provides the common interface and shared functionality
    for all diagram type generators.
    """

    # Override in subclasses
    DIAGRAM_TYPE = "base"
    RENDERER = "unknown"
    CODE_EXTENSION = ".txt"
    SUPPORTED_FORMATS = ["png", "svg"]

    def __init__(
        self,
        output_dir: str = "./output",
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize the base generator.

        Args:
            output_dir: Directory for output files.
            config: Configuration dictionary for this diagram type.
        """
        self.output_dir = Path(output_dir)
        self.config = config or {}
        self._ensure_output_dir()

    def _ensure_output_dir(self) -> None:
        """Ensure the output directory exists."""
        ensure_directory(self.output_dir)

    def generate_filename(
        self,
        base_name: Optional[str] = None,
        include_timestamp: bool = True,
    ) -> str:
        """
        Generate a unique filename for output.

        Args:
            base_name: Optional base name for the file.
            include_timestamp: Whether to include timestamp.

        Returns:
            Generated filename without extension.
        """
        parts = []

        if base_name:
            parts.append(sanitize_filename(base_name))
        else:
            parts.append(f"{self.DIAGRAM_TYPE}_diagram")

        if include_timestamp:
            parts.append(generate_timestamp())

        return "_".join(parts)

    @abstractmethod
    def generate_code(self, prompt: str, **kwargs) -> str:
        """
        Generate diagram code from a prompt.

        This method should be implemented by subclasses to return
        the appropriate diagram code for their specific type.

        Args:
            prompt: User prompt describing the diagram.
            **kwargs: Additional arguments for code generation.

        Returns:
            Generated diagram code as a string.
        """
        pass

    @abstractmethod
    def render(
        self,
        code: str,
        output_path: str,
        output_format: str = "png",
    ) -> str:
        """
        Render diagram code to an image file.

        Args:
            code: Diagram code to render.
            output_path: Path for the output file (without extension).
            output_format: Output format (png, svg, etc.).

        Returns:
            Path to the generated diagram file.
        """
        pass

    def validate_code(self, code: str) -> Tuple[bool, Optional[str]]:
        """
        Validate generated code before execution.

        Args:
            code: Code to validate.

        Returns:
            Tuple of (is_valid, error_message).
        """
        # Check for dangerous patterns
        dangerous = check_dangerous_patterns(code)
        if dangerous:
            return False, f"Dangerous patterns detected: {', '.join(dangerous)}"

        return True, None

    def save_code(
        self,
        code: str,
        output_path: str,
        extension: Optional[str] = None,
    ) -> str:
        """
        Save diagram code to a file.

        Args:
            code: Code to save.
            output_path: Base path for the output file.
            extension: File extension (uses default if not specified).

        Returns:
            Path to the saved code file.
        """
        ext = extension or self.CODE_EXTENSION
        code_path = f"{output_path}{ext}"

        with open(code_path, "w") as f:
            f.write(code)

        logger.debug(f"Saved code to {code_path}")
        return code_path

    def save_metadata(
        self,
        output_path: str,
        prompt: str,
        code: str,
        diagram_path: str,
        additional: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Save metadata about the generated diagram.

        Args:
            output_path: Base path for the output file.
            prompt: Original user prompt.
            code: Generated code.
            diagram_path: Path to the generated diagram.
            additional: Additional metadata to include.

        Returns:
            Path to the metadata file.
        """
        metadata = {
            "timestamp": datetime.now().isoformat(),
            "diagram_type": self.DIAGRAM_TYPE,
            "renderer": self.RENDERER,
            "prompt": prompt,
            "diagram_file": str(diagram_path),
            "code_length": len(code),
        }

        if additional:
            metadata.update(additional)

        metadata_path = f"{output_path}_metadata.json"
        with open(metadata_path, "w") as f:
            json.dump(metadata, f, indent=2)

        logger.debug(f"Saved metadata to {metadata_path}")
        return metadata_path

    def generate(
        self,
        prompt: str,
        output_name: Optional[str] = None,
        output_format: str = "png",
        save_code: bool = True,
        save_metadata: bool = True,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Full pipeline: generate code and render diagram.

        Args:
            prompt: User prompt describing the diagram.
            output_name: Optional name for output files.
            output_format: Output format for the diagram.
            save_code: Whether to save the generated code.
            save_metadata: Whether to save metadata.
            **kwargs: Additional arguments passed to generate_code.

        Returns:
            Dictionary with paths to generated files and status.
        """
        result = {
            "success": False,
            "diagram_type": self.DIAGRAM_TYPE,
            "prompt": prompt,
            "files": {},
            "error": None,
        }

        try:
            # Generate filename
            filename = self.generate_filename(output_name)
            output_path = self.output_dir / filename

            # Generate code
            logger.info(f"Generating {self.DIAGRAM_TYPE} code...")
            code = self.generate_code(prompt, output_name=filename, **kwargs)

            # Validate code
            is_valid, error = self.validate_code(code)
            if not is_valid:
                raise DiagramGenerationError(f"Code validation failed: {error}")

            # Save code if requested
            if save_code:
                code_path = self.save_code(code, str(output_path))
                result["files"]["code"] = code_path

            # Render diagram
            logger.info(f"Rendering {self.DIAGRAM_TYPE} diagram...")
            diagram_path = self.render(code, str(output_path), output_format)
            result["files"]["diagram"] = diagram_path

            # Save metadata if requested
            if save_metadata:
                metadata_path = self.save_metadata(
                    str(output_path), prompt, code, diagram_path, kwargs
                )
                result["files"]["metadata"] = metadata_path

            result["success"] = True
            logger.info(f"Successfully generated diagram: {diagram_path}")

        except Exception as e:
            result["error"] = str(e)
            logger.error(f"Diagram generation failed: {e}")

        return result

    def get_supported_formats(self) -> list:
        """Get list of supported output formats."""
        return self.SUPPORTED_FORMATS.copy()

    def get_info(self) -> Dict[str, Any]:
        """Get information about this generator."""
        return {
            "diagram_type": self.DIAGRAM_TYPE,
            "renderer": self.RENDERER,
            "supported_formats": self.SUPPORTED_FORMATS,
            "code_extension": self.CODE_EXTENSION,
        }


class PythonDiagramGenerator(BaseGenerator):
    """
    Base class for diagram generators that use Python code.

    This class adds Python-specific functionality like code execution
    in a controlled environment.
    """

    CODE_EXTENSION = ".py"

    def validate_code(self, code: str) -> Tuple[bool, Optional[str]]:
        """Validate Python code."""
        # First, run base validation
        is_valid, error = super().validate_code(code)
        if not is_valid:
            return False, error

        # Validate Python syntax
        is_valid, error = validate_python_syntax(code)
        if not is_valid:
            return False, error

        return True, None

    def execute_code(
        self,
        code: str,
        working_dir: Optional[str] = None,
        timeout: int = 60,
    ) -> Tuple[bool, str]:
        """
        Execute Python code in a subprocess.

        Args:
            code: Python code to execute.
            working_dir: Working directory for execution.
            timeout: Timeout in seconds.

        Returns:
            Tuple of (success, output_or_error).
        """
        work_dir = working_dir or str(self.output_dir)

        # Create a temporary file for the code
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            dir=work_dir,
            delete=False,
        ) as f:
            f.write(code)
            temp_file = f.name

        try:
            # Execute the code
            result = subprocess.run(
                ["python", temp_file],
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=timeout,
            )

            if result.returncode == 0:
                return True, result.stdout
            else:
                return False, result.stderr

        except subprocess.TimeoutExpired:
            return False, f"Code execution timed out after {timeout} seconds"
        except Exception as e:
            return False, str(e)
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_file)
            except Exception:
                pass


class PlantUMLGenerator(BaseGenerator):
    """
    Base class for diagram generators using PlantUML.

    This class provides common PlantUML rendering functionality.
    """

    CODE_EXTENSION = ".puml"
    RENDERER = "plantuml"

    def render(
        self,
        code: str,
        output_path: str,
        output_format: str = "png",
    ) -> str:
        """
        Render PlantUML code to an image.

        Args:
            code: PlantUML code.
            output_path: Output path without extension.
            output_format: Output format.

        Returns:
            Path to rendered image.
        """
        from .plantuml_renderer import render_plantuml

        output_file = f"{output_path}.{output_format}"
        render_plantuml(code, output_file, output_format)
        return output_file


class MermaidGenerator(BaseGenerator):
    """
    Base class for diagram generators using Mermaid.

    This class provides common Mermaid rendering functionality.
    """

    CODE_EXTENSION = ".mmd"
    RENDERER = "mermaid"

    def render(
        self,
        code: str,
        output_path: str,
        output_format: str = "png",
    ) -> str:
        """
        Render Mermaid code to an image.

        Args:
            code: Mermaid code.
            output_path: Output path without extension.
            output_format: Output format.

        Returns:
            Path to rendered image.
        """
        from .mermaid_renderer import render_mermaid

        output_file = f"{output_path}.{output_format}"
        render_mermaid(code, output_file, output_format)
        return output_file
