"""Choose the language model that reads resumes and drafts applications.

AI_PROVIDER selects the primary model: "ollama" (local, default), "groq" or "gemini".
AI_FALLBACK_PROVIDERS lists backups tried in order when the primary fails, e.g. "gemini".
Every client exposes generate_json(system_prompt, user_prompt) -> str.
"""

import json
import logging
import urllib.error
import urllib.request
from typing import Any

from django.conf import settings

from .exceptions import AIServiceError
from .ollama_client import OllamaClient

logger = logging.getLogger(__name__)


class CloudAIError(AIServiceError):
    pass


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str], provider: str, timeout: int) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "JobAgent/1.0", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise CloudAIError(f"{provider} rejected the API key. Check it in .env.") from exc
        if exc.code == 429:
            raise CloudAIError(f"{provider} rate limit reached. Try again in a minute.") from exc
        raise CloudAIError(f"{provider} request failed (HTTP {exc.code}).") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise CloudAIError(f"{provider} could not be reached.") from exc


class GroqClient:
    """Groq's OpenAI-compatible chat API in JSON mode."""

    name = "Groq"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or settings.GROQ_API_KEY
        self.model = model or settings.GROQ_MODEL

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        payload = {
            "model": self.model,
            "temperature": 0.1,
            "max_completion_tokens": 4096,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if self.model.startswith("qwen/"):
            payload["reasoning_effort"] = "none"  # extraction needs no thinking tokens
        result = _post_json(
            "https://api.groq.com/openai/v1/chat/completions",
            payload,
            {"Authorization": f"Bearer {self.api_key}"},
            self.name,
            settings.CLOUD_AI_TIMEOUT_SECONDS,
        )
        try:
            content = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise CloudAIError("Groq returned an empty response.") from exc
        if not content:
            raise CloudAIError("Groq returned an empty response.")
        return content


class GeminiClient:
    """Google Gemini generateContent API with JSON output."""

    name = "Gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1, "maxOutputTokens": 8192},
        }
        result = _post_json(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            payload,
            {"x-goog-api-key": self.api_key},  # header, so the key never appears in URLs or logs
            self.name,
            settings.CLOUD_AI_TIMEOUT_SECONDS,
        )
        try:
            parts = result["candidates"][0]["content"]["parts"]
            content = "".join(part.get("text", "") for part in parts)
        except (KeyError, IndexError, TypeError) as exc:
            raise CloudAIError("Gemini returned an empty response.") from exc
        if not content:
            raise CloudAIError("Gemini returned an empty response.")
        return content


class FallbackClient:
    """Try each client in order; the first successful answer wins."""

    def __init__(self, clients: list):
        self.clients = clients
        self.name = " → ".join(getattr(client, "name", "Ollama") for client in clients)

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        errors = []
        for client in self.clients:
            try:
                return client.generate_json(system_prompt, user_prompt)
            except AIServiceError as exc:
                logger.warning("AI provider %s failed: %s", getattr(client, "name", "Ollama"), exc)
                errors.append(str(exc))
        raise CloudAIError(" ".join(errors) or "No AI provider is configured.")


def _build(provider: str):
    provider = provider.strip().lower()
    if provider == "groq" and settings.GROQ_API_KEY:
        return GroqClient()
    if provider == "gemini" and settings.GEMINI_API_KEY:
        return GeminiClient()
    if provider == "ollama":
        return OllamaClient()
    return None


def get_llm_client():
    names = [settings.AI_PROVIDER, *settings.AI_FALLBACK_PROVIDERS]
    clients = [client for client in (_build(name) for name in names if name) if client is not None]
    if not clients:
        return OllamaClient()
    return clients[0] if len(clients) == 1 else FallbackClient(clients)
