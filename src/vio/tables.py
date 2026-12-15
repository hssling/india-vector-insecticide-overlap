"""Display tables built from the run outputs (overlap register, evidence map, Table 1)."""
import pandas as pd


def register_counts(ov):
    """Headline counts of the overlap register: public-health (ph) and household (hh) actives and their overlaps."""
    ph, hh, crop, food = ov["public_health"], ov["household"], ov["crop"], ov["food_crop"]
    return dict(ph=int(ph.sum()), ph_crop=int((ph & crop).sum()), ph_crop_food=int((ph & crop & food).sum()),
                hh=int(hh.sum()), hh_crop=int((hh & crop).sum()), ph_hh=int((ph & hh).sum()),
                all3=int((ph & hh & crop).sum()))


STATUSES = ("resistant", "possible", "susceptible")
Q4_VALUES = ("none", "mentioned", "measured", "association_tested")


def period(year):
    """Collection start-year band of the evidence map; a missing year is 'not stated'."""
    try:
        y = int(float(str(year).strip()))
    except ValueError:
        return "not stated"
    if y <= 2005:
        return "up to 2005"
    if y >= 2021:
        return "2021 onwards"
    start = 2006 + (y - 2006) // 5 * 5
    return f"{start}-{start + 4}"


def vector_unit(name):
    """The species a record belongs to in Table 2 and Fig. 3: complex, sibling, form, 'group', 's.s.' and labels in
    brackets are dropped (siblings stay separate records in tests.csv)."""
    import re
    from vio.evidence import species_unit
    base = species_unit(re.sub(r"\s*\(.*?\)", "", str(name)))[0]
    base = re.sub(r"\s+(s\.l\.|s\.s\.|group|form\s+\w+)$", "", base, flags=re.I)
    return re.sub(r"\s+(form\s+\w+)$", "", base, flags=re.I).strip()


def _frame(tests):
    t = tests.copy()
    t["layer"] = t["vector_layer"].fillna("")
    t["vector_unit"] = [vector_unit(s) for s in t["species"]]
    t["irac_class"] = t["irac_group"].fillna("").astype(str).replace("", "no insecticide named")
    t["period"] = [period(y) for y in t["year"]]
    t["status"] = t["status"].fillna("")
    t["_states"] = [{s for s in str(v).split(";") if s.strip() and s != "nan"} for v in t["states"]]
    return t


def _counts(rows):
    status = rows[rows["status"].isin(STATUSES)]
    states = set().union(*status["_states"]) if len(status) else set()
    out = dict(tests=len(status), **{s: int((status["status"] == s).sum()) for s in STATUSES})
    examined = set().union(*map(mechanism_types, rows.get("mechanism_tested", pd.Series(dtype=str)).fillna("")))
    out.update(states=len(states), papers=status["paper"].nunique(),
               mechanisms=int((rows["status"] == "").sum()), mechanism_types=";".join(sorted(examined)))
    return out


def evidence_map(tests):
    """Table 2: layer x vector x IRAC class x period. Status records are counted by status; records without a status
    (cone, intensity, synergist, mechanism-only, or no usable result) are counted in `mechanisms`, never as tests."""
    t = _frame(tests)
    keys = ["layer", "vector_unit", "irac_class", "period"]
    rows = [dict(zip(keys, k), **_counts(g)) for k, g in t.groupby(keys, sort=True)]
    return pd.DataFrame(rows)


def resistance_by_active(tests):
    """Status counts per active ingredient and layer (the members of a class row sum to it)."""
    t = _frame(tests)
    rows = [dict(active=a, layer=l, **_counts(g)) for (a, l), g in t.groupby(["active", "layer"], sort=True)]
    return pd.DataFrame(rows)[["active", "layer", "resistant", "possible", "susceptible", "tests", "papers"]]


def q4(papers):
    """Question 4: included papers by what they say about agricultural or household insecticide use."""
    inc = papers[papers["eligibility"] == "include"]
    counts = inc["agri_household_use"].fillna("").value_counts()
    return pd.DataFrame({"agri_household_use": Q4_VALUES, "papers": [int(counts.get(v, 0)) for v in Q4_VALUES]})


MECHANISMS = [("kdr", r"kdr|l1014|v1016|f1534|s989|t1520|i1011|l978|vgsc"), ("P450", r"p450|cyp|mfo|monooxygenase"),
              ("esterase", r"ester|cce"), ("GST", r"gst|glutathione"), ("ace-1", r"ace-?1|ache|g119"),
              ("Rdl", r"rdl|gaba"), ("synergist", r"synergist|pbo")]


def mechanism_types(tested):
    """The mechanism types a record examined, from its ';'-separated mechanism_tested list."""
    import re
    text = str(tested or "").lower()
    return {name for name, pattern in MECHANISMS if re.search(pattern, text)}


def _rps(res, active, layer):
    r = res[(res["active"] == active) & (res["layer"] == layer)]
    return "/".join(str(int(r[c].sum())) for c in ("resistant", "possible", "susceptible"))


def table1(overlap, consumption, imports, resistance, year="2024-25"):
    """Table 1: one row per active registered on crops and for public-health or household use, with its register
    columns, reported national consumption in `year` (status beside it), imports apart, and resistance counts
    resistant/possible/susceptible in mosquitoes and in sand flies."""
    ov = overlap[overlap["crop"] & (overlap["public_health"] | overlap["household"])].copy()
    cons = consumption[consumption["year"] == year].set_index("active")
    imp = imports[imports["year"] == year].set_index("active")
    ov["consumption_2024_25_t"] = [cons["tonnes"].get(a) for a in ov["active"]]
    ov["consumption_status"] = [cons["status"].get(a, "not reported") for a in ov["active"]]
    ov["imports_2024_25_t"] = [imp["tonnes"].get(a) for a in ov["active"]]
    ov["mosquito_rps"] = [_rps(resistance, a, "mosquito") for a in ov["active"]]
    ov["sand_fly_rps"] = [_rps(resistance, a, "sand fly") for a in ov["active"]]
    return ov.sort_values("active").reset_index(drop=True)
