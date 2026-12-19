import pytest

from jobscout.harness import parse_agent_json, select_alerts
from jobscout.models import Verdict
from jobscout.store import SeenStore


# ---- exercise 5: parse_agent_json -------------------------------------------------
def test_parse_dict_passthrough():
    assert parse_agent_json({"a": 1}) == {"a": 1}


def test_parse_clean_string():
    assert parse_agent_json('{"a": 1}') == {"a": 1}


def test_parse_markdown_fence_and_chatter():
    raw = 'Sure! Here you go:\n```json\n{"shortlist": ["x"]}\n```\nHope that helps.'
    assert parse_agent_json(raw) == {"shortlist": ["x"]}


@pytest.mark.parametrize("raw", ["no json here", "{broken json", ""])
def test_parse_bad_output_raises_value_error(raw):
    with pytest.raises(ValueError):
        parse_agent_json(raw)


# ---- exercise 6: select_alerts ----------------------------------------------------
def v(job_id, score):
    return Verdict(job_id, score, "reason")


def test_select_drops_unknown_low_and_seen(tmp_path, make_job):
    cache = {"ok": make_job("ok"), "low": make_job("low"), "seen": make_job("seen")}
    store = SeenStore(tmp_path / "s.json")
    store.add("seen")
    verdicts = [v("ok", 9), v("low", 3), v("seen", 10), v("ghost", 10)]
    picked = select_alerts(verdicts, cache, store, threshold=7, limit=5)
    assert [job.id for job, _ in picked] == ["ok"]


def test_select_sorts_best_first_and_respects_limit(tmp_path, make_job):
    cache = {i: make_job(i) for i in "abc"}
    store = SeenStore(tmp_path / "s.json")
    picked = select_alerts([v("a", 7), v("b", 10), v("c", 8)], cache, store, 7, limit=2)
    assert [job.id for job, _ in picked] == ["b", "c"]


def test_select_duplicate_ids_keep_best_score(tmp_path, make_job):
    cache = {"a": make_job("a")}
    picked = select_alerts([v("a", 7), v("a", 9)], cache, SeenStore(tmp_path / "s.json"), 7, 5)
    assert len(picked) == 1 and picked[0][1].score == 9
