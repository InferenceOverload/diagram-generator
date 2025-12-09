"""
Flowchart generator using Mermaid.

This module generates flowcharts for process documentation
and workflow visualization.
"""

import logging
from typing import Optional, Dict, Any

from .base import MermaidGenerator, DiagramGenerationError

logger = logging.getLogger(__name__)


class FlowchartGenerator(MermaidGenerator):
    """
    Generator for flowcharts using Mermaid.

    Creates process flowcharts, decision trees, and workflow diagrams
    using Mermaid syntax.
    """

    DIAGRAM_TYPE = "flowchart"
    SUPPORTED_FORMATS = ["png", "svg", "pdf"]

    # Node shapes in Mermaid
    NODE_SHAPES = {
        "rectangle": "[]",      # [text]
        "rounded": "()",        # (text)
        "stadium": "([]))",     # ([text])
        "subroutine": "[[]]",   # [[text]]
        "cylindrical": "[()]",  # [(text)]
        "circle": "(())",       # ((text))
        "asymmetric": ">]",     # >text]
        "rhombus": "{}",        # {text}
        "hexagon": "{{}}",      # {{text}}
        "parallelogram": "[/]", # [/text/]
        "trapezoid": "[/\\]",   # [/text\]
    }

    def __init__(
        self,
        output_dir: str = "./output",
        config: Optional[Dict[str, Any]] = None,
        llm_client=None,
        prompt_template: Optional[str] = None,
    ):
        """
        Initialize the flowchart generator.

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
        return """Generate a Mermaid flowchart for the following process:

{user_prompt}

Requirements:
- Start with 'flowchart {direction}'
- Use appropriate node shapes for different step types:
  - [] for process steps
  - {{}} for decisions (yes/no)
  - ([]) for start/end (stadium shape)
  - [()] for database operations
  - (()) for circular connectors
- Show clear flow with arrows (-->)
- Add labels to arrows where needed (-->|label|)
- Use subgraphs for grouping related steps
- Use meaningful node IDs

Mermaid flowchart syntax:
- flowchart {direction} (TB, BT, LR, RL)
- A[Process Step]
- B{{Decision}}
- C([Start/End])
- D[(Database)]
- A --> B
- B -->|Yes| C
- B -->|No| D
- subgraph title
    nodes
end

Node styling (optional):
- style A fill:#f9f,stroke:#333
- classDef className fill:#f9f
- class A,B className

Generate only the Mermaid code, no explanations or markdown."""

    def generate_code(
        self,
        prompt: str,
        direction: str = "TB",
        **kwargs,
    ) -> str:
        """
        Generate flowchart code from prompt.

        Args:
            prompt: User prompt describing the process.
            direction: Flow direction (TB, BT, LR, RL).

        Returns:
            Mermaid code for the flowchart.
        """
        if not self.llm_client:
            raise DiagramGenerationError("LLM client not configured")

        # Build the full prompt
        full_prompt = self.prompt_template.format(
            user_prompt=prompt,
            direction=direction,
        )

        # Get system prompt
        system_prompt = self.config.get("system_prompt", """You are an expert flowchart designer.
Generate only valid Mermaid flowchart code. No explanations, no markdown.
Create clear, logical flowcharts with proper shapes for different step types.
Use decision diamonds for conditionals and appropriate connectors.""")

        # Invoke LLM
        response = self.llm_client.invoke(
            prompt=full_prompt,
            system_prompt=system_prompt,
        )

        # Clean the response
        from ..utils.helpers import clean_llm_response
        code = clean_llm_response(response.content)

        # Ensure proper start
        if not code.strip().startswith("flowchart"):
            code = f"flowchart {direction}\n" + code

        return code

    def get_example_code(self, style: str = "basic") -> str:
        """
        Get example flowchart code.

        Args:
            style: Style of example (basic, decision, subprocess).

        Returns:
            Example Mermaid code.
        """
        examples = {
            "basic": '''flowchart TB
    A([Start]) --> B[Initialize System]
    B --> C[Load Configuration]
    C --> D{Config Valid?}
    D -->|Yes| E[Start Services]
    D -->|No| F[Use Defaults]
    F --> E
    E --> G[Ready]
    G --> H([End])

    style A fill:#90EE90
    style H fill:#90EE90
    style D fill:#FFE4B5''',
            "decision": '''flowchart TD
    A([Customer Request]) --> B{Existing Customer?}
    B -->|Yes| C[Load Profile]
    B -->|No| D[Create Account]
    D --> C
    C --> E{Credit Check}
    E -->|Pass| F[Process Order]
    E -->|Fail| G[Request Payment]
    G --> H{Payment Received?}
    H -->|Yes| F
    H -->|No| I[Cancel Order]
    F --> J[Ship Product]
    J --> K([Order Complete])
    I --> L([Order Cancelled])

    style A fill:#87CEEB
    style K fill:#90EE90
    style L fill:#FFB6C1''',
            "subprocess": '''flowchart TB
    subgraph Input
        A([Start]) --> B[Receive Data]
        B --> C[Validate Format]
    end

    subgraph Processing
        C --> D{Valid?}
        D -->|Yes| E[Transform Data]
        D -->|No| F[Log Error]
        E --> G[Apply Business Rules]
        G --> H[Calculate Results]
    end

    subgraph Output
        H --> I[Format Output]
        I --> J[Store Results]
        F --> K[Generate Error Report]
        J --> L([Success])
        K --> M([Failed])
    end

    style A fill:#90EE90
    style L fill:#90EE90
    style M fill:#FFB6C1''',
            "ci_cd": '''flowchart LR
    subgraph Development
        A[Code Change] --> B[Commit]
        B --> C[Push]
    end

    subgraph CI Pipeline
        C --> D[Trigger Build]
        D --> E[Run Tests]
        E --> F{Tests Pass?}
        F -->|No| G[Notify Developer]
        G --> A
        F -->|Yes| H[Build Artifact]
    end

    subgraph CD Pipeline
        H --> I[Deploy to Staging]
        I --> J[Integration Tests]
        J --> K{Tests Pass?}
        K -->|No| G
        K -->|Yes| L{Manual Approval?}
        L -->|Yes| M[Deploy to Production]
        L -->|No| N[Auto Deploy]
        N --> M
    end

    subgraph Production
        M --> O[Health Check]
        O --> P{Healthy?}
        P -->|Yes| Q([Success])
        P -->|No| R[Rollback]
        R --> S([Rollback Complete])
    end

    style Q fill:#90EE90
    style S fill:#FFE4B5''',
        }

        return examples.get(style, examples["basic"])
