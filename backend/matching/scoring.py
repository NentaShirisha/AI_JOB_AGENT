import math
import re
from decimal import Decimal
from threading import Lock
from typing import Callable, Iterable

from django.conf import settings

from candidates.models import Candidate
from jobs.models import Job, JobPreference

from .exceptions import SemanticModelUnavailable

WEIGHTS = {
    "skill_score": Decimal("0.35"),
    "experience_score": Decimal("0.20"),
    "location_score": Decimal("0.15"),
    "salary_score": Decimal("0.10"),
    "semantic_score": Decimal("0.20"),
}
_MODEL = None
_MODEL_ERROR: Exception | None = None
_MODEL_LOCK = Lock()


def _normalise(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _normalise_list(values: Iterable[str]) -> set[str]:
    return {_normalise(str(value)) for value in values if str(value).strip()}


def _clamp(score: float | Decimal) -> Decimal:
    return Decimal(str(round(max(0.0, min(100.0, float(score))), 2)))


def _experience_floor(value: str) -> float | None:
    numbers = re.findall(r"\d+(?:\.\d+)?", value or "")
    return float(numbers[0]) if numbers else None


def skill_score(candidate: Candidate, job: Job) -> tuple[Decimal, list[str], list[str]]:
    candidate_skills = {
        _normalise(skill.skill): skill.skill
        for skill in candidate.skills.all()
        if skill.skill.strip()
    }
    required = {_normalise(str(item)): str(item).strip() for item in job.skills if str(item).strip()}  # keep the job's casing
    if not required:
        return Decimal("0.00"), [], []
    matched_keys = sorted(set(candidate_skills) & set(required))
    missing_keys = sorted(set(required) - set(candidate_skills))
    matched = [candidate_skills[key] for key in matched_keys]
    missing = [required[key] for key in missing_keys]
    return _clamp(len(matched) / len(required) * 100), matched, missing


def skill_gain(job: Job) -> Decimal:
    """Points the overall score rises for each missing job skill the candidate adds."""
    required = _normalise_list(job.skills)
    if not required:
        return Decimal("0.00")
    return _clamp(WEIGHTS["skill_score"] * Decimal(100) / len(required))


def experience_score(candidate: Candidate, job: Job) -> Decimal:
    required = _experience_floor(job.experience_required)
    if required is None:
        return Decimal("100.00")
    if candidate.years_of_experience is None:
        return Decimal("0.00")
    return _clamp(float(candidate.years_of_experience) / required * 100)


def location_score(candidate: Candidate, preference: JobPreference, job: Job) -> Decimal:
    locations = _normalise_list(preference.preferred_locations)
    if preference.remote_preference == JobPreference.RemotePreference.REMOTE:
        return Decimal("100.00") if job.remote else Decimal("0.00")
    if preference.remote_preference == JobPreference.RemotePreference.ONSITE:
        return Decimal("0.00") if job.remote else Decimal("100.00")
    if not locations:
        return Decimal("100.00")
    job_location = _normalise(job.location)
    if job.remote and preference.remote_preference in (
        JobPreference.RemotePreference.ANY,
        JobPreference.RemotePreference.HYBRID,
    ):
        return Decimal("100.00")
    return Decimal("100.00") if any(location in job_location for location in locations) else Decimal("0.00")


def salary_score(preference: JobPreference, job: Job) -> Decimal:
    minimum = preference.minimum_salary
    maximum = preference.maximum_salary
    if minimum is None and maximum is None:
        return Decimal("100.00")
    if job.salary_min is None and job.salary_max is None:
        return Decimal("50.00")
    job_min = job.salary_min or job.salary_max
    job_max = job.salary_max or job.salary_min
    if minimum is not None and job_max < minimum:
        return Decimal("0.00")
    if maximum is not None and job_min > maximum:
        return Decimal("0.00")
    return Decimal("100.00")


def _profile_text(candidate: Candidate) -> str:
    skills = ", ".join(skill.skill for skill in candidate.skills.all())
    experience = " ".join(
        f"{item.designation} at {item.company}. {item.description}"
        for item in candidate.experiences.all()
    )
    return f"{candidate.current_designation}. {skills}. {experience}".strip()


def get_embedding_model():
    global _MODEL, _MODEL_ERROR
    if _MODEL is None:
        with _MODEL_LOCK:
            if _MODEL is None:
                if _MODEL_ERROR is not None:  # don't retry a slow failing import on every request
                    raise SemanticModelUnavailable(str(_MODEL_ERROR)) from _MODEL_ERROR
                try:
                    from sentence_transformers import SentenceTransformer

                    _MODEL = SentenceTransformer(settings.MATCHING_EMBEDDING_MODEL)
                except Exception as exc:
                    _MODEL_ERROR = exc
                    raise SemanticModelUnavailable(
                        "Local semantic matching is unavailable. Install the configured Sentence Transformer model "
                        f"({settings.MATCHING_EMBEDDING_MODEL}) and try again."
                    ) from exc
    return _MODEL


_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+#.]*[a-z0-9+#]|[a-z0-9]")
_STOPWORDS = frozenset(
    "a an and are as at be by for from has have in is it its of on or our that the this to "
    "we will with you your they their who what work working team role job our us can".split()
)


def _tfidf_similarities(query: str, documents: list[str]) -> list[float]:
    """Cosine similarity of TF-IDF vectors; dependency-free fallback for embeddings."""
    tokenised = [
        [token for token in _TOKEN_RE.findall(text.lower()) if token not in _STOPWORDS]
        for text in [query, *documents]
    ]
    document_frequency: dict[str, int] = {}
    for tokens in tokenised:
        for token in set(tokens):
            document_frequency[token] = document_frequency.get(token, 0) + 1
    total = len(tokenised)

    def vector(tokens: list[str]) -> dict[str, float]:
        counts: dict[str, int] = {}
        for token in tokens:
            counts[token] = counts.get(token, 0) + 1
        weights = {
            token: (1 + math.log(count)) * (math.log((1 + total) / (1 + document_frequency[token])) + 1)
            for token, count in counts.items()
        }
        norm = math.sqrt(sum(weight * weight for weight in weights.values())) or 1.0
        return {token: weight / norm for token, weight in weights.items()}

    query_vector = vector(tokenised[0])
    return [
        sum(weight * query_vector.get(token, 0.0) for token, weight in vector(tokens).items())
        for tokens in tokenised[1:]
    ]


def text_similarities(query: str, documents: list[str]) -> list[float]:
    """Cosine similarity (-1..1) between query and each document.

    Uses the local Sentence Transformer when it loads; otherwise falls back to TF-IDF
    (some Windows Application Control policies block scipy, which transformers imports).
    """
    if not documents:
        return []
    try:
        model = get_embedding_model()
    except SemanticModelUnavailable:
        return _tfidf_similarities(query, documents)
    vectors = model.encode([query, *documents], normalize_embeddings=True, batch_size=32)
    return [float(vectors[0] @ vector) for vector in vectors[1:]]


def semantic_score(candidate: Candidate, job: Job) -> Decimal:
    similarity = text_similarities(_profile_text(candidate), [job.description])[0]
    return _clamp((similarity + 1) * 50)


def calculate_match(
    candidate: Candidate,
    job: Job,
    preference: JobPreference,
    semantic_scorer: Callable[[Candidate, Job], Decimal] | None = None,
) -> dict:
    skills, matched, missing = skill_score(candidate, job)
    scores = {
        "skill_score": skills,
        "experience_score": experience_score(candidate, job),
        "location_score": location_score(candidate, preference, job),
        "salary_score": salary_score(preference, job),
        "semantic_score": (semantic_scorer or semantic_score)(candidate, job),
    }
    overall = _clamp(sum(scores[key] * WEIGHTS[key] for key in WEIGHTS))
    skill_text = ", ".join(matched) if matched else "no listed skills"
    explanation = (
        f"{overall}% match based on {skill_text}; experience score {scores['experience_score']}%, "
        f"location score {scores['location_score']}%, salary score {scores['salary_score']}%, "
        f"and semantic score {scores['semantic_score']}%."
    )
    return {
        **scores,
        "overall_score": overall,
        "explanation": explanation,
        "matched_skills": matched,
        "missing_skills": missing,
    }
