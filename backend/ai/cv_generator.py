"""Tailor the candidate's CV to one job, without inventing anything.

The model only rewrites wording and chooses an order. It refers to experience and
projects by index, and may only pick skills from the resume's own list; names,
companies, dates, education and contact details are copied from the parsed resume.
"""

import json
import re
from typing import Any

from .exceptions import AIServiceError
from .llm import get_llm_client
from .resume_parser import extract_json_object, flatten_skills

MAX_SKILLS = 24
MAX_BULLETS = 5
MAX_PROJECTS = 4

SYSTEM_PROMPT = """You tailor a candidate's CV to a specific job.
STRICT RULES:
- Use ONLY facts in the candidate's resume. Never invent employers, titles, dates, degrees,
  certifications, tools, metrics, numbers or achievements.
- You may rephrase, shorten, and reorder, and use the job's vocabulary where the resume supports it.
- Skills must be copied exactly from the provided skills list; choose the most relevant first.
- Refer to experience and projects by their "index" from the input.
- Write bullets as concise action statements (under 30 words), past tense for past roles.
Return ONLY valid JSON."""

USER_TEMPLATE = """Job:
{job}

Candidate resume (indexed):
{resume}

Return JSON exactly in this shape:
{{
  "headline": "short professional headline for this job, e.g. 'Python Full Stack Developer'",
  "summary": "3-4 sentence professional summary aimed at this job",
  "skills": ["exact skill names from the resume, most relevant to this job first"],
  "experience": [{{"index": 0, "bullets": ["..."]}}],
  "projects": [{{"index": 0, "description": "1-2 sentences emphasising what matters for this job"}}]
}}
Include every experience index. Include up to {max_projects} projects, most relevant first."""


class CVGenerationError(AIServiceError):
    pass


def _text(value: Any, limit: int = 1200) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def _indexed_resume(parsed: dict[str, Any]) -> dict[str, Any]:
    return {
        "summary": parsed.get("summary"),
        "skills": flatten_skills(parsed.get("skills") or []),
        "experience": [
            {
                "index": index,
                "designation": item.get("designation"),
                "company": item.get("company"),
                "description": item.get("description") or [],
                "technologies": item.get("technologies") or [],
            }
            for index, item in enumerate(parsed.get("experience") or [])
        ],
        "projects": [
            {
                "index": index,
                "name": item.get("name"),
                "description": item.get("description"),
                "technologies": item.get("technologies") or [],
            }
            for index, item in enumerate(parsed.get("projects") or [])
        ],
        "certifications": parsed.get("certifications") or [],
        "achievements": parsed.get("achievements") or [],
    }


def _as_index(value: Any, size: int) -> int | None:
    try:
        index = int(value)
    except (TypeError, ValueError):
        return None
    return index if 0 <= index < size else None


def build_cv(parsed: dict[str, Any], tailored: dict[str, Any], job_title: str = "") -> dict[str, Any]:
    """Merge the model's tailoring with facts copied from the resume."""
    personal = parsed.get("personal_information") or {}
    resume_skills = flatten_skills(parsed.get("skills") or [])
    by_lower = {skill.lower(): skill for skill in resume_skills}

    # Skills: only ones that exist in the resume, relevant first, then the rest.
    chosen = []
    for skill in tailored.get("skills") or []:
        original = by_lower.get(_text(skill, 128).lower())
        if original and original not in chosen:
            chosen.append(original)
    skills = (chosen + [skill for skill in resume_skills if skill not in chosen])[:MAX_SKILLS]

    # Experience: keep the resume's order, companies and dates; take rewritten bullets by index.
    experiences = parsed.get("experience") or []
    bullets_by_index: dict[int, list[str]] = {}
    for item in tailored.get("experience") or []:
        index = _as_index(item.get("index") if isinstance(item, dict) else None, len(experiences))
        if index is not None:
            bullets = [_text(bullet, 300) for bullet in item.get("bullets") or [] if _text(bullet, 300)]
            if bullets:
                bullets_by_index[index] = bullets[:MAX_BULLETS]
    experience = [
        {
            "designation": _text(item.get("designation"), 255),
            "company": _text(item.get("company"), 255),
            "start_date": _text(item.get("start_date"), 32),
            "end_date": _text(item.get("end_date"), 32) or "Present",
            "bullets": bullets_by_index.get(index)
            or [_text(line, 300) for line in item.get("description") or [] if _text(line, 300)][:MAX_BULLETS],
        }
        for index, item in enumerate(experiences)
        if item.get("company") or item.get("designation")
    ]

    # Projects: model chooses order and wording; names and tech come from the resume.
    resume_projects = parsed.get("projects") or []
    projects = []
    for item in tailored.get("projects") or []:
        index = _as_index(item.get("index") if isinstance(item, dict) else None, len(resume_projects))
        if index is None or any(project["index"] == index for project in projects):
            continue
        original = resume_projects[index]
        projects.append({
            "index": index,
            "name": _text(original.get("name"), 255),
            "description": _text(item.get("description"), 500) or _text(original.get("description"), 500),
            "technologies": [str(tech) for tech in original.get("technologies") or []],
        })
        if len(projects) >= MAX_PROJECTS:
            break
    if not projects:
        projects = [
            {
                "index": index,
                "name": _text(item.get("name"), 255),
                "description": _text(item.get("description"), 500),
                "technologies": [str(tech) for tech in item.get("technologies") or []],
            }
            for index, item in enumerate(resume_projects[:MAX_PROJECTS])
            if item.get("name")
        ]
    for project in projects:
        project.pop("index", None)

    return {
        "name": _text(personal.get("name"), 255),
        "headline": _text(tailored.get("headline"), 120) or _text(job_title, 120),
        "contact": {
            key: _text(personal.get(key), 255)
            for key in ("email", "phone", "location", "linkedin", "github", "portfolio")
            if _text(personal.get(key), 255)
        },
        "summary": _text(tailored.get("summary"), 900) or _text(parsed.get("summary"), 900),
        "skills": skills,
        "experience": experience,
        "projects": projects,
        "education": [
            {
                "degree": _text(item.get("degree"), 255),
                "institution": _text(item.get("institution"), 255),
                "specialization": _text(item.get("specialization"), 255),
                "start_year": _text(item.get("start_year"), 8),
                "end_year": _text(item.get("end_year"), 8),
            }
            for item in parsed.get("education") or []
            if item.get("degree") or item.get("institution")
        ],
        "certifications": [_text(item, 255) for item in parsed.get("certifications") or [] if _text(item, 255)],
        "achievements": [_text(item, 300) for item in parsed.get("achievements") or [] if _text(item, 300)],
    }


class CVGenerator:
    def __init__(self, client=None):
        self.client = client or get_llm_client()

    def generate(self, parsed: dict[str, Any], job: dict[str, Any]) -> dict[str, Any]:
        if not parsed:
            raise CVGenerationError("Parse a resume before generating a CV.")
        prompt = USER_TEMPLATE.format(
            job=json.dumps(
                {
                    "title": job.get("title"),
                    "company": job.get("company"),
                    "skills": job.get("skills") or [],
                    "description": _text(job.get("description"), 6000),
                },
                ensure_ascii=False,
            ),
            resume=json.dumps(_indexed_resume(parsed), ensure_ascii=False)[:30000],
            max_projects=MAX_PROJECTS,
        )
        raw = self.client.generate_json(SYSTEM_PROMPT, prompt)
        try:
            tailored = extract_json_object(raw)
        except (ValueError, TypeError) as exc:
            raise CVGenerationError("The AI model returned an invalid CV. Try regenerating.") from exc
        if not isinstance(tailored, dict):
            raise CVGenerationError("The AI model returned an invalid CV. Try regenerating.")
        return build_cv(parsed, tailored, job.get("title") or "")
