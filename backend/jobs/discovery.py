import json
import urllib.parse
import urllib.request
from abc import ABC, abstractmethod
from typing import Any

from .models import Job


class JobDiscoveryError(Exception):
    pass


class PublicJobSource(ABC):
    source: str

    @abstractmethod
    def discover(self, identifier: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    def fetch_json(self, url: str) -> Any:
        request = urllib.request.Request(url, headers={"User-Agent": "JobAgent/1.0"})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            raise JobDiscoveryError(f"Could not reach public job source: {exc}") from exc


class GreenhouseSource(PublicJobSource):
    source = Job.Source.AUTHORIZED_ATS

    def discover(self, identifier: str) -> list[dict[str, Any]]:
        board = identifier.strip().rstrip("/").split("/")[-1]
        payload = self.fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{urllib.parse.quote(board)}/jobs?content=true")
        jobs = []
        for item in payload.get("jobs", []):
            location = (item.get("location") or {}).get("name", "")
            jobs.append({
                "title": item.get("title", ""),
                "company": board,
                "description": item.get("content", ""),
                "location": location,
                "url": item.get("absolute_url", ""),
                "posted_at": item.get("updated_at"),
                "skills": [],
                "remote": "remote" in location.lower(),
            })
        return jobs


class LeverSource(PublicJobSource):
    source = Job.Source.AUTHORIZED_ATS

    def discover(self, identifier: str) -> list[dict[str, Any]]:
        site = identifier.strip().rstrip("/").split("/")[-1]
        payload = self.fetch_json(f"https://api.lever.co/v0/postings/{urllib.parse.quote(site)}?mode=json")
        jobs = []
        for item in payload if isinstance(payload, list) else []:
            categories = item.get("categories") or {}
            lists = item.get("lists") or []
            description = item.get("descriptionPlain") or item.get("description") or ""
            jobs.append({
                "title": item.get("text", ""),
                "company": site,
                "description": description,
                "location": categories.get("location", ""),
                "url": item.get("hostedUrl", ""),
                "posted_at": None,
                "skills": [entry.get("text", "") for entry in lists if entry.get("text")],
                "remote": "remote" in (categories.get("commitment", "") + " " + categories.get("location", "")).lower(),
            })
        return jobs


DISCOVERY_SOURCES = {"greenhouse": GreenhouseSource(), "lever": LeverSource()}


def get_discovery_source(name: str) -> PublicJobSource:
    try:
        return DISCOVERY_SOURCES[name]
    except KeyError as exc:
        raise JobDiscoveryError("Supported public sources are greenhouse and lever.") from exc
