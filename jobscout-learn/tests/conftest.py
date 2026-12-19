import pytest

from jobscout.config import Settings
from jobscout.models import Job


@pytest.fixture
def make_job():
    def _make(job_id="a", title="Python Intern"):
        return Job(job_id, title, "Acme", f"https://x.test/{job_id}", ["python"], "desc")

    return _make


@pytest.fixture
def settings(tmp_path):
    profile = tmp_path / "profile.md"
    profile.write_text("Junior developer. Python, ML.", encoding="utf-8")
    return Settings(
        gemini_api_key="k", model_id="m", gmail_user="", gmail_app_password="",
        ntfy_topic=None, keywords=["python intern"], profile_path=profile,
        seen_path=tmp_path / "seen.json", dry_run=True,
    )
