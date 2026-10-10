import json
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from ai.exceptions import AIServiceError
from ai.llm import CloudAIError, FallbackClient, GeminiClient, GroqClient, get_llm_client
from ai.ollama_client import OllamaClient


class ProviderSelectionTests(SimpleTestCase):
    @override_settings(AI_PROVIDER="ollama", AI_FALLBACK_PROVIDERS=[])
    def test_default_is_local_ollama(self):
        self.assertIsInstance(get_llm_client(), OllamaClient)

    @override_settings(AI_PROVIDER="groq", AI_FALLBACK_PROVIDERS=["gemini"], GROQ_API_KEY="g", GEMINI_API_KEY="m")
    def test_groq_with_gemini_fallback(self):
        client = get_llm_client()
        self.assertIsInstance(client, FallbackClient)
        self.assertEqual([type(item) for item in client.clients], [GroqClient, GeminiClient])

    @override_settings(AI_PROVIDER="groq", AI_FALLBACK_PROVIDERS=[], GROQ_API_KEY="")
    def test_missing_key_falls_back_to_ollama(self):
        self.assertIsInstance(get_llm_client(), OllamaClient)

    def test_fallback_uses_next_provider_when_first_fails(self):
        class Broken:
            name = "Broken"

            def generate_json(self, system_prompt, user_prompt):
                raise CloudAIError("down")

        class Works:
            name = "Works"

            def generate_json(self, system_prompt, user_prompt):
                return '{"ok": true}'

        self.assertEqual(FallbackClient([Broken(), Works()]).generate_json("s", "u"), '{"ok": true}')
        with self.assertRaises(AIServiceError):
            FallbackClient([Broken()]).generate_json("s", "u")


class CloudClientTests(SimpleTestCase):
    @override_settings(GROQ_API_KEY="g", GROQ_MODEL="qwen/qwen3.8-27b", CLOUD_AI_TIMEOUT_SECONDS=5)
    @patch("ai.llm._post_json")
    def test_groq_requests_json_mode(self, post):
        post.return_value = {"choices": [{"message": {"content": '{"name": "A"}'}}]}
        self.assertEqual(GroqClient().generate_json("sys", "user"), '{"name": "A"}')
        url, payload, headers = post.call_args.args[:3]
        self.assertIn("api.groq.com", url)
        self.assertEqual(payload["response_format"], {"type": "json_object"})
        self.assertEqual(headers["Authorization"], "Bearer g")

    @override_settings(GEMINI_API_KEY="SECRET-KEY-123", GEMINI_MODEL="gemini-2.5-flash", CLOUD_AI_TIMEOUT_SECONDS=5)
    @patch("ai.llm._post_json")
    def test_gemini_key_sent_in_header_not_url(self, post):
        post.return_value = {"candidates": [{"content": {"parts": [{"text": '{"a": 1}'}]}}]}
        self.assertEqual(json.loads(GeminiClient().generate_json("sys", "user")), {"a": 1})
        url, payload, headers = post.call_args.args[:3]
        self.assertNotIn("SECRET-KEY-123", url)
        self.assertEqual(headers["x-goog-api-key"], "SECRET-KEY-123")
        self.assertEqual(payload["generationConfig"]["responseMimeType"], "application/json")
