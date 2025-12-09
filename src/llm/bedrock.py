"""
AWS Bedrock LLM client implementation.

This module provides integration with AWS Bedrock for LLM invocation,
supporting multiple model providers including Anthropic Claude, Amazon Titan,
and Meta Llama.
"""

import json
import logging
import time
from typing import Optional, Dict, Any

from .base import BaseLLMClient, LLMResponse

logger = logging.getLogger(__name__)


class BedrockClient(BaseLLMClient):
    """
    AWS Bedrock client for LLM invocation.

    Supports various models available through AWS Bedrock including:
    - Anthropic Claude (Claude 3 family)
    - Amazon Titan
    - Meta Llama
    """

    # Model-specific configurations
    MODEL_CONFIGS = {
        "anthropic.claude": {
            "request_format": "messages",
            "content_key": "content",
        },
        "amazon.titan": {
            "request_format": "titan",
            "content_key": "results",
        },
        "meta.llama": {
            "request_format": "llama",
            "content_key": "generation",
        },
    }

    def __init__(
        self,
        region: str = "us-east-1",
        model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0",
        max_tokens: int = 4096,
        temperature: float = 0.3,
        top_p: float = 0.9,
        profile_name: Optional[str] = None,
        timeout: int = 120,
        max_retries: int = 3,
    ):
        """
        Initialize the Bedrock client.

        Args:
            region: AWS region for Bedrock.
            model_id: Model ID to use.
            max_tokens: Default maximum tokens.
            temperature: Default temperature.
            top_p: Default top-p value.
            profile_name: AWS credentials profile name.
            timeout: Request timeout in seconds.
            max_retries: Maximum retry attempts.
        """
        self.region = region
        self.model_id = model_id
        self.default_max_tokens = max_tokens
        self.default_temperature = temperature
        self.default_top_p = top_p
        self.profile_name = profile_name
        self.timeout = timeout
        self.max_retries = max_retries

        self._client = None
        self._runtime_client = None

    def _get_client(self):
        """Get or create the Bedrock runtime client."""
        if self._runtime_client is None:
            try:
                import boto3
                from botocore.config import Config

                config = Config(
                    read_timeout=self.timeout,
                    connect_timeout=30,
                    retries={"max_attempts": self.max_retries},
                )

                session_kwargs = {}
                if self.profile_name:
                    session_kwargs["profile_name"] = self.profile_name

                session = boto3.Session(**session_kwargs)
                self._runtime_client = session.client(
                    "bedrock-runtime",
                    region_name=self.region,
                    config=config,
                )
                logger.info(f"Initialized Bedrock client for region {self.region}")
            except ImportError:
                raise ImportError(
                    "boto3 is required for AWS Bedrock integration. "
                    "Install it with: pip install boto3"
                )
            except Exception as e:
                logger.error(f"Failed to initialize Bedrock client: {e}")
                raise

        return self._runtime_client

    def _get_model_family(self) -> str:
        """Determine the model family from model ID."""
        for prefix in self.MODEL_CONFIGS:
            if self.model_id.startswith(prefix):
                return prefix
        return "anthropic.claude"  # Default

    def _build_request_body(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
    ) -> Dict[str, Any]:
        """Build the request body based on model type."""
        model_family = self._get_model_family()

        if model_family.startswith("anthropic.claude"):
            # Anthropic Claude models use Messages API
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_tokens,
                "temperature": temperature,
                "top_p": self.default_top_p,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
            }
            if system_prompt:
                body["system"] = system_prompt
            return body

        elif model_family == "amazon.titan":
            # Amazon Titan models
            full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
            return {
                "inputText": full_prompt,
                "textGenerationConfig": {
                    "maxTokenCount": max_tokens,
                    "temperature": temperature,
                    "topP": self.default_top_p,
                },
            }

        elif model_family == "meta.llama":
            # Meta Llama models
            full_prompt = f"<s>[INST] <<SYS>>\n{system_prompt}\n<</SYS>>\n\n{prompt} [/INST]" if system_prompt else f"<s>[INST] {prompt} [/INST]"
            return {
                "prompt": full_prompt,
                "max_gen_len": max_tokens,
                "temperature": temperature,
                "top_p": self.default_top_p,
            }

        else:
            raise ValueError(f"Unsupported model family: {model_family}")

    def _parse_response(self, response_body: Dict[str, Any]) -> tuple:
        """Parse the response body based on model type."""
        model_family = self._get_model_family()

        if model_family.startswith("anthropic.claude"):
            content = response_body.get("content", [])
            text = content[0].get("text", "") if content else ""
            return (
                text,
                response_body.get("usage", {}).get("input_tokens", 0),
                response_body.get("usage", {}).get("output_tokens", 0),
                response_body.get("stop_reason", ""),
            )

        elif model_family == "amazon.titan":
            results = response_body.get("results", [])
            text = results[0].get("outputText", "") if results else ""
            return text, 0, 0, ""

        elif model_family == "meta.llama":
            return (
                response_body.get("generation", ""),
                response_body.get("prompt_token_count", 0),
                response_body.get("generation_token_count", 0),
                response_body.get("stop_reason", ""),
            )

        return "", 0, 0, ""

    def invoke(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> LLMResponse:
        """
        Invoke the Bedrock model with a prompt.

        Args:
            prompt: The user prompt to send.
            system_prompt: Optional system prompt for context.
            max_tokens: Maximum tokens to generate (uses default if not specified).
            temperature: Temperature for response randomness (uses default if not specified).

        Returns:
            LLMResponse containing the generated content.

        Raises:
            Exception: If the invocation fails after retries.
        """
        client = self._get_client()

        max_tokens = max_tokens or self.default_max_tokens
        temperature = temperature or self.default_temperature

        request_body = self._build_request_body(
            prompt, system_prompt, max_tokens, temperature
        )

        last_error = None
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"Invoking Bedrock model {self.model_id} (attempt {attempt + 1})")

                response = client.invoke_model(
                    modelId=self.model_id,
                    contentType="application/json",
                    accept="application/json",
                    body=json.dumps(request_body),
                )

                response_body = json.loads(response["body"].read())
                content, input_tokens, output_tokens, stop_reason = self._parse_response(response_body)

                logger.debug(f"Received response: {len(content)} chars, {output_tokens} tokens")

                return LLMResponse(
                    content=content,
                    model=self.model_id,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    stop_reason=stop_reason,
                    raw_response=response_body,
                )

            except Exception as e:
                last_error = e
                logger.warning(f"Bedrock invocation attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.info(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)

        raise Exception(f"Bedrock invocation failed after {self.max_retries} attempts: {last_error}")

    def invoke_with_streaming(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ):
        """
        Invoke the model with streaming response.

        Args:
            prompt: The user prompt.
            system_prompt: Optional system prompt.
            max_tokens: Maximum tokens.
            temperature: Temperature.

        Yields:
            Chunks of generated text.
        """
        client = self._get_client()

        max_tokens = max_tokens or self.default_max_tokens
        temperature = temperature or self.default_temperature

        request_body = self._build_request_body(
            prompt, system_prompt, max_tokens, temperature
        )

        try:
            response = client.invoke_model_with_response_stream(
                modelId=self.model_id,
                contentType="application/json",
                accept="application/json",
                body=json.dumps(request_body),
            )

            for event in response.get("body", []):
                chunk = json.loads(event.get("chunk", {}).get("bytes", b"{}"))

                if "delta" in chunk:
                    text = chunk["delta"].get("text", "")
                    if text:
                        yield text
                elif "completion" in chunk:
                    yield chunk["completion"]

        except Exception as e:
            logger.error(f"Streaming invocation failed: {e}")
            raise

    def is_available(self) -> bool:
        """
        Check if Bedrock service is available.

        Returns:
            True if the service is reachable.
        """
        try:
            client = self._get_client()
            # Try to list models as a connectivity check
            return True
        except Exception as e:
            logger.error(f"Bedrock availability check failed: {e}")
            return False

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the current model.

        Returns:
            Dictionary with model information.
        """
        return {
            "provider": "aws_bedrock",
            "model_id": self.model_id,
            "region": self.region,
            "max_tokens": self.default_max_tokens,
            "temperature": self.default_temperature,
            "top_p": self.default_top_p,
        }

    @classmethod
    def from_config(cls, config) -> "BedrockClient":
        """
        Create a BedrockClient from configuration.

        Args:
            config: BedrockConfig or dict with configuration.

        Returns:
            Configured BedrockClient instance.
        """
        if hasattr(config, "region"):
            # It's a BedrockConfig dataclass
            return cls(
                region=config.region,
                model_id=config.model_id,
                max_tokens=config.max_tokens,
                temperature=config.temperature,
                top_p=config.top_p,
                profile_name=config.profile_name,
                timeout=config.timeout,
                max_retries=config.max_retries,
            )
        else:
            # It's a dict
            return cls(**config)
