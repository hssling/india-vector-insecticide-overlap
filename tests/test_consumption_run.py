from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
YEARS = ["2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]
ran = pytest.mark.skipif(not (OUT / "consumption.csv").exists(), reason="run src/04_consumption.py first")


def load(name):
    return pd.read_csv(OUT / name)


@ran
def test_every_overlap_active_has_every_year():
    ov, c = load("overlap.csv"), load("consumption.csv")
    wanted = set(ov[ov.public_health | ov.household].active)
    assert set(c.active) == wanted
    assert c.groupby("active").year.apply(lambda y: sorted(y) == YEARS).all()
    assert c.status.isin(["reported", "zero", "not reported"]).all()


@ran
def test_ddt_is_not_reported_not_zero():
    c = load("consumption.csv")
    assert (c[c.active == "ddt"].status == "not reported").all()
    assert c[c.active == "ddt"].tonnes.isna().all()


@ran
def test_imports_are_separate():
    assert "imports" not in " ".join(load("consumption.csv").columns)
    imp = load("imports.csv")
    assert list(imp.columns) == ["active", "year", "tonnes", "status", "provisional"]


@ran
def test_2025_26_only_provisional():
    c = load("consumption.csv")
    assert c[c.year == "2025-26"].provisional.all() and not c[c.year != "2025-26"].provisional.any()


@ran
def test_disclosed_values():
    from vio.dppqs import read_table
    raw = read_table(ROOT / "data_raw" / "dppqs_pesticidewise_consumption_2021-26.xlsx")
    row = raw[(raw.name == "Malathion") & (raw.year == "2024-25")]
    assert round(float(row.value.iloc[0])) == 631
    c = load("consumption.csv").set_index(["active", "year"])
    assert c.loc[("malathion", "2024-25"), "tonnes"] >= 631
    assert c.loc[("bacillus thuringiensis var. israelensis", "2024-25"), "tonnes"] == 0


@ran
def test_change_rows_match_consumption_actives():
    ch, c = load("change.csv"), load("consumption.csv")
    assert set(ch.active) == set(c.active)
