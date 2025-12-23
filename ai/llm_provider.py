"""Abstract LLM provider interface."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Any, Optional


@dataclass
class LLMResponse:
    """Response from LLM provider."""

    content: str
    model: str
    tokens_used: Optional[int] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        """Initialize default values."""
        if self.metadata is None:
            self.metadata = {}


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    def generate(
        self, prompt: str, system_prompt: Optional[str] = None, **kwargs
    ) -> LLMResponse:
        """
        Generate text using the LLM.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional provider-specific parameters

        Returns:
            LLMResponse
        """
        pass

    @abstractmethod
    def generate_batch(
        self, prompts: List[str], system_prompt: Optional[str] = None, **kwargs
    ) -> List[LLMResponse]:
        """
        Generate text for multiple prompts (batch processing).

        Args:
            prompts: List of user prompts
            system_prompt: Optional system prompt
            **kwargs: Additional provider-specific parameters

        Returns:
            List of LLMResponse
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Get provider name."""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider implementation."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-3.5-turbo",
        base_url: Optional[str] = None,
    ):
        """
        Initialize OpenAI provider.

        Args:
            api_key: OpenAI API key (or use OPENAI_API_KEY env var)
            model: Model name
            base_url: Optional base URL for API
        """
        import os

        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.base_url = base_url

        if not self.api_key:
            raise ValueError("OpenAI API key is required")

    def get_name(self) -> str:
        """Get provider name."""
        return "openai"

    def generate(
        self, prompt: str, system_prompt: Optional[str] = None, **kwargs
    ) -> LLMResponse:
        """
        Generate text using OpenAI API.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional parameters

        Returns:
            LLMResponse
        """
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.api_key, base_url=self.base_url)

            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = client.chat.completions.create(
                model=self.model, messages=messages, **kwargs
            )

            return LLMResponse(
                content=response.choices[0].message.content,
                model=self.model,
                tokens_used=response.usage.total_tokens if response.usage else None,
                metadata={"finish_reason": response.choices[0].finish_reason},
            )
        except ImportError:
            raise ImportError(
                "openai package is required. Install with: pip install openai"
            )
        except Exception as e:
            raise RuntimeError(f"OpenAI API error: {e}")

    def generate_batch(
        self, prompts: List[str], system_prompt: Optional[str] = None, **kwargs
    ) -> List[LLMResponse]:
        """
        Generate text for multiple prompts.

        Args:
            prompts: List of prompts
            system_prompt: Optional system prompt
            **kwargs: Additional parameters

        Returns:
            List of LLMResponse
        """
        return [self.generate(p, system_prompt, **kwargs) for p in prompts]


class MockLLMProvider(LLMProvider):
    """Mock LLM provider for testing and development."""

    def __init__(self, model: str = "mock-model"):
        """
        Initialize mock provider.

        Args:
            model: Mock model name
        """
        self.model = model

    def get_name(self) -> str:
        """Get provider name."""
        return "mock"

    def generate(
        self, prompt: str, system_prompt: Optional[str] = None, **kwargs
    ) -> LLMResponse:
        """
        Generate mock response.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional parameters

        Returns:
            Mock LLMResponse
        """
        # Generate a simple mock recommendation
        mock_response = f"""Based on the code analysis, here are refactoring recommendations:

1. **Extract Method**: Break down the complex function into smaller, focused methods.
   - Impact: Improves readability and maintainability
   - Effort: Medium
   - Example: Extract validation logic into a separate method.

2. **Reduce Complexity**: Simplify conditional logic using early returns.
   - Impact: Improves readability and testability
   - Effort: Low
   - Example: Use guard clauses instead of nested if statements.

3. **Add Type Hints**: Add type annotations to function signatures.
   - Impact: Improves code clarity and IDE support
   - Effort: Low
   - Example: def process_data(data: List[str]) -> Dict[str, Any]:

These refactorings will improve code quality and maintainability."""
        return LLMResponse(
            content=mock_response, model=self.model, tokens_used=len(mock_response)
        )

    def generate_batch(
        self, prompts: List[str], system_prompt: Optional[str] = None, **kwargs
    ) -> List[LLMResponse]:
        """
        Generate mock responses for batch.

        Args:
            prompts: List of prompts
            system_prompt: Optional system prompt
            **kwargs: Additional parameters

        Returns:
            List of mock LLMResponse
        """
        return [self.generate(p, system_prompt, **kwargs) for p in prompts]

