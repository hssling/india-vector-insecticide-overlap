from pathlib import Path

import pandas as pd
import pytest

from vio.programme import load_pairs, match

ROOT = Path(__file__).resolve().parents[1]


def pair(**kw):
    base = dict(vector="Phlebotomus argentipes", target="ddt", target_level="active", intervention="IRS (kala-azar)",
                life_stage="adult", operational_states="Bihar;Jharkhand", source_id="s", page="1", vector_source="v",
                monitoring_rule="m", status="current", basis="programme guidance")
    return pd.DataFrame([{**base, **kw}])


def rows_fx(rows):
    cols = ["vector", "active", "irac_group", "life_stage", "year", "status", "states", "status_source"]
    return pd.DataFrame(rows, columns=cols)


def test_thirty_pairs_one_history():
    pairs = load_pairs(ROOT / "data" / "ncvbdc_guidance.csv")
    assert len(pairs) == 30 and (pairs.status == "history").sum() == 1


def test_window_uses_collection_year():
    t = rows_fx([("P. argentipes", "ddt", "3B", "adult", "", "resistant", "Bihar", "computed"),
                  ("P. argentipes", "ddt", "3B", "adult", "2014", "resistant", "Bihar", "computed"),
                  ("P. argentipes", "ddt", "3B", "adult", "2016", "resistant", "Bihar", "author")])
    row = match(pair(), t, search_year=2026).iloc[0]
    assert row.resistant_tests == 1 and row.author_based == 1 and row.cdc_based == 0


def test_operational_area_uses_current_state():
    # a test reported in "Bihar" for Godda district counts in Jharkhand today (outputs/tests.csv carries current States)
    t = rows_fx([("P. argentipes", "ddt", "3B", "adult", "2018", "resistant", "Jharkhand", "computed"),
                  ("P. argentipes", "ddt", "3B", "adult", "2018", "resistant", "Odisha", "computed")])
    row = match(pair(), t, search_year=2026).iloc[0]
    assert (row.resistant_tests, row.states_resistant, row.area_resistant_tests, row.area_states_resistant) == (
        2, 2, 1, 1)


@pytest.mark.skipif(not (ROOT / "outputs" / "table3.csv").exists(), reason="run src/13_programme.py first")
def test_table3_has_every_pair_and_history_without_counts():
    t3 = pd.read_csv(ROOT / "outputs" / "table3.csv")
    assert len(t3) == 30
    assert t3[t3.status == "history"].resistant_tests.isna().all()


def test_rows_behind_each_count_are_the_counted_rows():
    from vio.programme import rows_behind
    t = rows_fx([("P. argentipes", "ddt", "3B", "adult", "2018", "resistant", "Jharkhand", "computed"),
                 ("P. argentipes", "ddt", "3B", "adult", "2010", "resistant", "Bihar", "computed"),
                 ("P. argentipes", "ddt", "3B", "adult", "2019", "susceptible", "Bihar", "computed")])
    rows = rows_behind(pair(), t, search_year=2026)
    assert list(rows.index) == [0]
    assert match(pair(), t, 2026).iloc[0].resistant_tests == len(rows)


def test_window_tests_count_every_classed_test_as_the_denominator():
    t = rows_fx([("P. argentipes", "ddt", "3B", "adult", "2018", "resistant", "Jharkhand", "computed"),
                 ("P. argentipes", "ddt", "3B", "adult", "2019", "susceptible", "Bihar", "computed"),
                 ("P. argentipes", "ddt", "3B", "adult", "2019", "possible", "Odisha", "computed"),
                 ("P. argentipes", "ddt", "3B", "adult", "2019", "", "Bihar", "computed"),
                 ("P. argentipes", "ddt", "3B", "adult", "2010", "susceptible", "Bihar", "computed")])
    row = match(pair(), t, search_year=2026).iloc[0]
    assert (row.window_tests, row.resistant_tests, row.area_window_tests, row.area_resistant_tests) == (3, 1, 2, 1)
