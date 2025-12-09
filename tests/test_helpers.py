"""Tests for helper utilities."""

import os
import pytest
import tempfile

from src.utils.helpers import (
    ensure_directory,
    sanitize_filename,
    generate_timestamp,
    generate_cache_key,
    extract_code_blocks,
    clean_llm_response,
    validate_python_syntax,
    check_dangerous_patterns,
    format_file_size,
    truncate_text,
)


class TestEnsureDirectory:
    """Tests for ensure_directory function."""

    def test_create_new_directory(self):
        """Test creating a new directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            new_dir = os.path.join(tmpdir, "new_subdir")
            result = ensure_directory(new_dir)
            assert result.exists()
            assert result.is_dir()

    def test_existing_directory(self):
        """Test with existing directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = ensure_directory(tmpdir)
            assert result.exists()

    def test_nested_directory(self):
        """Test creating nested directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            nested = os.path.join(tmpdir, "a", "b", "c")
            result = ensure_directory(nested)
            assert result.exists()


class TestSanitizeFilename:
    """Tests for sanitize_filename function."""

    def test_basic_sanitization(self):
        """Test basic filename sanitization."""
        assert sanitize_filename("my file") == "my_file"
        assert sanitize_filename("test<>file") == "test__file"

    def test_max_length(self):
        """Test max length truncation."""
        long_name = "a" * 100
        result = sanitize_filename(long_name, max_length=20)
        assert len(result) <= 20

    def test_empty_result(self):
        """Test handling of names that would become empty."""
        result = sanitize_filename(".....")
        assert result == "diagram"

    def test_special_characters(self):
        """Test removal of special characters."""
        assert ":" not in sanitize_filename("file:name")
        assert "/" not in sanitize_filename("file/name")
        assert "\\" not in sanitize_filename("file\\name")


class TestGenerateTimestamp:
    """Tests for generate_timestamp function."""

    def test_default_format(self):
        """Test default timestamp format."""
        timestamp = generate_timestamp()
        assert len(timestamp) == 15  # YYYYMMDD_HHMMSS

    def test_custom_format(self):
        """Test custom timestamp format."""
        timestamp = generate_timestamp("%Y-%m-%d")
        assert "-" in timestamp
        assert len(timestamp) == 10


class TestGenerateCacheKey:
    """Tests for generate_cache_key function."""

    def test_consistent_key(self):
        """Test that same inputs produce same key."""
        key1 = generate_cache_key("test", "prompt")
        key2 = generate_cache_key("test", "prompt")
        assert key1 == key2

    def test_different_keys(self):
        """Test that different inputs produce different keys."""
        key1 = generate_cache_key("test", "prompt1")
        key2 = generate_cache_key("test", "prompt2")
        assert key1 != key2


class TestExtractCodeBlocks:
    """Tests for extract_code_blocks function."""

    def test_extract_python_block(self):
        """Test extracting Python code blocks."""
        text = """Here is some code:
```python
print("hello")
```
End of code."""
        blocks = extract_code_blocks(text, "python")
        assert len(blocks) == 1
        assert 'print("hello")' in blocks[0]

    def test_extract_any_block(self):
        """Test extracting any code block."""
        text = """```
some code
```"""
        blocks = extract_code_blocks(text)
        assert len(blocks) == 1

    def test_no_blocks(self):
        """Test when no code blocks present."""
        text = "Just plain text"
        blocks = extract_code_blocks(text)
        assert len(blocks) == 0

    def test_raw_code_detection(self):
        """Test detection of raw code without markdown."""
        text = "from diagrams import Diagram\nprint('test')"
        blocks = extract_code_blocks(text)
        assert len(blocks) == 1


class TestCleanLLMResponse:
    """Tests for clean_llm_response function."""

    def test_remove_explanation(self):
        """Test removal of explanations."""
        response = """Here is the code:
```python
print("hello")
```"""
        cleaned = clean_llm_response(response)
        assert 'print("hello")' in cleaned

    def test_keep_raw_code(self):
        """Test keeping raw code."""
        response = "from diagrams import Diagram"
        cleaned = clean_llm_response(response)
        assert "from diagrams import Diagram" in cleaned


class TestValidatePythonSyntax:
    """Tests for validate_python_syntax function."""

    def test_valid_syntax(self):
        """Test valid Python syntax."""
        code = "x = 1\nprint(x)"
        is_valid, error = validate_python_syntax(code)
        assert is_valid is True
        assert error is None

    def test_invalid_syntax(self):
        """Test invalid Python syntax."""
        code = "x = \nprint(x"
        is_valid, error = validate_python_syntax(code)
        assert is_valid is False
        assert error is not None


class TestCheckDangerousPatterns:
    """Tests for check_dangerous_patterns function."""

    def test_safe_code(self):
        """Test code without dangerous patterns."""
        code = "x = 1 + 2\nprint(x)"
        dangerous = check_dangerous_patterns(code)
        assert len(dangerous) == 0

    def test_subprocess(self):
        """Test detection of subprocess."""
        code = "import subprocess\nsubprocess.run(['ls'])"
        dangerous = check_dangerous_patterns(code)
        assert len(dangerous) > 0

    def test_eval(self):
        """Test detection of eval."""
        code = "eval('print(1)')"
        dangerous = check_dangerous_patterns(code)
        assert len(dangerous) > 0

    def test_os_system(self):
        """Test detection of os.system."""
        code = "import os\nos.system('ls')"
        dangerous = check_dangerous_patterns(code)
        assert len(dangerous) > 0


class TestFormatFileSize:
    """Tests for format_file_size function."""

    def test_bytes(self):
        """Test bytes formatting."""
        assert "B" in format_file_size(500)

    def test_kilobytes(self):
        """Test kilobytes formatting."""
        assert "KB" in format_file_size(1500)

    def test_megabytes(self):
        """Test megabytes formatting."""
        assert "MB" in format_file_size(1500000)


class TestTruncateText:
    """Tests for truncate_text function."""

    def test_no_truncation(self):
        """Test text that doesn't need truncation."""
        text = "short"
        result = truncate_text(text, max_length=100)
        assert result == text

    def test_truncation(self):
        """Test text truncation."""
        text = "a" * 200
        result = truncate_text(text, max_length=50)
        assert len(result) == 50
        assert result.endswith("...")

    def test_custom_suffix(self):
        """Test custom suffix."""
        text = "a" * 200
        result = truncate_text(text, max_length=50, suffix="[...]")
        assert result.endswith("[...]")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
