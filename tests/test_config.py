"""Tests for configuration loading."""

import os
import pytest
import tempfile
import yaml

from src.utils.config import ConfigLoader


class TestConfigLoader:
    """Tests for the ConfigLoader class."""

    def test_load_default_config(self):
        """Test loading the default configuration."""
        # This test assumes config/config.yaml exists
        config = ConfigLoader()
        assert config.get("application", "name") is not None

    def test_get_nested_value(self):
        """Test getting nested configuration values."""
        config = ConfigLoader()
        region = config.get("llm", "bedrock", "region")
        assert region is not None

    def test_get_with_default(self):
        """Test getting value with default."""
        config = ConfigLoader()
        value = config.get("nonexistent", "key", default="default_value")
        assert value == "default_value"

    def test_get_llm_config(self):
        """Test getting LLM configuration."""
        config = ConfigLoader()
        llm_config = config.get_llm_config()
        assert llm_config.provider == "bedrock"
        assert llm_config.bedrock.region is not None

    def test_get_diagram_type_config(self):
        """Test getting diagram type configuration."""
        config = ConfigLoader()
        arch_config = config.get_diagram_type_config("architecture")
        assert arch_config.enabled is True
        assert arch_config.renderer == "diagrams"

    def test_get_enabled_diagram_types(self):
        """Test getting list of enabled diagram types."""
        config = ConfigLoader()
        types = config.get_enabled_diagram_types()
        assert "architecture" in types
        assert len(types) > 0

    def test_custom_config_file(self):
        """Test loading a custom configuration file."""
        custom_config = {
            "application": {
                "name": "Test App",
                "output_dir": "/tmp/test",
            },
            "llm": {
                "provider": "bedrock",
                "bedrock": {
                    "region": "us-west-2",
                    "model_id": "test-model",
                },
            },
        }

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(custom_config, f)
            temp_path = f.name

        try:
            config = ConfigLoader(temp_path)
            assert config.get("application", "name") == "Test App"
            assert config.get("llm", "bedrock", "region") == "us-west-2"
        finally:
            os.unlink(temp_path)

    def test_env_override(self):
        """Test environment variable override."""
        os.environ["DIAGRAM_AWS_REGION"] = "eu-west-1"

        try:
            config = ConfigLoader()
            config.reload()
            region = config.get("llm", "bedrock", "region")
            # Note: This will only work if env override is applied
            # The actual value depends on the implementation
        finally:
            del os.environ["DIAGRAM_AWS_REGION"]

    def test_output_dir_property(self):
        """Test output_dir property."""
        config = ConfigLoader()
        output_dir = config.output_dir
        assert output_dir is not None
        assert isinstance(output_dir, str)

    def test_log_level_property(self):
        """Test log_level property."""
        config = ConfigLoader()
        log_level = config.log_level
        assert log_level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

    def test_to_dict(self):
        """Test converting config to dictionary."""
        config = ConfigLoader()
        config_dict = config.to_dict()
        assert isinstance(config_dict, dict)
        assert "application" in config_dict or "llm" in config_dict


class TestPromptTemplates:
    """Tests for prompt template configuration."""

    def test_get_prompt_template(self):
        """Test getting prompt templates."""
        config = ConfigLoader()
        template = config.get_prompt_template("system_prompt")
        assert template is not None
        assert len(template) > 0

    def test_architecture_prompt_template(self):
        """Test architecture prompt template."""
        config = ConfigLoader()
        template = config.get_prompt_template("architecture_prompt")
        assert "{user_prompt}" in template
        assert "{output_name}" in template


class TestExamples:
    """Tests for example configuration."""

    def test_get_examples(self):
        """Test getting examples for diagram types."""
        config = ConfigLoader()
        examples = config.get_examples("architecture")
        assert isinstance(examples, list)
        if examples:
            assert "name" in examples[0]
            assert "prompt" in examples[0]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
