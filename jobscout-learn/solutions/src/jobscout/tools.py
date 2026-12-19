"""Tools = the ONLY ways an agent can touch the outside world.

smolagents turns a normal Python function into a tool with the @tool decorator and
shows the LLM the function NAME, the DOCSTRING and the TYPE HINTS. So the docstring is
not decoration: it is the instruction manual the LLM reads. Every argument must be
described in an "Args:" block or smolagents raises an error.

Both tools share one dict called `cache` (job id -> Job). This is the team's shared
memory: the Scout fills it, the Judge reads it, and the harness resolves ids with it.
"""

from __future__ import annotations

from smolagents import tool

from jobscout.models import Job
from jobscout.sources import fetch_remotive
from jobscout.store import SeenStore


def build_scout_tools(cache: dict[str, Job], store: SeenStore) -> list:
    """Tools for the SCOUT agent. They are built inside a function (a "closure") so
    that they can see `cache` and `store` without using global variables."""

    @tool
    def search_jobs(keyword: str) -> list:
        """Search remote job boards for a keyword and return compact job cards.

        Args:
            keyword: Search term, for example 'python intern' or 'machine learning'.
        """
        # SOLUTION(3): write the body (about 5 lines). Steps:
        #   1. jobs = fetch_remotive(keyword)
        #   2. drop jobs we already alerted about  (store.filter_unseen)
        #   3. put every remaining job into the shared cache:  cache[job.id] = job
        #   4. return a LIST OF SMALL DICTS: id, title, company, tags (first 6 tags only)
        #      Do NOT return the description: cards are small so the Scout spends few tokens.
        # Check yourself:  pytest tests/test_tools.py
        jobs = store.filter_unseen(fetch_remotive(keyword))
        for job in jobs:
            cache[job.id] = job                       # shared memory for Judge + harness
        return [
            {"id": j.id, "title": j.title, "company": j.company, "tags": j.tags[:6]}
            for j in jobs
        ]

    return [search_jobs]


def build_judge_tools(cache: dict[str, Job]) -> list:
    """GIVEN. Tools for the JUDGE agent."""

    @tool
    def get_job_details(job_id: str) -> dict:
        """Get the full description of ONE job. Only call it if title, tags and snippet
        are not enough to decide.

        Args:
            job_id: The job id exactly as shown in the candidate list.
        """
        job = cache.get(job_id)
        if job is None:
            # Return an error the LLM can read, instead of crashing the whole run.
            return {"error": f"unknown job_id {job_id!r}"}
        return {"id": job.id, "title": job.title, "company": job.company,
                "tags": job.tags, "description": job.description}

    return [get_job_details]
