"""The "messages" that flow between the agents and the harness.

Agents talk in free text, which is messy. The harness converts that text into these
small typed objects, so everything after that point is predictable code.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    """GIVEN. One job posting, as the harness knows it (the source of truth)."""

    id: str
    title: str
    company: str
    url: str
    tags: list[str]
    description: str


@dataclass(frozen=True)
class Verdict:
    """GIVEN. The Judge agent's opinion about ONE job."""

    job_id: str
    score: int   # 1 (bad fit) .. 10 (perfect fit)
    reason: str  # one sentence, shown in your email

    @classmethod
    def from_dict(cls, data: dict) -> Verdict:
        """TODO(1): build a Verdict from a dict the LLM produced, and DISTRUST it.

        LLM output is untrusted input, exactly like a web form. Make this true:
          * data["job_id"] is required            -> missing key raises KeyError
          * score may arrive as "8" or 8.0        -> convert with int(...)
          * score is clamped into the range 1..10 -> 15 becomes 10, 0 becomes 1
          * reason must not be empty              -> empty/blank raises ValueError

        Hints: int(), max(), min(), str.strip(), `raise ValueError("...")`.
        Check yourself:  pytest tests/test_models.py

        """
        job_id = data["job_id"]
        score = int(data["score"])
        score = max(1, min(score, 10))  # clamp into range
        reason = data["reason"].strip()
        if not reason:
            raise ValueError("reason must not be empty")
        return cls(job_id=job_id, score=score, reason=reason)
        
