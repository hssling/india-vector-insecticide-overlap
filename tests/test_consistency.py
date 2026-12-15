"""Whole-table checks: counts tie across tests.csv, Table 1, Table 2, Table 3, PRISMA and S1."""
from pathlib import Path

import pandas as pd
import pytest

from vio import figures

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
pytestmark = pytest.mark.skipif(not (OUT / "table3.csv").exists(), reason="run the pipeline first")
STAT = ["resistant", "possible", "susceptible"]


def load(name):
    return pd.read_csv(OUT / name, dtype={"year": str})


def test_table2_totals_equal_tests():
    t, t2 = load("tests.csv"), load("table2.csv")
    for s in STAT:
        assert t2[s].sum() == (t.status == s).sum()
    assert t2.mechanisms.sum() == t.status.isna().sum()


def test_by_active_and_table1_tie_to_table2():
    t2, by, t1 = load("table2.csv"), load("resistance_by_active.csv"), load("table1.csv")
    for s in STAT:
        assert by[s].sum() == t2[s].sum()
    for r in t1.to_dict("records"):
        for layer, col in (("mosquito", "mosquito_rps"), ("sand fly", "sand_fly_rps")):
            m = by[(by.active == r["active"]) & (by.layer == layer)]
            assert r[col] == "/".join(str(int(m[s].sum())) for s in STAT)


def test_every_included_paper_has_a_record_and_every_record_an_included_paper():
    t, p = load("tests.csv"), load("papers.csv")
    inc = set(p[p.eligibility == "include"].paper)
    assert set(t.paper) <= inc
    linked = {x for v in t.linked_reports.dropna() for x in v.split(";")}
    assert inc <= set(t.paper) | linked


def test_prisma_ties_to_papers_and_tests():
    pc = figures.prisma_counts(ROOT)
    p = load("papers.csv")
    assert pc["included"] == (p.eligibility == "include").sum()
    assert pc["sought"] == len(p)


def test_table3_recent_counts_never_exceed_all_resistant_tests():
    t3, t = load("table3.csv"), load("tests.csv")
    assert (t3.resistant_tests.fillna(0) <= (t.status == "resistant").sum()).all()
    cur = t3[t3.status == "current"]
    assert (cur.author_based + cur.cdc_based <= cur.resistant_tests).all()
    assert (cur.area_resistant_tests.fillna(0) <= cur.resistant_tests).all()


def test_no_test_without_year_is_in_a_dated_period():
    t = load("tests.csv")
    assert (t[t.year.isna()].period == "not stated").all()
