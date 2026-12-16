"""Evidence-map rules: eligibility, resistance status, the unit of a record and de-duplication (spec 6.2 and 6.3)."""
import re

import pandas as pd

ADULT_TESTS = ("who_tube", "who_bottle")
LARVAL_TESTS = ("larval_diagnostic", "larval_rr50")
SUPPORTING_TESTS = ("cone", "intensity", "synergist", "mechanism_only")  # never set a status
TEST_TYPES = ADULT_TESTS + LARVAL_TESTS + ("cdc_bottle",) + SUPPORTING_TESTS
VECTORS = re.compile(r"^(Anopheles\b|Aedes (aegypti|albopictus)\b|Culex\b|Phlebotomus argentipes\b)")
GENUS = {"an.": "Anopheles", "ae.": "Aedes", "cx.": "Culex", "p.": "Phlebotomus", "ph.": "Phlebotomus",
         "st.": "Aedes", "stegomyia": "Aedes"}  # Stegomyia: a former genus name for Aedes aegypti and albopictus
EPITHET = {"albopicta": "albopictus"}  # the feminine form used with Stegomyia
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
    words = [EPITHET.get(w.lower(), w) for w in words]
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


def _stated(value):
    return value is not None and str(value).strip() not in ("", "nan", "None")


def _value(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return str(value).strip()


def dedupe_tests(tests, separate=frozenset()):
    """Linked reports of one survey become one record. Only rows of different papers link, and only when district
    and year are stated (rows of one paper that share a key are different sites or rounds; blank place or year proves
    nothing). The most complete paper's rows are kept; the other papers are listed in linked_reports, all States in
    states, and any CHECKED field in conflicts where neither paper's set of values contains the other's (a fuller report that
    includes the other's values is no conflict; the paper with most rows is kept). Keys in `separate` were
    ruled different tests on re-reading and are never linked."""
    frame = tests.copy().reset_index(drop=True)
    frame["key"] = ["|".join(record_key(r)) for r in frame.to_dict("records")]
    frame["_filled"] = frame.notna().sum(axis=1)
    linkable = [_stated(d) and _stated(y) and k not in separate
                for d, y, k in zip(frame["district"], frame["year"], frame["key"])]
    frame["_group"] = [k if ok else f"{k}#{i}" for i, (k, ok) in enumerate(zip(frame["key"], linkable))]
    out = []
    for _, rows in frame.groupby("_group", sort=False):
        papers = sorted(set(rows["paper"].astype(str)))
        if len(papers) == 1 or len(rows.groupby("paper")) == 1:
            for r in rows.to_dict("records"):
                states = {s.strip() for s in str(r.get("state") or "").split(";") if _stated(s)}
                out.append({**r, "linked_reports": papers[0], "states": ";".join(sorted(states)), "conflicts": ""})
            continue
        completeness = rows.groupby("paper")["_filled"].mean()
        size = rows.groupby("paper").size()
        kept_paper = sorted(papers, key=lambda p: (-size[p], -completeness[p], p))[0]
        states = {s.strip() for v in rows["state"].dropna().astype(str) for s in v.split(";") if _stated(s)}
        conflicts = []
        for f in CHECKED:
            if f not in rows:
                continue
            sets = {frozenset(_value(v) for v in g[f] if _stated(v)) for _, g in rows.groupby("paper")}
            sets.discard(frozenset())
            if any(not (a <= b or b <= a) for a in sets for b in sets):
                conflicts.append(f)
        for r in rows[rows["paper"].astype(str) == kept_paper].to_dict("records"):
            out.append({**r, "linked_reports": ";".join(papers), "states": ";".join(sorted(states)),
                        "conflicts": ";".join(conflicts)})
    return pd.DataFrame(out).drop(columns=["_filled", "_group"]).reset_index(drop=True)


def drop_pooled_overlaps(tests):
    """A pooled multi-district row is dropped where the same paper also gives a single-district row of the same
    species, active, concentration, year and method for one of its districts, so no test is counted twice; a pooled
    row with no such district row stays (one record listing all its places)."""
    t = tests.reset_index(drop=True)
    dists = [{_norm(d) for d in str(v).split(";") if _stated(d)} for v in t["district"]]
    same = ["paper", "species", "active", "concentration", "year", "test_type"]
    sig = [tuple(_norm(r[c]) for c in same) for r in t[same].to_dict("records")]
    single = {}
    for s, d in zip(sig, dists):
        if len(d) == 1:
            single.setdefault(s, set()).update(d)
    keep = [len(d) <= 1 or not (d & single.get(s, set())) for s, d in zip(sig, dists)]
    return t[keep].reset_index(drop=True)

MATCH = ("paper", "species", "active", "concentration", "district", "year", "mortality")


def apply_corrections(tests, corrections):
    """Corrections found by the independent verification (data/verification/corrections.csv, DEV-10). Each row names
    a test by the non-empty fields among paper, species, active, concentration, district, year and mortality, and either drops it ("drop") or
    sets one field ("set": field = value), or removes a
    duplicate of another paper's test ("link"; `record_links` then credits the paper on the kept record). A correction that matches no test raises ValueError."""
    out = tests.copy()
    keep = pd.Series(True, index=out.index)
    for c in corrections.fillna("").to_dict("records"):
        hit = pd.Series(True, index=out.index)
        for name in MATCH:
            if c.get(name, ""):
                if name == "mortality":
                    hit &= pd.to_numeric(out[name], errors="coerce").sub(float(c[name])).abs().lt(0.05)
                else:
                    hit &= out[name].astype(str).eq(c[name])
        if not hit.any():
            raise ValueError(f"correction matches no test: {c}")
        if c["action"] in ("drop", "link"):
            keep &= ~hit
        elif c["action"] == "set":
            out.loc[hit, c["field"]] = c["value"]
        else:
            raise ValueError(f"unknown action {c['action']}")
    return out[keep].reset_index(drop=True)


def record_links(tests, corrections):
    """After `dedupe_tests`: each "link" correction adds its paper to linked_reports of the kept record (same active,
    the record's linked_reports holding kept_paper, district kept_district, year kept_year). A link that finds no kept
    record raises ValueError."""
    out = tests.copy()
    for c in corrections.fillna("").to_dict("records"):
        if c.get("action") != "link":
            continue
        hit = (out["active"].astype(str).eq(c["active"]) & out["district"].astype(str).eq(c["kept_district"])
               & out["year"].astype(str).eq(c["kept_year"])
               & out["linked_reports"].astype(str).str.split(";").apply(lambda v: c["kept_paper"] in v))
        if not hit.any():
            raise ValueError(f"no kept record for link: {c}")
        out.loc[hit, "linked_reports"] = [";".join(sorted(set(v.split(";")) | {c["paper"]}))
                                          for v in out.loc[hit, "linked_reports"].astype(str)]
    return out
