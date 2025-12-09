"""
Mind map generator using PlantUML.

This module generates mind maps for brainstorming and concept visualization.
"""

import logging
from typing import Optional, Dict, Any

from .base import PlantUMLGenerator, DiagramGenerationError

logger = logging.getLogger(__name__)


class MindMapGenerator(PlantUMLGenerator):
    """
    Generator for mind maps using PlantUML.

    Creates hierarchical mind maps for brainstorming, concept mapping,
    and information organization.
    """

    DIAGRAM_TYPE = "mindmap"
    SUPPORTED_FORMATS = ["png", "svg", "eps", "pdf"]

    # Color schemes for mind maps
    COLOR_SCHEMES = {
        "default": ["#4299E1", "#48BB78", "#ED8936", "#9F7AEA", "#F56565", "#38B2AC"],
        "pastel": ["#B5E4CA", "#FFE5B4", "#DDA0DD", "#ADD8E6", "#FFB6C1", "#98FB98"],
        "vibrant": ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7", "#DDA0DD"],
        "monochrome": ["#2D3748", "#4A5568", "#718096", "#A0AEC0", "#CBD5E0", "#E2E8F0"],
        "earth": ["#8B4513", "#DAA520", "#228B22", "#4682B4", "#CD853F", "#2F4F4F"],
        "ocean": ["#001F3F", "#0074D9", "#7FDBFF", "#39CCCC", "#3D9970", "#2ECC40"],
    }

    def __init__(
        self,
        output_dir: str = "./output",
        config: Optional[Dict[str, Any]] = None,
        llm_client=None,
        prompt_template: Optional[str] = None,
    ):
        """
        Initialize the mind map generator.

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
        return """Generate a PlantUML mind map for the following concept:

{user_prompt}

Requirements:
- Start with @startmindmap and end with @endmindmap
- Use * for root (center), ** for level 1, *** for level 2, etc.
- Organize information hierarchically with clear relationships
- Keep node labels concise (1-4 words per node)
- Group related concepts together
- Maximum depth: {max_depth} levels
- Balance the branches for visual appeal

PlantUML mind map syntax:
- * Root Node
- ** First Level Branch
- *** Second Level Item
- **** Third Level Detail
- Use + for right side, - for left side to control placement
- Use [#color] after * to set node colors
- Use _ before text for boxed nodes: *_ Boxed Node
- Use : for multiline: * First line\\nsecond line

Tips:
- Start with main categories as first-level branches
- Add details and sub-topics at deeper levels
- Use parallel structure for sibling nodes
- Keep the hierarchy logical and intuitive

Generate only the PlantUML code, no explanations or markdown."""

    def generate_code(
        self,
        prompt: str,
        max_depth: int = 5,
        color_scheme: str = "default",
        **kwargs,
    ) -> str:
        """
        Generate mind map code from prompt.

        Args:
            prompt: User prompt describing the mind map topic.
            max_depth: Maximum depth levels for the map.
            color_scheme: Color scheme to use.

        Returns:
            PlantUML code for the mind map.
        """
        if not self.llm_client:
            raise DiagramGenerationError("LLM client not configured")

        # Build the full prompt
        full_prompt = self.prompt_template.format(
            user_prompt=prompt,
            max_depth=max_depth,
        )

        # Get system prompt
        system_prompt = self.config.get("system_prompt", """You are an expert mind map designer.
Generate only valid PlantUML mind map code. No explanations, no markdown.
Create well-organized, visually balanced mind maps with clear hierarchies.
Use concise labels and logical groupings.""")

        # Invoke LLM
        response = self.llm_client.invoke(
            prompt=full_prompt,
            system_prompt=system_prompt,
        )

        # Clean the response
        from ..utils.helpers import clean_llm_response
        code = clean_llm_response(response.content)

        # Ensure proper markers
        code = self._ensure_markers(code)

        # Apply color scheme if configured
        colors = self.COLOR_SCHEMES.get(color_scheme, self.COLOR_SCHEMES["default"])
        if "style" not in code.lower():
            code = self._add_styling(code, colors)

        return code

    def _ensure_markers(self, code: str) -> str:
        """Ensure code has proper PlantUML mind map markers."""
        code = code.strip()

        if not code.startswith("@startmindmap"):
            code = "@startmindmap\n" + code
        if not code.endswith("@endmindmap"):
            code = code + "\n@endmindmap"

        return code

    def _add_styling(self, code: str, colors: list) -> str:
        """Add styling to the mind map."""
        style_block = """
<style>
mindmapDiagram {
    node {
        BackgroundColor white
        FontColor black
        LineColor #333333
    }
    rootNode {
        BackgroundColor """ + colors[0] + """
        FontColor white
        LineThickness 2.0
    }
    :depth(1) {
        BackgroundColor """ + colors[1] + """
    }
    :depth(2) {
        BackgroundColor """ + colors[2] + """
    }
    :depth(3) {
        BackgroundColor """ + colors[3] + """
    }
    :depth(4) {
        BackgroundColor """ + colors[4] + """
    }
}
</style>
"""
        # Insert style after @startmindmap
        lines = code.split('\n')
        for i, line in enumerate(lines):
            if line.strip() == "@startmindmap":
                lines.insert(i + 1, style_block)
                break

        return '\n'.join(lines)

    def get_example_code(self, style: str = "technology") -> str:
        """
        Get example mind map code.

        Args:
            style: Style of example (technology, project, learning).

        Returns:
            Example PlantUML code.
        """
        examples = {
            "technology": '''@startmindmap
<style>
mindmapDiagram {
    rootNode {
        BackgroundColor #4299E1
        FontColor white
    }
    :depth(1) {
        BackgroundColor #48BB78
    }
    :depth(2) {
        BackgroundColor #ED8936
    }
}
</style>

* Software Development
** Frontend
*** Frameworks
**** React
**** Vue
**** Angular
*** Styling
**** CSS
**** Tailwind
**** Sass
*** State Management
**** Redux
**** MobX
** Backend
*** Languages
**** Python
**** Node.js
**** Go
*** Databases
**** PostgreSQL
**** MongoDB
**** Redis
*** APIs
**** REST
**** GraphQL
** DevOps
*** CI/CD
**** GitHub Actions
**** Jenkins
*** Containers
**** Docker
**** Kubernetes
*** Cloud
**** AWS
**** GCP
**** Azure

@endmindmap''',
            "project": '''@startmindmap
* Project Planning
** Requirements
*** Functional
**** User Stories
**** Acceptance Criteria
*** Non-Functional
**** Performance
**** Security
**** Scalability
** Design
*** Architecture
**** System Design
**** Data Model
*** UI/UX
**** Wireframes
**** Prototypes
** Development
*** Sprints
**** Sprint 1
**** Sprint 2
**** Sprint 3
*** Code Review
*** Testing
**** Unit Tests
**** Integration Tests
** Deployment
*** Staging
*** Production
*** Monitoring
** Documentation
*** Technical Docs
*** User Guide
*** API Reference

@endmindmap''',
            "learning": '''@startmindmap
* Machine Learning
** Supervised Learning
*** Classification
**** Decision Trees
**** Random Forest
**** SVM
**** Neural Networks
*** Regression
**** Linear
**** Polynomial
**** Ridge/Lasso
** Unsupervised Learning
*** Clustering
**** K-Means
**** Hierarchical
**** DBSCAN
*** Dimensionality Reduction
**** PCA
**** t-SNE
**** UMAP
** Deep Learning
*** Architectures
**** CNN
**** RNN/LSTM
**** Transformers
*** Applications
**** Computer Vision
**** NLP
**** Speech
** Tools & Frameworks
*** Python Libraries
**** Scikit-learn
**** TensorFlow
**** PyTorch
*** Platforms
**** Jupyter
**** Colab
**** SageMaker

@endmindmap''',
        }

        return examples.get(style, examples["technology"])
