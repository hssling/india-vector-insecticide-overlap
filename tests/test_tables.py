from pathlib import Path

import pandas as pd
import pytest

from vio import tables

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def sets_fx():
    rows = [("a", 1, 1, 0), ("b", 1, 0, 0), ("c", 1, 1, 1), ("d", 0, 1, 1), ("e", 0, 0, 1), ("f", 0, 1, 0)]
    df = pd.DataFrame(rows, columns=["active", "public_health", "household", "crop"]).astype(
        {"public_health": bool, "household": bool, "crop": bool})
    df["food_crop"] = [False, False, True, True, False, False]
    return df


def test_register_counts_on_synthetic_sets():
    c = tables.register_counts(sets_fx())
    assert c == dict(ph=3, ph_crop=1, ph_crop_food=1, hh=4, hh_crop=2, ph_hh=2, all3=1)


@pytest.mark.skipif(not (OUT / "overlap.csv").exists(), reason="run src/03_overlap.py first")
def test_real_run_has_no_excluded_class():
    ov = pd.read_csv(OUT / "overlap.csv")
    assert not ov["active"].isin(["zinc phosphide", "piperonyl butoxide"]).any()
    assert not ov["class_name"].fillna("").isin(["rodenticide", "synergist"]).any()


@pytest.mark.skipif(not (OUT / "register_log.csv").exists(), reason="run src/03_overlap.py first")
def test_every_log_row_has_a_reason_or_is_counted():
    log = pd.read_csv(OUT / "register_log.csv")
    assert log["reason"].isin(["not_an_active", "rodenticide", "synergist", "non_crop_target", "heading_artefact"]).all()


@pytest.mark.skipif(not (OUT / "overlap.csv").exists(), reason="run src/03_overlap.py first")
def test_heading_artefact_does_not_make_public_health_actives():
    ov = pd.read_csv(OUT / "overlap.csv").set_index("active")
    assert not ov.loc["triflumezopyrim", "public_health"] and not ov.loc["spinetoram", "public_health"]


def tests_fx():
    rows = [  # paper, vector_layer, species, active, irac_group, test_type, status, year, states
        ("p1", "mosquito", "An. culicifacies", "deltamethrin", "3A", "who_tube", "resistant", "2012", "Odisha"),
        ("p1", "mosquito", "An. culicifacies", "permethrin", "3A", "who_tube", "possible", "2012", "Odisha"),
        ("p2", "mosquito", "An. culicifacies", "deltamethrin", "3A", "who_tube", "susceptible", "", "Jharkhand"),
        ("p2", "mosquito", "An. culicifacies", "deltamethrin", "3A", "synergist", "", "2012", "Jharkhand"),
        ("p3", "mosquito", "An. culicifacies", "ddt", "3B", "who_tube", "resistant", "1998", "Bihar;Jharkhand"),
    ]
    return pd.DataFrame(rows, columns=["paper", "vector_layer", "species", "active", "irac_group", "test_type",
                                       "status", "year", "states"])


def test_missing_year_is_not_stated():
    assert tables.period("") == "not stated"
    assert tables.period(float("nan")) == "not stated"
    assert tables.period("2005") == "up to 2005"
    assert tables.period(2006) == "2006-2010"
    assert tables.period("2015") == "2011-2015"
    assert tables.period(2020) == "2016-2020"
    assert tables.period(2021) == "2021 onwards"


def test_supporting_records_carry_no_status():
    m = tables.evidence_map(tests_fx())
    pyr = m[(m.irac_class == "3A") & (m.period == "2011-2015")].iloc[0]
    assert (pyr.tests, pyr.resistant, pyr.possible, pyr.mechanisms) == (2, 1, 1, 1)
    assert m.tests.sum() == 4 and m.mechanisms.sum() == 1


def test_class_rows_sum_members():
    m = tables.evidence_map(tests_fx())
    by = tables.resistance_by_active(tests_fx())
    members = by[by.active.isin(["deltamethrin", "permethrin"])]
    cls = m[m.irac_class == "3A"]
    for col in ("resistant", "possible", "susceptible"):
        assert members[col].sum() == cls[col].sum()
    ddt = m[m.irac_class == "3B"].iloc[0]
    assert ddt.states == 2 and ddt.period == "up to 2005"


def test_q4_counts_each_value():
    papers = pd.DataFrame({"eligibility": ["include"] * 3 + ["exclude"],
                           "agri_household_use": ["none", "mentioned", "mentioned", "measured"]})
    q = tables.q4(papers)
    assert dict(zip(q.agri_household_use, q.papers)) == {"none": 1, "mentioned": 2, "measured": 0,
                                                          "association_tested": 0}


def test_mechanism_types_from_tested_lists():
    assert tables.mechanism_types("kdr L1014F; L1014S; P450s (CYP6P12); esterases") == {"kdr", "P450", "esterase"}
    assert tables.mechanism_types("GSTs; ace-1; synergist") == {"GST", "ace-1", "synergist"}
    assert tables.mechanism_types("") == set()


def test_table1_rows_are_overlapping_actives_with_consumption_and_layers():
    ov = pd.DataFrame([("malathion", "1B", "organophosphate", True, False, True, True),
                       ("temephos", "1B", "organophosphate", True, False, False, False),
                       ("transfluthrin", "3A", "pyrethroid", False, True, True, False)],
                      columns=["active", "irac_group", "class_name", "public_health", "household", "crop",
                               "food_crop"])
    cons = pd.DataFrame([("malathion", "2024-25", 631.0, "reported"), ("malathion", "2023-24", 500.0, "reported"),
                         ("transfluthrin", "2024-25", None, "not reported")],
                        columns=["active", "year", "tonnes", "status"])
    imp = pd.DataFrame([("malathion", "2024-25", 10.0, "reported")], columns=["active", "year", "tonnes", "status"])
    res = pd.DataFrame([("malathion", "mosquito", 5, 1, 2, 8, 3), ("malathion", "sand fly", 1, 0, 0, 1, 1)],
                       columns=["active", "layer", "resistant", "possible", "susceptible", "tests", "papers"])
    t1 = tables.table1(ov, cons, imp, res)
    assert list(t1.active) == ["malathion", "transfluthrin"]
    m = t1.set_index("active")
    assert m.at["malathion", "consumption_2024_25_t"] == 631.0 and m.at["malathion", "imports_2024_25_t"] == 10.0
    assert m.at["transfluthrin", "consumption_status"] == "not reported"
    assert m.at["malathion", "mosquito_rps"] == "5/1/2" and m.at["malathion", "sand_fly_rps"] == "1/0/0"
    assert m.at["transfluthrin", "mosquito_rps"] == "0/0/0"


def test_vector_unit_is_the_species():
    for name in ("An. culicifacies", "An. culicifacies s.l.", "An. culicifacies species C", "Anopheles culicifacies"):
        assert tables.vector_unit(name) == "Anopheles culicifacies"
    assert tables.vector_unit("Cx. quinquefasciatus (field)") == "Culex quinquefasciatus"
    assert tables.vector_unit("An. subpictus Form A") == "Anopheles subpictus"
    assert tables.vector_unit("Cx. vishnui group") == "Culex vishnui"
    assert tables.vector_unit("An. minimus s.s.") == "Anopheles minimus"
    assert tables.vector_unit("P. argentipes") == "Phlebotomus argentipes"
