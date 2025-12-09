"""
Command-line interface for the Diagram-as-Code Generator.

This module provides a rich CLI for generating diagrams from natural
language prompts.
"""

import os
import sys
import argparse
import logging
from typing import Optional, List

from .engine import DiagramEngine
from . import __version__

logger = logging.getLogger(__name__)


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser for the CLI."""
    parser = argparse.ArgumentParser(
        prog="diagram-generator",
        description="Generate technical diagrams from natural language prompts using AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate an architecture diagram
  %(prog)s generate -t architecture -p "A microservices architecture with API Gateway, 3 services, and a database"

  # Generate a sequence diagram
  %(prog)s generate -t sequence -p "User authentication flow with OAuth2"

  # Generate with auto-detection
  %(prog)s generate -p "Create a mind map about machine learning concepts"

  # List available diagram types
  %(prog)s list-types

  # Show examples for a diagram type
  %(prog)s examples -t uml

  # Interactive mode
  %(prog)s interactive

For more information, visit: https://github.com/yourusername/diagram-generator
        """,
    )

    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    parser.add_argument(
        "-c", "--config",
        help="Path to configuration file",
        default=None,
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose output",
    )

    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress all output except errors",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Generate command
    gen_parser = subparsers.add_parser(
        "generate",
        help="Generate a diagram from a prompt",
        aliases=["gen", "g"],
    )
    gen_parser.add_argument(
        "-p", "--prompt",
        required=True,
        help="Natural language description of the diagram",
    )
    gen_parser.add_argument(
        "-t", "--type",
        choices=["architecture", "uml", "sequence", "mindmap", "flowchart", "er_diagram", "auto"],
        default="auto",
        help="Type of diagram to generate (default: auto-detect)",
    )
    gen_parser.add_argument(
        "-o", "--output",
        help="Output filename (without extension)",
    )
    gen_parser.add_argument(
        "-f", "--format",
        choices=["png", "svg", "pdf"],
        default="png",
        help="Output format (default: png)",
    )
    gen_parser.add_argument(
        "--no-code",
        action="store_true",
        help="Don't save the generated code",
    )
    gen_parser.add_argument(
        "--no-metadata",
        action="store_true",
        help="Don't save metadata",
    )
    gen_parser.add_argument(
        "--code-only",
        action="store_true",
        help="Only generate code, don't render diagram",
    )

    # List types command
    list_parser = subparsers.add_parser(
        "list-types",
        help="List available diagram types",
        aliases=["list", "ls"],
    )

    # Examples command
    examples_parser = subparsers.add_parser(
        "examples",
        help="Show example prompts for a diagram type",
        aliases=["ex"],
    )
    examples_parser.add_argument(
        "-t", "--type",
        choices=["architecture", "uml", "sequence", "mindmap", "flowchart", "er_diagram"],
        required=True,
        help="Diagram type to show examples for",
    )

    # Interactive command
    interactive_parser = subparsers.add_parser(
        "interactive",
        help="Start interactive mode",
        aliases=["i"],
    )

    # Render command (render existing code)
    render_parser = subparsers.add_parser(
        "render",
        help="Render existing diagram code to an image",
        aliases=["r"],
    )
    render_parser.add_argument(
        "-i", "--input",
        required=True,
        help="Path to diagram code file",
    )
    render_parser.add_argument(
        "-t", "--type",
        choices=["architecture", "uml", "sequence", "mindmap", "flowchart", "er_diagram"],
        required=True,
        help="Type of diagram",
    )
    render_parser.add_argument(
        "-o", "--output",
        help="Output filename (without extension)",
    )
    render_parser.add_argument(
        "-f", "--format",
        choices=["png", "svg", "pdf"],
        default="png",
        help="Output format",
    )

    # Health check command
    health_parser = subparsers.add_parser(
        "health",
        help="Check system health and configuration",
    )

    return parser


def cmd_generate(args, engine: DiagramEngine) -> int:
    """Handle the generate command."""
    diagram_type = args.type if args.type != "auto" else None

    if args.code_only:
        # Only generate code
        try:
            if diagram_type is None:
                diagram_type = engine.detect_diagram_type(args.prompt)
                print(f"Detected diagram type: {diagram_type}")

            code = engine.generate_code_only(args.prompt, diagram_type)
            print("\n--- Generated Code ---\n")
            print(code)
            print("\n--- End Code ---\n")
            return 0
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1

    # Full generation
    result = engine.interactive_generate(
        prompt=args.prompt,
        diagram_type=diagram_type,
        output_name=args.output,
        output_format=args.format,
        save_code=not args.no_code,
        save_metadata=not args.no_metadata,
        quiet=args.quiet if hasattr(args, 'quiet') else False,
    )

    if result["success"]:
        print(f"\nDiagram generated successfully!")
        print(f"Type: {result['diagram_type']}")
        if "diagram" in result.get("files", {}):
            print(f"Diagram: {result['files']['diagram']}")
        if "code" in result.get("files", {}):
            print(f"Code: {result['files']['code']}")
        if "metadata" in result.get("files", {}):
            print(f"Metadata: {result['files']['metadata']}")
        return 0
    else:
        print(f"\nDiagram generation failed: {result.get('error')}", file=sys.stderr)
        return 1


def cmd_list_types(args, engine: DiagramEngine) -> int:
    """Handle the list-types command."""
    print("\nAvailable Diagram Types:\n")
    print("-" * 60)

    for dtype, info in engine.list_generators().items():
        if "error" in info:
            status = f"[ERROR: {info['error']}]"
        elif info.get("enabled", True):
            status = "[ENABLED]"
        else:
            status = "[DISABLED]"

        print(f"\n{dtype}")
        print(f"  Status: {status}")
        if "display_name" in info:
            print(f"  Name: {info['display_name']}")
        if "description" in info:
            print(f"  Description: {info['description']}")
        if "renderer" in info:
            print(f"  Renderer: {info['renderer']}")
        if "available_formats" in info:
            print(f"  Formats: {', '.join(info['available_formats'])}")

    print("\n" + "-" * 60)
    return 0


def cmd_examples(args, engine: DiagramEngine) -> int:
    """Handle the examples command."""
    examples = engine.get_examples(args.type)

    print(f"\nExample prompts for {args.type} diagrams:\n")
    print("-" * 60)

    if examples:
        for i, example in enumerate(examples, 1):
            print(f"\n{i}. {example.get('name', 'Example')}")
            print(f"   Prompt: \"{example.get('prompt', '')}\"")
    else:
        print("\nNo examples configured for this diagram type.")
        print("You can add examples in the configuration file.")

    # Also show example code
    try:
        generator = engine._get_generator(args.type)
        if hasattr(generator, "get_example_code"):
            print("\n\nExample generated code:")
            print("-" * 60)
            print(generator.get_example_code())
    except Exception:
        pass

    print("\n" + "-" * 60)
    return 0


def cmd_interactive(args, engine: DiagramEngine) -> int:
    """Handle the interactive command."""
    print("\n" + "=" * 60)
    print("Diagram-as-Code Generator - Interactive Mode")
    print("=" * 60)
    print("\nAvailable commands:")
    print("  /types    - List available diagram types")
    print("  /format   - Change output format (png, svg, pdf)")
    print("  /type     - Set diagram type")
    print("  /help     - Show this help")
    print("  /quit     - Exit interactive mode")
    print("\nEnter a description to generate a diagram.\n")

    current_type = "auto"
    current_format = "png"

    while True:
        try:
            prompt = input(f"[{current_type}|{current_format}] > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return 0

        if not prompt:
            continue

        # Handle commands
        if prompt.startswith("/"):
            cmd = prompt[1:].lower().split()

            if cmd[0] in ("quit", "exit", "q"):
                print("Goodbye!")
                return 0
            elif cmd[0] == "types":
                cmd_list_types(args, engine)
            elif cmd[0] == "format":
                if len(cmd) > 1 and cmd[1] in ("png", "svg", "pdf"):
                    current_format = cmd[1]
                    print(f"Output format set to: {current_format}")
                else:
                    print("Usage: /format <png|svg|pdf>")
            elif cmd[0] == "type":
                if len(cmd) > 1:
                    valid_types = ["auto"] + list(engine.GENERATORS.keys())
                    if cmd[1] in valid_types:
                        current_type = cmd[1]
                        print(f"Diagram type set to: {current_type}")
                    else:
                        print(f"Invalid type. Available: {', '.join(valid_types)}")
                else:
                    print(f"Usage: /type <{'|'.join(['auto'] + list(engine.GENERATORS.keys()))}>")
            elif cmd[0] == "help":
                print("\nCommands:")
                print("  /types    - List available diagram types")
                print("  /format   - Change output format")
                print("  /type     - Set diagram type")
                print("  /quit     - Exit")
            else:
                print(f"Unknown command: {cmd[0]}")
            continue

        # Generate diagram
        print("\nGenerating diagram...")
        diagram_type = current_type if current_type != "auto" else None

        result = engine.interactive_generate(
            prompt=prompt,
            diagram_type=diagram_type,
            output_format=current_format,
        )

        if result["success"]:
            print(f"Success! Generated {result['diagram_type']} diagram")
            if "diagram" in result.get("files", {}):
                print(f"Saved to: {result['files']['diagram']}")
        else:
            print(f"Failed: {result.get('error')}")

        print()

    return 0


def cmd_render(args, engine: DiagramEngine) -> int:
    """Handle the render command."""
    if not os.path.exists(args.input):
        print(f"Error: File not found: {args.input}", file=sys.stderr)
        return 1

    with open(args.input, "r") as f:
        code = f.read()

    result = engine.render_code(
        code=code,
        diagram_type=args.type,
        output_name=args.output,
        output_format=args.format,
    )

    if result["success"]:
        print(f"Diagram rendered to: {result['diagram_path']}")
        return 0
    else:
        print(f"Rendering failed: {result.get('error')}", file=sys.stderr)
        return 1


def cmd_health(args, engine: DiagramEngine) -> int:
    """Handle the health command."""
    print("\nSystem Health Check\n")
    print("-" * 40)

    status = engine.health_check()

    print(f"Engine: {status['engine']}")
    print(f"Config: {status['config']}")
    print(f"LLM: {status['llm']}")

    print("\nGenerators:")
    for name, state in status.get("generators", {}).items():
        print(f"  {name}: {state}")

    print("-" * 40)

    # Overall status
    is_healthy = (
        status["engine"] == "healthy" and
        status["config"] == "healthy" and
        status["llm"] == "healthy"
    )

    if is_healthy:
        print("\nOverall: HEALTHY")
        return 0
    else:
        print("\nOverall: UNHEALTHY")
        return 1


def main(argv: Optional[List[str]] = None) -> int:
    """Main entry point for the CLI."""
    parser = create_parser()
    args = parser.parse_args(argv)

    # Set up logging
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    elif args.quiet:
        logging.basicConfig(level=logging.ERROR)
    else:
        logging.basicConfig(level=logging.INFO)

    # Show help if no command
    if not args.command:
        parser.print_help()
        return 0

    try:
        # Initialize engine
        engine = DiagramEngine(config_path=args.config)

        # Route to command handler
        commands = {
            "generate": cmd_generate,
            "gen": cmd_generate,
            "g": cmd_generate,
            "list-types": cmd_list_types,
            "list": cmd_list_types,
            "ls": cmd_list_types,
            "examples": cmd_examples,
            "ex": cmd_examples,
            "interactive": cmd_interactive,
            "i": cmd_interactive,
            "render": cmd_render,
            "r": cmd_render,
            "health": cmd_health,
        }

        handler = commands.get(args.command)
        if handler:
            return handler(args, engine)
        else:
            print(f"Unknown command: {args.command}", file=sys.stderr)
            return 1

    except Exception as e:
        if args.verbose:
            import traceback
            traceback.print_exc()
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
