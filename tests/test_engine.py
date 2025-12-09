"""Tests for the diagram generation engine."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from src.engine import DiagramEngine
from src.llm.base import LLMResponse


class MockLLMClient:
    """Mock LLM client for testing."""

    def __init__(self, response_content="mock response"):
        self.response_content = response_content

    def invoke(self, prompt, system_prompt=None, **kwargs):
        return LLMResponse(
            content=self.response_content,
            model="mock-model",
            input_tokens=100,
            output_tokens=50,
        )

    def is_available(self):
        return True

    def get_model_info(self):
        return {"model": "mock"}


class TestDiagramEngine:
    """Tests for the DiagramEngine class."""

    def test_initialization(self):
        """Test engine initialization."""
        with patch.object(DiagramEngine, '_create_llm_client', return_value=MockLLMClient()):
            engine = DiagramEngine()
            assert engine is not None
            assert engine.output_dir is not None

    def test_get_available_types(self):
        """Test getting available diagram types."""
        with patch.object(DiagramEngine, '_create_llm_client', return_value=MockLLMClient()):
            engine = DiagramEngine()
            types = engine.get_available_types()
            assert isinstance(types, list)
            assert len(types) > 0

    def test_get_type_info(self):
        """Test getting type information."""
        with patch.object(DiagramEngine, '_create_llm_client', return_value=MockLLMClient()):
            engine = DiagramEngine()
            info = engine.get_type_info("architecture")
            assert "type" in info
            assert "display_name" in info
            assert "renderer" in info

    def test_invalid_diagram_type(self):
        """Test handling invalid diagram type."""
        with patch.object(DiagramEngine, '_create_llm_client', return_value=MockLLMClient()):
            engine = DiagramEngine()
            with pytest.raises(ValueError):
                engine.get_type_info("invalid_type")

    def test_list_generators(self):
        """Test listing all generators."""
        with patch.object(DiagramEngine, '_create_llm_client', return_value=MockLLMClient()):
            engine = DiagramEngine()
            generators = engine.list_generators()
            assert isinstance(generators, dict)
            assert "architecture" in generators
            assert "uml" in generators

    def test_health_check(self):
        """Test health check."""
        with patch.object(DiagramEngine, '_create_llm_client', return_value=MockLLMClient()):
            engine = DiagramEngine()
            status = engine.health_check()
            assert "engine" in status
            assert "config" in status
            assert "llm" in status
            assert "generators" in status


class TestDiagramTypeDetection:
    """Tests for automatic diagram type detection."""

    @pytest.fixture
    def engine(self):
        """Create engine with mock LLM client."""
        with patch.object(DiagramEngine, '_create_llm_client', return_value=MockLLMClient()):
            return DiagramEngine()

    def test_detect_architecture(self, engine):
        """Test architecture detection."""
        prompts = [
            "AWS infrastructure with EC2 and RDS",
            "Microservices architecture with API gateway",
            "Cloud deployment with load balancer",
            "Kubernetes cluster with pods and services",
        ]
        for prompt in prompts:
            detected = engine.detect_diagram_type(prompt)
            assert detected == "architecture", f"Failed for: {prompt}"

    def test_detect_sequence(self, engine):
        """Test sequence diagram detection."""
        prompts = [
            "Sequence of API calls between services",
            "User authentication interaction flow",
            "Request response message flow",
        ]
        for prompt in prompts:
            detected = engine.detect_diagram_type(prompt)
            assert detected == "sequence", f"Failed for: {prompt}"

    def test_detect_uml(self, engine):
        """Test UML diagram detection."""
        prompts = [
            "UML class diagram for e-commerce",
            "Classes with inheritance and interfaces",
            "Component diagram showing modules",
        ]
        for prompt in prompts:
            detected = engine.detect_diagram_type(prompt)
            assert detected == "uml", f"Failed for: {prompt}"

    def test_detect_mindmap(self, engine):
        """Test mind map detection."""
        prompts = [
            "Mind map about project planning",
            "Brainstorm ideas for features",
            "Concept map for learning topics",
        ]
        for prompt in prompts:
            detected = engine.detect_diagram_type(prompt)
            assert detected == "mindmap", f"Failed for: {prompt}"

    def test_detect_flowchart(self, engine):
        """Test flowchart detection."""
        prompts = [
            "Flowchart for user registration",
            "Process workflow for order handling",
            "Decision tree for approval process",
        ]
        for prompt in prompts:
            detected = engine.detect_diagram_type(prompt)
            assert detected == "flowchart", f"Failed for: {prompt}"

    def test_detect_er_diagram(self, engine):
        """Test ER diagram detection."""
        prompts = [
            "ER diagram for blog database",
            "Database schema with tables and relationships",
            "Entity relationship model for users and orders",
        ]
        for prompt in prompts:
            detected = engine.detect_diagram_type(prompt)
            assert detected == "er_diagram", f"Failed for: {prompt}"

    def test_default_detection(self, engine):
        """Test default detection for ambiguous prompts."""
        prompt = "something technical"
        detected = engine.detect_diagram_type(prompt)
        assert detected == "architecture"  # Default


class TestCodeGeneration:
    """Tests for code generation functionality."""

    def test_generate_code_only(self):
        """Test generating only code without rendering."""
        mock_response = """@startuml
actor User
participant Server
User -> Server: Request
@enduml"""

        with patch.object(DiagramEngine, '_create_llm_client', return_value=MockLLMClient(mock_response)):
            engine = DiagramEngine()
            code = engine.generate_code_only(
                prompt="Simple sequence diagram",
                diagram_type="sequence"
            )
            assert "@startuml" in code or "User" in code


class TestExamples:
    """Tests for example retrieval."""

    def test_get_examples(self):
        """Test getting examples for a diagram type."""
        with patch.object(DiagramEngine, '_create_llm_client', return_value=MockLLMClient()):
            engine = DiagramEngine()
            examples = engine.get_examples("architecture")
            assert isinstance(examples, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
