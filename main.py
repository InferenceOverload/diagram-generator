#!/usr/bin/env python3
"""
Diagram-as-Code Generator

Main entry point for the application.
Generate technical diagrams from natural language prompts using AI.

Usage:
    python main.py generate -p "Your diagram description" -t architecture
    python main.py interactive
    python main.py --help
"""

import sys
from src.cli import main

if __name__ == "__main__":
    sys.exit(main())
