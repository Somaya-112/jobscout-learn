from unittest.mock import patch

from jobscout.store import SeenStore
from jobscout.tools import build_scout_tools


def test_search_jobs_fills_cache_and_returns_small_cards(tmp_path, make_job):
    cache: dict = {}
    (search_jobs,) = build_scout_tools(cache, SeenStore(tmp_path / "s.json"))
    with patch("jobscout.tools.fetch_remotive", return_value=[make_job("a"), make_job("b")]):
        cards = search_jobs(keyword="python")
    assert set(cache) == {"a", "b"}                      # shared memory was filled
    assert [c["id"] for c in cards] == ["a", "b"]
    assert "description" not in cards[0]                 # cards stay small
    assert {"id", "title", "company", "tags"} <= set(cards[0])


def test_search_jobs_hides_jobs_already_alerted(tmp_path, make_job):
    cache: dict = {}
    store = SeenStore(tmp_path / "s.json")
    store.add("a")
    (search_jobs,) = build_scout_tools(cache, store)
    with patch("jobscout.tools.fetch_remotive", return_value=[make_job("a"), make_job("b")]):
        cards = search_jobs(keyword="python")
    assert [c["id"] for c in cards] == ["b"]
    assert "a" not in cache
