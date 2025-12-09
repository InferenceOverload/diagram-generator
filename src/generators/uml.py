"""
UML diagram generator using PlantUML.

This module generates various UML diagrams including class diagrams,
component diagrams, use case diagrams, and more.
"""

import logging
from typing import Optional, Dict, Any, List

from .base import PlantUMLGenerator, DiagramGenerationError

logger = logging.getLogger(__name__)


class UMLGenerator(PlantUMLGenerator):
    """
    Generator for UML diagrams using PlantUML.

    Supports multiple UML diagram types including:
    - Class diagrams
    - Component diagrams
    - Use case diagrams
    - Activity diagrams
    - State diagrams
    - Object diagrams
    """

    DIAGRAM_TYPE = "uml"
    SUPPORTED_FORMATS = ["png", "svg", "eps", "pdf"]

    # UML subtypes and their PlantUML markers
    SUBTYPES = {
        "class": {
            "marker": "@startuml",
            "description": "Class diagrams showing classes, attributes, methods, and relationships",
            "elements": ["class", "interface", "abstract", "enum", "annotation"],
        },
        "component": {
            "marker": "@startuml",
            "description": "Component diagrams showing system components and dependencies",
            "elements": ["component", "interface", "package", "node"],
        },
        "usecase": {
            "marker": "@startuml",
            "description": "Use case diagrams showing actors and use cases",
            "elements": ["actor", "usecase", "rectangle"],
        },
        "activity": {
            "marker": "@startuml",
            "description": "Activity diagrams showing workflows and processes",
            "elements": ["start", "stop", "if", "while", "fork", "join"],
        },
        "state": {
            "marker": "@startuml",
            "description": "State diagrams showing state transitions",
            "elements": ["state", "[*]", "-->"],
        },
        "object": {
            "marker": "@startuml",
            "description": "Object diagrams showing instances and relationships",
            "elements": ["object", "map"],
        },
    }

    def __init__(
        self,
        output_dir: str = "./output",
        config: Optional[Dict[str, Any]] = None,
        llm_client=None,
        prompt_template: Optional[str] = None,
    ):
        """
        Initialize the UML generator.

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
        return """Generate PlantUML code for the following {subtype} diagram:

{user_prompt}

Requirements:
- Start with @startuml and end with @enduml
- Use proper PlantUML syntax for {subtype} diagrams
- Include appropriate relationships and multiplicities
- Add meaningful labels and notes where appropriate
- Use proper visibility markers (+, -, #, ~) for class members
- Follow UML conventions and best practices

PlantUML {subtype} syntax reference:
{syntax_hints}

Generate only the PlantUML code, no explanations or markdown."""

    def _get_syntax_hints(self, subtype: str) -> str:
        """Get syntax hints for a specific UML subtype."""
        hints = {
            "class": """
- class ClassName { +publicMethod() -privateField }
- interface InterfaceName
- ClassName --|> ParentClass (inheritance)
- ClassA --* ClassB (composition)
- ClassA --o ClassB (aggregation)
- ClassA --> ClassB (association)
- ClassA ..> ClassB (dependency)
""",
            "component": """
- component "Name" as alias
- interface "Interface" as IF
- [Component1] --> [Component2]
- package "Package" { }
- database "DB" as db
""",
            "usecase": """
- actor "User" as user
- usecase "Use Case" as UC1
- user --> UC1
- rectangle "System" { }
- UC1 .> UC2 : <<include>>
- UC1 .> UC3 : <<extend>>
""",
            "activity": """
- start
- stop
- :Activity;
- if (condition?) then (yes)
  :action;
else (no)
  :other action;
endif
- fork
  :Task1;
fork again
  :Task2;
end fork
""",
            "state": """
- [*] --> State1
- State1 --> State2 : event
- State2 --> [*]
- state "State" as S1 { }
""",
            "object": """
- object ObjectName {
  field1 = "value"
  field2 = 123
}
- ObjectA -- ObjectB
""",
        }
        return hints.get(subtype, "")

    def _detect_subtype(self, prompt: str) -> str:
        """Detect the UML subtype from the prompt."""
        prompt_lower = prompt.lower()

        subtype_keywords = {
            "class": ["class diagram", "classes", "inheritance", "attributes", "methods", "oop"],
            "component": ["component", "architecture", "module", "package", "system components"],
            "usecase": ["use case", "actor", "user story", "functionality", "requirements"],
            "activity": ["activity", "workflow", "process", "flowchart", "business process"],
            "state": ["state", "state machine", "transition", "lifecycle"],
            "object": ["object diagram", "instance", "object instance"],
        }

        for subtype, keywords in subtype_keywords.items():
            if any(kw in prompt_lower for kw in keywords):
                return subtype

        return "class"  # Default to class diagram

    def generate_code(
        self,
        prompt: str,
        subtype: Optional[str] = None,
        **kwargs,
    ) -> str:
        """
        Generate UML diagram code from prompt.

        Args:
            prompt: User prompt describing the diagram.
            subtype: UML diagram subtype (class, component, etc.).

        Returns:
            PlantUML code for the diagram.
        """
        if not self.llm_client:
            raise DiagramGenerationError("LLM client not configured")

        # Detect subtype if not specified
        subtype = subtype or self._detect_subtype(prompt)
        syntax_hints = self._get_syntax_hints(subtype)

        # Build the full prompt
        full_prompt = self.prompt_template.format(
            user_prompt=prompt,
            subtype=subtype,
            syntax_hints=syntax_hints,
        )

        # Get system prompt
        system_prompt = self.config.get("system_prompt", """You are an expert UML diagram generator.
Generate only valid PlantUML code. No explanations, no markdown formatting.
Ensure the code is syntactically correct and follows UML conventions.""")

        # Invoke LLM
        response = self.llm_client.invoke(
            prompt=full_prompt,
            system_prompt=system_prompt,
        )

        # Clean the response
        from ..utils.helpers import clean_llm_response
        code = clean_llm_response(response.content)

        # Ensure proper PlantUML markers
        code = self._ensure_markers(code)

        return code

    def _ensure_markers(self, code: str) -> str:
        """Ensure code has proper PlantUML start/end markers."""
        code = code.strip()

        if not code.startswith("@start"):
            code = "@startuml\n" + code
        if not code.endswith("@enduml"):
            code = code + "\n@enduml"

        return code

    def get_supported_subtypes(self) -> List[str]:
        """Get list of supported UML subtypes."""
        return list(self.SUBTYPES.keys())

    def get_subtype_info(self, subtype: str) -> Dict[str, Any]:
        """Get information about a specific subtype."""
        return self.SUBTYPES.get(subtype, {})

    def get_example_code(self, subtype: str = "class") -> str:
        """
        Get example UML code for a specific subtype.

        Args:
            subtype: UML diagram subtype.

        Returns:
            Example PlantUML code.
        """
        examples = {
            "class": '''@startuml
skinparam classAttributeIconSize 0

abstract class Animal {
  -name: String
  -age: int
  +getName(): String
  +makeSound(): void
}

class Dog {
  -breed: String
  +bark(): void
  +fetch(): void
}

class Cat {
  -indoor: boolean
  +meow(): void
  +scratch(): void
}

interface Pet {
  +play(): void
  +feed(): void
}

Animal <|-- Dog
Animal <|-- Cat
Pet <|.. Dog
Pet <|.. Cat

class Owner {
  -name: String
  -pets: List<Pet>
  +addPet(pet: Pet): void
}

Owner "1" *-- "0..*" Pet : owns

@enduml''',
            "component": '''@startuml
skinparam componentStyle uml2

package "Frontend" {
  [Web App] as webapp
  [Mobile App] as mobile
}

package "Backend Services" {
  [API Gateway] as api
  [Auth Service] as auth
  [User Service] as user
  [Order Service] as order
}

package "Data Layer" {
  database "User DB" as userdb
  database "Order DB" as orderdb
  [Cache] as cache
}

webapp --> api
mobile --> api
api --> auth
api --> user
api --> order
user --> userdb
user --> cache
order --> orderdb

@enduml''',
            "usecase": '''@startuml
left to right direction

actor Customer
actor Admin

rectangle "E-Commerce System" {
  usecase "Browse Products" as UC1
  usecase "Add to Cart" as UC2
  usecase "Checkout" as UC3
  usecase "Make Payment" as UC4
  usecase "Track Order" as UC5
  usecase "Manage Products" as UC6
  usecase "View Reports" as UC7

  Customer --> UC1
  Customer --> UC2
  Customer --> UC3
  Customer --> UC5
  UC3 ..> UC4 : <<include>>

  Admin --> UC6
  Admin --> UC7
}

@enduml''',
            "activity": '''@startuml
start

:User submits order;

if (Items in stock?) then (yes)
  :Reserve inventory;
  :Process payment;

  if (Payment successful?) then (yes)
    :Create shipment;
    :Send confirmation email;
    :Update order status;
  else (no)
    :Release inventory;
    :Send payment failure notification;
  endif
else (no)
  :Add to backorder queue;
  :Notify user of delay;
endif

stop

@enduml''',
            "state": '''@startuml
[*] --> Draft

Draft --> Submitted : submit()
Submitted --> UnderReview : assign_reviewer()
UnderReview --> Approved : approve()
UnderReview --> Rejected : reject()
UnderReview --> Draft : request_changes()
Approved --> Published : publish()
Rejected --> Draft : revise()
Published --> Archived : archive()
Archived --> [*]

state UnderReview {
  [*] --> Reviewing
  Reviewing --> NeedsRevision : issues_found()
  NeedsRevision --> Reviewing : resubmit()
  Reviewing --> Ready : no_issues()
  Ready --> [*]
}

@enduml''',
        }

        return examples.get(subtype, examples["class"])
