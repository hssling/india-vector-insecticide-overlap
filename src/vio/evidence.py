"""Evidence-map rules: eligibility, resistance status, the unit of a record and de-duplication (spec 6.2 and 6.3)."""
import re

import pandas as pd

ADULT_TESTS = ("who_tube", "who_bottle")
LARVAL_TESTS = ("larval_diagnostic", "larval_rr50")
SUPPORTING_TESTS = ("cone", "intensity", "synergist", "mechanism_only")  # never set a status
TEST_TYPES = ADULT_TESTS + LARVAL_TESTS + ("cdc_bottle",) + SUPPORTING_TESTS
VECTORS = re.compile(r"^(Anopheles\b|Aedes (aegypti|albopictus)\b|Culex\b|Phlebotomus argentipes\b)")
GENUS = {"an.": "Anopheles", "ae.": "Aedes", "cx.": "Culex", "p.": "Phlebotomus", "ph.": "Phlebotomus"}
STATUSES = ("susceptible", "possible", "resistant")


def abbott(test_pct, control_pct):
    """Abbott-corrected mortality: unchanged under 5% control mortality, corrected at 5-20%, None (invalid) above."""
    if control_pct is None or pd.isna(control_pct) or control_pct < 5:
        return test_pct
    if control_pct > 20:
        return None
    return (test_pct - control_pct) / (100 - control_pct) * 100


def status_adult(mortality_pct):
    """WHO bands: 98% or more susceptible, 90% to under 98% possible resistance, under 90% resistant."""
    if mortality_pct >= 98:
        return "susceptible"
    return "possible" if mortality_pct >= 90 else "resistant"


def status_larval(kind, value):
    """Diagnostic dose: the adult bands. RR50: under 5 susceptible, 5 to 10 moderate (counted as possible),
    over 10 resistant."""
    if kind == "diagnostic":
        return status_adult(value)
    if value < 5:
        return "susceptible"
    return "possible" if value <= 10 else "resistant"


def _given(test, name):
    value = test.get(name)
    return value is not None and not (isinstance(value, float) and pd.isna(value))


def status_of(test):
    """(status or None, how it was set): computed, author, cdc_as_reported, supporting, invalid_control, no_status."""
    kind = test.get("test_type")
    author = test.get("author_status") if _given(test, "author_status") else None
    if kind in SUPPORTING_TESTS:
        return None, "supporting"
    if kind == "cdc_bottle":
        return (author, "cdc_as_reported") if author else (None, "no_status")
    if kind == "larval_rr50" and _given(test, "rr50"):
        return status_larval("rr50", float(test["rr50"])), "computed"
    if kind in ADULT_TESTS + ("larval_diagnostic",) and _given(test, "mortality"):
        corrected = abbott(float(test["mortality"]), test.get("control"))
        if corrected is None:
            return None, "invalid_control"
        return status_adult(corrected), "computed"
    if author in STATUSES:
        return author, "author"
    return None, "no_status"


def species_unit(name):
    """(species or complex, sibling or None): 'An. culicifacies species C' -> ('Anopheles culicifacies s.l.', 'C')."""
    words = name.strip().split()
    if words and words[0].lower() in GENUS:
        words[0] = GENUS[words[0].lower()]
    text = " ".join(words)
    sibling = re.search(r"\b(?:sibling\s+)?species\s+([A-H])\b", text)
    if sibling:
        base = text[:sibling.start()].strip().removesuffix("s.l.").strip()
        return base + " s.l.", sibling[1]
    return text, None


def eligible(study):
    """(include?, reason): Indian field populations of an in-scope vector with an eligible test; reviews and
    laboratory-selected strains (unless they test cross-resistance) are out."""
    if not study.get("india"):
        return False, "not_india"
    if not study.get("english", True):
        return False, "not_english"
    if study.get("review"):
        return False, "review"
    if not VECTORS.match(species_unit(str(study.get("vector", "")))[0]):
        return False, "vector_out_of_scope"
    if not study.get("field_population") and not study.get("cross_resistance"):
        return False, "laboratory_strain"
    if study.get("test_type") not in TEST_TYPES:
        return False, "no_eligible_test"
    return True, "include"


def record_key(test):
    """One record = species (or complex) x active x diagnostic concentration x district x collection year x method."""
    return (species_unit(str(test["species"]))[0], str(test["active"]).strip().lower(),
            str(test["concentration"]).strip(), str(test["district"]).strip(), str(test["year"]).strip(),
            str(test["test_type"]).strip())


def dedupe_tests(tests):
    """One row per record key: the most complete report is kept; the other papers are listed in linked_reports and
    all States in states."""
    frame = tests.copy()
    frame["key"] = ["|".join(record_key(r)) for r in frame.to_dict("records")]
    frame["_filled"] = frame.notna().sum(axis=1)
    out = []
    for key, rows in frame.groupby("key", sort=False):
        kept = rows.sort_values(["_filled", "paper"], ascending=[False, True]).iloc[0].to_dict()
        kept["linked_reports"] = ";".join(sorted(set(rows["paper"].astype(str))))
        states = {s.strip() for v in rows["state"].dropna().astype(str) for s in v.split(";") if s.strip()}
        kept["states"] = ";".join(sorted(states))
        out.append(kept)
    return pd.DataFrame(out).drop(columns="_filled").reset_index(drop=True)
