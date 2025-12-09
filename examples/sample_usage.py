#!/usr/bin/env python3
"""
Sample usage examples for the Diagram-as-Code Generator.

This file demonstrates various ways to use the diagram generator
programmatically.
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engine import DiagramEngine


def example_architecture_diagram():
    """Generate an architecture diagram."""
    print("\n=== Architecture Diagram Example ===\n")

    engine = DiagramEngine()

    result = engine.generate(
        prompt="""
        A three-tier web application architecture with:
        - Load balancer at the front
        - 3 web servers in an auto-scaling group
        - 2 application servers
        - Primary database with read replica
        - Redis cache
        - S3 bucket for static assets
        """,
        diagram_type="architecture",
        output_name="sample_architecture",
        output_format="png",
    )

    if result["success"]:
        print(f"Architecture diagram saved to: {result['files']['diagram']}")
    else:
        print(f"Failed: {result['error']}")

    return result


def example_sequence_diagram():
    """Generate a sequence diagram."""
    print("\n=== Sequence Diagram Example ===\n")

    engine = DiagramEngine()

    result = engine.generate(
        prompt="""
        User authentication sequence:
        1. User enters username and password on the login page
        2. Frontend validates input locally
        3. Frontend sends credentials to Auth API
        4. Auth API queries User Database
        5. Database returns user record
        6. Auth API generates JWT token
        7. Auth API returns token to Frontend
        8. Frontend stores token and redirects to dashboard
        """,
        diagram_type="sequence",
        output_name="sample_sequence",
        output_format="png",
    )

    if result["success"]:
        print(f"Sequence diagram saved to: {result['files']['diagram']}")
    else:
        print(f"Failed: {result['error']}")

    return result


def example_uml_class_diagram():
    """Generate a UML class diagram."""
    print("\n=== UML Class Diagram Example ===\n")

    engine = DiagramEngine()

    result = engine.generate(
        prompt="""
        Class diagram for a library management system:

        - Library class with name, address, and methods to add/remove books
        - Book class with ISBN, title, author, status (available/borrowed)
        - Member class with ID, name, email, borrowedBooks list
        - Librarian class extending Member with additional admin methods
        - Loan class with loanDate, dueDate, returnDate, book, member

        Relationships:
        - Library has many Books (composition)
        - Library has many Members (aggregation)
        - Member can borrow many Books (association)
        - Loan connects Member and Book
        """,
        diagram_type="uml",
        output_name="sample_uml_class",
        output_format="png",
    )

    if result["success"]:
        print(f"UML diagram saved to: {result['files']['diagram']}")
    else:
        print(f"Failed: {result['error']}")

    return result


def example_mindmap():
    """Generate a mind map."""
    print("\n=== Mind Map Example ===\n")

    engine = DiagramEngine()

    result = engine.generate(
        prompt="""
        Mind map about Cloud Computing covering:

        - Infrastructure as a Service (IaaS)
          - Virtual Machines
          - Storage
          - Networking

        - Platform as a Service (PaaS)
          - Container Services
          - Serverless Functions
          - Managed Databases

        - Software as a Service (SaaS)
          - Email Services
          - CRM Systems
          - Collaboration Tools

        - Cloud Providers
          - AWS
          - Azure
          - Google Cloud
          - Others

        - Best Practices
          - Security
          - Cost Optimization
          - High Availability
        """,
        diagram_type="mindmap",
        output_name="sample_mindmap",
        output_format="png",
    )

    if result["success"]:
        print(f"Mind map saved to: {result['files']['diagram']}")
    else:
        print(f"Failed: {result['error']}")

    return result


def example_flowchart():
    """Generate a flowchart."""
    print("\n=== Flowchart Example ===\n")

    engine = DiagramEngine()

    result = engine.generate(
        prompt="""
        Flowchart for order processing:

        1. Start: Receive Order
        2. Validate order details
        3. Decision: Is order valid?
           - No: Send error notification, End
           - Yes: Continue
        4. Check inventory
        5. Decision: Items in stock?
           - No: Add to backorder queue, Notify customer, End
           - Yes: Continue
        6. Reserve inventory
        7. Process payment
        8. Decision: Payment successful?
           - No: Release inventory, Notify payment failure, End
           - Yes: Continue
        9. Create shipment
        10. Send confirmation email
        11. End: Order Complete
        """,
        diagram_type="flowchart",
        output_name="sample_flowchart",
        output_format="png",
    )

    if result["success"]:
        print(f"Flowchart saved to: {result['files']['diagram']}")
    else:
        print(f"Failed: {result['error']}")

    return result


def example_er_diagram():
    """Generate an ER diagram."""
    print("\n=== ER Diagram Example ===\n")

    engine = DiagramEngine()

    result = engine.generate(
        prompt="""
        ER diagram for a music streaming service:

        Entities:
        - User: id (PK), username, email, subscription_type, created_at
        - Artist: id (PK), name, bio, verified, follower_count
        - Album: id (PK), artist_id (FK), title, release_date, genre
        - Song: id (PK), album_id (FK), title, duration, track_number
        - Playlist: id (PK), user_id (FK), name, is_public, created_at
        - PlaylistSong: playlist_id (FK), song_id (FK), added_at
        - UserFollow: user_id (FK), artist_id (FK), followed_at
        - PlayHistory: id (PK), user_id (FK), song_id (FK), played_at

        Relationships:
        - Artist has many Albums
        - Album has many Songs
        - User has many Playlists
        - Playlist has many Songs (many-to-many)
        - User follows many Artists (many-to-many)
        - User has play history for Songs
        """,
        diagram_type="er_diagram",
        output_name="sample_er_diagram",
        output_format="png",
    )

    if result["success"]:
        print(f"ER diagram saved to: {result['files']['diagram']}")
    else:
        print(f"Failed: {result['error']}")

    return result


def example_auto_detect():
    """Demonstrate automatic diagram type detection."""
    print("\n=== Auto-Detection Example ===\n")

    engine = DiagramEngine()

    prompts = [
        "AWS architecture with Lambda, API Gateway, and DynamoDB",
        "Class diagram for User and Order with inheritance",
        "Authentication flow between client and server",
        "Mind map about programming languages",
        "Database schema for blog with posts and comments",
    ]

    for prompt in prompts:
        detected = engine.detect_diagram_type(prompt)
        print(f"Prompt: '{prompt[:50]}...'")
        print(f"Detected type: {detected}\n")


def example_code_only():
    """Generate only the diagram code without rendering."""
    print("\n=== Code-Only Generation Example ===\n")

    engine = DiagramEngine()

    code = engine.generate_code_only(
        prompt="Simple REST API with client, server, and database",
        diagram_type="sequence",
    )

    print("Generated PlantUML code:")
    print("-" * 40)
    print(code)
    print("-" * 40)

    return code


def main():
    """Run all examples."""
    print("=" * 60)
    print("Diagram-as-Code Generator - Sample Usage")
    print("=" * 60)

    # Note: These examples require AWS Bedrock access
    # Comment out examples you don't want to run

    # Show auto-detection (doesn't require LLM)
    example_auto_detect()

    # The following examples require AWS Bedrock credentials
    # Uncomment to run:

    # example_architecture_diagram()
    # example_sequence_diagram()
    # example_uml_class_diagram()
    # example_mindmap()
    # example_flowchart()
    # example_er_diagram()
    # example_code_only()

    print("\nDone! Check the output/ directory for generated diagrams.")


if __name__ == "__main__":
    main()
