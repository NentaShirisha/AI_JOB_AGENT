from typing import Any

from .exceptions import AIServiceError
from .llm import get_llm_client
from .resume_parser import extract_json_object

SYSTEM_PROMPT = """You prepare job applications using only the supplied candidate facts and job description.
Never invent companies, degrees, skills, certifications, experience, projects, achievements, metrics, or dates.
If the candidate facts do not support an answer, say that the candidate should provide or review the missing detail.
Return only valid JSON with keys: cover_letter, resume_suggestions, relevant_projects, skills_to_highlight, answers.
answers must be an array of objects with question and generated_answer strings."""


class ApplicationPreparationError(AIServiceError):
    pass


class ApplicationGenerator:
    def __init__(self, client=None):
        self.client = client or get_llm_client()

    def generate(
        self,
        candidate_context: dict[str, Any],
        resume_context: dict[str, Any],
        job_context: dict[str, Any],
        questions: list[str],
    ) -> dict[str, Any]:
        prompt = f"""Prepare an application from these facts.

Candidate profile:
{candidate_context}

Resume data and text:
{resume_context}

Job:
{job_context}

Application questions to answer:
{questions}

Use an empty list when there are no resume suggestions, projects, skills, or questions."""
        try:
            raw = self.client.generate_json(SYSTEM_PROMPT, prompt)
            payload = extract_json_object(raw)
        except (ValueError, TypeError) as exc:
            raise ApplicationPreparationError(
                "The AI model returned invalid application preparation JSON. Try regenerating."
            ) from exc

        if not isinstance(payload, dict):
            raise ApplicationPreparationError("The AI model returned an invalid preparation object.")
        for key in ("cover_letter", "resume_suggestions", "relevant_projects", "skills_to_highlight", "answers"):
            if key not in payload:
                raise ApplicationPreparationError(f"The AI response is missing '{key}'.")
        if not isinstance(payload["cover_letter"], str) or not isinstance(payload["answers"], list):
            raise ApplicationPreparationError("The AI model returned an invalid application preparation shape.")
        normalized_answers = []
        for answer in payload["answers"]:
            if not isinstance(answer, dict) or not isinstance(answer.get("question"), str) or not isinstance(answer.get("generated_answer"), str):
                raise ApplicationPreparationError("The AI model returned an invalid application answer.")
            normalized_answers.append({
                "question": answer["question"],
                "generated_answer": answer["generated_answer"],
            })
        return {
            "cover_letter": payload["cover_letter"],
            "resume_suggestions": [str(item) for item in payload["resume_suggestions"]],
            "relevant_projects": [str(item) for item in payload["relevant_projects"]],
            "skills_to_highlight": [str(item) for item in payload["skills_to_highlight"]],
            "answers": normalized_answers,
        }
