"""Programme-guidance check: for each molecule or class the programme recommends for a vector, the documented
resistance in that vector in the last 10 years, nationally and inside the operational area where the guidance names one.
It reports documented resistance, not programme failure."""
import pandas as pd

BASES = ("programme guidance", "CIB&RC approval")
COLUMNS = ["vector", "target", "target_level", "intervention", "operational_states", "source_id", "page", "basis"]


def load_pairs(path):
    return pd.read_csv(path, dtype=str).fillna("")[COLUMNS]


def _states(value):
    return {s.strip() for s in str(value).split(";") if s.strip()}


def match(pairs, tests, search_year, window=10):
    """One row per pair: resistant tests and States reporting them, nationally and in the operational area (NaN where
    the guidance names no area). Tests count from search_year - window onwards; only 'resistant' counts."""
    recent = tests[(tests["year"].astype(int) >= search_year - window) & (tests["status"] == "resistant")]
    out = []
    for p in pairs.to_dict("records"):
        mine = recent[recent["vector"].astype(str).str.startswith(p["vector"])]
        column = "irac_group" if p["target_level"] == "class" else "active"
        mine = mine[mine[column] == p["target"]]
        states = set().union(*map(_states, mine["states"])) if len(mine) else set()
        row = dict(vector=p["vector"], target=p["target"], intervention=p["intervention"], basis=p["basis"],
                   resistant_tests=len(mine), states_resistant=len(states),
                   area_resistant_tests=float("nan"), area_states_resistant=float("nan"))
        area = _states(p["operational_states"])
        if area:
            inside = mine[[bool(_states(s) & area) for s in mine["states"]]]
            row["area_resistant_tests"] = len(inside)
            row["area_states_resistant"] = len(set().union(*map(_states, inside["states"])) & area) if len(
                inside) else 0
        out.append(row)
    return pd.DataFrame(out)
