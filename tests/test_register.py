import csv
from pathlib import Path

import pandas as pd
import pytest

from vio.register import (actives_in, formulation_types, load_aliases, load_crop_map, load_irac, overlap,
                          parse_irac, parse_ph_list, register_log, sector)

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


CROPS = {"Rice": {"stratum": "field_crop", "key": "rice", "food": True},
         "Rose": {"stratum": "non_food", "key": "rose", "food": False},
         "Mosquitoes": {"stratum": "non_food", "key": "public health", "food": False},  # study 24 keeps it in crop_key
         "Pre-construction (Building)": {"stratum": "non_food", "key": "building", "food": False},
         "Pest": {"stratum": "non_food", "key": "unresolved", "food": False}}
IR = {"deltamethrin": ("3A", "pyrethroid"), "buprofezin": ("16", "buprofezin"), "temephos": ("1B", "organophosphate"),
      "zinc phosphide": ("none", "rodenticide"), "piperonyl butoxide": ("none", "synergist")}


def claim(row_id, section, product, actives, crop):
    return dict(row_id=row_id, pclass="insecticide", section=section, product_raw=product, actives=actives,
                crop_raw=crop)


def claims_fx():
    return pd.DataFrame([
        claim("1", "PUBLIC HEALTH USE", "Deltamethrin 2.5% WP", "Deltamethrin", "Mosquitoes"),
        claim("2", "Agricultural Use", "Deltamethrin+Buprofezin", "Deltamethrin + Buprofezin", "Rice"),
        claim("2b", "Agricultural Use", "Deltamethrin+Buprofezin", "Deltamethrin + Buprofezin", "Rice"),  # 2nd pest
        claim("3", "Agricultural Use", "Deltamethrin 2.8% EC", "Deltamethrin", "Rose"),
        claim("4", "HOUSEHOLD INSECTICIDES", "Temephos", "Temephos", "Mosquitoes"),
        claim("5", "Agricultural Use", "Deltamethrin 25% WDG", "Deltamethrin", "Mosquitoes"),  # non-crop target
        claim("6", "Agricultural Use", "Zinc Phosphide 80%", "Zinc Phosphide", "Rice"),
        claim("7", "PUBLIC HEALTH USE", "Deltamethrin + Piperonyl EC", "Deltamethrin + Piperonyl", "Mosquitoes"),
        claim("8", "HOUSEHOLD INSECTICIDES", "Spray", "Indoor", "Mosquitoes")])


def test_overlap_counts_combination_once_per_active_and_flags_food():
    ph = pd.DataFrame([dict(formulation="Temephos 50 % EC", active="temephos", use="public_health", page=1),
                       dict(formulation="Deltamethrin impregnated Bed Net 55 mg/m2", active="deltamethrin",
                            use="public_health", page=1)])
    out = overlap(claims_fx(), ph, A, IR, CROPS).set_index("active")
    d = out.loc["deltamethrin"]
    assert (d.public_health, d.crop, d.household, d.crop_products, d.crop_uses, d.n_crops, d.food_crop,
            d.irac_group) == (True, True, False, 2, 2, 2, True, "3A")
    assert d.ph_formulation_types == "EC; WP; net"
    t = out.loc["temephos"]
    assert (t.public_health, t.household, t.crop) == (True, True, False)
    assert out.loc["buprofezin", "public_health"] == False  # noqa: E712
    assert "zinc phosphide" not in out.index and "piperonyl butoxide" not in out.index


def test_register_log_lists_every_exclusion():
    log = register_log(claims_fx(), A, IR, CROPS)
    got = set(zip(log.row_id, log.item, log.reason))
    assert ("5", "deltamethrin", "non_crop_target") in got
    assert ("6", "zinc phosphide", "rodenticide") in got
    assert ("7", "piperonyl butoxide", "synergist") in got
    assert ("8", "Indoor", "not_an_active") in got


def test_formulation_types():
    assert formulation_types(["Deltamethrin 2.5% WP", "Alphacypermethrin 0.58 w/w LLIN",
                              "Temephos 50 % EC", "Pyriproxyfen 00.50 % GR"]) == "EC; GR; WP; net"
    assert formulation_types(["Allethrin 04 % Mat"]) == "other"


def test_crop_map_reads_stratum_and_food():
    crops = load_crop_map(ROOT / "data" / "study24" / "crop_map.csv")
    assert crops["~rice"]["food"] is True or any(v["food"] for k, v in crops.items() if "rice" in k.lower())
    assert all(set(v) == {"stratum", "key", "food"} for v in crops.values())


def test_pest_place_and_heading_targets_are_not_counted():
    claims = pd.DataFrame([
        claim("a", "Agricultural Use", "Fipronil 2.92% EC", "Deltamethrin", "Pre-construction (Building)"),
        claim("b", "PUBLIC HEALTH USE", "Buprofezin 10% WG", "Buprofezin", "Pest"),  # a table heading carried as a row
        claim("c", "Agricultural Use", "Buprofezin 25% SC", "Buprofezin", "Rice")])
    out = overlap(claims, pd.DataFrame(columns=["formulation", "active", "use", "page"]), A, IR, CROPS)
    out = out.set_index("active")
    assert "deltamethrin" not in out.index  # a building is a place, not a crop
    assert (out.loc["buprofezin", "public_health"], out.loc["buprofezin", "crop"]) == (False, True)
    log = register_log(claims, A, IR, CROPS)
    assert set(zip(log.row_id, log.reason)) == {("a", "non_crop_target"), ("b", "heading_artefact")}


def test_real_crop_map_carries_the_key():
    crops = load_crop_map(ROOT / "data" / "study24" / "crop_map.csv")
    assert crops["Adult Mosquito"]["key"] == "public health"



@pytest.mark.skipif(not (ROOT / "data_raw" / "irac_moa.pdf").exists(), reason="IRAC PDF not fetched")
def test_group_code_printed_with_spaced_asterisk_is_read():
    # IRAC v11.5 p.11 prints group 13 as "13 *"; chlorfenapyr was read as 12D (tetradifon's row)
    from vio.register import parse_irac
    got = parse_irac(ROOT / "data_raw" / "irac_moa.pdf", ["chlorfenapyr", "tetradifon", "diafenthiuron"])
    assert got["chlorfenapyr"][0] == "13" and got["tetradifon"][0] == "12D" and got["diafenthiuron"][0] == "12A"
