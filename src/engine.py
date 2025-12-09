"""
Diagram Generation Engine.

This module provides the main engine that orchestrates diagram generation
from natural language prompts using LLM and various diagram renderers.
"""

import os
import logging
from typing import Optional, Dict, Any, List, Type

from .utils.config import ConfigLoader
from .utils.helpers import ensure_directory, ProgressReporter
from .llm.bedrock import BedrockClient
from .llm.base import BaseLLMClient
from .generators.base import BaseGenerator
from .generators.architecture import ArchitectureGenerator
from .generators.uml import UMLGenerator
from .generators.sequence import SequenceGenerator
from .generators.mindmap import MindMapGenerator
from .generators.flowchart import FlowchartGenerator
from .generators.er_diagram import ERDiagramGenerator

logger = logging.getLogger(__name__)


class DiagramEngine:
    """
    Main engine for diagram generation.

    Orchestrates the entire diagram generation pipeline from natural
    language prompts to rendered diagram images.
    """

    # Registry of available diagram generators
    GENERATORS: Dict[str, Type[BaseGenerator]] = {
        "architecture": ArchitectureGenerator,
        "uml": UMLGenerator,
        "sequence": SequenceGenerator,
        "mindmap": MindMapGenerator,
        "flowchart": FlowchartGenerator,
        "er_diagram": ERDiagramGenerator,
    }

    def __init__(
        self,
        config_path: Optional[str] = None,
        llm_client: Optional[BaseLLMClient] = None,
    ):
        """
        Initialize the diagram engine.

        Args:
            config_path: Path to configuration file.
            llm_client: Pre-configured LLM client (creates one from config if not provided).
        """
        self.config = ConfigLoader(config_path)
        self._setup_logging()

        self.llm_client = llm_client or self._create_llm_client()
        self.output_dir = self.config.output_dir
        ensure_directory(self.output_dir)

        self._generators: Dict[str, BaseGenerator] = {}
        logger.info("DiagramEngine initialized successfully")

    def _setup_logging(self) -> None:
        """Configure logging based on configuration."""
        log_level = getattr(logging, self.config.log_level.upper(), logging.INFO)
        logging.basicConfig(
            level=log_level,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )

    def _create_llm_client(self) -> BaseLLMClient:
        """Create LLM client from configuration."""
        llm_config = self.config.get_llm_config()

        if llm_config.provider == "bedrock":
            return BedrockClient.from_config(llm_config.bedrock)
        else:
            raise ValueError(f"Unsupported LLM provider: {llm_config.provider}")

    def _get_generator(self, diagram_type: str) -> BaseGenerator:
        """
        Get or create a generator for the specified diagram type.

        Args:
            diagram_type: Type of diagram (architecture, uml, etc.).

        Returns:
            Configured generator instance.
        """
        if diagram_type not in self._generators:
            if diagram_type not in self.GENERATORS:
                raise ValueError(
                    f"Unknown diagram type: {diagram_type}. "
                    f"Available types: {list(self.GENERATORS.keys())}"
                )

            generator_class = self.GENERATORS[diagram_type]
            type_config = self.config.get_diagram_type_config(diagram_type)

            if not type_config.enabled:
                raise ValueError(f"Diagram type '{diagram_type}' is disabled in configuration")

            # Get prompt template
            template_name = f"{diagram_type}_prompt"
            prompt_template = self.config.get_prompt_template(template_name)

            self._generators[diagram_type] = generator_class(
                output_dir=self.output_dir,
                config=type_config.__dict__,
                llm_client=self.llm_client,
                prompt_template=prompt_template or None,
            )

        return self._generators[diagram_type]

    def generate(
        self,
        prompt: str,
        diagram_type: str,
        output_name: Optional[str] = None,
        output_format: Optional[str] = None,
        save_code: bool = True,
        save_metadata: bool = True,
        quiet: bool = False,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Generate a diagram from a natural language prompt.

        Args:
            prompt: Natural language description of the diagram.
            diagram_type: Type of diagram to generate.
            output_name: Optional name for output files.
            output_format: Output format (png, svg, etc.).
            save_code: Whether to save generated code.
            save_metadata: Whether to save metadata.
            quiet: Suppress progress output.
            **kwargs: Additional arguments for specific generators.

        Returns:
            Dictionary with generation results including file paths.
        """
        progress = ProgressReporter(quiet=quiet)

        progress.step(f"Generating {diagram_type} diagram")

        try:
            generator = self._get_generator(diagram_type)

            # Use type-specific default format if not specified
            if not output_format:
                type_config = self.config.get_diagram_type_config(diagram_type)
                output_format = type_config.default_format

            result = generator.generate(
                prompt=prompt,
                output_name=output_name,
                output_format=output_format,
                save_code=save_code,
                save_metadata=save_metadata,
                **kwargs,
            )

            if result["success"]:
                progress.info(f"Diagram saved to: {result['files'].get('diagram')}")
            else:
                progress.error(result.get("error", "Unknown error"))

            return result

        except Exception as e:
            logger.error(f"Diagram generation failed: {e}")
            return {
                "success": False,
                "diagram_type": diagram_type,
                "prompt": prompt,
                "files": {},
                "error": str(e),
            }

    def generate_code_only(
        self,
        prompt: str,
        diagram_type: str,
        **kwargs,
    ) -> str:
        """
        Generate only the diagram code without rendering.

        Args:
            prompt: Natural language description.
            diagram_type: Type of diagram.
            **kwargs: Additional arguments.

        Returns:
            Generated diagram code.
        """
        generator = self._get_generator(diagram_type)
        return generator.generate_code(prompt, **kwargs)

    def render_code(
        self,
        code: str,
        diagram_type: str,
        output_name: Optional[str] = None,
        output_format: str = "png",
    ) -> Dict[str, Any]:
        """
        Render pre-existing diagram code to an image.

        Args:
            code: Diagram code to render.
            diagram_type: Type of diagram.
            output_name: Name for output file.
            output_format: Output format.

        Returns:
            Dictionary with rendering results.
        """
        generator = self._get_generator(diagram_type)
        filename = generator.generate_filename(output_name)
        output_path = os.path.join(self.output_dir, filename)

        try:
            diagram_path = generator.render(code, output_path, output_format)
            return {
                "success": True,
                "diagram_path": diagram_path,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }

    def get_available_types(self) -> List[str]:
        """Get list of available diagram types."""
        return self.config.get_enabled_diagram_types()

    def get_type_info(self, diagram_type: str) -> Dict[str, Any]:
        """Get information about a specific diagram type."""
        if diagram_type not in self.GENERATORS:
            raise ValueError(f"Unknown diagram type: {diagram_type}")

        config = self.config.get_diagram_type_config(diagram_type)
        generator_class = self.GENERATORS[diagram_type]

        return {
            "type": diagram_type,
            "display_name": config.display_name,
            "description": config.description,
            "enabled": config.enabled,
            "renderer": config.renderer,
            "default_format": config.default_format,
            "available_formats": config.available_formats,
        }

    def get_examples(self, diagram_type: str) -> List[Dict[str, str]]:
        """Get example prompts for a diagram type."""
        return self.config.get_examples(diagram_type)

    def detect_diagram_type(self, prompt: str) -> str:
        """
        Automatically detect the most appropriate diagram type from prompt.

        Args:
            prompt: User's natural language prompt.

        Returns:
            Detected diagram type.
        """
        prompt_lower = prompt.lower()

        # Keywords for each diagram type
        type_keywords = {
            "architecture": [
                "architecture", "infrastructure", "cloud", "aws", "azure", "gcp",
                "kubernetes", "microservices", "deployment", "system design",
                "server", "database", "load balancer", "api gateway"
            ],
            "uml": [
                "uml", "class diagram", "classes", "inheritance", "interface",
                "component diagram", "use case", "activity diagram"
            ],
            "sequence": [
                "sequence", "interaction", "message flow", "api call",
                "request response", "communication", "protocol"
            ],
            "mindmap": [
                "mind map", "mindmap", "brainstorm", "concepts", "ideas",
                "organize thoughts", "topic map", "knowledge map"
            ],
            "flowchart": [
                "flowchart", "flow chart", "process", "workflow", "steps",
                "decision tree", "algorithm", "procedure"
            ],
            "er_diagram": [
                "er diagram", "entity relationship", "database schema",
                "data model", "tables", "entities", "relationships",
                "database design"
            ],
        }

        # Score each type based on keyword matches
        scores = {}
        for dtype, keywords in type_keywords.items():
            score = sum(1 for kw in keywords if kw in prompt_lower)
            if score > 0:
                scores[dtype] = score

        if scores:
            return max(scores, key=scores.get)

        # Default to architecture for generic technical descriptions
        return "architecture"

    def interactive_generate(
        self,
        prompt: str,
        output_name: Optional[str] = None,
        output_format: Optional[str] = None,
        auto_detect_type: bool = True,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Generate diagram with automatic type detection.

        Args:
            prompt: Natural language description.
            output_name: Optional output name.
            output_format: Optional output format.
            auto_detect_type: Whether to auto-detect diagram type.
            **kwargs: Additional arguments.

        Returns:
            Generation results.
        """
        diagram_type = kwargs.pop("diagram_type", None)

        if not diagram_type and auto_detect_type:
            diagram_type = self.detect_diagram_type(prompt)
            logger.info(f"Auto-detected diagram type: {diagram_type}")

        if not diagram_type:
            diagram_type = "architecture"

        return self.generate(
            prompt=prompt,
            diagram_type=diagram_type,
            output_name=output_name,
            output_format=output_format,
            **kwargs,
        )

    def list_generators(self) -> Dict[str, Dict[str, Any]]:
        """List all available generators with their info."""
        result = {}
        for dtype in self.GENERATORS:
            try:
                result[dtype] = self.get_type_info(dtype)
            except Exception as e:
                result[dtype] = {"error": str(e)}
        return result

    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on all components.

        Returns:
            Dictionary with health status of each component.
        """
        status = {
            "engine": "healthy",
            "config": "healthy",
            "llm": "unknown",
            "generators": {},
        }

        # Check LLM
        try:
            if self.llm_client.is_available():
                status["llm"] = "healthy"
            else:
                status["llm"] = "unavailable"
        except Exception as e:
            status["llm"] = f"error: {e}"

        # Check generators
        for dtype in self.GENERATORS:
            try:
                config = self.config.get_diagram_type_config(dtype)
                status["generators"][dtype] = "enabled" if config.enabled else "disabled"
            except Exception as e:
                status["generators"][dtype] = f"error: {e}"

        return status
