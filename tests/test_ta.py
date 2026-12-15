import pytest

from vio.review import ta_outcome
from vio.screen import collect, make_batches


def recs(n):
    return [dict(key=f"k{i}", title="T" * 10, abstract="A" * 90) for i in range(n)]


def test_every_record_in_one_batch():
    batches = make_batches(recs(25), "T", 500)
    ids = [i for b in batches for i, _ in b]
    assert len(ids) == len(set(ids)) == 25 and all(len(b) <= 5 for b in batches)


def test_collect_refuses_missing_keys(tmp_path):
    (tmp_path / "T01.csv").write_text("id,decision,reason\nT0001,include,\n", encoding="utf-8")
    with pytest.raises(ValueError):
        collect(tmp_path, ["T0001", "T0002"])


def test_either_pass_keeps():
    out = ta_outcome({"a": "include", "b": "exclude", "c": "exclude"},
                     {"a": "exclude", "b": "include", "c": "exclude"}, ["a", "b", "c"])
    assert out == {"a": "include", "b": "include", "c": "exclude"}


def test_stopped_batch_is_logged_not_dropped():
    # pass 2 never saw d and e (its batch was stopped): d is kept on pass 1's include; e waits for the author
    out = ta_outcome({"d": "include", "e": "exclude"}, {}, ["d", "e"])
    assert out == {"d": "include", "e": "unscreened"}
