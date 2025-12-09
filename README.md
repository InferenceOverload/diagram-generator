# Diagram-as-Code Generator

Generate technical diagrams from natural language prompts using AI (AWS Bedrock) and diagram-as-code libraries.

## Features

- **AI-Powered Generation**: Convert natural language descriptions into professional diagrams
- **Multiple Diagram Types**:
  - Technical Architecture Diagrams (AWS, Azure, GCP, Kubernetes)
  - UML Diagrams (Class, Component, Use Case, Activity, State)
  - Sequence Diagrams
  - Mind Maps
  - Flowcharts
  - Entity-Relationship Diagrams
- **Flexible Configuration**: Comprehensive YAML configuration with full documentation
- **Multiple Renderers**: Support for `diagrams` library, PlantUML, and Mermaid
- **Multiple Output Formats**: PNG, SVG, PDF, and more

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/diagram-generator.git
cd diagram-generator

# Install dependencies
pip install -r requirements.txt

# Or install as a package
pip install -e .
```

### Prerequisites

1. **AWS Credentials**: Configure AWS credentials for Bedrock access
   ```bash
   aws configure
   # Or set environment variables
   export AWS_ACCESS_KEY_ID=your_key
   export AWS_SECRET_ACCESS_KEY=your_secret
   export AWS_DEFAULT_REGION=us-east-1
   ```

2. **Graphviz** (for architecture diagrams):
   ```bash
   # Ubuntu/Debian
   sudo apt-get install graphviz

   # macOS
   brew install graphviz

   # Windows
   choco install graphviz
   ```

### Usage

#### Command Line

```bash
# Generate an architecture diagram
python main.py generate -t architecture -p "A microservices architecture with API Gateway, user service, order service, and PostgreSQL database"

# Generate a sequence diagram
python main.py generate -t sequence -p "User authentication flow: user enters credentials, frontend calls auth API, API validates with database, returns JWT token"

# Generate with auto-detection
python main.py generate -p "Create a mind map about software development lifecycle"

# List available diagram types
python main.py list-types

# Start interactive mode
python main.py interactive

# Show examples
python main.py examples -t uml
```

#### Python API

```python
from src.engine import DiagramEngine

# Initialize the engine
engine = DiagramEngine()

# Generate a diagram
result = engine.generate(
    prompt="A web application with load balancer, 3 web servers, and a database cluster",
    diagram_type="architecture",
    output_format="png"
)

if result["success"]:
    print(f"Diagram saved to: {result['files']['diagram']}")

# Auto-detect diagram type
result = engine.interactive_generate(
    prompt="Class diagram for an e-commerce system with User, Product, Order, and Payment classes"
)

# Generate only code (no rendering)
code = engine.generate_code_only(
    prompt="OAuth2 authentication sequence",
    diagram_type="sequence"
)
print(code)
```

## Configuration

The application uses a comprehensive YAML configuration file (`config/config.yaml`). Key sections include:

### LLM Configuration

```yaml
llm:
  provider: "bedrock"
  bedrock:
    region: "us-east-1"
    model_id: "anthropic.claude-3-sonnet-20240229-v1:0"
    max_tokens: 4096
    temperature: 0.3
```

### Diagram Types

Each diagram type can be configured individually:

```yaml
diagram_types:
  architecture:
    enabled: true
    renderer: "diagrams"
    default_format: "png"
    default_direction: "LR"
    supported_providers:
      - "aws"
      - "azure"
      - "gcp"
      - "kubernetes"
```

### Environment Variables

Override configuration with environment variables:

- `DIAGRAM_AWS_REGION`: AWS region for Bedrock
- `DIAGRAM_MODEL_ID`: Bedrock model ID
- `DIAGRAM_AWS_PROFILE`: AWS credentials profile
- `DIAGRAM_OUTPUT_DIR`: Output directory for diagrams
- `DIAGRAM_LOG_LEVEL`: Logging level

## Supported Diagram Types

### 1. Architecture Diagrams

Generate cloud infrastructure and system architecture diagrams using the `diagrams` library.

**Supported providers**: AWS, Azure, GCP, Kubernetes, On-premise, Generic, Programming, SaaS

```bash
python main.py generate -t architecture -p "AWS serverless architecture with API Gateway, Lambda, DynamoDB, and S3"
```

### 2. UML Diagrams

Generate various UML diagrams using PlantUML:
- Class diagrams
- Component diagrams
- Use case diagrams
- Activity diagrams
- State diagrams

```bash
python main.py generate -t uml -p "Class diagram for a banking system with Account, Customer, and Transaction classes"
```

### 3. Sequence Diagrams

Generate interaction diagrams showing message flows between components.

```bash
python main.py generate -t sequence -p "API request flow: client sends request to gateway, gateway authenticates, forwards to service, service queries database"
```

### 4. Mind Maps

Generate hierarchical concept maps for brainstorming and organization.

```bash
python main.py generate -t mindmap -p "Software development topics including frontend, backend, databases, and DevOps"
```

### 5. Flowcharts

Generate process and workflow diagrams.

```bash
python main.py generate -t flowchart -p "User registration process with email verification and profile setup"
```

### 6. ER Diagrams

Generate database schema diagrams.

```bash
python main.py generate -t er_diagram -p "E-commerce database with users, products, orders, and reviews tables"
```

## Project Structure

```
diagram-generator/
├── config/
│   └── config.yaml          # Main configuration file
├── src/
│   ├── __init__.py
│   ├── engine.py            # Main diagram generation engine
│   ├── cli.py               # Command-line interface
│   ├── generators/          # Diagram generators
│   │   ├── base.py          # Base generator class
│   │   ├── architecture.py  # Architecture diagram generator
│   │   ├── uml.py           # UML diagram generator
│   │   ├── sequence.py      # Sequence diagram generator
│   │   ├── mindmap.py       # Mind map generator
│   │   ├── flowchart.py     # Flowchart generator
│   │   ├── er_diagram.py    # ER diagram generator
│   │   ├── plantuml_renderer.py  # PlantUML rendering
│   │   └── mermaid_renderer.py   # Mermaid rendering
│   ├── llm/                 # LLM integration
│   │   ├── base.py          # Base LLM client interface
│   │   └── bedrock.py       # AWS Bedrock client
│   └── utils/               # Utilities
│       ├── config.py        # Configuration loader
│       └── helpers.py       # Helper functions
├── output/                  # Generated diagrams
├── examples/                # Example prompts and diagrams
├── main.py                  # Entry point
├── requirements.txt         # Dependencies
├── setup.py                 # Package setup
└── README.md               # This file
```

## Examples

### Architecture Diagram Example

**Prompt**: "A three-tier web application with load balancer, web servers, application servers, and database with read replicas"

**Generated Code**:
```python
from diagrams import Diagram, Cluster
from diagrams.aws.network import ELB
from diagrams.aws.compute import EC2
from diagrams.aws.database import RDS

with Diagram("Three-Tier Architecture", show=False):
    lb = ELB("Load Balancer")

    with Cluster("Web Tier"):
        web = [EC2("Web1"), EC2("Web2")]

    with Cluster("App Tier"):
        app = [EC2("App1"), EC2("App2")]

    with Cluster("Database"):
        db_primary = RDS("Primary")
        db_replica = RDS("Replica")
        db_primary - db_replica

    lb >> web >> app >> db_primary
```

### Sequence Diagram Example

**Prompt**: "User login with JWT authentication"

**Generated Code**:
```plantuml
@startuml
actor User
participant "Frontend" as FE
participant "Auth API" as Auth
database "User DB" as DB

User -> FE: Enter credentials
FE -> Auth: POST /login
Auth -> DB: Validate credentials
DB --> Auth: User data
Auth --> FE: JWT Token
FE --> User: Login successful
@enduml
```

## Troubleshooting

### Common Issues

1. **AWS Credentials Error**
   ```
   Error: Unable to locate credentials
   ```
   Solution: Configure AWS credentials using `aws configure` or environment variables.

2. **Graphviz Not Found**
   ```
   Error: "dot" not found in path
   ```
   Solution: Install Graphviz and ensure it's in your PATH.

3. **Model Access Denied**
   ```
   Error: AccessDeniedException
   ```
   Solution: Enable the model in AWS Bedrock console and check IAM permissions.

### Debug Mode

Enable verbose logging for troubleshooting:

```bash
python main.py --verbose generate -p "Your prompt"
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the LICENSE file for details.
