import pandas as pd

from vio.evidence import (abbott, dedupe_tests, eligible, record_key, species_unit, status_adult, status_larval,
                          status_of)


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
    assert status_of({"test_type": "who_tube", "mortality": 85, "control": 3}) == ("resistant", "computed")
    assert status_of({"test_type": "who_tube", "mortality": 92, "control": 10}) == ("possible", "computed")
    assert status_of({"test_type": "who_tube", "mortality": None, "author_status": "resistant"}) == (
        "resistant", "author")
    assert status_of({"test_type": "cdc_bottle", "author_status": "resistant"}) == ("resistant", "cdc_as_reported")
    assert status_of({"test_type": "cone", "mortality": 40}) == (None, "supporting")
    assert status_of({"test_type": "intensity", "mortality": 40}) == (None, "supporting")
    assert status_of({"test_type": "who_tube", "mortality": 85, "control": 25}) == (None, "invalid_control")
    assert status_of({"test_type": "larval_rr50", "rr50": 12.0}) == ("resistant", "computed")
    assert status_of({"test_type": "larval_diagnostic", "mortality": 99}) == ("susceptible", "computed")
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
