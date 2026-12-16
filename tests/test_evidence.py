import pandas as pd

import pytest

from vio.evidence import (abbott, dedupe_tests, eligible, life_stage, record_key, species_unit, status_adult,
                          status_larval, status_of)


def test_adult_bands():
    assert [status_adult(m) for m in (98.0, 97.9, 90.0, 89.9)] == [
        "susceptible", "possible", "possible", "resistant"]


def test_abbott_and_invalid_control():
    assert abbott(80, 4) == 80
    assert round(abbott(80, 10), 1) == 77.8
    assert round(abbott(80, 20), 1) == 75.0
    assert abbott(80, 21) is None


def test_larval_branch():
    assert status_larval("diagnostic", 97.0) == "possible"
    assert [status_larval("rr50", r) for r in (4.9, 5.0, 10.0, 10.1)] == [
        "susceptible", "possible", "possible", "resistant"]


def test_status_sources():
    assert status_of({"test_type": "who_tube", "mortality": 85, "control": 3, "diagnostic": "yes"}) == (
        "resistant", "computed")
    assert status_of({"test_type": "who_tube", "mortality": 92, "control": 10, "diagnostic": "yes"}) == (
        "possible", "computed")
    assert status_of({"test_type": "who_tube", "mortality": None, "author_status": "resistant"}) == (
        "resistant", "author")
    assert status_of({"test_type": "cdc_bottle", "author_status": "resistant"}) == ("resistant", "cdc_as_reported")
    assert status_of({"test_type": "cone", "mortality": 40}) == (None, "supporting")
    assert status_of({"test_type": "intensity", "mortality": 40}) == (None, "supporting")
    assert status_of({"test_type": "who_tube", "mortality": 85, "control": 25}) == (None, "invalid_control")
    assert status_of({"test_type": "larval_rr50", "rr50": 12.0}) == ("resistant", "computed")
    assert status_of({"test_type": "larval_diagnostic", "mortality": 99, "control": 0, "diagnostic": "yes"}) == (
        "susceptible", "computed")
    assert status_of({"test_type": "who_tube", "mortality": None}) == (None, "no_status")


def test_eligibility():
    base = dict(india=True, english=True, field_population=True, vector="Aedes aegypti",
                test_type="who_tube", review=False, cross_resistance=False)
    assert eligible(base) == (True, "include")
    assert eligible({**base, "field_population": False})[0] is False
    assert eligible({**base, "field_population": False, "cross_resistance": True})[0] is True
    assert eligible({**base, "vector": "Rhipicephalus microplus"}) == (False, "vector_out_of_scope")
    assert eligible({**base, "review": True}) == (False, "review")
    assert eligible({**base, "india": False}) == (False, "not_india")
    assert eligible({**base, "vector": "Phlebotomus argentipes"})[0] is True
    assert eligible({**base, "vector": "An. stephensi"})[0] is True
    assert eligible({**base, "test_type": "mechanism_only"})[0] is True
    assert eligible({**base, "test_type": "unknown"}) == (False, "no_eligible_test")


def test_species_complex():
    assert species_unit("An. culicifacies species C") == ("Anopheles culicifacies s.l.", "C")
    assert species_unit("Anopheles fluviatilis s.l.") == ("Anopheles fluviatilis s.l.", None)
    assert species_unit("Aedes aegypti") == ("Aedes aegypti", None)
    assert species_unit("Cx. quinquefasciatus") == ("Culex quinquefasciatus", None)


def test_one_survey_in_two_papers_is_one_record():
    row = dict(species="An. culicifacies species C", active="deltamethrin", concentration="0.05%",
               district="Koraput", state="Odisha", year=2017, test_type="who_tube", mortality=70.0, control=2.0)
    tests = pd.DataFrame([{**row, "paper": "P1"}, {**row, "paper": "P2", "control": None},
                          {**row, "paper": "P3", "district": "Bhopal;Indore", "state": "Madhya Pradesh",
                           "year": 2018}])
    out = dedupe_tests(tests)
    key = "|".join(map(str, record_key(row)))
    assert len(out) == 2
    kept = out[out.key == key].iloc[0]
    assert (kept.linked_reports, kept.paper, kept.states) == ("P1;P2", "P1", "Odisha")
    assert out[out.key != key].iloc[0].states == "Madhya Pradesh"


def test_flags_no_control_unverified_dose_and_non_diagnostic_dose():
    assert status_of({"test_type": "who_tube", "mortality": 85, "diagnostic": "yes"}) == (
        "resistant", "computed;no_control")
    assert status_of({"test_type": "who_tube", "mortality": 85, "control": 0}) == ("resistant",
                                                                                   "computed;dose_unverified")
    assert status_of({"test_type": "who_tube", "mortality": 40, "control": 0, "diagnostic": "no"}) == (
        None, "intensity")


def test_abbott_is_rounded_before_banding_and_bad_mortality_refused():
    # (98.4 - 5) / 95 * 100 = 98.315... -> 98.3, susceptible; 97.95 rounds to 98.0
    assert status_of({"test_type": "who_tube", "mortality": 97.95, "control": 0, "diagnostic": "yes"})[0] == (
        "susceptible")
    with pytest.raises(ValueError):
        status_of({"test_type": "who_tube", "mortality": 101, "control": 0})
    with pytest.raises(ValueError):
        status_of({"test_type": "who_tube", "mortality": 0.95, "control": 0, "proportion": True})


def test_author_words_are_read_case_insensitively():
    t = {"test_type": "who_tube", "mortality": None}
    assert status_of({**t, "author_status": "Resistant"}) == ("resistant", "author")
    assert status_of({**t, "author_status": "tolerant"}) == ("possible", "author")
    assert status_of({**t, "author_status": "incipient resistance"}) == ("possible", "author")
    assert status_of({**t, "author_status": "unclear words"}) == (None, "no_status")


def test_more_eligibility_rules():
    base = dict(india=True, english=True, field_population=True, vector="Aedes aegypti",
                test_type="who_tube", review=False, cross_resistance=False)
    assert eligible({**base, "conference_abstract": True}) == (False, "conference_abstract")
    assert eligible({**base, "multi_country": True, "india_separable": False}) == (False, "india_not_separable")
    assert eligible({**base, "multi_country": True, "india_separable": True})[0] is True
    assert eligible({**base, "preprint": True})[0] is True


def test_wider_species_complex_names():
    assert species_unit("An. fluviatilis species S") == ("Anopheles fluviatilis s.l.", "S")
    assert species_unit("Anopheles culicifacies Species B") == ("Anopheles culicifacies s.l.", "B")
    assert species_unit("Anopheles culicifacies sensu lato") == ("Anopheles culicifacies s.l.", None)
    assert species_unit("Anopheles culicifacies complex") == ("Anopheles culicifacies s.l.", None)


def test_siblings_are_separate_records_and_keys_are_normalised():
    row = dict(species="An. culicifacies species A", active="Deltamethrin", concentration="0.05 %",
               district="Koraput ", state="Odisha", year=2017, test_type="who_tube", mortality=70.0)
    assert record_key(row) == record_key({**row, "district": "koraput", "concentration": "0.05%"})
    assert record_key(row) != record_key({**row, "species": "An. culicifacies species B"})


def test_conflicting_values_across_linked_papers_are_flagged():
    row = dict(species="Aedes aegypti", active="temephos", concentration="0.02 mg/L", district="Delhi",
               state="Delhi", year=2019, test_type="larval_diagnostic", mortality=80.0, n_tested=100)
    out = dedupe_tests(pd.DataFrame([{**row, "paper": "P1"}, {**row, "paper": "P2", "mortality": 75.0}]))
    assert out.iloc[0].conflicts == "mortality"


def test_life_stage():
    assert life_stage("larval_rr50") == "larva" and life_stage("who_tube") == "adult"


def test_rows_of_one_paper_are_never_merged():
    # two blocks of one district in one paper share the frozen key but are two tests
    row = dict(species="Cx. vishnui", active="ddt", concentration="4%", district="Darjeeling", state="West Bengal",
               year=2016, test_type="who_tube", paper="P1")
    out = dedupe_tests(pd.DataFrame([{**row, "mortality": 12.5}, {**row, "mortality": 20.6}]))
    assert len(out) == 2 and set(out.conflicts) == {""} and set(out.linked_reports) == {"P1"}


def test_a_link_needs_a_stated_district_and_year():
    row = dict(species="Aedes aegypti", active="", concentration="", district="Chennai", state="Tamil Nadu",
               year=None, test_type="mechanism_only", n_tested=50)
    out = dedupe_tests(pd.DataFrame([{**row, "paper": "P1"}, {**row, "paper": "P2", "n_tested": 80}]))
    assert len(out) == 2 and set(out.conflicts) == {""}
    out = dedupe_tests(pd.DataFrame([{**row, "year": 2019, "district": "", "paper": "P1"},
                                     {**row, "year": 2019, "district": "", "paper": "P2"}]))
    assert len(out) == 2


def test_linked_paper_keeps_all_its_rows_and_compares_values_as_sets():
    row = dict(species="Cx. vishnui", active="ddt", concentration="4%", district="Darjeeling", state="West Bengal",
               year=2016, test_type="who_tube", n_tested=80)
    out = dedupe_tests(pd.DataFrame([{**row, "paper": "P1", "mortality": 12.5}, {**row, "paper": "P1", "mortality": 20.6},
                                     {**row, "paper": "P2", "mortality": 20.6}, {**row, "paper": "P2", "mortality": 12.5}]))
    assert len(out) == 2 and set(out.paper) == {"P1"} and set(out.linked_reports) == {"P1;P2"}
    assert set(out.conflicts) == {""}


def test_keys_ruled_separate_are_not_linked():
    row = dict(species="Cx. vishnui", active="ddt", concentration="4%", district="Darjeeling", state="West Bengal",
               year=2016, test_type="who_tube", n_tested=80)
    tests = pd.DataFrame([{**row, "paper": "P1", "mortality": 12.5}, {**row, "paper": "P2", "mortality": 30.0}])
    key = "|".join(record_key(row))
    out = dedupe_tests(tests, separate={key})
    assert len(out) == 2 and set(out.linked_reports) == {"P1", "P2"} and set(out.conflicts) == {""}


def test_a_fuller_report_containing_the_other_is_no_conflict():
    row = dict(species="An. culicifacies", active="alpha-cypermethrin", concentration="0.05%", district="Dhar",
               state="Madhya Pradesh", year=2017, test_type="who_tube", n_tested=100)
    out = dedupe_tests(pd.DataFrame([{**row, "paper": "P1", "mortality": 84.2}, {**row, "paper": "P1", "mortality": 82.9},
                                     {**row, "paper": "P2", "mortality": 82.9}]))
    assert set(out.conflicts) == {""} and sorted(out.mortality) == [82.9, 84.2]


def test_pooled_row_overlapping_a_district_row_of_the_same_paper_is_dropped():
    from vio.evidence import drop_pooled_overlaps
    row = dict(paper="P1", species="An. culicifacies", active="alpha-cypermethrin", concentration="0.05%",
               year="2017", test_type="who_tube")
    tests = pd.DataFrame([{**row, "district": "Dhar", "mortality": 84.2},
                          {**row, "district": "Panna;Dhar;Alirajpur", "mortality": 80.0},
                          {**row, "active": "ddt", "district": "Panna;Dhar;Alirajpur", "mortality": 16.2},
                          {**row, "paper": "P2", "district": "Panna;Dhar", "mortality": 70.0}])
    out = drop_pooled_overlaps(tests)
    assert sorted(out.mortality) == [16.2, 70.0, 84.2]


def test_verification_corrections_drop_and_set_and_refuse_a_miss():
    import pytest
    from vio.evidence import apply_corrections
    tests = pd.DataFrame([
        dict(paper="pmid:1", active="ddt", district="Bastar", year="2021", mortality="16.3", author_status=""),
        dict(paper="pmid:2", active="ddt", district="Bastar", year="2022", mortality="16.3", author_status=""),
        dict(paper="pmid:3", active="alpha-cypermethrin", district="Balaghat", year="2022", mortality="", author_status="resistant")])
    corr = pd.DataFrame([
        dict(paper="pmid:1", active="ddt", district="Bastar", year="2021", mortality="16.3", action="drop", field="", value="", reason="same test as pmid:2"),
        dict(paper="pmid:3", active="alpha-cypermethrin", district="Balaghat", year="", mortality="", action="set", field="author_status", value="possible resistance", reason="site-level text")])
    out = apply_corrections(tests, corr)
    assert list(out.paper) == ["pmid:2", "pmid:3"] and out.author_status.iloc[1] == "possible resistance"
    miss = corr.assign(district="Nowhere")
    with pytest.raises(ValueError):
        apply_corrections(tests, miss)


def test_verification_corrections_match_on_concentration():
    from vio.evidence import apply_corrections
    tests = pd.DataFrame(dict(paper=["p1", "p1"], active=["alpha"] * 2, concentration=["0.3%", "1.5%"],
                              district=["A"] * 2, year=["2022"] * 2, mortality=["", ""],
                              author_status=["resistant", "low"]))
    corr = pd.DataFrame([dict(paper="p1", active="alpha", concentration="0.3%", district="A", year="2022",
                              mortality="", action="set", field="author_status", value="possible resistance")])
    assert apply_corrections(tests, corr).author_status.tolist() == ["possible resistance", "low"]


def test_link_corrections_credit_the_dropped_paper_on_the_kept_record():
    import pytest
    from vio.evidence import apply_corrections, record_links
    tests = pd.DataFrame(dict(paper=["dup", "keep", "keep"], active=["ddt", "ddt", "malathion"],
                              concentration=["4%"] * 3, district=["Jagdalpur/Bastar", "Bastar", "Bastar"],
                              year=["2021", "2022", "2022"], mortality=["16.3", "16.3", "75"]))
    corr = pd.DataFrame([dict(paper="dup", active="ddt", concentration="4%", district="Jagdalpur/Bastar",
                              year="2021", mortality="16.3", action="link", field="", value="",
                              kept_paper="keep", kept_district="Bastar", kept_year="2022")])
    out = apply_corrections(tests, corr)
    assert out.paper.tolist() == ["keep", "keep"]
    out["linked_reports"] = ["keep", "keep"]
    linked = record_links(out, corr)
    assert linked.linked_reports.tolist() == ["dup;keep", "keep"]
    with pytest.raises(ValueError, match="kept record"):
        record_links(out, corr.assign(kept_year="1999"))


def test_stegomyia_names_are_aedes_and_in_scope():
    from vio.evidence import eligible, species_unit
    assert species_unit("St. albopicta")[0] == "Aedes albopictus"
    assert species_unit("Stegomyia aegypti")[0] == "Aedes aegypti"
    ok, _ = eligible(dict(india=True, vector="St. aegypti", test_type="who_tube", field_population=True))
    assert ok


def test_corrections_can_match_on_species():
    from vio.evidence import apply_corrections
    tests = pd.DataFrame(dict(paper=["p", "p"], species=["St. aegypti", "St. albopicta"], active=["ddt"] * 2))
    corr = pd.DataFrame([dict(paper="p", species="St. aegypti", action="set", field="species", value="Ae. aegypti")])
    assert apply_corrections(tests, corr).species.tolist() == ["Ae. aegypti", "St. albopicta"]
