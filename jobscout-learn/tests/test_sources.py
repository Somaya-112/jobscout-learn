from unittest.mock import MagicMock, patch

from jobscout.sources import fetch_remotive

FAKE = {"jobs": [{"id": 1, "title": "Python Intern", "company_name": "Acme",
                  "url": "https://acme.test/1", "tags": ["python"],
                  "description": "<p>Build <b>things</b></p>"}]}


def test_fetch_remotive_normalizes_jobs():
    resp = MagicMock()
    resp.json.return_value = FAKE
    with patch("jobscout.sources.requests.get", return_value=resp):
        jobs = fetch_remotive("python")
    assert jobs[0].id == "remotive:1"
    assert jobs[0].description == "Build things"
