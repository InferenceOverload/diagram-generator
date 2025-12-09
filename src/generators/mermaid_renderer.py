"""
Mermaid rendering utilities.

This module provides functionality to render Mermaid code to various
image formats using either the Mermaid CLI or the Mermaid.ink service.
"""

import os
import json
import logging
import tempfile
import subprocess
import urllib.request
import urllib.parse
import base64
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Default Mermaid.ink server
DEFAULT_MERMAID_SERVER = "https://mermaid.ink"


def _encode_mermaid(code: str) -> str:
    """
    Encode Mermaid code for URL-based rendering.

    Uses base64 encoding as expected by mermaid.ink.
    """
    # Create a JSON object with the code
    graph_data = {"code": code, "mermaid": {"theme": "default"}}
    json_str = json.dumps(graph_data)

    # Base64 encode
    encoded = base64.urlsafe_b64encode(json_str.encode('utf-8')).decode('utf-8')

    return encoded


def _find_mmdc() -> Optional[str]:
    """Find Mermaid CLI (mmdc) executable."""
    paths_to_check = [
        "mmdc",
        "./node_modules/.bin/mmdc",
        os.path.expanduser("~/.npm-global/bin/mmdc"),
        "/usr/local/bin/mmdc",
    ]

    for path in paths_to_check:
        try:
            result = subprocess.run(
                [path, "--version"],
                capture_output=True,
                timeout=5,
            )
            if result.returncode == 0:
                return path
        except Exception:
            continue

    return None


def render_mermaid_server(
    code: str,
    output_file: str,
    output_format: str = "png",
    server_url: str = DEFAULT_MERMAID_SERVER,
) -> str:
    """
    Render Mermaid diagram using mermaid.ink service.

    Args:
        code: Mermaid code to render.
        output_file: Path for output file.
        output_format: Output format (png, svg).
        server_url: Mermaid.ink server URL.

    Returns:
        Path to the rendered file.
    """
    # Encode the Mermaid code
    encoded = _encode_mermaid(code)

    # Build URL
    format_path = {
        "png": "img",
        "svg": "svg",
        "pdf": "img",  # Will convert PNG to PDF
    }.get(output_format, "img")

    url = f"{server_url}/{format_path}/{encoded}"

    logger.debug(f"Fetching diagram from Mermaid.ink: {url[:100]}...")

    try:
        # Create request with user agent
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "DiagramGenerator/1.0"}
        )

        # Fetch the diagram
        with urllib.request.urlopen(req, timeout=60) as response:
            content = response.read()

        # Handle PDF conversion if needed
        if output_format == "pdf":
            # Save as PNG first, then convert
            png_file = output_file.replace(".pdf", ".png")
            with open(png_file, "wb") as f:
                f.write(content)
            _convert_to_pdf(png_file, output_file)
            os.unlink(png_file)
        else:
            # Write directly to file
            with open(output_file, "wb") as f:
                f.write(content)

        logger.info(f"Rendered Mermaid diagram to {output_file}")
        return output_file

    except Exception as e:
        raise RuntimeError(f"Failed to render Mermaid via server: {e}")


def render_mermaid_local(
    code: str,
    output_file: str,
    output_format: str = "png",
    mmdc_path: Optional[str] = None,
) -> str:
    """
    Render Mermaid diagram using local mmdc CLI.

    Args:
        code: Mermaid code to render.
        output_file: Path for output file.
        output_format: Output format (png, svg, pdf).
        mmdc_path: Path to mmdc executable.

    Returns:
        Path to the rendered file.
    """
    mmdc = mmdc_path or _find_mmdc()
    if not mmdc:
        raise RuntimeError(
            "Mermaid CLI (mmdc) not found. Install it with: npm install -g @mermaid-js/mermaid-cli"
        )

    # Create temporary file for input
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".mmd",
        delete=False,
    ) as f:
        f.write(code)
        input_file = f.name

    try:
        # Run mmdc
        cmd = [
            mmdc,
            "-i", input_file,
            "-o", output_file,
            "-b", "transparent",
        ]

        logger.debug(f"Running mmdc: {' '.join(cmd)}")

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
        )

        if result.returncode != 0:
            raise RuntimeError(f"mmdc failed: {result.stderr}")

        logger.info(f"Rendered Mermaid diagram to {output_file}")
        return output_file

    finally:
        # Clean up temporary file
        try:
            os.unlink(input_file)
        except Exception:
            pass


def _convert_to_pdf(png_file: str, pdf_file: str) -> None:
    """Convert PNG to PDF using available tools."""
    # Try using img2pdf if available
    try:
        import img2pdf
        with open(pdf_file, "wb") as f:
            f.write(img2pdf.convert(png_file))
        return
    except ImportError:
        pass

    # Try using PIL/Pillow
    try:
        from PIL import Image
        image = Image.open(png_file)
        image.convert("RGB").save(pdf_file, "PDF")
        return
    except ImportError:
        pass

    # Try ImageMagick convert
    try:
        result = subprocess.run(
            ["convert", png_file, pdf_file],
            capture_output=True,
            timeout=30,
        )
        if result.returncode == 0:
            return
    except Exception:
        pass

    raise RuntimeError(
        "Cannot convert to PDF. Install img2pdf, Pillow, or ImageMagick."
    )


def render_mermaid(
    code: str,
    output_file: str,
    output_format: str = "png",
    use_server: bool = True,
    server_url: str = DEFAULT_MERMAID_SERVER,
    mmdc_path: Optional[str] = None,
) -> str:
    """
    Render Mermaid code to an image file.

    Automatically chooses between server and local rendering based on
    availability.

    Args:
        code: Mermaid code to render.
        output_file: Path for output file.
        output_format: Output format (png, svg, pdf).
        use_server: Whether to prefer server rendering.
        server_url: Mermaid.ink server URL.
        mmdc_path: Path to mmdc executable.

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
            return render_mermaid_server(code, output_file, output_format, server_url)
        except Exception as e:
            logger.warning(f"Server rendering failed, trying local: {e}")

    # Try local rendering
    try:
        return render_mermaid_local(code, output_file, output_format, mmdc_path)
    except Exception as e:
        logger.error(f"Local rendering failed: {e}")

        # If local fails, try server as fallback
        if not use_server:
            try:
                return render_mermaid_server(code, output_file, output_format, server_url)
            except Exception as e2:
                raise RuntimeError(f"Both rendering methods failed: Local: {e}, Server: {e2}")

        raise
