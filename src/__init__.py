"""
Diagram-as-Code Generator

A Python application that generates technical diagrams from natural language prompts
using LLM (AWS Bedrock) and various diagram rendering libraries.

Supported diagram types:
- Technical Architecture Diagrams (using 'diagrams' library)
- UML Diagrams (using PlantUML)
- Sequence Diagrams (using PlantUML)
- Mind Maps (using PlantUML/Mermaid)
- Flowcharts (using Mermaid)
- ER Diagrams (using Mermaid)
"""

__version__ = "1.0.0"
__author__ = "Diagram-as-Code Team"

from .engine import DiagramEngine
from .utils.config import ConfigLoader

__all__ = ["DiagramEngine", "ConfigLoader", "__version__"]
