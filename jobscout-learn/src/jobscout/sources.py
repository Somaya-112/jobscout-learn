"""GIVEN. Job sources. Each source returns a list of normalized `Job` objects.

To add another job board later, write one more function that returns list[Job].
"""

from __future__ import annotations

import re

import requests

from jobscout.models import Job

REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
MAX_DESCRIPTION_CHARS = 600  # small text = fewer tokens = cheaper and faster agents


def _clean_html(html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", html or "")          # drop HTML tags
    return re.sub(r"\s+", " ", text).strip()[:MAX_DESCRIPTION_CHARS]


def fetch_remotive(keyword: str, limit: int = 15, timeout: int = 20) -> list[Job]:
    resp = requests.get(REMOTIVE_URL, params={"search": keyword, "limit": limit}, timeout=timeout)
    resp.raise_for_status()
    return [
        Job(
            id=f"remotive:{j['id']}",
            title=j["title"],
            company=j["company_name"],
            url=j["url"],
            tags=j.get("tags", []),
            description=_clean_html(j.get("description", "")),
        )
        for j in resp.json().get("jobs", [])
    ]
