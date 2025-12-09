"""
Sequence diagram generator using PlantUML.

This module generates sequence diagrams showing interactions
between components over time.
"""

import logging
from typing import Optional, Dict, Any

from .base import PlantUMLGenerator, DiagramGenerationError

logger = logging.getLogger(__name__)


class SequenceGenerator(PlantUMLGenerator):
    """
    Generator for sequence diagrams using PlantUML.

    Creates diagrams showing the interaction between components/actors
    over time, including message flows, activation bars, and lifelines.
    """

    DIAGRAM_TYPE = "sequence"
    SUPPORTED_FORMATS = ["png", "svg", "eps", "pdf"]

    # Participant types supported by PlantUML
    PARTICIPANT_TYPES = [
        "participant",  # Default box
        "actor",        # Stick figure
        "boundary",     # UI boundary
        "control",      # Control logic
        "entity",       # Data entity
        "database",     # Database cylinder
        "collections",  # Multiple instances
        "queue",        # Message queue
    ]

    def __init__(
        self,
        output_dir: str = "./output",
        config: Optional[Dict[str, Any]] = None,
        llm_client=None,
        prompt_template: Optional[str] = None,
    ):
        """
        Initialize the sequence diagram generator.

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
        return """Generate a PlantUML sequence diagram for the following interaction:

{user_prompt}

Requirements:
- Start with @startuml and end with @enduml
- Define all participants at the top with appropriate types
- Show clear message flows with arrows:
  - -> for synchronous calls
  - --> for asynchronous calls
  - ->> for response messages
- Include return messages where appropriate
- Use activation bars to show processing time
- Add notes for important clarifications
- Use alt/else blocks for conditional flows
- Use loop blocks for repeated actions
- Use group blocks for logical grouping
{autonumber}

Participant types available: participant, actor, boundary, control, entity, database, collections, queue

PlantUML sequence diagram syntax:
- participant "Name" as alias
- actor User
- A -> B : message
- activate B / deactivate B
- A -> B ++ : activate with call
- return response
- alt condition
    A -> B : action
else other
    A -> C : other action
end
- loop N times
    A -> B : repeated action
end
- note left of A : note text
- group Logical Group
    A -> B : grouped action
end

Generate only the PlantUML code, no explanations or markdown."""

    def generate_code(
        self,
        prompt: str,
        autonumber: bool = True,
        **kwargs,
    ) -> str:
        """
        Generate sequence diagram code from prompt.

        Args:
            prompt: User prompt describing the sequence.
            autonumber: Whether to auto-number messages.

        Returns:
            PlantUML code for the sequence diagram.
        """
        if not self.llm_client:
            raise DiagramGenerationError("LLM client not configured")

        autonumber_hint = "- Use 'autonumber' to automatically number messages" if autonumber else ""

        # Build the full prompt
        full_prompt = self.prompt_template.format(
            user_prompt=prompt,
            autonumber=autonumber_hint,
        )

        # Get system prompt
        system_prompt = self.config.get("system_prompt", """You are an expert sequence diagram generator.
Generate only valid PlantUML sequence diagram code. No explanations, no markdown.
Focus on clear message flows and proper activation/deactivation of participants.""")

        # Invoke LLM
        response = self.llm_client.invoke(
            prompt=full_prompt,
            system_prompt=system_prompt,
        )

        # Clean the response
        from ..utils.helpers import clean_llm_response
        code = clean_llm_response(response.content)

        # Ensure proper markers and add autonumber if requested
        code = self._ensure_markers(code)
        if autonumber and "autonumber" not in code:
            code = self._add_autonumber(code)

        return code

    def _ensure_markers(self, code: str) -> str:
        """Ensure code has proper PlantUML start/end markers."""
        code = code.strip()

        if not code.startswith("@startuml"):
            code = "@startuml\n" + code
        if not code.endswith("@enduml"):
            code = code + "\n@enduml"

        return code

    def _add_autonumber(self, code: str) -> str:
        """Add autonumber directive after @startuml."""
        lines = code.split('\n')
        for i, line in enumerate(lines):
            if line.strip() == "@startuml":
                lines.insert(i + 1, "autonumber")
                break
        return '\n'.join(lines)

    def get_example_code(self, style: str = "basic") -> str:
        """
        Get example sequence diagram code.

        Args:
            style: Style of example (basic, auth, api, microservices).

        Returns:
            Example PlantUML code.
        """
        examples = {
            "basic": '''@startuml
autonumber

actor User
participant "Web App" as webapp
participant "API Server" as api
database "Database" as db

User -> webapp : Open application
activate webapp

webapp -> api : GET /data
activate api

api -> db : Query data
activate db
db --> api : Return results
deactivate db

api --> webapp : JSON response
deactivate api

webapp --> User : Display data
deactivate webapp

@enduml''',
            "auth": '''@startuml
autonumber

actor User
participant "Client App" as client
participant "Auth Server" as auth
participant "Resource Server" as resource
database "User DB" as db

User -> client : Login request
activate client

client -> auth : POST /oauth/token\\n(credentials)
activate auth

auth -> db : Validate credentials
activate db
db --> auth : User info
deactivate db

alt Valid credentials
    auth --> client : Access token + Refresh token
    client -> resource : GET /api/data\\n(Bearer token)
    activate resource
    resource -> auth : Validate token
    auth --> resource : Token valid
    resource --> client : Protected data
    deactivate resource
    client --> User : Display data
else Invalid credentials
    auth --> client : 401 Unauthorized
    client --> User : Show error
end

deactivate auth
deactivate client

@enduml''',
            "api": '''@startuml
autonumber

participant "Client" as client
participant "API Gateway" as gateway
participant "Load Balancer" as lb
participant "Service A" as svcA
participant "Service B" as svcB
queue "Message Queue" as queue
database "Database" as db

client -> gateway : API Request
activate gateway

gateway -> gateway : Validate API Key
gateway -> gateway : Rate Limiting

gateway -> lb : Forward Request
activate lb

lb -> svcA : Route to Service A
activate svcA

svcA -> db : Read Data
activate db
db --> svcA : Data
deactivate db

svcA -> queue : Publish Event
activate queue
queue --> svcA : ACK
deactivate queue

par Async Processing
    queue -> svcB : Consume Event
    activate svcB
    svcB -> svcB : Process Event
    deactivate svcB
end

svcA --> lb : Response
deactivate svcA

lb --> gateway : Response
deactivate lb

gateway --> client : API Response
deactivate gateway

@enduml''',
            "microservices": '''@startuml
autonumber

actor Customer
participant "Web UI" as ui
participant "API Gateway" as gateway
participant "Order Service" as order
participant "Inventory Service" as inventory
participant "Payment Service" as payment
participant "Notification Service" as notify
queue "Event Bus" as events
database "Order DB" as orderdb

Customer -> ui : Place Order
activate ui

ui -> gateway : POST /orders
activate gateway

gateway -> order : Create Order
activate order

order -> inventory : Check Availability
activate inventory
inventory --> order : Items Available
deactivate inventory

order -> orderdb : Save Order (Pending)
activate orderdb
orderdb --> order : Order ID
deactivate orderdb

order -> payment : Process Payment
activate payment

alt Payment Success
    payment --> order : Payment Confirmed
    deactivate payment

    order -> orderdb : Update Status (Confirmed)
    order -> events : OrderConfirmed Event
    activate events

    events -> inventory : Reserve Items
    events -> notify : Send Confirmation
    activate notify
    notify --> Customer : Email Notification
    deactivate notify

    deactivate events
    order --> gateway : Order Confirmed
else Payment Failed
    payment --> order : Payment Failed
    order -> orderdb : Update Status (Failed)
    order --> gateway : Order Failed
end

deactivate order
gateway --> ui : Response
deactivate gateway

ui --> Customer : Order Status
deactivate ui

@enduml''',
        }

        return examples.get(style, examples["basic"])
