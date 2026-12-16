from pathlib import Path

import pandas as pd
import pytest

from vio import figures

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
need = pytest.mark.skipif(not (OUT / "table2.csv").exists(), reason="run the pipeline first")


@need
def test_upset_counts_equal_exact_combinations():
    sets = pd.read_csv(OUT / "overlap_sets.csv")
    up = figures.upset_counts(sets)
    cols = ["crop", "public_health", "household"]
    for r in up.to_dict("records"):
        exact = (sets[cols] == pd.Series({c: r[c] for c in cols})).all(axis=1)
        assert r["n"] == exact.sum()
    assert up.n.sum() == sets[cols].any(axis=1).sum()


@need
def test_consumption_panels_equal_csv_cells():
    cons = pd.read_csv(OUT / "consumption.csv")
    actives = ["malathion", "deltamethrin", "sulfoxaflor"]
    panel = figures.consumption_panels(cons, actives)
    for r in cons[cons.active.isin(actives)].to_dict("records"):
        got = panel.at[r["year"], r["active"]]
        if r["status"] == "not reported":
            assert pd.isna(got)  # a gap, never 0
        else:
            assert got == r["tonnes"]


@need
def test_map_grid_cells_sum_table2():
    t2 = pd.read_csv(OUT / "table2.csv")
    tests, share = figures.map_grid(t2)
    assert tests.values.sum() == t2.tests.sum()
    cul = t2[(t2.vector_unit == "Anopheles culicifacies") & (t2.irac_class == "3A") & (t2.period == "2016-2020")]
    assert tests.at["Anopheles culicifacies", ("Pyrethroids (3A)", "2016-2020")] == cul.tests.sum()
    assert share.at["Anopheles culicifacies", ("Pyrethroids (3A)", "2016-2020")] == pytest.approx(
        cul.resistant.sum() / cul.tests.sum())


@need
def test_prisma_numbers_equal_screening_files():
    p = figures.prisma_counts(ROOT)
    log = pd.read_csv(OUT / "search_log.csv")
    out = pd.read_csv(ROOT / "data" / "screening" / "ta_outcome.csv")
    papers = pd.read_csv(OUT / "papers.csv", dtype=str).fillna("")
    assert p["identified_databases"] == log.retrieved.sum()
    assert p["screened"] == len(out) and p["excluded_ta"] == (out.outcome == "exclude").sum()
    assert p["sought"] == (out.outcome == "include").sum()
    assert p["not_retrieved"] == (papers.eligibility == "not_obtained").sum()
    assert p["assessed"] == papers.eligibility.isin(["include", "exclude"]).sum()
    assert p["included"] == (papers.eligibility == "include").sum()
    assert p["sought"] == p["not_retrieved"] + p["assessed"]
    assert sum(p["excluded_reasons"].values()) == (papers.eligibility == "exclude").sum()
    assert p["identified_databases"] - p["duplicates"] + p["identified_other"] == p["screened"]


ORDER = ["overlap register", "register exclusions", "household layer", "IRAC overrides", "DPPQS aliases",
         "search strings", "journal check", "records screened", "papers", "adjudication log", "verification",
         "test records", "quality appraisal", "conflicts settled", "no collection year", "programme pairs",
         "deviations", "PRISMA counts"]  # order of first citation in the article
SHEET = {label: f"S1.{i} {label}" for i, label in enumerate(ORDER, 1)}


def test_s1_sheets_are_numbered_in_order_of_citation():
    s1 = pd.read_excel(OUT / "supp_S1.xlsx", sheet_name=None)
    assert list(s1)[1:] == [SHEET[label] for label in ORDER]
    assert list(s1["contents"].sheet) == [SHEET[label] for label in ORDER]


@pytest.mark.skipif(not (OUT / "supp_S1.xlsx").exists(), reason="run src/15_supplement.py first")
def test_s1_has_one_row_per_test_and_per_paper():
    s1 = pd.read_excel(OUT / "supp_S1.xlsx", sheet_name=None)
    assert len(s1[SHEET["test records"]]) == len(pd.read_csv(OUT / "tests.csv"))
    assert len(s1[SHEET["papers"]]) == len(pd.read_csv(OUT / "papers.csv"))
    nyear = s1[SHEET["test records"]]["year"].isna().sum()
    assert len(s1[SHEET["no collection year"]]) == nyear
    for name in SHEET.values():
        assert name in s1 and len(s1[name]) > 0


@pytest.mark.skipif(not (OUT / "supp_S1.xlsx").exists(), reason="run src/15_supplement.py first")
def test_s1_verification_sheet_rules_every_checked_row():
    v = pd.read_excel(OUT / "supp_S1.xlsx", sheet_name=SHEET["verification"], dtype=str)
    assert len(v) == len(pd.read_csv(ROOT / "data" / "verification" / "table3_rows.csv"))
    assert v.ruling.notna().all()
    assert v.ruling.str.contains("linked").sum() == 10 and v.ruling.str.contains("set to possible").sum() == 3
    assert v.ruling.str.contains("author_status set to tolerant").sum() == 7  # author check, DEV-11
    g = pd.read_excel(OUT / "supp_S1.xlsx", sheet_name=SHEET["programme pairs"], dtype=str)
    assert len(g) == len(pd.read_csv(ROOT / "data" / "ncvbdc_guidance.csv")) and g.source_title.notna().all()
