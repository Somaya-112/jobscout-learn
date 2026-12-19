import pytest

from jobscout.models import Verdict


def test_valid_verdict():
    v = Verdict.from_dict({"job_id": "a", "score": 8, "reason": "good fit"})
    assert (v.job_id, v.score, v.reason) == ("a", 8, "good fit")


def test_score_is_converted_from_string_or_float():
    assert Verdict.from_dict({"job_id": "a", "score": "8", "reason": "x"}).score == 8
    assert Verdict.from_dict({"job_id": "a", "score": 7.0, "reason": "x"}).score == 7


def test_score_is_clamped_to_1_10():
    assert Verdict.from_dict({"job_id": "a", "score": 15, "reason": "x"}).score == 10
    assert Verdict.from_dict({"job_id": "a", "score": 0, "reason": "x"}).score == 1


def test_missing_job_id_raises():
    with pytest.raises(KeyError):
        Verdict.from_dict({"score": 5, "reason": "x"})


def test_blank_reason_raises():
    with pytest.raises(ValueError):
        Verdict.from_dict({"job_id": "a", "score": 5, "reason": "   "})
