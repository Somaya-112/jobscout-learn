"""Tests the whole harness with FAKE agents: no LLM, no network, no API quota.

This is how you test non-deterministic systems: fake the LLM-driven parts, then check
that the deterministic harness around them behaves correctly.
"""

import json

from jobscout.harness import Harness
from jobscout.prompts import JUDGE_TASK
from jobscout.store import SeenStore


def test_judge_prompt_contract():
    """Exercise 4: your prompt must contain the placeholders and the JSON keys the harness expects."""
    for needle in ["$profile", "$candidates", "$threshold",
                   "verdicts", "job_id", "score", "reason", "feedback", "final_answer"]:
        assert needle in JUDGE_TASK, f"JUDGE_TASK is missing {needle!r}"


class FakeScout:
    def __init__(self, cache, batches):
        self.cache, self.batches, self.tasks = cache, batches, []

    def run(self, task):
        self.tasks.append(task)
        batch = self.batches[len(self.tasks) - 1]
        for job in batch:
            self.cache[job.id] = job  # what the real search_jobs tool does
        return json.dumps({"shortlist": [j.id for j in batch]})


class FakeJudge:
    def __init__(self, replies):
        self.replies = list(replies)

    def run(self, task):
        return self.replies.pop(0)


def test_only_good_validated_matches_are_alerted(settings, make_job):
    store = SeenStore(settings.seen_path)
    h = Harness(settings, store)
    good, bad = make_job("good"), make_job("bad")
    h.scout = FakeScout(h.cache, [[good, bad]])
    h.judge = FakeJudge([json.dumps({
        "verdicts": [
            {"job_id": "good", "score": 9, "reason": "fits"},
            {"job_id": "bad", "score": 3, "reason": "too senior"},
            {"job_id": "ghost", "score": 10, "reason": "hallucinated id"},
        ],
        "feedback": "",
    })])
    report = h.run()
    assert [j.id for j, _ in report.alerts] == ["good"]
    assert store.is_seen("good") and not store.is_seen("bad")


def test_judge_feedback_reaches_scout_in_round_two(settings, make_job):
    store = SeenStore(settings.seen_path)
    h = Harness(settings, store)
    a, b = make_job("a"), make_job("b")
    h.scout = FakeScout(h.cache, [[a], [b]])
    h.judge = FakeJudge([
        json.dumps({"verdicts": [{"job_id": "a", "score": 2, "reason": "senior"}],
                    "feedback": "try intern roles"}),
        json.dumps({"verdicts": [{"job_id": "b", "score": 8, "reason": "intern"}],
                    "feedback": ""}),
    ])
    report = h.run()
    assert report.rounds == 2
    assert "try intern roles" in h.scout.tasks[1]        # agent-to-agent communication
    assert [j.id for j, _ in report.alerts] == ["b"]


def test_garbage_from_scout_is_handled(settings):
    h = Harness(settings, SeenStore(settings.seen_path))

    class Garbage:
        def run(self, task):
            return "I could not find anything, sorry"

    h.scout, h.judge = Garbage(), Garbage()
    assert h.run().alerts == []
