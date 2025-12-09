"""
Architecture diagram generator using the 'diagrams' library.

This module generates cloud infrastructure and system architecture
diagrams using Python's diagrams library.
"""

import os
import logging
from typing import Optional, Dict, Any

from .base import PythonDiagramGenerator, DiagramGenerationError

logger = logging.getLogger(__name__)


class ArchitectureGenerator(PythonDiagramGenerator):
    """
    Generator for technical architecture diagrams.

    Uses the 'diagrams' Python library to create cloud infrastructure
    and system architecture diagrams with icons from various providers.
    """

    DIAGRAM_TYPE = "architecture"
    RENDERER = "diagrams"
    CODE_EXTENSION = ".py"
    SUPPORTED_FORMATS = ["png", "svg", "pdf", "dot"]

    # Available providers and their common node types
    PROVIDERS = {
        "aws": [
            "compute", "database", "network", "storage", "integration",
            "analytics", "security", "ml", "management", "devtools"
        ],
        "azure": [
            "compute", "database", "network", "storage", "integration",
            "analytics", "security", "ml", "devops", "identity"
        ],
        "gcp": [
            "compute", "database", "network", "storage", "analytics",
            "security", "ml", "devtools", "operations"
        ],
        "kubernetes": [
            "compute", "network", "storage", "rbac", "group",
            "controlplane", "infra", "podconfig", "others"
        ],
        "onprem": [
            "compute", "database", "network", "queue", "storage",
            "container", "client", "security", "monitoring"
        ],
        "generic": [
            "compute", "database", "network", "storage", "os",
            "virtualization", "device", "blank"
        ],
        "programming": [
            "framework", "language", "runtime"
        ],
        "saas": [
            "analytics", "cdn", "chat", "identity", "logging",
            "media", "recommendation", "social"
        ],
    }

    def __init__(
        self,
        output_dir: str = "./output",
        config: Optional[Dict[str, Any]] = None,
        llm_client=None,
        prompt_template: Optional[str] = None,
    ):
        """
        Initialize the architecture generator.

        Args:
            output_dir: Directory for output files.
            config: Configuration dictionary.
            llm_client: LLM client for code generation.
            prompt_template: Template for prompts to LLM.
        """
        super().__init__(output_dir, config)
        self.llm_client = llm_client
        self.prompt_template = prompt_template or self._default_prompt_template()

    def _default_prompt_template(self) -> str:
        """Get the default prompt template."""
        return """Generate a Python diagram using the 'diagrams' library for the following system:

{user_prompt}

Requirements:
- Use the 'diagrams' library (from diagrams import Diagram, Cluster, Edge)
- Import appropriate node types from diagrams.{provider} modules
- Group related components using Cluster
- Use Edge for custom connections if needed
- Set filename="{output_name}" and show=False in Diagram constructor
- Set outformat="{output_format}" in Diagram constructor
- Use direction="{direction}" for layout
- Use graph_attr for styling if appropriate

Available providers: aws, azure, gcp, k8s, onprem, generic, programming, saas

Example imports:
from diagrams import Diagram, Cluster, Edge
from diagrams.aws.compute import EC2, Lambda
from diagrams.aws.database import RDS, DynamoDB
from diagrams.aws.network import ELB, Route53

Generate only the Python code, no explanations or markdown."""

    def _detect_provider(self, prompt: str) -> str:
        """Detect the most likely cloud provider from the prompt."""
        prompt_lower = prompt.lower()

        provider_keywords = {
            "aws": ["aws", "amazon", "ec2", "s3", "lambda", "dynamodb", "rds", "eks", "ecs"],
            "azure": ["azure", "microsoft", "cosmos", "blob storage", "aks", "app service"],
            "gcp": ["gcp", "google cloud", "bigquery", "cloud run", "gke", "firestore"],
            "kubernetes": ["kubernetes", "k8s", "pod", "deployment", "service mesh", "helm"],
            "onprem": ["on-prem", "on premise", "bare metal", "physical", "datacenter"],
        }

        for provider, keywords in provider_keywords.items():
            if any(kw in prompt_lower for kw in keywords):
                return provider

        return "generic"

    def generate_code(
        self,
        prompt: str,
        output_name: str = "architecture",
        output_format: str = "png",
        direction: str = "LR",
        provider: Optional[str] = None,
        **kwargs,
    ) -> str:
        """
        Generate architecture diagram code from prompt.

        Args:
            prompt: User prompt describing the architecture.
            output_name: Name for output file.
            output_format: Output format.
            direction: Graph direction (LR, TB, etc.).
            provider: Cloud provider to use.

        Returns:
            Python code for generating the diagram.
        """
        if not self.llm_client:
            raise DiagramGenerationError("LLM client not configured")

        # Detect provider if not specified
        provider = provider or self._detect_provider(prompt)

        # Build the full prompt
        full_prompt = self.prompt_template.format(
            user_prompt=prompt,
            provider=provider,
            output_name=output_name,
            output_format=output_format,
            direction=direction,
        )

        # Get system prompt from config if available
        system_prompt = self.config.get("system_prompt", """You are an expert diagram generator.
Generate only valid, executable Python code using the diagrams library.
No explanations, no markdown formatting - just the code.""")

        # Invoke LLM
        response = self.llm_client.invoke(
            prompt=full_prompt,
            system_prompt=system_prompt,
        )

        # Clean the response
        from ..utils.helpers import clean_llm_response
        code = clean_llm_response(response.content)

        # Ensure output path is absolute
        output_path = os.path.join(self.output_dir, output_name)
        code = self._fix_output_path(code, output_path, output_format)

        return code

    def _fix_output_path(self, code: str, output_path: str, output_format: str) -> str:
        """Ensure the code uses the correct output path."""
        import re

        # Fix filename in Diagram constructor
        pattern = r'(Diagram\s*\([^)]*filename\s*=\s*["\'])([^"\']+)(["\'])'
        replacement = f'\\1{output_path}\\3'
        code = re.sub(pattern, replacement, code)

        # If no filename specified, try to add it
        if "filename=" not in code and "Diagram(" in code:
            code = code.replace(
                "Diagram(",
                f'Diagram(filename="{output_path}", outformat="{output_format}", ',
                1
            )

        # Ensure show=False
        if "show=True" in code:
            code = code.replace("show=True", "show=False")

        return code

    def render(
        self,
        code: str,
        output_path: str,
        output_format: str = "png",
    ) -> str:
        """
        Render architecture diagram by executing Python code.

        Args:
            code: Python code to execute.
            output_path: Output path without extension.
            output_format: Output format.

        Returns:
            Path to the generated diagram.
        """
        # Execute the code
        success, output = self.execute_code(code)

        if not success:
            raise DiagramGenerationError(f"Code execution failed: {output}")

        # Find the generated file
        expected_file = f"{output_path}.{output_format}"
        if os.path.exists(expected_file):
            return expected_file

        # Look for any generated diagram file
        base_name = os.path.basename(output_path)
        dir_path = os.path.dirname(output_path) or self.output_dir

        for ext in self.SUPPORTED_FORMATS:
            potential_file = os.path.join(dir_path, f"{base_name}.{ext}")
            if os.path.exists(potential_file):
                return potential_file

        raise DiagramGenerationError(
            f"Diagram file not found after execution. Expected: {expected_file}"
        )

    def get_example_code(self, style: str = "simple") -> str:
        """
        Get example architecture diagram code.

        Args:
            style: Style of example (simple, microservices, serverless).

        Returns:
            Example Python code.
        """
        examples = {
            "simple": '''from diagrams import Diagram, Cluster
from diagrams.aws.compute import EC2
from diagrams.aws.database import RDS
from diagrams.aws.network import ELB

with Diagram("Simple Web Architecture", filename="output/simple_web", show=False):
    lb = ELB("Load Balancer")

    with Cluster("Web Servers"):
        web_servers = [EC2("Web1"), EC2("Web2"), EC2("Web3")]

    db = RDS("Database")

    lb >> web_servers >> db
''',
            "microservices": '''from diagrams import Diagram, Cluster, Edge
from diagrams.aws.compute import ECS
from diagrams.aws.database import RDS, ElastiCache
from diagrams.aws.network import ELB, APIGateway
from diagrams.aws.integration import SQS

with Diagram("Microservices Architecture", filename="output/microservices", show=False, direction="TB"):
    api_gw = APIGateway("API Gateway")

    with Cluster("Services"):
        with Cluster("User Service"):
            user_svc = ECS("Users")
            user_db = RDS("User DB")

        with Cluster("Order Service"):
            order_svc = ECS("Orders")
            order_db = RDS("Order DB")

        with Cluster("Product Service"):
            product_svc = ECS("Products")
            product_cache = ElastiCache("Cache")

    queue = SQS("Event Queue")

    api_gw >> user_svc >> user_db
    api_gw >> order_svc >> order_db
    api_gw >> product_svc >> product_cache

    order_svc >> Edge(label="events") >> queue
    queue >> user_svc
''',
            "serverless": '''from diagrams import Diagram, Cluster
from diagrams.aws.compute import Lambda
from diagrams.aws.database import DynamoDB
from diagrams.aws.network import APIGateway
from diagrams.aws.storage import S3
from diagrams.aws.integration import SNS

with Diagram("Serverless Architecture", filename="output/serverless", show=False):
    api = APIGateway("API Gateway")

    with Cluster("Lambda Functions"):
        create_fn = Lambda("Create")
        read_fn = Lambda("Read")
        update_fn = Lambda("Update")
        delete_fn = Lambda("Delete")

    db = DynamoDB("DynamoDB")
    storage = S3("S3 Bucket")
    notifications = SNS("SNS")

    api >> [create_fn, read_fn, update_fn, delete_fn]
    [create_fn, update_fn, delete_fn] >> db
    read_fn >> db
    create_fn >> storage
    [create_fn, update_fn, delete_fn] >> notifications
''',
        }

        return examples.get(style, examples["simple"])
