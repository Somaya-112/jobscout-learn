from jobscout.store import SeenStore


def test_add_and_is_seen(tmp_path):
    store = SeenStore(tmp_path / "seen.json")
    assert not store.is_seen("a")
    store.add("a")
    assert store.is_seen("a")


def test_persists_across_instances(tmp_path):
    path = tmp_path / "seen.json"
    SeenStore(path).add("a")
    assert SeenStore(path).is_seen("a")


def test_filter_unseen_keeps_order(tmp_path, make_job):
    store = SeenStore(tmp_path / "seen.json")
    store.add("b")
    result = store.filter_unseen([make_job("a"), make_job("b"), make_job("c")])
    assert [j.id for j in result] == ["a", "c"]
