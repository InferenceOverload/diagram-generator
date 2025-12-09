"""
PlantUML rendering utilities.

This module provides functionality to render PlantUML code to various
image formats using either a local JAR file or a PlantUML server.
"""

import os
import logging
import tempfile
import subprocess
import urllib.request
import urllib.parse
import zlib
import base64
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Default PlantUML server
DEFAULT_PLANTUML_SERVER = "http://www.plantuml.com/plantuml"

# PlantUML JAR download URL
PLANTUML_JAR_URL = "https://github.com/plantuml/plantuml/releases/download/v1.2024.3/plantuml-1.2024.3.jar"


def _encode_plantuml(text: str) -> str:
    """
    Encode PlantUML text for URL-based rendering.

    Uses PlantUML's custom encoding scheme.
    """
    # Compress with zlib
    compressed = zlib.compress(text.encode('utf-8'))[2:-4]

    # Custom base64-like encoding for PlantUML
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"

    result = []
    for i in range(0, len(compressed), 3):
        chunk = compressed[i:i+3]
        if len(chunk) == 3:
            b1, b2, b3 = chunk
            result.append(alphabet[b1 >> 2])
            result.append(alphabet[((b1 & 0x3) << 4) | (b2 >> 4)])
            result.append(alphabet[((b2 & 0xF) << 2) | (b3 >> 6)])
            result.append(alphabet[b3 & 0x3F])
        elif len(chunk) == 2:
            b1, b2 = chunk
            result.append(alphabet[b1 >> 2])
            result.append(alphabet[((b1 & 0x3) << 4) | (b2 >> 4)])
            result.append(alphabet[(b2 & 0xF) << 2])
        elif len(chunk) == 1:
            b1 = chunk[0]
            result.append(alphabet[b1 >> 2])
            result.append(alphabet[(b1 & 0x3) << 4])

    return ''.join(result)


def _find_java() -> Optional[str]:
    """Find Java executable."""
    java_paths = [
        "java",
        "/usr/bin/java",
        "/usr/local/bin/java",
        os.path.expandvars("$JAVA_HOME/bin/java"),
    ]

    for path in java_paths:
        try:
            result = subprocess.run(
                [path, "-version"],
                capture_output=True,
                timeout=5,
            )
            if result.returncode == 0:
                return path
        except Exception:
            continue

    return None


def _find_plantuml_jar() -> Optional[str]:
    """Find PlantUML JAR file."""
    search_paths = [
        "./plantuml.jar",
        "./lib/plantuml.jar",
        os.path.expanduser("~/.local/lib/plantuml.jar"),
        "/usr/local/lib/plantuml.jar",
        "/opt/plantuml/plantuml.jar",
    ]

    for path in search_paths:
        if os.path.exists(path):
            return path

    return None


def render_plantuml_server(
    code: str,
    output_file: str,
    output_format: str = "png",
    server_url: str = DEFAULT_PLANTUML_SERVER,
) -> str:
    """
    Render PlantUML using a PlantUML server.

    Args:
        code: PlantUML code to render.
        output_file: Path for output file.
        output_format: Output format (png, svg, eps, pdf).
        server_url: PlantUML server URL.

    Returns:
        Path to the rendered file.
    """
    # Encode the PlantUML code
    encoded = _encode_plantuml(code)

    # Build URL
    format_prefix = {
        "png": "png",
        "svg": "svg",
        "eps": "eps",
        "pdf": "pdf",
        "txt": "txt",
    }.get(output_format, "png")

    url = f"{server_url}/{format_prefix}/{encoded}"

    logger.debug(f"Fetching diagram from PlantUML server: {url[:100]}...")

    try:
        # Fetch the diagram
        with urllib.request.urlopen(url, timeout=60) as response:
            content = response.read()

        # Write to file
        with open(output_file, "wb") as f:
            f.write(content)

        logger.info(f"Rendered PlantUML diagram to {output_file}")
        return output_file

    except Exception as e:
        raise RuntimeError(f"Failed to render PlantUML via server: {e}")


def render_plantuml_local(
    code: str,
    output_file: str,
    output_format: str = "png",
    jar_path: Optional[str] = None,
) -> str:
    """
    Render PlantUML using local JAR file.

    Args:
        code: PlantUML code to render.
        output_file: Path for output file.
        output_format: Output format (png, svg, eps, pdf).
        jar_path: Path to PlantUML JAR file.

    Returns:
        Path to the rendered file.
    """
    java = _find_java()
    if not java:
        raise RuntimeError("Java not found. Install Java or use server rendering.")

    jar = jar_path or _find_plantuml_jar()
    if not jar:
        raise RuntimeError(
            "PlantUML JAR not found. Download it or use server rendering."
        )

    # Create temporary file for input
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".puml",
        delete=False,
    ) as f:
        f.write(code)
        input_file = f.name

    try:
        # Determine output format flag
        format_flag = {
            "png": "-tpng",
            "svg": "-tsvg",
            "eps": "-teps",
            "pdf": "-tpdf",
        }.get(output_format, "-tpng")

        # Get output directory
        output_dir = os.path.dirname(output_file) or "."

        # Run PlantUML
        cmd = [
            java,
            "-jar", jar,
            format_flag,
            "-o", output_dir,
            input_file,
        ]

        logger.debug(f"Running PlantUML: {' '.join(cmd)}")

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
        )

        if result.returncode != 0:
            raise RuntimeError(f"PlantUML failed: {result.stderr}")

        # PlantUML creates output file with same base name
        base_name = os.path.splitext(os.path.basename(input_file))[0]
        generated_file = os.path.join(output_dir, f"{base_name}.{output_format}")

        # Rename to desired output file
        if generated_file != output_file:
            os.rename(generated_file, output_file)

        logger.info(f"Rendered PlantUML diagram to {output_file}")
        return output_file

    finally:
        # Clean up temporary file
        try:
            os.unlink(input_file)
        except Exception:
            pass


def render_plantuml(
    code: str,
    output_file: str,
    output_format: str = "png",
    use_server: bool = True,
    server_url: str = DEFAULT_PLANTUML_SERVER,
    jar_path: Optional[str] = None,
) -> str:
    """
    Render PlantUML code to an image file.

    Automatically chooses between server and local rendering based on
    availability.

    Args:
        code: PlantUML code to render.
        output_file: Path for output file.
        output_format: Output format (png, svg, eps, pdf).
        use_server: Whether to prefer server rendering.
        server_url: PlantUML server URL.
        jar_path: Path to PlantUML JAR file.

    Returns:
        Path to the rendered file.
    """
    # Ensure output directory exists
    output_dir = os.path.dirname(output_file)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    # Try server rendering first if preferred
    if use_server:
        try:
            return render_plantuml_server(code, output_file, output_format, server_url)
        except Exception as e:
            logger.warning(f"Server rendering failed, trying local: {e}")

    # Try local rendering
    try:
        return render_plantuml_local(code, output_file, output_format, jar_path)
    except Exception as e:
        logger.error(f"Local rendering failed: {e}")

        # If local fails, try server as fallback
        if not use_server:
            try:
                return render_plantuml_server(code, output_file, output_format, server_url)
            except Exception as e2:
                raise RuntimeError(f"Both rendering methods failed: Local: {e}, Server: {e2}")

        raise
