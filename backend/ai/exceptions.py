class AIServiceError(Exception):
    """Base error for AI services (Ollama, Groq, Gemini)."""


class OllamaUnavailableError(AIServiceError):
    def __init__(self, message=None):
        super().__init__(
            message
            or "Ollama is not running. Install Ollama, start it, and pull your model "
            "(see README), or set AI_PROVIDER=groq / gemini in .env."
        )


class OllamaModelNotFoundError(AIServiceError):
    def __init__(self, model: str):
        super().__init__(
            f"Ollama model '{model}' is not available. Run: ollama pull {model}"
        )


class ResumeParseError(AIServiceError):
    pass
