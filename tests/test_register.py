import csv
from pathlib import Path

import pandas as pd
import pytest

from vio.register import (actives_in, load_aliases, load_crop_food, load_irac, overlap, parse_irac,
                          parse_ph_list, sector)

ROOT = Path(__file__).resolve().parents[1]
A = load_aliases(ROOT / "data" / "study24" / "pesticide_synonyms.csv", [ROOT / "data" / "ph_list_aliases.csv"])
IRAC = load_irac(ROOT / "data" / "irac_groups.csv")
RAW = ROOT / "data_raw"


def test_net_and_strength_names_resolve():
    assert actives_in("2 Deltamethrin impregnated Bed Net 55 mg/m", A) == (["deltamethrin"], [])
    assert actives_in("2 Alphacypermethrin Impregnated long lasting nets", A)[0] == ["alpha-cypermethrin"]


def test_fragments_are_dropped_and_logged():
    assert actives_in("German Cockroaches", A) == ([], ["German Cockroaches"])
    assert actives_in("Indoor", A) == ([], ["Indoor"])


def test_isomers_stay_distinct_spellings_merge():
    assert actives_in("Alphacypermethrin", A)[0] != actives_in("Cypermethrin", A)[0]
    assert actives_in("Chlorpyriphos Methyl", A)[0] == ["chlorpyrifos-methyl"]
    assert actives_in("Chlorpyriphos", A)[0] == ["chlorpyrifos"]
    assert actives_in("Lambda Cyhalothrin", A)[0] == actives_in("Lambda-cyhalothrin", A)[0]
    assert actives_in("D-Trans Allethrin + Permethrin + Imiprothrin", A)[0] == [
        "bioallethrin", "imiprothrin", "permethrin"]
    assert actives_in("D-Allethrin", A)[0] == ["d-allethrin"]


def test_unknown_name_is_an_error_not_a_silent_drop():
    with pytest.raises(KeyError):
        actives_in("Unheardofmethrin", A)


def test_sector():
    assert sector("2. PUBLIC HEALTH USE", "insecticide") == "public_health"
    assert sector("PUBLIC HEALTH USE", "bio_insecticide") == "public_health"
    assert sector("HOUSEHOLD INSECTICIDES", "insecticide") == "household"
    assert sector("Agricultural Use", "insecticide") == "crop"
    assert sector("", "bio_insecticide") == "crop"
    assert sector("1. Fungicides single product formulations use", "fungicide") is None


def test_every_study24_active_has_an_irac_row():
    claims = pd.read_csv(ROOT / "data" / "study24" / "label_claims_raw.csv", dtype=str).fillna("")
    for _, c in claims.iterrows():
        if sector(c["section"], c["pclass"]):
            for active in actives_in(c["actives"], A)[0]:
                assert active in IRAC, active


def test_irac_groups_agree_with_the_classification_pdf():
    if not (RAW / "irac_moa.pdf").exists():
        pytest.skip("raw source not on this machine")
    rows = list(csv.DictReader(open(ROOT / "data" / "irac_groups.csv", encoding="utf-8")))
    probe = ["deltamethrin", "temephos", "fipronil", "pyriproxyfen", "diflubenzuron", "propoxur", "cypermethrin",
             "alpha-cypermethrin", "ddt"]
    parsed = {k: v[0] for k, v in parse_irac(RAW / "irac_moa.pdf", probe + [r["active"] for r in rows]).items()}
    assert [parsed[n] for n in probe] == ["3A", "1B", "2B", "7C", "15", "1A", "3A", "3A", "3B"]
    for r in rows:
        if r["source"].startswith("IRAC v11.5"):
            assert parsed.get(r["active"]) == r["irac_group"], r["active"]


def test_public_health_list_sections():
    if not (RAW / "cib_public_health_list.pdf").exists():
        pytest.skip("raw source not on this machine")
    ph = parse_ph_list(RAW / "cib_public_health_list.pdf", A)
    first = ph.iloc[0]
    assert (first.formulation, first.use, first.active) == ("Alphacypermethrin 05 % WP", "public_health",
                                                            "alpha-cypermethrin")
    assert ph[ph.use == "public_health"].sr.nunique() == 22 and ph.sr.max() == 133
    assert sorted(ph[ph.sr == 8].active) == ["deltamethrin", "piperonyl butoxide"]
    assert set(ph.use) == {"public_health", "household", "rodenticide"}
    assert ph.formulation.str.contains("Temephos 50 % EC").any()


def test_overlap_counts_combination_once_per_active_and_flags_food():
    claims = pd.DataFrame([
        dict(row_id="1", pclass="insecticide", section="PUBLIC HEALTH USE", product_raw="Deltamethrin 2.5% WP",
             actives="Deltamethrin", crop_raw="Mosquitoes"),
        dict(row_id="2", pclass="insecticide", section="Agricultural Use", product_raw="Deltamethrin+Buprofezin",
             actives="Deltamethrin + Buprofezin", crop_raw="Rice"),
        dict(row_id="3", pclass="insecticide", section="Agricultural Use", product_raw="Deltamethrin 2.8% EC",
             actives="Deltamethrin", crop_raw="Rose"),
        dict(row_id="4", pclass="insecticide", section="HOUSEHOLD INSECTICIDES", product_raw="Temephos",
             actives="Temephos", crop_raw="Mosquitoes")])
    ph = pd.DataFrame([dict(formulation="Temephos 50 % EC", active="temephos", use="public_health", page=1)])
    food = {"Rice": True, "Rose": False}
    out = overlap(claims, ph, A, IRAC, food).set_index("active")
    d = out.loc["deltamethrin"]
    assert (d.public_health, d.crop, d.household, d.crop_products, d.crop_uses, d.food_crop, d.irac_group) == (
        True, True, False, 2, 2, True, "3A")
    t = out.loc["temephos"]
    assert (t.public_health, t.household, t.crop) == (True, True, False)
    assert out.loc["buprofezin", "public_health"] == False  # noqa: E712
