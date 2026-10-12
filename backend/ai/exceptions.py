import logging

logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    """Base error for AI services (Ollama, Groq, Gemini)."""


class OllamaUnavailableError(AIServiceError):
    def __init__(self, message=None):
        super().__init__(
            message or "Something went wrong on our side. Please try again in a moment."
        )


class OllamaModelNotFoundError(AIServiceError):
    def __init__(self, model: str):
        logger.warning("Ollama model %r is not installed; run `ollama pull %s`.", model, model)
        super().__init__("Something went wrong on our side. Please try again in a moment.")


class ResumeParseError(AIServiceError):
    pass
