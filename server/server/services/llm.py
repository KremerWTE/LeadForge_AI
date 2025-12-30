"""
LLM Service

Provides an abstracted interface to LLM providers.
Supports multiple providers - use whichever you're paying for:

- OpenAI (GPT-4, GPT-4 Turbo, GPT-3.5)
- Anthropic (Claude 3 Opus, Sonnet, Haiku)
- Google (Gemini Pro) - coming soon
- Local models via Ollama - coming soon

Configure via environment variables:
  LLM_PROVIDER=openai|anthropic
  OPENAI_API_KEY=sk-...
  ANTHROPIC_API_KEY=sk-ant-...
  LLM_MODEL=gpt-4-turbo-preview|claude-3-sonnet-20240229
"""
import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Optional

import httpx

from server.config import get_settings

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
    ) -> str:
        """Generate a response from the LLM."""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI API provider."""

    def __init__(self, api_key: str, model: str = "gpt-4-turbo-preview"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.openai.com/v1"

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
    ) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]


class AnthropicProvider(LLMProvider):
    """Anthropic Claude API provider."""

    def __init__(self, api_key: str, model: str = "claude-3-sonnet-20240229"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.anthropic.com/v1"

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
    ) -> str:
        async with httpx.AsyncClient(timeout=60.0) as client:
            request_body: dict[str, Any] = {
                "model": self.model,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            }
            if system_prompt:
                request_body["system"] = system_prompt

            response = await client.post(
                f"{self.base_url}/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json=request_body,
            )
            response.raise_for_status()
            data = response.json()
            return data["content"][0]["text"]


class MockProvider(LLMProvider):
    """Mock provider for testing."""

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2000,
        temperature: float = 0.7,
    ) -> str:
        # Return a valid JSON structure for testing
        return json.dumps({
            "headline": "Let's Improve Your Digital Presence",
            "diagnosis": "Based on public-facing signals, there may be opportunities to enhance your website's performance and user experience.",
            "quick_wins": [
                {
                    "title": "Improve Site Speed",
                    "description": "Optimizing load times can significantly improve user engagement and search rankings."
                },
                {
                    "title": "Mobile Optimization",
                    "description": "Ensuring your site works well on mobile devices is crucial for reaching today's users."
                },
                {
                    "title": "Clear Call-to-Action",
                    "description": "A prominent contact form or booking button makes it easy for visitors to reach you."
                }
            ],
            "case_study_teaser": {
                "industry": "Similar industry",
                "outcome": "Achieved 40% increase in lead generation after website improvements",
                "note": "Details available on request"
            },
            "cta_text": "Book a Free Consultation",
            "faqs": [
                {
                    "question": "How long does a typical project take?",
                    "answer": "Most projects are completed within 4-8 weeks, depending on scope and complexity."
                },
                {
                    "question": "What's the investment?",
                    "answer": "We offer flexible engagement models to fit different budgets. Let's discuss your needs."
                }
            ]
        })


class LLMService:
    """
    Service for generating content using LLMs.

    Abstracts away the specific provider so callers don't need
    to know if we're using OpenAI, Anthropic, or another provider.
    """

    def __init__(self):
        self.settings = get_settings()
        self._provider: Optional[LLMProvider] = None

    @property
    def provider(self) -> LLMProvider:
        """Lazy-load the LLM provider based on settings."""
        if self._provider is None:
            if self.settings.llm_provider == "openai":
                if not self.settings.openai_api_key:
                    raise ValueError("OPENAI_API_KEY not set")
                self._provider = OpenAIProvider(
                    api_key=self.settings.openai_api_key,
                    model=self.settings.llm_model,
                )
            elif self.settings.llm_provider == "anthropic":
                if not self.settings.anthropic_api_key:
                    raise ValueError("ANTHROPIC_API_KEY not set")
                self._provider = AnthropicProvider(
                    api_key=self.settings.anthropic_api_key,
                    model=self.settings.llm_model,
                )
            else:
                # Default to mock for local development
                logger.warning("Using mock LLM provider - set LLM_PROVIDER to use real API")
                self._provider = MockProvider()

        return self._provider

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """
        Generate content using the configured LLM.

        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt for context
            max_tokens: Maximum tokens to generate (uses config default if not set)
            temperature: Sampling temperature (uses config default if not set)

        Returns:
            The generated text
        """
        return await self.provider.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=max_tokens or self.settings.llm_max_tokens,
            temperature=temperature or self.settings.llm_temperature,
        )

    async def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
    ) -> dict:
        """
        Generate JSON content using the LLM.

        Args:
            prompt: The user prompt (should request JSON output)
            system_prompt: Optional system prompt

        Returns:
            Parsed JSON dict

        Raises:
            ValueError: If the response is not valid JSON
        """
        response = await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.7,  # Slightly lower for more consistent JSON
        )

        # Try to extract JSON from the response
        # LLMs sometimes wrap JSON in markdown code blocks
        response = response.strip()
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]

        try:
            return json.loads(response.strip())
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {response[:500]}")
            raise ValueError(f"LLM response was not valid JSON: {e}")
