"""
Entity-Relationship diagram generator using Mermaid.

This module generates ER diagrams for database schema visualization.
"""

import logging
from typing import Optional, Dict, Any

from .base import MermaidGenerator, DiagramGenerationError

logger = logging.getLogger(__name__)


class ERDiagramGenerator(MermaidGenerator):
    """
    Generator for Entity-Relationship diagrams using Mermaid.

    Creates database schema diagrams showing entities, attributes,
    and relationships between tables.
    """

    DIAGRAM_TYPE = "er_diagram"
    SUPPORTED_FORMATS = ["png", "svg", "pdf"]

    # Relationship cardinalities in Mermaid ER diagrams
    CARDINALITIES = {
        "one_to_one": "||--||",
        "one_to_many": "||--o{",
        "many_to_one": "}o--||",
        "many_to_many": "}o--o{",
        "one_to_zero_or_more": "||--o{",
        "zero_or_one_to_one": "|o--||",
        "zero_or_one_to_many": "|o--o{",
    }

    # Common data types
    DATA_TYPES = [
        "string", "varchar", "text", "char",
        "int", "integer", "bigint", "smallint",
        "float", "double", "decimal", "numeric",
        "boolean", "bool",
        "date", "datetime", "timestamp", "time",
        "uuid", "guid",
        "json", "jsonb",
        "blob", "binary",
    ]

    def __init__(
        self,
        output_dir: str = "./output",
        config: Optional[Dict[str, Any]] = None,
        llm_client=None,
        prompt_template: Optional[str] = None,
    ):
        """
        Initialize the ER diagram generator.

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
        return """Generate a Mermaid ER diagram for the following data model:

{user_prompt}

Requirements:
- Start with 'erDiagram'
- Define all entities with their attributes
- Use appropriate data types (string, int, datetime, etc.)
- Show relationships with proper cardinality:
  - ||--|| for one-to-one
  - ||--o{{ for one-to-many
  - }}o--o{{ for many-to-many
  - |o--|| for zero-or-one to one
- Mark primary keys with PK
- Mark foreign keys with FK
- Add relationship labels where helpful

Mermaid ER diagram syntax:
erDiagram
    ENTITY1 ||--o{{ ENTITY2 : "has many"
    ENTITY1 {{
        type attribute_name PK
        type attribute_name FK
        type attribute_name
    }}

Example:
erDiagram
    CUSTOMER ||--o{{ ORDER : places
    CUSTOMER {{
        int id PK
        string name
        string email
    }}
    ORDER {{
        int id PK
        int customer_id FK
        datetime order_date
        decimal total
    }}

Common data types: string, int, bigint, float, decimal, boolean, date, datetime, timestamp, uuid, json, text

Generate only the Mermaid code, no explanations or markdown."""

    def generate_code(
        self,
        prompt: str,
        show_attributes: bool = True,
        **kwargs,
    ) -> str:
        """
        Generate ER diagram code from prompt.

        Args:
            prompt: User prompt describing the data model.
            show_attributes: Whether to show entity attributes.

        Returns:
            Mermaid code for the ER diagram.
        """
        if not self.llm_client:
            raise DiagramGenerationError("LLM client not configured")

        # Build the full prompt
        full_prompt = self.prompt_template.format(
            user_prompt=prompt,
        )

        # Get system prompt
        system_prompt = self.config.get("system_prompt", """You are an expert database designer.
Generate only valid Mermaid ER diagram code. No explanations, no markdown.
Create well-normalized database schemas with proper relationships and data types.
Always include primary keys and foreign keys where appropriate.""")

        # Invoke LLM
        response = self.llm_client.invoke(
            prompt=full_prompt,
            system_prompt=system_prompt,
        )

        # Clean the response
        from ..utils.helpers import clean_llm_response
        code = clean_llm_response(response.content)

        # Ensure proper start
        if not code.strip().startswith("erDiagram"):
            code = "erDiagram\n" + code

        return code

    def get_example_code(self, style: str = "ecommerce") -> str:
        """
        Get example ER diagram code.

        Args:
            style: Style of example (ecommerce, blog, inventory).

        Returns:
            Example Mermaid code.
        """
        examples = {
            "ecommerce": '''erDiagram
    CUSTOMER ||--o{ ORDER : places
    CUSTOMER {
        int id PK
        string first_name
        string last_name
        string email UK
        string phone
        datetime created_at
    }

    ORDER ||--|{ ORDER_ITEM : contains
    ORDER {
        int id PK
        int customer_id FK
        datetime order_date
        string status
        decimal subtotal
        decimal tax
        decimal total
        string shipping_address
    }

    PRODUCT ||--o{ ORDER_ITEM : "ordered in"
    PRODUCT {
        int id PK
        int category_id FK
        string name
        string description
        decimal price
        int stock_quantity
        string sku UK
    }

    ORDER_ITEM {
        int id PK
        int order_id FK
        int product_id FK
        int quantity
        decimal unit_price
        decimal line_total
    }

    CATEGORY ||--o{ PRODUCT : contains
    CATEGORY {
        int id PK
        string name
        string description
        int parent_id FK
    }

    CUSTOMER ||--o{ REVIEW : writes
    PRODUCT ||--o{ REVIEW : "has"
    REVIEW {
        int id PK
        int customer_id FK
        int product_id FK
        int rating
        text comment
        datetime created_at
    }''',
            "blog": '''erDiagram
    USER ||--o{ POST : writes
    USER ||--o{ COMMENT : writes
    USER {
        int id PK
        string username UK
        string email UK
        string password_hash
        string display_name
        text bio
        string avatar_url
        datetime created_at
        boolean is_active
    }

    POST ||--o{ COMMENT : has
    POST ||--o{ POST_TAG : "tagged with"
    POST {
        int id PK
        int author_id FK
        string title
        string slug UK
        text content
        text excerpt
        string status
        datetime published_at
        datetime created_at
        datetime updated_at
        int view_count
    }

    COMMENT {
        int id PK
        int post_id FK
        int author_id FK
        int parent_id FK
        text content
        datetime created_at
        boolean is_approved
    }

    TAG ||--o{ POST_TAG : "applied to"
    TAG {
        int id PK
        string name UK
        string slug UK
        text description
    }

    POST_TAG {
        int post_id PK,FK
        int tag_id PK,FK
    }

    USER ||--o{ USER_FOLLOW : follows
    USER ||--o{ USER_FOLLOW : "followed by"
    USER_FOLLOW {
        int follower_id PK,FK
        int following_id PK,FK
        datetime created_at
    }''',
            "inventory": '''erDiagram
    WAREHOUSE ||--o{ INVENTORY : stores
    WAREHOUSE {
        int id PK
        string name
        string code UK
        string address
        string city
        string country
        int capacity
        boolean is_active
    }

    PRODUCT ||--o{ INVENTORY : "stocked in"
    PRODUCT {
        int id PK
        int supplier_id FK
        string sku UK
        string name
        text description
        string unit
        decimal cost
        decimal price
        int min_stock_level
        int max_stock_level
    }

    INVENTORY {
        int id PK
        int warehouse_id FK
        int product_id FK
        int quantity
        string location
        datetime last_updated
    }

    SUPPLIER ||--o{ PRODUCT : supplies
    SUPPLIER ||--o{ PURCHASE_ORDER : "receives"
    SUPPLIER {
        int id PK
        string name
        string contact_name
        string email
        string phone
        string address
        int lead_time_days
    }

    PURCHASE_ORDER ||--|{ PO_LINE_ITEM : contains
    PURCHASE_ORDER {
        int id PK
        int supplier_id FK
        int warehouse_id FK
        string po_number UK
        datetime order_date
        datetime expected_date
        string status
        decimal total
    }

    PRODUCT ||--o{ PO_LINE_ITEM : "ordered in"
    PO_LINE_ITEM {
        int id PK
        int po_id FK
        int product_id FK
        int quantity_ordered
        int quantity_received
        decimal unit_cost
    }

    INVENTORY ||--o{ STOCK_MOVEMENT : "tracked by"
    STOCK_MOVEMENT {
        int id PK
        int inventory_id FK
        string movement_type
        int quantity
        string reference_type
        int reference_id
        datetime created_at
        string notes
    }''',
        }

        return examples.get(style, examples["ecommerce"])
