"""The data each figure draws (so every plotted value can be checked against its CSV cell) and PRISMA 2020 counts."""
import pandas as pd

SETS = ["crop", "public_health", "household"]
PERIODS = ["up to 2005", "2006-2010", "2011-2015", "2016-2020", "2021 onwards", "not stated"]
CLASS_GROUPS = [("DDT (3B)", {"3B"}), ("Organophosphates (1B)", {"1B"}), ("Pyrethroids (3A)", {"3A"}),
                ("Carbamates (1A)", {"1A"}), ("Other classes", None)]


def upset_counts(sets):
    """One row per exact combination of the three registers that holds at least one active, largest first."""
    s = sets[SETS].astype(bool)
    counts = s[s.any(axis=1)].value_counts().rename("n").reset_index()
    return counts.sort_values(["n"] + SETS, ascending=[False, False, False, False]).reset_index(drop=True)


def consumption_panels(consumption, actives):
    """Year x active tonnes; 'not reported' stays missing (a gap), a reported zero is 0."""
    c = consumption[consumption["active"].isin(actives)].copy()
    c.loc[c["status"] == "not reported", "tonnes"] = float("nan")
    c.loc[c["status"] == "zero", "tonnes"] = 0.0
    return c.pivot(index="year", columns="active", values="tonnes").reindex(columns=actives).sort_index()


def _class_group(code):
    for name, codes in CLASS_GROUPS:
        if codes is None or code in codes:
            return name


def map_grid(table2, min_tests=10):
    """Fig. 3 grid: rows = species (those with fewer than min_tests status tests folded into 'Other <genus>'),
    columns = (class group, period); returns (tests, share resistant)."""
    t = table2[table2["tests"] > 0].copy()
    total = t.groupby("vector_unit")["tests"].sum()
    t["row"] = [v if total[v] >= min_tests else f"Other {v.split()[0]}" for v in t["vector_unit"]]
    t["group"] = t["irac_class"].map(_class_group)
    cols = pd.MultiIndex.from_tuples([(g, p) for g, _ in CLASS_GROUPS for p in PERIODS])
    agg = t.groupby(["row", "group", "period"])[["tests", "resistant"]].sum()
    tests = agg["tests"].unstack(["group", "period"]).reindex(columns=cols).fillna(0).astype(int)
    res = agg["resistant"].unstack(["group", "period"]).reindex(columns=cols).fillna(0)
    layer = t.groupby("row")["layer"].first()
    order = sorted(tests.index, key=lambda r: (layer[r] != "mosquito", r.startswith("Other"), -tests.loc[r].sum()))
    tests, res = tests.loc[order], res.loc[order]
    return tests, (res / tests.where(tests > 0))


def prisma_counts(root):
    """PRISMA 2020 flow numbers from the search log, record list, screening outcome and paper eligibility."""
    log = pd.read_csv(root / "outputs" / "search_log.csv")
    rec = pd.read_csv(root / "data" / "search" / "records.csv", dtype=str).fillna("")
    out = pd.read_csv(root / "data" / "screening" / "ta_outcome.csv", dtype=str)
    papers = pd.read_csv(root / "outputs" / "papers.csv", dtype=str).fillna("")
    other = rec["sources"].str.split(";").map(lambda s: all("handsearch" in x for x in s))
    excl = papers[papers["eligibility"] == "exclude"]["reason"].str.split(" \\(").str[0].value_counts()
    return dict(identified_databases=int(log["retrieved"].sum()),
                duplicates=int(log["retrieved"].sum() - (~other).sum()),
                identified_other=int(other.sum()),
                other_mtm=int(rec["sources"].str.contains("handsearch_mtm").sum()),
                other_reviews=int(rec["sources"].str.contains("handsearch_reviews").sum()),
                screened=len(out), excluded_ta=int((out["outcome"] == "exclude").sum()),
                sought=int((out["outcome"] == "include").sum()),
                not_retrieved=int((papers["eligibility"] == "not_obtained").sum()),
                assessed=int(papers["eligibility"].isin(["include", "exclude"]).sum()),
                excluded_reasons={k: int(v) for k, v in excl.items()},
                included=int((papers["eligibility"] == "include").sum()))
