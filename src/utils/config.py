"""
Configuration loader for the Diagram-as-Code Generator.

This module handles loading and validating YAML configuration files,
providing type-safe access to configuration values.
"""

import os
import logging
from pathlib import Path
from typing import Any, Dict, Optional, List
from dataclasses import dataclass, field

import yaml

logger = logging.getLogger(__name__)


@dataclass
class BedrockConfig:
    """AWS Bedrock configuration."""
    region: str = "us-east-1"
    model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0"
    max_tokens: int = 4096
    temperature: float = 0.3
    top_p: float = 0.9
    profile_name: Optional[str] = None
    timeout: int = 120
    max_retries: int = 3


@dataclass
class LLMConfig:
    """LLM configuration."""
    provider: str = "bedrock"
    bedrock: BedrockConfig = field(default_factory=BedrockConfig)


@dataclass
class DiagramTypeConfig:
    """Configuration for a specific diagram type."""
    enabled: bool = True
    display_name: str = ""
    description: str = ""
    renderer: str = ""
    default_format: str = "png"
    available_formats: List[str] = field(default_factory=lambda: ["png", "svg"])
    default_direction: str = "LR"
    graph_attr: Dict[str, str] = field(default_factory=dict)
    style: Dict[str, Any] = field(default_factory=dict)
    subtypes: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OutputConfig:
    """Output configuration."""
    default_format: str = "png"
    dpi: int = 150
    scale: float = 1.0
    save_code: bool = True
    save_metadata: bool = True


@dataclass
class ExecutionConfig:
    """Code execution configuration."""
    enabled: bool = True
    timeout: int = 60
    max_retries: int = 2
    sandbox: bool = True
    validate_code: bool = True


class ConfigLoader:
    """
    Loads and manages configuration from YAML files.

    Provides a hierarchical configuration system with defaults,
    environment variable overrides, and runtime modifications.
    """

    DEFAULT_CONFIG_PATH = "config/config.yaml"

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the configuration loader.

        Args:
            config_path: Path to the YAML configuration file.
                        If None, uses the default path.
        """
        self._config: Dict[str, Any] = {}
        self._config_path = config_path or self._find_config_path()
        self._load_config()

    def _find_config_path(self) -> str:
        """Find the configuration file path."""
        # Check multiple locations
        search_paths = [
            self.DEFAULT_CONFIG_PATH,
            os.path.join(os.path.dirname(__file__), "..", "..", "config", "config.yaml"),
            os.path.expanduser("~/.diagram-generator/config.yaml"),
            "/etc/diagram-generator/config.yaml",
        ]

        for path in search_paths:
            if os.path.exists(path):
                return path

        # Return default path even if it doesn't exist
        return self.DEFAULT_CONFIG_PATH

    def _load_config(self) -> None:
        """Load configuration from YAML file."""
        if os.path.exists(self._config_path):
            try:
                with open(self._config_path, "r") as f:
                    self._config = yaml.safe_load(f) or {}
                logger.info(f"Loaded configuration from {self._config_path}")
            except yaml.YAMLError as e:
                logger.error(f"Error parsing YAML configuration: {e}")
                self._config = {}
            except Exception as e:
                logger.error(f"Error loading configuration: {e}")
                self._config = {}
        else:
            logger.warning(f"Configuration file not found: {self._config_path}")
            self._config = {}

        # Apply environment variable overrides
        self._apply_env_overrides()

    def _apply_env_overrides(self) -> None:
        """Apply environment variable overrides to configuration."""
        env_mappings = {
            "DIAGRAM_AWS_REGION": ("llm", "bedrock", "region"),
            "DIAGRAM_MODEL_ID": ("llm", "bedrock", "model_id"),
            "DIAGRAM_AWS_PROFILE": ("llm", "bedrock", "profile_name"),
            "DIAGRAM_OUTPUT_DIR": ("application", "output_dir"),
            "DIAGRAM_LOG_LEVEL": ("application", "log_level"),
        }

        for env_var, config_path in env_mappings.items():
            value = os.environ.get(env_var)
            if value:
                self._set_nested(config_path, value)
                logger.debug(f"Applied environment override: {env_var}")

    def _set_nested(self, path: tuple, value: Any) -> None:
        """Set a nested configuration value."""
        current = self._config
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[path[-1]] = value

    def get(self, *keys: str, default: Any = None) -> Any:
        """
        Get a configuration value by key path.

        Args:
            *keys: Key path to the configuration value.
            default: Default value if key not found.

        Returns:
            The configuration value or default.

        Example:
            config.get("llm", "bedrock", "model_id")
        """
        current = self._config
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current

    def get_llm_config(self) -> LLMConfig:
        """Get LLM configuration as a dataclass."""
        llm_dict = self.get("llm", default={})
        bedrock_dict = llm_dict.get("bedrock", {})

        return LLMConfig(
            provider=llm_dict.get("provider", "bedrock"),
            bedrock=BedrockConfig(
                region=bedrock_dict.get("region", "us-east-1"),
                model_id=bedrock_dict.get("model_id", "anthropic.claude-3-sonnet-20240229-v1:0"),
                max_tokens=bedrock_dict.get("max_tokens", 4096),
                temperature=bedrock_dict.get("temperature", 0.3),
                top_p=bedrock_dict.get("top_p", 0.9),
                profile_name=bedrock_dict.get("profile_name"),
                timeout=bedrock_dict.get("timeout", 120),
                max_retries=bedrock_dict.get("max_retries", 3),
            )
        )

    def get_diagram_type_config(self, diagram_type: str) -> DiagramTypeConfig:
        """Get configuration for a specific diagram type."""
        type_config = self.get("diagram_types", diagram_type, default={})

        return DiagramTypeConfig(
            enabled=type_config.get("enabled", True),
            display_name=type_config.get("display_name", diagram_type.title()),
            description=type_config.get("description", ""),
            renderer=type_config.get("renderer", ""),
            default_format=type_config.get("default_format", "png"),
            available_formats=type_config.get("available_formats", ["png", "svg"]),
            default_direction=type_config.get("default_direction", "LR"),
            graph_attr=type_config.get("graph_attr", {}),
            style=type_config.get("style", {}),
            subtypes=type_config.get("subtypes", {}),
        )

    def get_enabled_diagram_types(self) -> List[str]:
        """Get list of enabled diagram types."""
        diagram_types = self.get("diagram_types", default={})
        return [
            name for name, config in diagram_types.items()
            if isinstance(config, dict) and config.get("enabled", True)
        ]

    def get_prompt_template(self, template_name: str) -> str:
        """Get a prompt template by name."""
        return self.get("prompt_templates", template_name, default="")

    def get_output_config(self) -> OutputConfig:
        """Get output configuration."""
        output_dict = self.get("output", default={})
        quality = output_dict.get("quality", {})

        return OutputConfig(
            default_format=output_dict.get("default_format", "png"),
            dpi=quality.get("dpi", 150),
            scale=quality.get("scale", 1.0),
            save_code=output_dict.get("save_code", True),
            save_metadata=output_dict.get("save_metadata", True),
        )

    def get_execution_config(self) -> ExecutionConfig:
        """Get execution configuration."""
        exec_dict = self.get("execution", default={})

        return ExecutionConfig(
            enabled=exec_dict.get("enabled", True),
            timeout=exec_dict.get("timeout", 60),
            max_retries=exec_dict.get("max_retries", 2),
            sandbox=exec_dict.get("sandbox", True),
            validate_code=exec_dict.get("validate_code", True),
        )

    def get_examples(self, diagram_type: str) -> List[Dict[str, str]]:
        """Get example prompts for a diagram type."""
        return self.get("examples", diagram_type, default=[])

    @property
    def output_dir(self) -> str:
        """Get the output directory path."""
        return self.get("application", "output_dir", default="./output")

    @property
    def log_level(self) -> str:
        """Get the logging level."""
        return self.get("application", "log_level", default="INFO")

    def reload(self) -> None:
        """Reload configuration from file."""
        self._load_config()

    def to_dict(self) -> Dict[str, Any]:
        """Return the full configuration as a dictionary."""
        return self._config.copy()
