"""Evidence map: outputs/tests.csv (the reconciled tests with current States, IRAC group and period), Table 2
(outputs/table2.csv), resistance by active (outputs/resistance_by_active.csv), Table 1 (outputs/table1.csv) and
question 4 (outputs/q4.csv). Run: PYTHONPATH=src python src/12_evidence_map.py
"""
from pathlib import Path

import pandas as pd

from vio import places, tables

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data", ROOT / "outputs"


def _year(value):
    try:
        return str(int(float(value)))
    except (TypeError, ValueError):
        return ""


def build_tests(tests, irac, aliases, moves):
    t = tests.copy()
    name = t["active"].fillna("").str.strip().str.lower()
    t["active"] = name.map(dict(zip(aliases["name"], aliases["active"]))).fillna(name)
    group = dict(zip(irac["active"], irac["irac_group"]))
    t["irac_group"] = t["active"].map(group).fillna("")
    t["vector"] = t["species"]
    t["year"] = [_year(y) for y in t["year"]]
    t["states_reported"] = t["states"].fillna("")
    t["states"] = [places.current_states(s, d, y, moves) for s, d, y in zip(t["states_reported"],
                                                                               t["district"].fillna(""), t["year"])]
    t["period"] = [tables.period(y) for y in t["year"]]
    return t


def main():
    irac = pd.concat([pd.read_csv(DATA / "irac_groups.csv", dtype=str), pd.read_csv(DATA / "irac_vector_extra.csv",
                                                                                   dtype=str)])
    tests = build_tests(pd.read_csv(DATA / "extraction" / "tests_reconciled.csv", dtype=str), irac,
                        pd.read_csv(DATA / "test_active_aliases.csv", dtype=str), places.load_moves(DATA / "state_moves.csv"))
    missing = sorted(set(tests.loc[(tests.active != "") & (tests.irac_group == ""), "active"]))
    if missing:
        raise SystemExit(f"actives without an IRAC group: {missing}")
    tests.to_csv(OUT / "tests.csv", index=False)
    tables.evidence_map(tests).to_csv(OUT / "table2.csv", index=False)
    res = tables.resistance_by_active(tests)
    res.to_csv(OUT / "resistance_by_active.csv", index=False)
    overlap = pd.read_csv(OUT / "overlap.csv")
    t1 = tables.table1(overlap, pd.read_csv(OUT / "consumption.csv"), pd.read_csv(OUT / "imports.csv"), res)
    t1.to_csv(OUT / "table1.csv", index=False)
    papers = pd.read_csv(OUT / "papers.csv", dtype=str).fillna("")
    tables.q4(papers).to_csv(OUT / "q4.csv", index=False)
    print(len(tests), "tests;", len(t1), "Table 1 rows;", tables.q4(papers).set_index("agri_household_use").papers.to_dict())


if __name__ == "__main__":
    main()
