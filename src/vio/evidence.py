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
AUTHOR_WORDS = [("resist", "resistant"), ("toleran", "possible"), ("incipient", "possible"), ("suspect", "possible"),
                ("possibl", "possible"), ("verification", "possible"), ("susceptib", "susceptible")]
YES = ("yes", "y", "true", "1")
NO = ("no", "n", "false", "0")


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


def _author(word):
    """The authors' verdict in the study's three words; tolerant, incipient or suspected resistance is possible.
    "resistant" is checked after the qualifiers, so "incipient resistance" is possible."""
    text = str(word).strip().lower()
    for stem, status in AUTHOR_WORDS[1:]:
        if stem in text:
            return status
    return "resistant" if "resist" in text else None


def _flag(value):
    text = str(value).strip().lower()
    return True if text in YES else False if text in NO else None


def status_of(test):
    """(status or None, how it was set). How: computed (with ";no_control" when no control mortality was given and
    ";dose_unverified" when the concentration is not confirmed as the WHO diagnostic one), author, cdc_as_reported,
    supporting, intensity (a non-diagnostic dose), invalid_control or no_status. Mortality is a percentage, 0-100."""
    kind = test.get("test_type")
    author = _author(test["author_status"]) if _given(test, "author_status") else None
    if kind in SUPPORTING_TESTS:
        return None, "supporting"
    if kind == "cdc_bottle":
        return (author, "cdc_as_reported") if author else (None, "no_status")
    if kind == "larval_rr50" and _given(test, "rr50"):
        return status_larval("rr50", float(test["rr50"])), "computed"
    if kind in ADULT_TESTS + ("larval_diagnostic",) and _given(test, "mortality"):
        mortality = float(test["mortality"])
        if not 0 <= mortality <= 100 or test.get("proportion"):
            raise ValueError(f"mortality must be a percentage from 0 to 100, not {test['mortality']!r}")
        diagnostic = _flag(test.get("diagnostic"))
        if diagnostic is False:
            return None, "intensity"
        corrected = abbott(mortality, test.get("control"))
        if corrected is None:
            return None, "invalid_control"
        how = "computed" + (";no_control" if not _given(test, "control") else "") + (
            ";dose_unverified" if diagnostic is None else "")
        return status_adult(round(corrected, 1)), how
    if author in STATUSES:
        return author, "author"
    return None, "no_status"


def life_stage(test_type):
    return "larva" if str(test_type).startswith("larval") else "adult"


def species_unit(name):
    """(species or complex, sibling or None): 'An. culicifacies species C' -> ('Anopheles culicifacies s.l.', 'C');
    'sensu lato', 'complex' and 's.l.' all give the complex."""
    words = name.strip().split()
    if words and words[0].lower() in GENUS:
        words[0] = GENUS[words[0].lower()]
    text = " ".join(words)
    sibling = re.search(r"\b(?:sibling\s+)?species\s+([A-Z])\b", text, re.I)
    if sibling:
        text, letter = text[:sibling.start()], sibling[1].upper()
    else:
        letter = None
    base, n = re.subn(r"\s*\b(?:sensu lato|complex|s\.\s?l\.?)\s*$", "", text.strip(), flags=re.I)
    return (base.strip() + " s.l." if (n or letter) else base.strip()), letter


def eligible(study):
    """(include?, reason): Indian field populations of an in-scope vector with an eligible test; reviews and
    laboratory-selected strains (unless they test cross-resistance) are out."""
    if not study.get("india"):
        return False, "not_india"
    if not study.get("english", True):
        return False, "not_english"
    if study.get("review"):
        return False, "review"
    if study.get("conference_abstract"):
        return False, "conference_abstract"
    if study.get("multi_country") and not study.get("india_separable"):
        return False, "india_not_separable"
    if not VECTORS.match(species_unit(str(study.get("vector", "")))[0]):
        return False, "vector_out_of_scope"
    if not study.get("field_population") and not study.get("cross_resistance"):
        return False, "laboratory_strain"
    if study.get("test_type") not in TEST_TYPES:
        return False, "no_eligible_test"
    return True, "include"


def _norm(text):
    return " ".join(str(text).split()).lower()


def record_key(test):
    """One record = species (or complex) x sibling x active x diagnostic concentration x district x collection year x
    method; text is compared without case and extra spaces, concentrations without spaces."""
    species, sibling = species_unit(str(test["species"]))
    return (species, sibling or "", _norm(test["active"]), re.sub(r"\s", "", str(test["concentration"]).lower()),
            _norm(test["district"]), str(test["year"]).strip(), str(test["test_type"]).strip())


CHECKED = ("mortality", "control", "n_tested", "rr50")


def dedupe_tests(tests):
    """One row per record key: the most complete report is kept; the other papers are listed in linked_reports, all
    States in states, and any field the linked reports give differently in conflicts."""
    frame = tests.copy()
    frame["key"] = ["|".join(record_key(r)) for r in frame.to_dict("records")]
    frame["_filled"] = frame.notna().sum(axis=1)
    out = []
    for key, rows in frame.groupby("key", sort=False):
        kept = rows.sort_values(["_filled", "paper"], ascending=[False, True]).iloc[0].to_dict()
        kept["linked_reports"] = ";".join(sorted(set(rows["paper"].astype(str))))
        states = {s.strip() for v in rows["state"].dropna().astype(str) for s in v.split(";") if s.strip()}
        kept["states"] = ";".join(sorted(states))
        kept["conflicts"] = ";".join(f for f in CHECKED if f in rows and rows[f].dropna().nunique() > 1)
        out.append(kept)
    return pd.DataFrame(out).drop(columns="_filled").reset_index(drop=True)
