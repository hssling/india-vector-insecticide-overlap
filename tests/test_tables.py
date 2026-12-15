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
