import csv
from pathlib import Path

import pytest

from vio.sources import sha256_file

ROOT = Path(__file__).resolve().parents[1]
ROWS = list(csv.DictReader(open(ROOT / "data" / "source_register.csv", encoding="utf-8")))
STUDY24 = {"label_claims_raw.csv", "pesticide_synonyms.csv", "crop_map.csv"}


def test_study24_copies_match_manifest():
    rows = list(csv.DictReader(open(ROOT / "data" / "study24" / "MANIFEST.csv", encoding="utf-8")))
    assert {r["file"] for r in rows} == STUDY24
    assert all(sha256_file(ROOT / "data" / "study24" / r["file"]) == r["sha256"] for r in rows)


def test_every_register_row_has_hash_and_date():
    assert len({r["source_id"] for r in ROWS}) == len(ROWS)
    for r in ROWS:
        assert r["url"].startswith("https://"), r["source_id"]
        assert len(r["accessed"]) == 10, r["source_id"]
        if r["file"]:
            assert len(r["sha256"]) == 64, r["source_id"]
        else:  # a document that could not be obtained says why, and has no hash
            assert r["note"].startswith(("not obtainable:", "access check:")) and not r["sha256"], r["source_id"]


def test_register_names_required_sources():
    ids = {r["source_id"] for r in ROWS}
    assert {"cib_public_health_list", "dppqs_table10", "irac_moa", "who_test_procedures", "who_gpirm_2012",
            "who_gvcr_2017", "who_mtm_access"} <= ids
    assert any(i.startswith("ncvbdc_") for i in ids)


@pytest.mark.parametrize("row", [r for r in ROWS if r["file"]], ids=lambda r: r["source_id"])
def test_registered_files_present_match_their_hash(row):
    path = ROOT / row["file"]
    if not path.exists():
        pytest.skip("raw source not on this machine")
    assert sha256_file(path) == row["sha256"]
