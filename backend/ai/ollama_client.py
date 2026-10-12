import json
import logging
import urllib.error
import urllib.request
from typing import Any

from django.conf import settings

from .exceptions import OllamaModelNotFoundError, OllamaUnavailableError

logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: int | None = None,
    ):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL
        self.timeout_seconds = timeout_seconds or settings.OLLAMA_TIMEOUT_SECONDS

    def _request(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read().decode("utf-8")
                return json.loads(body)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise OllamaModelNotFoundError(self.model) from exc
            logger.warning("Ollama request failed with HTTP %s.", exc.code)
            raise OllamaUnavailableError() from exc
        except urllib.error.URLError as exc:
            raise OllamaUnavailableError() from exc
        except TimeoutError as exc:
            # Admin hint stays in the log: raise OLLAMA_TIMEOUT_SECONDS or use a smaller model.
            logger.warning("Ollama timed out after %ss (OLLAMA_TIMEOUT_SECONDS).", self.timeout_seconds)
            raise OllamaUnavailableError("That took longer than expected. Please try again.") from exc

    def list_models(self) -> list[str]:
        request = urllib.request.Request(
            f"{self.base_url}/api/tags",
            headers={"Content-Type": "application/json"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError) as exc:
            raise OllamaUnavailableError() from exc
        names: list[str] = []
        for item in payload.get("models") or []:
            name = item.get("name") or item.get("model")
            if name:
                names.append(name)
        return names

    def ensure_model_available(self) -> None:
        available = self.list_models()
        if not any(
            name == self.model or name.startswith(f"{self.model}:")
            for name in available
        ):
            raise OllamaModelNotFoundError(self.model)

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        self.ensure_model_available()
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "think": False,
            # Default 4096 context truncates resume prompts; leave room for the JSON answer too.
            "options": {"num_predict": 2048, "num_ctx": settings.OLLAMA_NUM_CTX},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        result = self._request("/api/chat", payload)
        message = result.get("message") or {}
        content = message.get("content")
        if not content:
            logger.warning("Ollama returned an empty response.")
            raise OllamaUnavailableError()
        logger.debug("Ollama response received (%s chars)", len(content))
        return content
