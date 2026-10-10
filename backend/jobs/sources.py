from abc import ABC, abstractmethod
from typing import Any

from .models import Job


class JobSource(ABC):
    name: str

    @abstractmethod
    def create_job(self, payload: dict[str, Any], user) -> Job:
        raise NotImplementedError


class UserProvidedJobSource(JobSource):
    name = Job.Source.USER_PROVIDED

    def create_job(self, payload: dict[str, Any], user) -> Job:
        return Job.objects.create(
            created_by=user,
            source=self.name,
            title=payload["title"],
            company=payload["company"],
            description=payload["description"],
            location=payload.get("location", ""),
            salary_min=payload.get("salary_min"),
            salary_max=payload.get("salary_max"),
            experience_required=payload.get("experience_required", ""),
            remote=payload.get("remote", False),
            url=payload.get("url", ""),
            posted_at=payload.get("posted_at"),
            skills=payload.get("skills", []),
        )


SOURCE_REGISTRY: dict[str, JobSource] = {
    UserProvidedJobSource.name: UserProvidedJobSource(),
}


def get_source(name: str) -> JobSource:
    try:
        return SOURCE_REGISTRY[name]
    except KeyError as exc:
        raise ValueError(f"Unsupported job source: {name}") from exc
