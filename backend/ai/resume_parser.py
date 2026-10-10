import json
import re
from typing import Any

from .exceptions import ResumeParseError
from .llm import get_llm_client
from .resume_schema import empty_resume_document, validate_resume_document

SYSTEM_PROMPT = """You extract structured resume data from raw resume text.
Return ONLY valid JSON matching the required schema.
CRITICAL RULES:
- Never invent or guess information not explicitly present in the resume text.
- If a field is missing, use null for nullable strings or [] for arrays.
- Do not add skills, companies, titles, education, certifications, projects, or achievements that are not in the text.
- Copy names, emails, and dates as written when present.
- "skills" must be a flat list of individual skills (e.g. "Python", "React"), not grouped category strings.
- Keep it compact: at most 3 short description bullets per role (under 20 words each), project descriptions under 25 words."""

USER_PROMPT_TEMPLATE = """Extract resume data from the text below into this JSON shape:
{{
  "personal_information": {{
    "name": null,
    "email": null,
    "phone": null,
    "location": null,
    "linkedin": null,
    "github": null,
    "portfolio": null
  }},
  "summary": null,
  "skills": [],
  "experience": [
    {{
      "company": null,
      "designation": null,
      "start_date": null,
      "end_date": null,
      "description": [],
      "technologies": []
    }}
  ],
  "education": [
    {{
      "degree": null,
      "institution": null,
      "specialization": null,
      "start_year": null,
      "end_year": null
    }}
  ],
  "certifications": [],
  "projects": [
    {{
      "name": null,
      "description": null,
      "technologies": []
    }}
  ],
  "achievements": []
}}

Resume text:
---
{resume_text}
---"""

CORRECTION_PROMPT = """Your previous response was invalid JSON or did not match the schema.
Return ONLY corrected JSON. Do not invent information. Missing values must be null or [].

Previous response:
{previous}

Schema validation errors:
{errors}

Resume text:
---
{resume_text}
---"""


def flatten_skills(skills: list[Any]) -> list[str]:
    """Split grouped entries like "Languages: Python, Java" into individual skills."""
    flat: list[str] = []
    seen: set[str] = set()
    for entry in skills or []:
        text = str(entry or "").strip()
        if ":" in text:
            text = text.split(":", 1)[1]
        # Split on commas/semicolons/pipes that are not inside parentheses.
        for part in re.split(r"[,;|](?![^()]*\))", text):
            skill = part.strip().strip(".").strip()
            if skill and skill.lower() not in seen:
                seen.add(skill.lower())
                flat.append(skill)
    return flat


def extract_json_object(raw: str) -> Any:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            raise ValueError("No JSON object found in model output.")
        return json.loads(match.group(0))


class ResumeParser:
    def __init__(self, client=None):
        self.client = client or get_llm_client()

    @staticmethod
    def _finalise(document: dict[str, Any]) -> dict[str, Any]:
        document["skills"] = flatten_skills(document.get("skills") or [])
        return document

    def parse(self, resume_text: str) -> dict[str, Any]:
        if not resume_text or len(resume_text.strip()) < 30:
            raise ResumeParseError(
                "Not enough text to parse. Upload a readable PDF/DOCX resume."
            )

        user_prompt = USER_PROMPT_TEMPLATE.format(resume_text=resume_text[:50000])
        raw = self.client.generate_json(SYSTEM_PROMPT, user_prompt)

        try:
            payload = extract_json_object(raw)
            return self._finalise(validate_resume_document(payload))
        except ValueError as first_error:
            correction = CORRECTION_PROMPT.format(
                previous=raw[:4000],
                errors=str(first_error),
                resume_text=resume_text[:50000],
            )
            raw_retry = self.client.generate_json(SYSTEM_PROMPT, correction)
            try:
                payload = extract_json_object(raw_retry)
                return self._finalise(validate_resume_document(payload))
            except ValueError as second_error:
                raise ResumeParseError(
                    f"Could not parse resume with AI: {second_error}"
                ) from second_error
