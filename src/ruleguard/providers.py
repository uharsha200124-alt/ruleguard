"""Thin adapters so the judge and generator can call any provider.

Nothing else in this package should import anthropic/openai directly -
go through LLMClient so the tool never locks a user into one vendor.
"""

from __future__ import annotations

from typing import Protocol


class LLMClient(Protocol):
    def complete(self, system: str, prompt: str) -> str:
        """Return the model's raw text reply to one single-turn call."""
        ...


class AnthropicClient:
    def __init__(self, model: str = "claude-sonnet-5-6", api_key: str | None = None) -> None:
        import anthropic  # local import: optional dependency

        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model

    def complete(self, system: str, prompt: str) -> str:
        resp = self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(block.text for block in resp.content if block.type == "text")


class OpenAIClient:
    def __init__(self, model: str = "gpt-4o", api_key: str | None = None) -> None:
        import openai  # local import: optional dependency

        self._client = openai.OpenAI(api_key=api_key)
        self._model = model

    def complete(self, system: str, prompt: str) -> str:
        resp = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        )
        return resp.choices[0].message.content or ""


class GeminiClient:
    """Uses Google AI Studio's free tier. Get a key at aistudio.google.com/apikey.

    Reads GEMINI_API_KEY (or GOOGLE_API_KEY) from the environment if api_key
    is not passed explicitly - this is the official SDK's own default lookup.
    """

    def __init__(self, model: str = "gemini-3.5-flash-lite", api_key: str | None = None) -> None:
        from google import genai  # local import: optional dependency

        self._client = genai.Client(api_key=api_key) if api_key else genai.Client()
        self._model = model

    def complete(self, system: str, prompt: str) -> str:
        from google.genai import types

        resp = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=system),
        )
        return resp.text or ""


class MockClient:
    """Returns scripted replies in order; raises once the script runs out.

    Used by the tool's own test suite so judge/generator logic can be
    verified with no API key and no network call.
    """

    def __init__(self, scripted_replies: list[str]) -> None:
        self._replies = list(scripted_replies)
        self.calls: list[tuple[str, str]] = []

    def complete(self, system: str, prompt: str) -> str:
        self.calls.append((system, prompt))
        if not self._replies:
            raise RuntimeError("MockClient: no scripted replies left")
        return self._replies.pop(0)


def build_client(provider: str, model: str | None = None, api_key: str | None = None) -> LLMClient:
    if provider == "anthropic":
        return AnthropicClient(model=model or "claude-sonnet-5-6", api_key=api_key)
    if provider == "openai":
        return OpenAIClient(model=model or "gpt-4o", api_key=api_key)
    if provider == "gemini":
        return GeminiClient(model=model or "gemini-3.5-flash-lite", api_key=api_key)
    raise ValueError(f"unknown provider: {provider!r} (expected 'anthropic', 'openai', or 'gemini')")
