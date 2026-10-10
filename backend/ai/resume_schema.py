from copy import deepcopy
from typing import Any

from jsonschema import Draft202012Validator

RESUME_PARSED_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "personal_information",
        "summary",
        "skills",
        "experience",
        "education",
        "certifications",
        "projects",
        "achievements",
    ],
    "properties": {
        "personal_information": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "name": {"type": ["string", "null"]},
                "email": {"type": ["string", "null"]},
                "phone": {"type": ["string", "null"]},
                "location": {"type": ["string", "null"]},
                "linkedin": {"type": ["string", "null"]},
                "github": {"type": ["string", "null"]},
                "portfolio": {"type": ["string", "null"]},
            },
        },
        "summary": {"type": ["string", "null"]},
        "skills": {"type": "array", "items": {"type": "string"}},
        "experience": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "company": {"type": ["string", "null"]},
                    "designation": {"type": ["string", "null"]},
                    "start_date": {"type": ["string", "null"]},
                    "end_date": {"type": ["string", "null"]},
                    "description": {"type": "array", "items": {"type": "string"}},
                    "technologies": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "education": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "degree": {"type": ["string", "null"]},
                    "institution": {"type": ["string", "null"]},
                    "specialization": {"type": ["string", "null"]},
                    "start_year": {"type": ["string", "null"]},
                    "end_year": {"type": ["string", "null"]},
                },
            },
        },
        "certifications": {"type": "array", "items": {"type": "string"}},
        "projects": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "name": {"type": ["string", "null"]},
                    "description": {"type": ["string", "null"]},
                    "technologies": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "achievements": {"type": "array", "items": {"type": "string"}},
    },
}

VALIDATOR = Draft202012Validator(RESUME_PARSED_SCHEMA)


def empty_resume_document() -> dict[str, Any]:
    return {
        "personal_information": {
            "name": None,
            "email": None,
            "phone": None,
            "location": None,
            "linkedin": None,
            "github": None,
            "portfolio": None,
        },
        "summary": None,
        "skills": [],
        "experience": [],
        "education": [],
        "certifications": [],
        "projects": [],
        "achievements": [],
    }


def validate_resume_document(data: Any) -> dict[str, Any]:
    errors = sorted(VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        messages = [e.message for e in errors[:5]]
        raise ValueError("; ".join(messages))
    return deepcopy(data)
