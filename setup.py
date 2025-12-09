#!/usr/bin/env python3
"""Setup script for the Diagram-as-Code Generator."""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text() if (this_directory / "README.md").exists() else ""

setup(
    name="diagram-generator",
    version="1.0.0",
    author="Diagram-as-Code Team",
    author_email="team@example.com",
    description="Generate technical diagrams from natural language prompts using AI",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/diagram-generator",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        "": ["config/*.yaml"],
    },
    python_requires=">=3.8",
    install_requires=[
        "boto3>=1.28.0",
        "PyYAML>=6.0",
        "diagrams>=0.23.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "black>=23.0.0",
            "mypy>=1.0.0",
            "flake8>=6.0.0",
        ],
        "pdf": [
            "Pillow>=10.0.0",
            "img2pdf>=0.5.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "diagram-generator=src.cli:main",
            "diaggen=src.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Documentation",
        "Topic :: Multimedia :: Graphics",
    ],
    keywords="diagram, architecture, uml, plantuml, mermaid, ai, llm, bedrock",
)
