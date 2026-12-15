import csv
from pathlib import Path

import pandas as pd

from vio.programme import BASES, load_pairs, match

ROOT = Path(__file__).resolve().parents[1]
KA = "Bihar;Jharkhand;Uttar Pradesh;West Bengal"


def fixture_tests():
    t = lambda vector, active, group, status, year, states, stage="adult": dict(  # noqa: E731
        vector=vector, active=active, irac_group=group, status=status, year=year, states=states, life_stage=stage)
    return pd.DataFrame([
        t("Anopheles culicifacies s.l.", "deltamethrin", "3A", "resistant", 2015, "Odisha"),
        t("Anopheles culicifacies s.l.", "deltamethrin", "3A", "resistant", 2014, "Odisha"),   # 11 years: out
        t("Anopheles stephensi", "malathion", "1B", "possible", 2020, "Delhi"),
        t("Phlebotomus argentipes", "alpha-cypermethrin", "3A", "resistant", 2022, "Kerala"),
        t("Phlebotomus argentipes", "alpha-cypermethrin", "3A", "resistant", 2023, "Bihar;Jharkhand"),
        t("An. stephensi", "malathion", "1B", "resistant", 2021, "delhi"),
        t("Anopheles stephensi", "malathion", "1B", "resistant", 2021, "Delhi", "larva"),
    ])


def pairs_fx():
    p = lambda vector, target, level, states, basis="programme guidance", status="current": dict(  # noqa: E731
        vector=vector, target=target, target_level=level, intervention="IRS", life_stage="adult",
        operational_states=states, source_id="ncvbdc_x", page=1, vector_source="ncvbdc_y:2",
        monitoring_rule="", status=status, basis=basis)
    return pd.DataFrame([p("Anopheles", "3A", "class", ""), p("Anopheles", "malathion", "active", ""),
                         p("Phlebotomus argentipes", "alpha-cypermethrin", "active", KA),
                         p("Aedes aegypti", "temephos", "active", "", "CIB&RC approval"),
                         p("Phlebotomus argentipes", "ddt", "active", KA, status="history")])


def test_window_class_level_and_possible_not_counted():
    out = match(pairs_fx(), fixture_tests(), search_year=2025).set_index(["vector", "target"])
    assert out.loc[("Anopheles", "3A"), "resistant_tests"] == 1        # 2015 in, 2014 out
    # "possible" is not resistant; "An." and lower-case States are normalised; a larval test never counts
    # against an adult pair
    assert out.loc[("Anopheles", "malathion"), "resistant_tests"] == 1


def test_history_rows_are_kept_apart():
    out = match(pairs_fx(), fixture_tests(), search_year=2025).set_index(["vector", "target"])
    row = out.loc[("Phlebotomus argentipes", "ddt")]
    assert row.status == "history" and pd.isna(row.resistant_tests)


def test_operational_area():
    row = match(pairs_fx(), fixture_tests(), search_year=2025).set_index(["vector", "target"]).loc[
        ("Phlebotomus argentipes", "alpha-cypermethrin")]
    assert (row.resistant_tests, row.states_resistant) == (2, 3)
    assert (row.area_resistant_tests, row.area_states_resistant) == (1, 2)
    nat = match(pairs_fx(), fixture_tests(), search_year=2025).set_index(["vector", "target"]).loc[("Anopheles", "3A")]
    assert pd.isna(nat.area_resistant_tests)


def test_basis_passes_through():
    out = match(pairs_fx(), fixture_tests(), search_year=2025).set_index(["vector", "target"])
    assert out.loc[("Aedes aegypti", "temephos"), "basis"] == "CIB&RC approval"


def test_curated_guidance_file_is_well_formed():
    pairs = load_pairs(ROOT / "data" / "ncvbdc_guidance.csv")
    sources = {r["source_id"] for r in csv.DictReader(open(ROOT / "data" / "source_register.csv", encoding="utf-8"))}
    assert len(pairs) >= 10
    assert set(pairs.basis) <= set(BASES) and set(pairs.target_level) <= {"active", "class"}
    assert set(pairs.source_id) <= sources
    assert pairs.page.astype(str).str.len().gt(0).all()
    ka = pairs[pairs.vector == "Phlebotomus argentipes"]
    assert len(ka) and (ka.operational_states == KA).all()
    assert set(pairs.status) <= {"current", "history"} and set(pairs.life_stage) <= {"adult", "larva"}
    assert pairs.vector_source.str.contains(":").all()
    culex = pairs[pairs.vector.str.startswith("Culex")]
    assert {"bacillus sphaericus", "pyriproxyfen"} <= set(culex.target)
    assert (pairs[(pairs.vector == "Phlebotomus argentipes") & (pairs.target == "ddt")].status == "history").all()
