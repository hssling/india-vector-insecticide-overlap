import pandas as pd
import pytest

from vio.evidence import status_of
from vio.extraction import (COLUMNS, apply_eligibility, check_adjudicated, free_text_cells, reconcile_passes,
                            to_disagreements, trim, with_status)

PAPER = dict(paper="pmid:1", test_type="paper", india="yes", english="yes", review="no", conference_abstract="no",
             preprint="no", multi_country="no", india_separable="", field_population="yes", cross_resistance="no",
             eligibility="include", reason="")
TEST = dict(paper="pmid:1", test_type="who_tube", species="An. culicifacies species C", vector_layer="mosquito",
            active="DDT", concentration="4%", diagnostic="yes", exposure_min="60", holding_h="24", state="Odisha",
            district="Koraput", year="2015", n_tested="100", mortality="42", control="0", rr50="",
            author_status="resistant", field_population="yes")


def frame(*rows):
    return pd.DataFrame([{c: r.get(c, "") for c in COLUMNS} for r in rows], columns=COLUMNS)


def test_reconcile_lists_every_disagreement():
    p1 = frame(PAPER, TEST, dict(TEST, district="Malkangiri", mortality="80"),
               dict(TEST, active="malathion", concentration="5%", mortality="100"))
    p2 = frame(dict(PAPER, eligibility="exclude", reason="not_testing"), dict(TEST, mortality="42.0"),
               dict(TEST, district="Malkangiri", mortality="85"),
               dict(TEST, active="deltamethrin", concentration="0.05%", mortality="99"))
    papers, tests, pd_, td = reconcile_passes(p1, p2)
    listed = to_disagreements(pd_, td)
    assert len(tests) == 1  # 42 and 42.0 agree
    assert {("pmid:1", "eligibility")} <= set(zip(listed.key, listed.field))
    malk = listed[listed.key.str.contains("malkangiri")]
    assert list(malk.field) == ["mortality"] and list(malk.pass1) == ["80"] and list(malk.pass2) == ["85"]
    one_sided = listed[listed.field == "row"]
    assert len(one_sided) == 2  # malathion only in pass 1, deltamethrin only in pass 2
    assert set(one_sided.pass1.astype(bool)) == {True, False}
    with pytest.raises(ValueError, match="not adjudicated"):
        check_adjudicated(listed, listed.iloc[:1].assign(decision="x", reason="y"))


def test_repeated_rows_in_one_pass_are_told_apart():
    p1 = frame(PAPER, TEST, dict(TEST, exposure_min="120"))
    p2 = frame(PAPER, TEST, dict(TEST, exposure_min="120"))
    papers, tests, pd_, td = reconcile_passes(p1, p2)
    assert len(tests) == 2 and td.empty


def test_status_recomputed_from_values():
    rows = frame(dict(TEST, author_status="susceptible"), dict(TEST, mortality="", author_status="incipient"),
                 dict(TEST, mortality="96", control="10"), dict(TEST, test_type="cdc_bottle", mortality="50",
                                                                author_status="resistant"),
                 dict(TEST, test_type="larval_rr50", mortality="", rr50="12.5"))
    out = with_status(rows)
    assert list(out.status) == ["resistant", "possible", "possible", "resistant", "resistant"]
    assert list(out.status_source) == ["computed", "author", "computed", "cdc_as_reported", "computed"]
    for row in out.to_dict("records"):
        clean = {k: (None if v == "" else v) for k, v in row.items()}
        for name in ("mortality", "control", "rr50"):
            clean[name] = None if clean[name] is None else float(clean[name])
        assert status_of(clean) == ((row["status"] or None), row["status_source"])


def test_ineligible_paper_has_no_tests():
    papers = frame(PAPER, dict(PAPER, paper="pmid:2", india="no"), dict(PAPER, paper="pmid:3", eligibility="exclude",
                                                                        reason="review"),
                   dict(PAPER, paper="pmid:4"))
    tests = frame(TEST, dict(TEST, paper="pmid:2"), dict(TEST, paper="pmid:3"),
                  dict(TEST, paper="pmid:4", species="Musca domestica"))
    p, t = apply_eligibility(papers, tests)
    assert list(p.eligibility) == ["include", "exclude", "exclude", "exclude"]
    assert list(p.reason)[1:] == ["not_india", "review", "vector_out_of_scope"]
    assert set(t.paper) == {"pmid:1"}


def test_no_free_text_beyond_notes():
    ok = frame(TEST, dict(TEST, district="Koraput;Malkangiri;Rayagada;Nabarangpur;Kalahandi", notes="x" * 300))
    assert free_text_cells(ok) == []
    bad = frame(dict(TEST, species="Anopheles culicifacies collected from cattle sheds in the hills near the river"))
    assert free_text_cells(bad) == [(0, "species")]


def test_trim_cuts_the_reference_list_only_late_in_the_text():
    body = "Methods\n" + "line\n" * 200 + "Results\nmortality 42%\n"
    assert trim(body + "References\n1. Smith 2001\n") == body
    early = "Title\nReferences\n" + body
    assert trim(early) == early


def test_prompt_header_is_the_column_list():
    from pathlib import Path
    prompt = (Path(__file__).resolve().parents[1] / "docs" / "prompts" / "extract.md").read_text(encoding="utf-8")
    assert ",".join(COLUMNS) in prompt.split("\n")


def test_batches_keep_papers_whole_and_under_the_limit():
    from vio.extraction import pack
    sizes = {"a": 50, "b": 60, "c": 200, "d": 10}
    batches = pack(list(sizes.items()), 120)
    assert batches == [["a", "b"], ["c"], ["d"]]


def test_adjudicated_papers_replace_both_passes():
    from vio.extraction import combine
    agreed_p = frame(PAPER, dict(PAPER, paper="pmid:2"))
    agreed_t = frame(TEST, dict(TEST, paper="pmid:2"))
    adjudicated = frame(dict(PAPER, paper="pmid:2"), dict(TEST, paper="pmid:2", mortality="85"),
                        dict(TEST, paper="pmid:2", district="Rayagada", mortality="70"))
    papers, tests = combine(agreed_p, agreed_t, adjudicated)
    assert list(papers.paper) == ["pmid:1", "pmid:2"]
    assert sorted(tests[tests.paper == "pmid:2"].mortality) == ["70", "85"]
    assert list(tests[tests.paper == "pmid:1"].mortality) == ["42"]
    with pytest.raises(ValueError, match="no paper row"):
        combine(agreed_p, agreed_t, frame(dict(TEST, paper="pmid:3")))


def test_notices_short_texts_and_retracted_papers_are_not_read():
    from vio.extraction import readable
    status = pd.DataFrame(dict(key=["a", "b", "c", "d"], source=["epmc_oa", "epmc_oa", "not_obtained", "pmc"],
                               chars=[5000, 300, 0, 9000]))
    pre = pd.DataFrame(dict(key=["d"], eligibility=["exclude"], reason=["retracted"]))
    assert readable(status, pre) == ["a"]


def test_author_wording_and_row_order_do_not_make_disagreements():
    p1 = frame(PAPER, dict(TEST, mortality="49", author_status="resistance reported"),
               dict(TEST, mortality="80", author_status="tolerant"))
    p2 = frame(PAPER, dict(TEST, mortality="80", author_status="possible resistance"),
               dict(TEST, mortality="49", author_status="resistant"))
    papers, tests, pd_, td = reconcile_passes(p1, p2)
    assert td.empty and len(tests) == 2


def test_a_missing_year_is_a_value_disagreement_not_a_missing_test():
    p1 = frame(PAPER, TEST)
    p2 = frame(PAPER, dict(TEST, year=""))
    papers, tests, pd_, td = reconcile_passes(p1, p2)
    listed = to_disagreements(pd_, td)
    assert list(listed.field) == ["year"] and list(listed.pass1) == ["2015"]


def test_mechanism_lists_are_codes_not_prose():
    rows = frame(dict(TEST, test_type="mechanism_only", mechanism_tested="kdr L1014S;L1014F;ace-1;GSTs;esterases;P450s"))
    assert free_text_cells(rows) == []


def test_one_sided_tests_are_logged_from_the_settled_rows():
    from vio.extraction import row_log
    listed = pd.DataFrame(dict(key=["pmid:1|Anopheles culicifacies s.l.|C|ddt|4%|koraput||who_tube#1",
                                    "pmid:1|Anopheles culicifacies s.l.|C|malathion|5%|koraput||who_tube#1",
                                    "pmid:1|Anopheles culicifacies s.l.|C|ddt|4%|koraput||who_tube#1"],
                               field=["row", "row", "mortality"], pass1=["present", "", "42"],
                               pass2=["", "present", "40"]))
    settled = frame(PAPER, TEST)
    log = row_log(listed, settled)
    assert list(log.field) == ["row", "row"]
    assert list(log.decision) == ["keep", "drop"]
    assert log.reason.str.len().min() > 10


def test_coded_none_is_a_value_not_a_blank():
    from vio.extraction import _canon
    assert _canon("none") == "none" and _canon("nan") == "" and _canon(None) == "" and _canon(float("nan")) == ""


def test_eligibility_overrides_exclude_a_paper_and_its_tests():
    import pytest
    from vio.extraction import override_eligibility
    papers = pd.DataFrame(dict(paper=["a", "b"], eligibility=["include", "include"], reason=["", ""]))
    tests = pd.DataFrame(dict(paper=["a", "b", "b"], active=["ddt"] * 3))
    over = pd.DataFrame([dict(paper="b", eligibility="exclude", reason="laboratory_strain", note="insectary strains")])
    p2, t2 = override_eligibility(papers, tests, over)
    assert p2.set_index("paper").loc["b", "eligibility"] == "exclude" and p2.set_index("paper").loc["b", "reason"] == "laboratory_strain"
    assert t2.paper.tolist() == ["a"]
    with pytest.raises(ValueError):
        override_eligibility(papers, tests, over.assign(paper="zzz"))
